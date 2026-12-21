// SPDX-License-Identifier: GPL-3.0-only
#include "eval.hpp"

#include <algorithm>
#include <bit>
#include <cstdlib>

namespace cb {
namespace {

// BEGIN COEFFICIENTS
constexpr std::array<Weight, TermCount> weights{{
    {100, 120}, {322, 311}, {331, 340}, {502, 532}, {968, 958}, {26, 41},
    {9, 8}, {3, 4}, {2, 3}, {1, 2},
    {4, 4}, {5, 5}, {-10, 0}, {-7, 0},
    {12, 3}, {2, 5}, {-11, -16}, {-10, -16}, {8, 10}, {4, 6},
    {2, 5}, {0, 3}, {20, 10}, {10, 5}, {17, 25},
    {-11, 11}, {12, 0}, {-13, 0}, {2, 0}, {-22, -13}, {2, 1}, {13, 6}
}};
// END COEFFICIENTS
static_assert(weights[Initiative].ending != 0);

using Mask = uint64_t;
constexpr Mask bit(int s) { return Mask{1} << s; }

struct Geometry {
    Mask file[8]{}, adjacent[8]{}, knight[64]{}, near[64]{};
    Mask shield[2][64]{}, ahead[2][64]{};
    int center[64]{};

    constexpr Geometry() {
        for (int s = 0; s < 64; ++s) {
            const int f = s % 8, r = s / 8;
            file[f] |= bit(s);
            if (f > 0) adjacent[f - 1] |= bit(s);
            if (f < 7) adjacent[f + 1] |= bit(s);
            center[s] = std::min(f, 7 - f) + std::min(r, 7 - r);
            for (int t = 0; t < 64; ++t) {
                const int x = std::max(f, t % 8) - std::min(f, t % 8);
                const int y = std::max(r, t / 8) - std::min(r, t / 8);
                if (x * y == 2) knight[s] |= bit(t);
                if (std::max(x, y) <= 1) near[s] |= bit(t);
                if (x > 1 || y == 0) continue;
                const int c = t > s ? WHITE : BLACK;
                ahead[c][s] |= bit(t);
                if (y <= 2) shield[c][s] |= bit(t);
            }
        }
    }
};

constexpr Geometry g{};
constexpr Mask center4 = bit(27) | bit(28) | bit(35) | bit(36);

int take(Mask& m) {
    const int sq = std::countr_zero(m);
    m &= m - 1;
    return sq;
}

Mask pawn_hits(Mask pawns, int side) {
    const Mask across = ((pawns & ~g.file[0]) >> 1) | ((pawns & ~g.file[7]) << 1);
    return side == WHITE ? across << 8 : across >> 8;
}

int distance(int a, int b) {
    return std::max(std::abs(a / 8 - b / 8), std::abs(a % 8 - b % 8));
}

template<int C>
void collect(const Board& b, Features& state) {
    constexpr int sign = C == WHITE ? 1 : -1;
    const auto& p = b.pieces[C];
    const Mask us = p[PAWN] | p[KNIGHT] | p[BISHOP] | p[ROOK] | p[QUEEN] | p[KING];
    const Mask enemy = b.pieces[C ^ 1][PAWN];
    const Mask unsafe = pawn_hits(enemy, C ^ 1);
    const Mask available = ~(us | unsafe);
    const int king = b.king(C), target = b.king(C ^ 1);
    const auto add = [&](Term i, int n) { state.diff[i] += sign * n; };
    add(Pawns, std::popcount(p[PAWN]));
    add(Knights, std::popcount(p[KNIGHT]));
    add(Bishops, std::popcount(p[BISHOP]));
    add(Rooks, std::popcount(p[ROOK]));
    add(Queens, std::popcount(p[QUEEN]));
    add(TwoBishops, std::popcount(p[BISHOP]) >= 2);
    state.phase += std::popcount(p[KNIGHT] | p[BISHOP])
        + 2 * std::popcount(p[ROOK]) + 4 * std::popcount(p[QUEEN]);

    add(KingLocation, g.center[king] - 2);
    const int guard = std::clamp(king % 8, 1, 6) + (king & ~7);
    add(Shield, std::popcount(g.shield[C][guard] & p[PAWN]));
    add(Exposed, !(p[PAWN] & g.file[king % 8] & g.ahead[C][king]));
    add(CenterPawns, std::popcount(p[PAWN] & center4));
    add(PawnThreat, std::popcount(unsafe & (us ^ p[PAWN] ^ p[KING])));
    add(Supported, std::popcount(p[PAWN] & pawn_hits(p[PAWN], C)));
    const Mask neighbors = (p[PAWN] & ~g.file[7]) << 1;
    add(Neighbors, std::popcount(p[PAWN] & neighbors));

    for (Mask rest = p[PAWN]; rest;) {
        const int s = take(rest);
        const int f = s % 8, r = (C == WHITE ? s : s ^ 56) / 8;
        add(PawnAdvance, r - 1);
        add(Isolated, !(p[PAWN] & g.adjacent[f]));
        if (p[PAWN] & g.file[f] & g.ahead[C][s]) {
            add(Doubled, 1);
        } else if (!(enemy & g.ahead[C][s])) {
            add(FreeRun, (r - 1) * (r - 1) + 1);
            const int front = s + sign * 8;
            add(Escort, (distance(front, target) - distance(front, king)) * (r - 1));
        }
    }

    int hits = 0, attackers = 0;
    Mask zone = pawn_hits(p[PAWN], C);
    const auto activity = [&](Mask attacks, Term t, int center) {
        add(t, std::popcount(attacks & available) - center);
        const int count = std::popcount(attacks & ~us & g.near[target]);
        hits += count;
        attackers += count > 0;
        zone |= attacks;
    };
    for (Mask rest = p[KNIGHT]; rest;) {
        const int s = take(rest);
        add(KnightLocation, g.center[s] - 3);
        activity(g.knight[s], KnightReach, 4);
    }
    for (Mask rest = p[BISHOP]; rest;) {
        const int s = take(rest);
        add(BishopLocation, g.center[s] - 3);
        activity(bishop_attacks(s, b.occ()), BishopReach, 6);
    }
    for (Mask rest = p[ROOK]; rest;) {
        const int s = take(rest);
        const Mask line = g.file[s % 8];
        if (!(line & p[PAWN])) add((line & enemy) ? HalfLane : OpenLane, 1);
        add(DeepRook, s / 8 == (C == WHITE ? 6 : 1));
        activity(rook_attacks(s, b.occ()), RookReach, 6);
    }
    for (Mask rest = p[QUEEN]; rest;) {
        const int s = take(rest);
        add(EarlyQueen, ((C == WHITE ? s : s ^ 56) / 8) > 1);
        activity(rook_attacks(s, b.occ()) | bishop_attacks(s, b.occ()), QueenReach, 10);
    }
    add(RingThreat, hits * std::min(attackers, 4) * (1 + !!p[QUEEN]));
    constexpr Mask theirHalf = C == WHITE ? ~Mask{0} << 32 : ~Mask{0} >> 32;
    add(Space, std::popcount(zone & theirHalf & available));
    constexpr Mask home = C == WHITE ? Mask{255} : Mask{255} << 56;
    add(BackRankMinor, std::popcount((p[KNIGHT] | p[BISHOP]) & home));
}
} // namespace

const std::array<Weight, TermCount>& coefficients() { return weights; }

Features features(const Board& b) {
    Features out;
    collect<WHITE>(b, out);
    collect<BLACK>(b, out);
    out.phase = std::min(out.phase, 24);
    out.diff[Initiative] = b.side == WHITE ? 1 : -1;
    return out;
}

int evaluate(const Board& b) {
    const auto f = features(b);
    int early = 0, late = 0;
    for (int i = 0; i < TermCount; ++i) {
        early += f.diff[i] * weights[i].opening;
        late += f.diff[i] * weights[i].ending;
    }
    const int score = (f.phase * early + (24 - f.phase) * late) / 24;
    return std::clamp(b.side == WHITE ? score : -score, -20000, 20000);
}

} // namespace cb
