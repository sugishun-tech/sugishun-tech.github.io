// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include "board.hpp"
#include <array>

namespace cb {

// Every feature is white minus black. The phase counts major and minor
// pieces on both sides, from 0 in pawn endings to 24 at the initial setup.
enum Term {
    Pawns, Knights, Bishops, Rooks, Queens, TwoBishops,
    KnightLocation, BishopLocation, RookReach, QueenReach,
    KnightReach, BishopReach, BackRankMinor, EarlyQueen,
    CenterPawns, PawnAdvance, Isolated, Doubled, Supported, Neighbors,
    FreeRun, Escort, OpenLane, HalfLane, DeepRook,
    KingLocation, Shield, Exposed, RingThreat, PawnThreat, Space, Initiative,
    TermCount
};

struct Features {
    std::array<int, TermCount> diff{};
    int phase = 0;
};

struct Weight {
    int opening, ending;
};

const std::array<Weight, TermCount>& coefficients();
Features features(const Board&);
int evaluate(const Board&);

} // namespace cb
