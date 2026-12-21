#pragma once

#include <bit>
#include <cstdint>
#include <string>

namespace cb {

enum Piece : int { PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING, EMPTY };
enum Color : int { WHITE, BLACK, NEITHER };

// Square indices run a1..h1, a2..h2, ..., a8..h8. A zero move is reserved.
struct Move {
    uint16_t raw = 0;
    constexpr int from() const { return raw & 63; }
    constexpr int to() const { return (raw >> 6) & 63; }
    constexpr int promo() const { return raw >> 12; }
    constexpr bool operator==(Move other) const { return raw == other.raw; }
};

constexpr Move move_of(int from, int to, int promotion = 0) {
    return Move{static_cast<uint16_t>(from | (to << 6) | (promotion << 12))};
}

std::string uci(Move);
uint64_t rook_attacks(int sq, uint64_t occ);
uint64_t bishop_attacks(int sq, uint64_t occ);

struct Moves {
    Move list[256];
    int n = 0;
};

// Copy the parent before play() and discard the copy to undo. This state
// contains no pointers or history. All move arguments must be legal moves.
struct Board {
    uint64_t pieces[2][6]{};
    uint64_t key = 0;
    int side = WHITE;
    int halfmove = 0;

    Board();
    int type(int sq) const { return squares[sq] & 7; }
    int color(int sq) const { return squares[sq] >> 3; }
    int king(int c) const { return std::countr_zero(pieces[c][KING]); }
    uint64_t occ() const { return occupied[WHITE] | occupied[BLACK]; }
    bool check() const { return attacked(king(side), side ^ 1); }
    bool attacked(int sq, int by) const;
    bool capture(Move m) const {
        return type(m.to()) != EMPTY || (m.to() == ep && type(m.from()) == PAWN);
    }
    void legal(Moves& out) const;
    // A sufficient witness of mobility only when the king is not in check.
    bool free_push() const;
    // Legal captures and promotions, in the same order as legal().
    void tactical(Moves& out) const;
    void play(Move);
    bool dead() const;
    bool load(const std::string& fen);
    std::string fen() const;

private:
    template<bool Tactical> void generate(Moves& out) const;
    struct Blank {};
    explicit Board(Blank);
    uint64_t occupied[2]{};
    uint8_t squares[64]{};
    uint64_t fullmove = 1;
    int ep = -1;
    int rights = 0;
    void put(int sq, int c, int p);
    void remove(int sq);
    uint64_t ep_key() const;
    bool safe_ep(int from) const;
    bool threatened(int sq, int by, uint64_t blockers, uint64_t removed) const;
};

} // namespace cb
