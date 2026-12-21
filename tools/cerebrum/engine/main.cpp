// SPDX-License-Identifier: GPL-3.0-only
#include "search.hpp"
#include "eval.hpp"
#include <algorithm>
#include <charconv>
#include <iostream>
#include <sstream>
#include <syncstream>
#include <thread>

namespace cb {
using Words = std::vector<std::string>;

void send(const std::string& line) {
    std::osyncstream(std::cout) << line << std::endl;
}

Words split(const std::string& line) {
    std::istringstream input(line);
    Words words;
    std::string word;
    while (input >> word) words.push_back(word);
    return words;
}

template<typename T>
bool number(const std::string& token, T& value) {
    T n{};
    auto end = token.data()+token.size();
    auto r = std::from_chars(token.data(), end, n);
    if (r.ec != std::errc{} || r.ptr != end || n < 0) return false;
    value = n;
    return true;
}

Move parse(const Board& b, const std::string& text) {
    Moves all;
    b.legal(all);
    for (int i=0; i<all.n; ++i) if (uci(all.list[i]) == text) return all.list[i];
    return {};
}

uint64_t perft(const Board& b, int depth, bool divide, const std::atomic_bool& stop) {
    if (!depth) return 1;
    Moves moves;
    b.legal(moves);
    if (!divide && depth == 1) return moves.n;
    uint64_t sum = 0;
    for (int i=0; i<moves.n && !stop.load(); ++i) {
        Board next = b;
        next.play(moves.list[i]);
        uint64_t n = perft(next, depth-1, false, stop);
        if (divide) send(uci(moves.list[i]) + ": " + std::to_string(n));
        sum += n;
    }
    return sum;
}

void info(const Result& r) {
    std::ostringstream s;
    s << "info depth " << r.depth << " seldepth " << r.selective << " score ";
    if (std::abs(r.score) >= mate-horizon)
        s << "mate " << (r.score < 0 ? -1 : 1) * ((mate-std::abs(r.score)+1)/2);
    else s << "cp " << r.score;
    s << " time " << r.elapsed << " nodes " << r.nodes
      << " nps " << 1000*r.nodes/std::max<int64_t>(r.elapsed,1);
    if (!r.pv.empty()) {
        s << " pv";
        for (Move m : r.pv) s << ' ' << uci(m);
    }
    send(s.str());
}

class Session {
    Board board;
    std::vector<uint64_t> history{board.key};
    Search search;
    std::atomic_bool stop{false};
    std::thread worker;
    int hash = 16;
    bool wait_for_stop = false;
    void finish() {
        stop.store(true);
        if (worker.joinable()) worker.join();
    }

    void position(const Words& w) {
        Board b;
        size_t i = 2;
        if (w.size() >= 8 && w[1] == "fen") {
            std::string fen = w[2];
            for (i=3; i<8; ++i) fen += " " + w[i];
            if (!b.load(fen)) return send("info string Invalid position");
        } else if (w.size()<2 || w[1]!="startpos") return send("info string Invalid position");
        std::vector<uint64_t> path{b.key};
        if (i<w.size() && w[i++]!="moves") return send("info string Invalid position");
        for (; i<w.size(); ++i) {
            Move m = parse(b,w[i]);
            if (!m.raw) return send("info string Invalid move " + w[i]);
            b.play(m);
            path.push_back(b.key);
        }
        board = b;
        history = std::move(path);
    }

    void option(const Words& w) {
        if (w == Words{"setoption","name","Clear","Hash"}) return search.reset();
        if (w.size()==5 && w[1]=="name" && w[3]=="value") {
            int n = 0;
            if (number(w[4],n)) {
                if ((w[2]=="Threads" || w[2]=="MultiPV") && n==1) return;
                if (w[2]=="Hash" && n>=1 && n<=1024) {
                    if (n!=hash) {
                        search = Search(n);
                        hash = n;
                    }
                    return;
                }
            }
        }
        send("info string Invalid option or value");
    }

