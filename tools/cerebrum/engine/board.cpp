#include "board.hpp"

#include <algorithm>
#include <charconv>
#include <limits>
#include <random>
#include <sstream>
#include <string_view>

namespace cb {
namespace {

using Bits = uint64_t;
constexpr Bits bit(int sq) { return Bits{1} << sq; }
constexpr int file(int sq) { return sq & 7; }
constexpr int rank(int sq) { return sq >> 3; }
constexpr int step(int c) { return c == WHITE ? 8 : -8; }
constexpr int home(int c) { return c == WHITE ? 0 : 56; }
constexpr int castle_flag(int c, int wing) { return 1 << (2 * c + wing); }
constexpr int rook_corner(int c, int wing) { return home(c) + (wing ? 0 : 7); }

inline int pop(Bits& mask) {
    int sq = std::countr_zero(mask);
    mask &= mask - 1;
    return sq;
}

// Directions 0..3 increase square index, 4..7 reverse them.
// Within each group the first two directions are straight.
struct Geometry {
    Bits pawn[2][64]{}, knight[64]{}, king[64]{}, ray[8][65]{}, shade{};
    Bits crossfire[64]{};
    int keep[64]{};

    constexpr Geometry() {
        for (int sq = 0; sq < 64; ++sq) {
            int x = file(sq), y = rank(sq);
            keep[sq] = 15;
            if ((x + y) % 2) shade |= bit(sq);
            for (int t = 0; t < 64; ++t) {
                int dx = file(t) - x, dy = rank(t) - y;
                int xx = dx * dx, yy = dy * dy;
                if (xx + yy == 5) knight[sq] |= bit(t);
                if (xx <= 1 && yy <= 1 && sq != t) king[sq] |= bit(t);
                if (xx == 1 && yy == 1) pawn[dy < 0][sq] |= bit(t);
                if (t == sq || (dx && dy && xx != yy)) continue;
                int d = !dy ? 0 : !dx ? 1 : dx == dy ? 2 : 3;
                ray[d + 4 * (t < sq)][sq] |= bit(t);
                if (dx) crossfire[sq] |= bit(t);
            }
        }
        for (int c : {WHITE, BLACK}) {
            for (int wing : {0, 1}) {
                keep[home(c) + 4] &= ~castle_flag(c, wing);
                keep[rook_corner(c, wing)] &= ~castle_flag(c, wing);
            }
        }
    }
};
constexpr Geometry g{};

// Index 64 has an empty ray, so a direction with no blocker stays intact.
inline int nearest(Bits mask, int d) {
    return d < 4 ? std::countr_zero(mask)
                 : mask ? 63 - std::countl_zero(mask) : 64;
}
inline Bits reach(int sq, int d, Bits occ) {
    Bits ray = g.ray[d][sq];
    return ray ^ g.ray[d][nearest(ray & occ, d)];
}
inline Bits slide(int sq, int first, Bits occ) {
    return reach(sq, first, occ) | reach(sq, first + 1, occ)
         | reach(sq, first + 4, occ) | reach(sq, first + 5, occ);
}

// One reproducible standard-library stream. The seed is ASCII "cb-board".
// The key includes exactly the state needed for repetition.
struct Keys {
    Bits man[2][6][64], castle[16], target[8], turn;
    Keys() {
        std::mt19937_64 draw(0x63622d626f617264ULL);
        for (auto& army : man) for (auto& kind : army) for (auto& v : kind) v = draw();
        for (auto& v : castle) v = draw();
        for (auto& v : target) v = draw();
        turn = draw();
    }
};
const Keys& keys() {
    static const Keys data;
    return data;
}

constexpr std::string_view men = "PNBRQKpnbrqk";
constexpr std::string_view flags = "KQkq";
std::string name(int sq) {
    return {char('a' + file(sq)), char('1' + rank(sq))};
}
template<class T> bool number(std::string_view text, T& value) {
    const char* end = text.data() + text.size();
    auto result = std::from_chars(text.data(), end, value);
    return result.ptr == end && result.ec == std::errc() && text.front() != '-';
}

} // namespace

std::string uci(Move m) {
    if (!m.raw) return "0000";
    auto result = name(m.from()) + name(m.to());
    if (m.promo()) result += men[6 + m.promo()];
    return result;
}

Board::Board(Blank) {
    std::fill_n(squares, 64, NEITHER * 8 + int(EMPTY));
}

Board::Board() : Board(Blank{}) {
    constexpr int back[] = {ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK};
    rights = 15;
    key = keys().castle[rights];
    for (int c : {WHITE, BLACK}) {
        for (int x = 0; x < 8; ++x) {
            put(home(c) + x, c, back[x]);
            put(home(c) + step(c) + x, c, PAWN);
        }
    }
}

void Board::put(int sq, int c, int p) {
    squares[sq] = static_cast<uint8_t>(8 * c + p);
    occupied[c] |= bit(sq);
    pieces[c][p] |= bit(sq);
    key ^= keys().man[c][p][sq];
}

void Board::remove(int sq) {
    int c = color(sq), p = type(sq);
    squares[sq] = NEITHER * 8 + int(EMPTY);
    occupied[c] ^= bit(sq);
    pieces[c][p] ^= bit(sq);
    key ^= keys().man[c][p][sq];
}

bool Board::threatened(int sq, int by, Bits blockers, Bits removed) const {
    const auto& a = pieces[by];
    if ((g.pawn[by ^ 1][sq] & a[PAWN] & ~removed)
        || (g.knight[sq] & a[KNIGHT]) || (g.king[sq] & a[KING])) return true;
    Bits straight = a[ROOK] | a[QUEEN], diagonal = a[BISHOP] | a[QUEEN];
    return (straight && (slide(sq, 0, blockers) & straight))
        || (diagonal && (slide(sq, 2, blockers) & diagonal));
}

bool Board::attacked(int sq, int by) const {
    return threatened(sq, by, occ(), 0);
}

bool Board::safe_ep(int from) const {
    Bits removed = bit(ep - step(side));
    Bits next = occ() ^ bit(from) ^ removed ^ bit(ep);
    return !threatened(king(side), side ^ 1, next, removed);
}

Bits Board::ep_key() const {
    if (ep < 0) return 0;
    Bits candidates = g.pawn[side ^ 1][ep] & pieces[side][PAWN];
    while (candidates) if (safe_ep(pop(candidates))) return keys().target[file(ep)];
    return 0;
}

void Board::play(Move m) {
    int from = m.from(), to = m.to(), mover = type(from);
    int victim = mover == PAWN && to == ep ? to - step(side) : to;
    bool takes = type(victim) != EMPTY;
    key ^= keys().castle[rights] ^ ep_key();
    if (takes) remove(victim);
    remove(from);
    put(to, side, m.promo() ? m.promo() : mover);
    if (mover == KING && (to - from == 2 || from - to == 2)) {
        remove(rook_corner(side, to < from));
        put((from + to) / 2, side, ROOK);
    }
    rights &= g.keep[from] & g.keep[to];
    ep = mover == PAWN && to - from == 2 * step(side) ? (from + to) / 2 : -1;
    if (mover == PAWN || takes) halfmove = 0;
    else if (halfmove < std::numeric_limits<int>::max()) ++halfmove;
    if (side == BLACK && fullmove < std::numeric_limits<uint64_t>::max()) ++fullmove;
    side ^= 1;
    key ^= keys().turn ^ keys().castle[rights] ^ ep_key();
}

bool Board::free_push() const {
    // A straight push cannot uncover the king on its own file.
    // Exclude every other possible line pin, even if no slider is present.
    Bits src = pieces[side][PAWN] & ~g.crossfire[king(side)];
    return ((side == WHITE ? src << 8 : src >> 8) & ~occ()) != 0;
}

void Board::legal(Moves& out) const { generate<false>(out); }
void Board::tactical(Moves& out) const { generate<true>(out); }

template<bool Tactical>
void Board::generate(Moves& out) const {
    out.n = 0;
    const int them = side ^ 1, k = king(side);
    const Bits us = occupied[side], foes = occupied[them], all = us | foes;
    const auto& a = pieces[them];
    auto emit = [&](int from, int to, int promote = 0) {
        out.list[out.n++] = move_of(from, to, promote);
    };

    // Occupancy at a king destination has no bearing on attacks *to* it.
    // The departure square must be cleared, including for retreat along a ray.
    const Bits destinations = Tactical ? foes : ~us;
    Bits steps = g.king[k] & destinations;
    while (steps) {
        int to = pop(steps);
        if (!threatened(to, them, all ^ bit(k), 0)) emit(k, to);
    }

    // For each checking piece intersect capture/block possibilities.
    // If one defender intervenes instead, constrain just that defender.
    Bits close = (g.pawn[side][k] & a[PAWN]) | (g.knight[k] & a[KNIGHT]);
    Bits evade = !close ? ~Bits{} : (close & (close - 1)) ? 0 : close;
    Bits pinned = 0, line[64];
    for (int d = 0; d < 8; ++d) {
        Bits ray = g.ray[d][k];
        Bits sliders = ray & (a[QUEEN] | a[d & 2 ? BISHOP : ROOK]);
        if (!sliders) continue;
        int attacker = nearest(sliders, d);
        Bits segment = ray ^ g.ray[d][attacker];
        Bits between = (segment & all) ^ bit(attacker);
        if (!between) evade &= segment;
        else if (std::has_single_bit(between) && (between & us)) {
            pinned |= between;
            line[std::countr_zero(between)] = segment;
        }
    }

    if (!Tactical && evade == ~Bits{} && rights) {
        for (int wing : {0, 1}) {
            if (!(rights & castle_flag(side, wing))) continue;
            int dir = wing ? -1 : 1;
            int via = k + dir, to = k + 2 * dir;
            Bits path = bit(via) | bit(to) | (wing ? bit(k - 3) : 0);
            if (!(all & path) && !threatened(via, them, all ^ bit(k), 0)
                && !threatened(to, them, all ^ bit(k), 0)) emit(k, to);
        }
    }

    // EP can remove a checker on a different square or expose two lines.
    if (ep >= 0) {
        Bits candidates = g.pawn[them][ep] & pieces[side][PAWN];
        while (candidates) {
            int from = pop(candidates);
            if (safe_ep(from)) emit(from, ep);
        }
    }
    if (!evade) return;
    auto allowed = [&](int from) {
        return (pinned & bit(from)) ? (evade & line[from]) : evade;
    };
    Bits pawns = pieces[side][PAWN];
    while (pawns) {
        int from = pop(pawns), one = from + step(side);
        Bits targets = g.pawn[side][from] & foes;
        if ((!Tactical || rank(one) == 0 || rank(one) == 7) && !(all & bit(one))) {
            targets |= bit(one);
            if (rank(from) == (side ? 6 : 1) && !(all & bit(one + step(side))))
                targets |= bit(one + step(side));
        }
        targets &= allowed(from);
        while (targets) {
            int to = pop(targets);
            if (rank(to) == 7 || rank(to) == 0) {
                for (int p : {QUEEN, ROOK, BISHOP, KNIGHT}) emit(from, to, p);
            } else emit(from, to);
        }
    }

    for (int p : {KNIGHT, BISHOP, ROOK, QUEEN}) {
        Bits src = pieces[side][p];
        while (src) {
            int from = pop(src);
            Bits targets = p == KNIGHT ? g.knight[from] : 0;
            if (p == BISHOP || p == QUEEN) targets |= slide(from, 2, all);
            if (p == ROOK || p == QUEEN) targets |= slide(from, 0, all);
            targets &= destinations & allowed(from);
            while (targets) emit(from, pop(targets));
        }
    }
}

bool Board::dead() const {
    const auto& w = pieces[WHITE];
    const auto& b = pieces[BLACK];
    if (w[PAWN] | b[PAWN] | w[QUEEN] | b[QUEEN] | w[ROOK] | b[ROOK]) return false;
    Bits knights = w[KNIGHT] | b[KNIGHT], bishops = w[BISHOP] | b[BISHOP];
    if (knights) return !bishops && std::has_single_bit(knights);
    return !(bishops & g.shade) || !(bishops & ~g.shade);
}

uint64_t rook_attacks(int sq, uint64_t occ) { return slide(sq, 0, occ); }
uint64_t bishop_attacks(int sq, uint64_t occ) { return slide(sq, 2, occ); }

// Parse transactionally. Enforce structural and immediate legality checks,
// without attempting to prove historical reachability by retrograde search.
bool Board::load(const std::string& fen) {
    Board b(Blank{});
    std::istringstream stream(fen);
    std::string layout, turn, castle, target, quiet, index, extra;
    if (!(stream >> layout >> turn >> castle >> target >> quiet >> index)
        || (stream >> extra)) return false;
    if (!number(quiet, b.halfmove) || !number(index, b.fullmove) || !b.fullmove)
        return false;
    if (turn != "w" && turn != "b") return false;
    b.side = turn == "b";

    int x = 0, y = 7;
    bool gap = false;
    for (char token : layout) {
        if (token == '/') {
            if (x != 8 || !y) return false;
            --y;
            x = 0;
            gap = false;
        } else if (token >= '1' && token <= '8') {
            if (gap) return false;
            gap = true;
            x += token - '0';
            if (x > 8) return false;
        } else {
            size_t pos = men.find(token);
            if (pos == men.npos || x >= 8) return false;
            int p = int(pos % 6);
            if (p == PAWN && (y == 0 || y == 7)) return false;
            b.put(y * 8 + x, int(pos / 6), p);
            ++x;
            gap = false;
        }
    }
    if (y || x != 8) return false;
    for (int c : {WHITE, BLACK}) {
        if (!std::has_single_bit(b.pieces[c][KING])) return false;
        int required = std::popcount(b.pieces[c][PAWN]);
        for (int p : {KNIGHT, ROOK, QUEEN})
            required += std::max(0, std::popcount(b.pieces[c][p]) - (p == QUEEN ? 1 : 2));
        for (auto shade : {g.shade, ~g.shade})
            required += std::max(0, std::popcount(b.pieces[c][BISHOP] & shade) - 1);
        if (required > 8) return false;
    }
    if (b.attacked(b.king(b.side ^ 1), b.side)) return false;

    if (castle != "-") {
        for (char token : castle) {
            size_t pos = flags.find(token);
            if (pos == flags.npos || (b.rights & (1 << pos))) return false;
            int c = int(pos / 2), corner = rook_corner(c, int(pos % 2));
            if (b.king(c) != home(c) + 4 || !(b.pieces[c][ROOK] & bit(corner)))
                return false;
            b.rights |= 1 << pos;
        }
    }
    if (target != "-") {
        if (target.size() != 2 || target[0] < 'a' || target[0] > 'h'
            || target[1] != (b.side == WHITE ? '6' : '3') || b.halfmove)
            return false;
        b.ep = (target[1] - '1') * 8 + target[0] - 'a';
        if (b.type(b.ep) != EMPTY || b.type(b.ep + step(b.side)) != EMPTY
            || !(b.pieces[b.side ^ 1][PAWN] & bit(b.ep - step(b.side)))) return false;
    }
    b.key ^= keys().castle[b.rights] ^ b.ep_key();
    if (b.side == BLACK) b.key ^= keys().turn;
    *this = b;
    return true;
}

std::string Board::fen() const {
    std::string s;
    for (int y = 7; y >= 0; --y) {
        int skip = 0;
        for (int x = 0; x < 8; ++x) {
            int sq = y * 8 + x;
            if (type(sq) == EMPTY) {
                ++skip;
                continue;
            }
            if (skip) s += char('0' + skip);
            skip = 0;
            s += men[6 * color(sq) + type(sq)];
        }
        if (skip) s += char('0' + skip);
        if (y) s += '/';
    }
    s += side == WHITE ? " w " : " b ";
    for (int i = 0; i < 4; ++i) if (rights & (1 << i)) s += flags[i];
    if (!rights) s += '-';
    s += ' ';
    s += ep < 0 ? "-" : name(ep);
    s += ' ';
    s += std::to_string(halfmove);
    s += ' ';
    s += std::to_string(fullmove);
    return s;
}

} // namespace cb
