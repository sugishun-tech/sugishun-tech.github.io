// SPDX-License-Identifier: GPL-3.0-only
#pragma once

#include "board.hpp"
#include <atomic>
#include <chrono>
#include <functional>
#include <vector>

namespace cb {

constexpr int mate = 30000;
constexpr int horizon = 112;
struct Limits {
    uint64_t nodes = UINT64_MAX;
    int depth = horizon - 1;
    int64_t milliseconds = -1;
    bool infinite = false;
    bool restrict_moves = false;
    std::vector<Move> root_moves;
};
struct Result {
    Move move;
    int score = 0, depth = 0, selective = 0;
    uint64_t nodes = 0, cutoffs = 0, hits = 0, reduced = 0;
    int64_t elapsed = 0;
    std::vector<Move> pv;
};
using Reporter = std::function<void(const Result&)>;

class Search {
public:
    explicit Search(int mib = 16);
    void reset();
    // History includes the root. Cancel belongs to the caller for this one job.
    Result run(const Board&, const std::vector<uint64_t>&, Limits,
               const std::atomic_bool* cancel = nullptr, Reporter report = {});
private:
    struct Entry {
        uint64_t position = 0, path = 0;
        Move move;
        int16_t score = 0;
        int8_t depth = -1, bound = 0;
    };
    struct Line {
        Move seq[horizon]{};
        int length = 0;
    };
    std::vector<Entry> table;
    std::vector<uint64_t> keys;
    Move killer[horizon]{};
    int merit[2][64][64]{};
    Line lines[horizon+1];
    std::chrono::steady_clock::time_point start;
    const std::atomic_bool* cancel = nullptr;
    Limits limit;
    Result stats;
    bool aborted = false;
    int64_t time_ms() const;
    int repeats(const Board&) const;
    int visit(const Board&, int ply, int depth, int alpha, int beta, uint64_t path);
};
} // namespace cb
