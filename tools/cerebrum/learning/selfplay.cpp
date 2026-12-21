// SPDX-License-Identifier: GPL-3.0-only
// Only this executable generates teacher data. No game, weights or position inputs.
#include "eval.hpp"
#include "search.hpp"
#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <random>
#include <sstream>
#include <stdexcept>

using namespace cb;
namespace {

std::string identity(const Board& b, const Moves& moves) {
    std::istringstream in(b.fen());
    std::string pieces, side, rights, ep;
    in >> pieces >> side >> rights >> ep;
    bool legal = false;
    for (int i = 0; ep != "-" && i < moves.n; ++i) {
        auto m = moves.list[i];
        legal |= b.type(m.from()) == PAWN && b.type(m.to()) == EMPTY && b.capture(m);
    }
    return pieces + " " + side + " " + rights + " " + (legal ? ep : "-");
}

int random_index(std::mt19937_64& stream, unsigned n) {
    const uint64_t threshold = (uint64_t{0} - n) % n;
    uint64_t x;
    do { x = stream(); } while (x < threshold);
    return int(x % n);
}

void generate(int game) {
    std::mt19937_64 stream(217001 + game);
    Search player(16), teacher(16);
    Limits fast, deep;
    fast.nodes = 500;
    deep.nodes = 10000;
    Board b;
    std::vector<uint64_t> keys{b.key};
    std::string moves_played;
    uint64_t play_nodes = 0, label_nodes = 0;
    for (int ply = 0; ; ++ply) {
        Moves moves;
        b.legal(moves);
        const char* why = nullptr;
        if (!moves.n) why = b.check() ? "mate" : "stalemate";
        else if (b.dead()) why = "dead";
        else if (std::count(keys.begin(), keys.end(), b.key) >= 3) why = "repetition";
        else if (b.halfmove >= 100) why = "fifty";
        else if (ply >= 96) why = "cutoff";
        if (why) {
            std::cout << "G\t" << game << '\t' << why << '\t' << play_nodes << '\t'
                      << label_nodes << '\t' << moves_played << '\n';
            return;
        }

        Move action;
        if (ply < 12) action = moves.list[random_index(stream, moves.n)];
        else {
            const auto played = player.run(b, keys, fast);
            play_nodes += played.nodes;
            action = played.move;
            if (ply % 4 == game % 4 && !b.check()) {
                const auto label = teacher.run(b, keys, deep);
                label_nodes += label.nodes;
                // A static estimate on a tactical recapture would be misleading.
                if (label.depth >= 3 && label.move.raw && !b.capture(label.move)
                    && !label.move.promo() && std::abs(label.score) <= 1500) {
                    const auto f = features(b);
                    std::cout << "S\t" << game << '\t' << ply << '\t' << identity(b, moves)
                              << '\t' << b.fen() << '\t' << label.depth << '\t' << label.score
                              << '\t' << evaluate(b) << '\t' << f.phase;
                    for (int v : f.diff) std::cout << '\t' << v;
                    std::cout << '\n';
                }
            }
        }
        if (std::find(moves.list, moves.list + moves.n, action) == moves.list + moves.n)
            throw std::logic_error("nonlegal self-play move");
        if (ply) moves_played += ' ';
        moves_played += uci(action);
        b.play(action);
        keys.push_back(b.key);
    }
}
} // namespace

int main() {
    std::cout << "W";
    for (auto w : coefficients()) std::cout << '\t' << w.opening << '\t' << w.ending;
    std::cout << '\n';
    for (int game = 0; game < 160; ++game) generate(game);
    return std::cout.good() ? 0 : 1;
}
