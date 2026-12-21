// SPDX-License-Identifier: GPL-3.0-only
#include "eval.hpp"
#include <iostream>
#include <sstream>
#include <stdexcept>

using namespace cb;
namespace {

void require(bool ok) {
    if (!ok) throw std::logic_error("inference consistency failure");
}

void verify(const Board& b) {
    Board loaded;
    require(loaded.load(b.fen()));
    const Features f = features(b), ref = features(loaded);
    require(f.diff == ref.diff && f.phase == ref.phase);
    require(evaluate(b) == evaluate(loaded) && b.key == loaded.key);
}

void edge(const std::string& fen, const std::string& action) {
    Board parent;
    require(parent.load(fen));
    Moves moves;
    parent.legal(moves);
    const auto old = evaluate(parent);
    for (int i = 0; i < moves.n; ++i) {
        if (uci(moves.list[i]) != action) continue;
        {
            Board child = parent;
            child.play(moves.list[i]);
            verify(child);
        }
        verify(parent);
        require(parent.fen() == fen && old == evaluate(parent));
        return;
    }
    throw std::logic_error("missing special move");
}

// Reconstruct the exact training positions from moves and derive a canonical
// identity separately from the sampler. No search or label generation here.
void replay() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream in(line);
        Board b;
        std::string action;
        while (in >> action) {
            Moves moves;
            b.legal(moves);
            Move selected{};
            bool ep = false;
            for (int i = 0; i < moves.n; ++i) {
                Move m = moves.list[i];
                if (uci(m) == action) selected = m;
                ep |= b.type(m.from()) == PAWN && b.type(m.to()) == EMPTY
                      && (m.from() % 8 != m.to() % 8);
            }
            require(selected.raw);
            std::cout << b.fen() << '\t' << ep << '\n';
            b.play(selected);
        }
    }
}
} // namespace
int main(int argc, char** argv) {
    if (argc == 2 && std::string(argv[1]) == "--replay") {
        replay();
        return std::cout.good() ? 0 : 1;
    }
    require(argc == 1);
    edge("4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1", "e1g1");
    edge("4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1", "e1c1");
    edge("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", "e5d6");
    for (char to : std::string("qrbn"))
        edge("4k3/P7/8/8/8/8/8/4K3 w - - 0 1", std::string("a7a8") + to);
    std::string fen;
    while (std::getline(std::cin, fen)) {
        Board b;
        require(b.load(fen));
        verify(b);
        Moves moves;
        b.legal(moves);
        const auto old = evaluate(b);
        for (int i = 0; i < moves.n; ++i) {
            Board child = b;
            child.play(moves.list[i]);
            verify(child);
        }
        require(b.fen() == fen && evaluate(b) == old);
        auto f = features(b);
        std::cout << old << ' ' << moves.n << ' ' << f.phase;
        for (int value : f.diff) std::cout << ' ' << value;
        std::cout << '\n';
    }
}