    void go(const Words& w) {
        wait_for_stop = false;
        auto received = std::chrono::steady_clock::now();
        stop.store(false);
        if (w.size()==3 && w[1]=="perft") {
            int depth;
            if (!number(w[2],depth) || depth>12) return send("info string Invalid perft depth");
            worker = std::thread([this,depth]{
                auto total = perft(board,depth,true,stop);
                send("Nodes searched: " + std::to_string(total));
            });
            return;
        }
        Limits l;
        int64_t left = -1, inc = 0, horizon_moves = 28;
        bool limited = false, clock_seen = false;
        for (size_t i=1; i<w.size(); ++i) {
            auto name = w[i];
            if (name=="infinite") { l.infinite = true; continue; }
            if (name=="searchmoves") {
                l.restrict_moves = true;
                while (i+1<w.size()) {
                    Move m = parse(board,w[i+1]);
                    if (!m.raw) break;
                    l.root_moves.push_back(m);
                    ++i;
                }
                continue;
            }
            if (i+1>=w.size()) break;
            uint64_t n = 0;
            if (name=="wtime" || name=="btime") clock_seen = true;
            if (!number(w[i+1],n)) {
                if (name!="wtime" && name!="btime" && name!="movetime") continue;
                // Some clock managers report negative or exhausted time.
                n = 0;
            }
            ++i;
            int64_t ms = int64_t(std::min<uint64_t>(n,1000000000000ULL));
            if (name==(board.side ? "btime" : "wtime")) left = ms;
            if (name==(board.side ? "binc" : "winc")) inc = ms;
            if (name=="movestogo") horizon_moves = std::clamp<int64_t>(ms,1,1000);
            if (name=="nodes") { l.nodes = n; limited = true; }
            if (name=="depth") { l.depth = std::clamp<int64_t>(ms,1,horizon-1); limited = true; }
            if (name=="movetime") l.milliseconds = std::max<int64_t>(0,ms-std::min<int64_t>(6,ms/5));
        }
        if (l.restrict_moves && l.root_moves.empty()) {
            send("info string No legal searchmoves");
            return send("bestmove 0000");
        }
        if (clock_seen && left<0) left = 0;
        if (left>=0 && !l.infinite) {
            // Keep a communication reserve, spread the rest over expected
            // moves, and spend only the increment that can actually be covered.
            int64_t bank = std::max<int64_t>(0,left-std::max<int64_t>(12,left/20));
            int64_t budget = std::min(bank,bank/horizon_moves + 9*inc/10);
            if (left < 500) budget = budget * left / 500;
            // A second ceiling must never supersede a shorter clock.
            if (l.milliseconds < 0 || budget < l.milliseconds) l.milliseconds = budget;
        }
        if (!limited && l.milliseconds<0) l.infinite = true;
        wait_for_stop = l.infinite;
        // When barely any clock remains, avoid scheduling a new thread.
        // Keep a small deterministic cap even if the increment is large.
        bool emergency = !l.infinite && left>=0 && left<=150;
        if (emergency) {
            l.nodes = std::min<uint64_t>(l.nodes, 256);
            l.milliseconds = std::min<int64_t>(l.milliseconds, 1);
        }
        auto work = [this,l,received]() mutable {
            if (l.milliseconds >= 0) {
                auto setup = std::chrono::duration_cast<std::chrono::milliseconds>(
                    std::chrono::steady_clock::now()-received).count();
                l.milliseconds = std::max<int64_t>(0, l.milliseconds - setup);
            }
            Result result = search.run(board,history,l,&stop,info);
            while (l.infinite && !stop.load()) std::this_thread::sleep_for(std::chrono::milliseconds(1));
            if (result.depth) info(result);
            send("info string cutoffs " + std::to_string(result.cutoffs) +
                 " hits " + std::to_string(result.hits) + " reduced " + std::to_string(result.reduced)
                 + " visited " + std::to_string(result.nodes));
            send("bestmove " + (result.move.raw ? uci(result.move) : std::string("0000")));
        };
        if (emergency) work();
        else worker = std::thread(std::move(work));
    }
public:
    ~Session() { finish(); }
    bool command(const std::string& line) {
        Words w = split(line);
        if (w.empty()) return true;
        const auto& cmd = w[0];
        if (cmd=="uci") {
            send("id name cerebrum " CB_VERSION "\nid author Cerebrum contributors\n"
                 "option name Hash type spin default 16 min 1 max 1024\n"
                 "option name Threads type spin default 1 min 1 max 1\n"
                 "option name MultiPV type spin default 1 min 1 max 1\n"
                 "option name Clear Hash type button\nuciok");
        } else if (cmd=="isready") send("readyok");
        else if (cmd=="d") send("Fen: " + board.fen());
        else if (cmd=="eval") send("info string evaluation cp " + std::to_string(evaluate(board)));
        else if (cmd=="quit") return false;
        else if (cmd=="stop") finish();
        else if (cmd=="position" || cmd=="ucinewgame" || cmd=="go" || cmd=="setoption") {
            finish();
            if (cmd=="position") position(w);
            if (cmd=="setoption") option(w);
            if (cmd=="ucinewgame") {
                search.reset();
                board = Board{};
                history = {board.key};
            }
            if (cmd=="go") go(w);
        }
        return true;
    }
    void wait() {
        if (wait_for_stop) finish();
        else if (worker.joinable()) worker.join();
    }
};
} // namespace cb

int main(int argc, char** argv) {
    if (argc==2 && std::string(argv[1])=="--version") {
        cb::send("cerebrum " CB_VERSION);
        return 0;
    }
    cb::Session session;
    if (argc>1) {
        std::string command = argv[1];
        for (int i=2; i<argc; ++i) command += " " + std::string(argv[i]);
        session.command(command);
        session.wait();
        return 0;
    }
    std::string line;
    while (std::getline(std::cin,line)) if (!session.command(line)) return 0;
    session.wait();
}
