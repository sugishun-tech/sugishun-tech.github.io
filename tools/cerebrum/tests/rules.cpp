// The external chess oracles, if any, are separate from this native test.
#include "../engine/board.hpp"

#include <algorithm>
#include <array>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string_view>
#include <type_traits>

namespace {
using namespace cb;

static_assert(std::is_trivially_copyable_v<Board>);

void expect(bool value, const std::string& context) {
    if (!value) throw std::runtime_error(context);
}

Board position(const std::string& fen) {
    Board b;
    expect(b.load(fen), "Rejected " + fen);
    expect(b.fen() == fen, "Round trip mismatch " + fen + " / " + b.fen());
    return b;
}

Move find(const Board& b, std::string_view text) {
    Moves moves;
    b.legal(moves);
    for (int i = 0; i < moves.n; ++i) {
        auto m = moves.list[i];
        if (uci(m) == text) return m;
    }
    return {};
}

void push_move(Board& b, std::string_view text) {
    auto m = find(b, text);
    expect(m.raw != 0, "Missing " + std::string(text) + " at " + b.fen());
    b.play(m);
}

uint64_t leaves(const Board& parent, int depth) {
    Moves moves;
    parent.legal(moves);
    if (depth == 1) return moves.n;
    uint64_t count = 0;
    for (int i = 0; i < moves.n; ++i) {
        auto next = parent;
        next.play(moves.list[i]);
        count += leaves(next, depth - 1);
    }
    return count;
}

// Widely published orthodox chess perft fixtures. Expected leaf counts
// are test-only observations. They never enter the engine or training.
void perft(const Board& b, std::initializer_list<uint64_t> known) {
    int d = 0;
    for (auto wanted : known) {
        auto got = leaves(b, ++d);
        expect(got == wanted, b.fen() + " depth " + std::to_string(d) + " wanted "
                + std::to_string(wanted) + " got " + std::to_string(got));
    }
    std::cout << "perft d" << d << " = " << *(known.end() - 1) << '\n';
}

void test_trees() {
    perft(Board{}, {20, 400, 8902, 197281, 4865609});
    perft(position("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"),
          {48, 2039, 97862, 4085603});
    perft(position("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"),
          {14, 191, 2812, 43238, 674624});
    perft(position("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"),
          {6, 264, 9467, 422333});
    perft(position("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8"),
          {44, 1486, 62379, 2103487});
    perft(position("r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10"),
          {46, 2079, 89890, 3894594});
}

// Compare the specialized generator with the full ordered legal list.
// The optimization needs a sufficient (never a necessary) mobility test.
void verify_frontier(const Board& b, const Moves& all) {
    Moves tactical;
    b.tactical(tactical);
    int matched = 0;
    bool has_push = false;
    for (int i = 0; i < all.n; ++i) {
        auto m = all.list[i];
        if (b.type(m.from()) == PAWN && m.to() % 8 == m.from() % 8) has_push = true;
        if (m.promo() || b.capture(m)) {
            if (matched >= tactical.n || tactical.list[matched++] != m)
                throw std::runtime_error("Missing or reordered tactic " + b.fen());
        }
    }
    if (matched != tactical.n || (!b.check() && b.free_push() && !has_push))
        throw std::runtime_error("Invalid tactical or mobility result " + b.fen());
}

void test_frontier() {
    for (const char* fen : {
            "k7/8/8/3pP3/4K3/8/8/8 w - d6 0 12",
            "4r2k/8/8/2PpP3/8/8/8/4K3 w - d6 0 1",
            "k7/8/8/1KpP3r/8/8/8/8 w - c6 0 32",
            "8/8/6k1/8/8/8/1p6/R3K3 b Q - 0 22",
            "1r5k/P7/8/8/8/8/8/K7 w - - 0 1",
            "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 20",
            "k7/8/1QK5/8/8/8/8/8 b - - 4 50"}) {
        Board b = position(fen);
        Moves all;
        b.legal(all);
        verify_frontier(b, all);
    }
    expect(!position("k7/8/8/8/8/8/KP5r/8 w - - 0 1").free_push(), "rank pin");
    expect(!position("k7/8/8/8/8/2b5/1P6/K7 w - - 0 1").free_push(), "diagonal pin");
    expect(position("4r2k/8/8/8/8/8/4P3/4K3 w - - 0 1").free_push(), "file pin");
}

void test_specials() {
    Board start;
    auto initial = start.key;
    expect(uci({}) == "0000", "null move");
    for (auto move : {"b1a3", "g8f6", "a3b1", "f6g8"}) push_move(start, move);
    expect(initial == start.key && start.halfmove == 4, "knight repetition");
    push_move(start, "a2a4");
    expect(start.fen() == "rnbqkbnr/pppppppp/8/8/P7/8/1PPPPPPP/RNBQKBNR b KQkq a3 0 3", "double");
    auto no_ep = position("rnbqkbnr/pppppppp/8/8/P7/8/1PPPPPPP/RNBQKBNR b KQkq - 0 3");
    expect(start.key == no_ep.key, "irrelevant EP");

    auto ep = position("k7/8/8/3pP3/4K3/8/8/8 w - d6 0 12");
    expect(ep.key != position("k7/8/8/3pP3/4K3/8/8/8 w - - 0 12").key, "legal EP key");
    expect(ep.check() && ep.capture(find(ep, "e5d6")), "ep check evasion");
    push_move(ep, "e5d6");
    expect(ep.fen() == "k7/8/3P4/8/4K3/8/8/8 b - - 0 12", "ep result");

    auto pinned = position("3k4/8/8/1KpP3r/8/8/8/8 w - c6 0 32");
    expect(!find(pinned, "d5c6").raw, "horizontal EP pin");
    expect(pinned.key == position("3k4/8/8/1KpP3r/8/8/8/8 w - - 0 32").key, "pinned EP key");
    auto split = position("4r2k/8/8/2PpP3/8/8/8/4K3 w - d6 0 1");
    expect(!find(split, "e5d6").raw && find(split, "c5d6").raw, "one of two EP allowed");

    auto castle = position("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 20");
    auto rights = castle.key;
    for (auto m : {"a1b1", "h8g8", "b1a1", "g8h8"}) push_move(castle, m);
    expect(castle.key != rights && castle.fen() == "r3k2r/8/8/8/8/8/8/R3K2R w Kq - 4 22", "lost rights");
    push_move(castle, "e1g1");
    push_move(castle, "e8c8");
    expect(castle.fen() == "2kr3r/8/8/8/8/8/8/R4RK1 w - - 6 23", "castling result");
    auto corner = position("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 1 25");
    push_move(corner, "h8h1");
    expect(corner.fen() == "r3k3/8/8/8/8/8/8/R3K2r w Qq - 0 26", "rook capture");
    auto through = position("4kr2/8/8/8/8/8/8/R3K2R w KQ - 0 1");
    expect(find(through, "e1c1").raw && !find(through, "e1g1").raw, "attacked transit");
    auto promotion = position("8/8/6k1/8/8/8/1p6/R3K3 b Q - 0 22");
    for (char suffix : std::string_view("qrbn")) {
        for (auto dest : {"b2b1", "b2a1"}) {
            auto b = promotion;
            push_move(b, std::string(dest) + suffix);
            expect(b.type(dest[2] - 'a') == int(std::string_view("pnbrq").find(suffix)), "promotion");
            expect(b.key == position(b.fen()).key && !b.halfmove, "promotion hash");
        }
    }
}

void test_endings() {
    Moves moves;
    auto mate = position("k7/1Q6/2K5/8/8/8/8/8 b - - 150 95");
    mate.legal(moves);
    expect(mate.check() && !moves.n, "mate");
    auto stalemate = position("k7/8/1QK5/8/8/8/8/8 b - - 4 50");
    stalemate.legal(moves);
    expect(!stalemate.check() && !moves.n, "stalemate");
    expect(position("k7/8/8/8/8/K7/8/8 b - - 0 1").dead(), "bare");
    expect(position("k7/8/8/8/8/K7/8/N7 b - - 0 1").dead(), "single minor");
    expect(position("k7/8/8/8/1b6/1K6/3B4/4B3 b - - 0 1").dead(), "one shade");
    expect(!position("k7/8/8/8/8/K7/3B4/3B4 b - - 0 1").dead(), "two shades");
    expect(!position("k7/8/8/8/8/K7/3N4/4N3 b - - 0 1").dead(), "two knights");
}

void test_parser() {
    Board b;
    auto key = b.key;
    for (auto bad : {"", "8/8/8/8/8/8/8/8 w - - 0 1", "8/8/8/8/8/8/8/kK6 b - - 0 1",
                     "4k3/8/8/8/8/8/8/4K3 w K - 0 1", "k7/8/8/8/8/8/8/4K3 w - a6 0 1",
                     "k7/8/8/8/8/8/8/4K2p b - - 0 1", "k7/8/8/8/8/8/8/4K3 b - - -1 1",
                     "k7/8/8/8/8/8/8/4K3 b - - 0 0", "k7/8/8/8/8/8/8/4K3 b - - 0 1 extra",
                     "k7/8/8/8/8/8/8/4K3 W - - 0 1", "kr6/8/8/8/8/8/8/1K6 b - - 0 1",
                     "k7/8/8/8/8/8/8/4K3 b - - 2147483648 1", "k7/8/8/8/8/8/8/4K3 w - - 1"}) {
        expect(!b.load(bad) && b.key == key && b.fen() == Board{}.fen(), "non-atomic rejection");
    }
}

void test_random() {
    std::mt19937 rng(658312);
    std::array<Board, 151> stack;
    int count = 0;
    for (int game = 0; game < 64; ++game) {
        int ply = 0;
        while (ply < 150) {
            const Board& b = stack[ply];
            Moves moves;
            b.legal(moves);
            verify_frontier(b, moves);
            if (!moves.n) break;
            auto& child = stack[ply + 1];
            child = b;
            auto m = moves.list[rng() % moves.n];
            child.play(m);
            expect(!child.attacked(child.king(b.side), child.side), "self-check");
            ++count;
            ++ply;
        }
        while (ply >= 0) {
            const Board& b = stack[ply--];
            Board decoded = position(b.fen());
            expect(b.key == decoded.key && b.occ() == decoded.occ(), "hash/occupancy");
            for (int c : {WHITE, BLACK}) for (int p = PAWN; p <= KING; ++p)
                expect(b.pieces[c][p] == decoded.pieces[c][p], "piece mask");
            for (int s = 0; s < 64; ++s)
                expect(b.type(s) == decoded.type(s) && b.color(s) == decoded.color(s), "mailbox");
            if (ply < 0) expect(b.key == Board{}.key, "undo to root");
        }
    }
    std::cout << "random plies checked " << count << '\n';
}
} // namespace

int main() {
    try {
        test_trees();
        test_specials();
        test_frontier();
        test_endings();
        test_parser();
        test_random();
        std::cout << "rules passed\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
