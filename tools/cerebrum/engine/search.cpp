// SPDX-License-Identifier: GPL-3.0-only
#include "search.hpp"
#include "eval.hpp"
#include <algorithm>
#include <limits>

namespace cb {
namespace {
constexpr int infinity = mate + 1;
using Clock = std::chrono::steady_clock;

int adjust(int value, int ply) {
    if (value >= mate - horizon) return value + ply;
    if (value <= horizon - mate) return value - ply;
    return value;
}

// A board is enough to suggest a move. For score reuse, require the same
// reversible history in order, including the clock at the beginning.
uint64_t append(uint64_t path, uint64_t key) {
    return std::rotl(path, 13) * 1000000007ULL + key;
}
} // namespace

Search::Search(int mib) : table(size_t(mib) * 1024 * 1024 / sizeof(Entry)) {}

void Search::reset() {
    std::fill(table.begin(), table.end(), Entry{});
    for (auto& side : merit)
        for (auto& file : side) std::fill_n(file, 64, 0);
    std::fill_n(killer, horizon, Move{});
}

int64_t Search::time_ms() const {
    return std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-start).count();
}

int Search::repeats(const Board& b) const {
    int count = 1;
    for (int back = 2; back <= b.halfmove && size_t(back) < keys.size(); back += 2)
        count += (keys[keys.size() - 1 - back] == b.key);
    return count;
}

int Search::visit(const Board& b, int ply, int depth, int alpha, int beta, uint64_t path) {
    auto& line = lines[ply];
    line.length = 0;
    if (stats.nodes >= limit.nodes || (cancel && cancel->load(std::memory_order_relaxed))
        || ((stats.nodes & 63) == 0 && limit.milliseconds >= 0 && time_ms() >= limit.milliseconds)) {
        aborted = true;
        return 0;
    }
    ++stats.nodes;
    stats.selective = std::max(stats.selective, ply);
    const bool checked = b.check();
    const bool quiet_layer = depth <= 0 && !checked;
    // Before omitting quiets, prove that this cannot be stalemate. A claim
    // by intended move needs at least seven reversible plies in the past.
    const bool tactical_only = quiet_layer && b.halfmove < 7 && b.free_push();
    Moves moves;
    if (!tactical_only) {
        b.legal(moves);
        if (!moves.n) return checked ? ply - mate : 0;
    }
    int reps = repeats(b);
    if (b.halfmove >= 150 || reps >= 5 || b.dead()) return 0;

    bool can_claim = b.halfmove >= 100 || reps >= 3;
    int best = can_claim ? 0 : -infinity;
    if (ply == horizon) return std::max(best, evaluate(b));
    const int low = alpha;
    if (best >= beta) return best;
    alpha = std::max(best, alpha);

    if (quiet_layer) {
        best = std::max(best, evaluate(b));
        if (best >= beta) return best;
        alpha = std::max(best, alpha);
        if (tactical_only) {
            b.tactical(moves);
            if (!moves.n) return best;
        }
    }

    Entry& slot = table[b.key % table.size()];
    bool known = slot.position == b.key && slot.depth >= 0;
    Move preferred = known ? slot.move : Move{};
    if (ply && depth > 0 && known && slot.path == path && slot.depth >= depth) {
        int value = adjust(slot.score, -ply);
        if (!slot.bound || (slot.bound > 0 ? value >= beta : value <= alpha)) {
            ++stats.hits;
            line.seq[line.length++] = preferred;
            return value;
        }
    }

    bool look_for_claim = b.halfmove >= 99;
    if (quiet_layer && best < 0 && b.halfmove >= 7 && !look_for_claim) {
        int range = int(std::min<size_t>(keys.size()-1, b.halfmove));
        for (int i=1; i+4<=range && !look_for_claim; i+=2)
            for (int j=i+4; j<=range; j+=2)
                if (keys[keys.size()-1-i] == keys[keys.size()-1-j]) {
                    look_for_claim = true;
                    break;
                }
    }
    int priority[256];
    int count = 0;
    for (int i = 0; i < moves.n; ++i) {
        Move m = moves.list[i];
        if (!ply && limit.restrict_moves &&
            std::find(limit.root_moves.begin(),limit.root_moves.end(),m) == limit.root_moves.end())
            continue;
        bool noisy = b.capture(m) || m.promo();
        if (quiet_layer && !noisy) {
            // A claim by announced move can rescue a negative stand pat.
            if (best < 0 && look_for_claim) {
                Board next = b;
                next.play(m);
                if (next.halfmove) {
                    keys.push_back(next.key);
                    if (next.halfmove >= 100 || repeats(next) >= 3) best = 0;
                    keys.pop_back();
                    if (best >= beta) return best;
                    alpha = std::max(best, alpha);
                }
            }
            continue;
        }
        int rank;
        if (m == preferred) rank = 1000000;
        else if (noisy) {
            constexpr int units[] = {1,3,3,5,9,12,1};
            rank = 50000 + 16 * (b.capture(m) ? units[b.type(m.to())] : 0)
                   - units[b.type(m.from())] + (m.promo() ? 16 * units[m.promo()] : 0);
        } else rank = m == killer[ply] ? 40000 : merit[b.side][m.from()][m.to()];
        priority[count] = rank;
        moves.list[count++] = m;
    }

    Move chosen{};
    for (int i = 0; i < count; ++i) {
        int top = i;
        for (int j = i+1; j < count; ++j) if (priority[j] > priority[top]) top = j;
        std::swap(priority[i],priority[top]);
        std::swap(moves.list[i],moves.list[top]);
        Move m = moves.list[i];
        Board child = b;
        child.play(m);
        keys.push_back(child.key);
        uint64_t branch = append(child.halfmove ? path : 0, child.key);
        int next_depth = depth - 1;
        int score;
        if (i == 0) {
            score = -visit(child, ply+1, next_depth, -beta, -alpha, branch);
        } else {
            score = -visit(child, ply+1, next_depth, -alpha-1, -alpha, branch);
            if (!aborted && score > alpha && score < beta)
                score = -visit(child, ply+1, next_depth, -beta, -alpha, branch);
        }
        // The mover can also claim before making this particular move.
        if (score < 0 && (child.halfmove >= 100 || repeats(child) >= 3)) score = 0;
        keys.pop_back();
        if (aborted) return 0;
        if (score > best || (!chosen.raw && !quiet_layer)) {
            best = std::max(best, score);
            chosen = m;
            auto& below = lines[ply+1];
            line.seq[0] = m;
            line.length = 1 + below.length;
            std::copy_n(below.seq, below.length, line.seq+1);
        }
        alpha = std::max(alpha, best);
        if (alpha >= beta) {
            ++stats.cutoffs;
            if (depth > 0 && !b.capture(m) && !m.promo()) {
                killer[ply] = m;
                int& credit = merit[b.side][m.from()][m.to()];
                credit = std::min(32000, credit + depth*depth);
            }
            break;
        }
    }
    if (depth > 0 && chosen.raw && (ply || !limit.restrict_moves)) {
        slot.position = b.key;
        slot.path = path;
        slot.move = chosen;
        slot.score = int16_t(adjust(best, ply));
        slot.depth = int8_t(depth);
        slot.bound = int8_t(best <= low ? -1 : best >= beta ? 1 : 0);
    }
    return best;
}

Result Search::run(const Board& b, const std::vector<uint64_t>& history, Limits limits,
                   const std::atomic_bool* stop, Reporter report) {
    start = Clock::now();
    limit = std::move(limits);
    cancel = stop;
    aborted = false;
    stats = {};
    keys = history;
    if (keys.empty() || keys.back()!=b.key) keys.push_back(b.key);
    keys.reserve(keys.size()+horizon);
    auto back = std::min<size_t>(keys.size()-1, b.halfmove);
    uint64_t path = b.halfmove - back;
    for (size_t i = keys.size()-1-back; i < keys.size(); ++i) path = append(path,keys[i]);
    for (auto& side : merit)
        for (auto& file : side) for (int& n : file) n /= 2;
    Moves moves;
    b.legal(moves);
    for (int i = 0; i < moves.n; ++i) {
        Move m = moves.list[i];
        if (!limit.restrict_moves ||
            std::find(limit.root_moves.begin(),limit.root_moves.end(),m)!=limit.root_moves.end()) {
            stats.move = m;
            break;
        }
    }
    for (int depth = 1; depth <= std::min(horizon-1,limit.depth); ++depth) {
        int value = visit(b,0,depth,-infinity,infinity,path);
        if (aborted) break;
        stats.depth = depth;
        stats.score = value;
        stats.pv.assign(lines[0].seq,lines[0].seq+lines[0].length);
        if (!stats.pv.empty()) stats.move = stats.pv.front();
        stats.elapsed = time_ms();
        if (report) report(stats);
        if (stats.pv.empty() || std::abs(value) >= mate-horizon || stats.nodes >= limit.nodes) break;
        if (limit.milliseconds >= 0 && stats.elapsed * 2 >= limit.milliseconds) break;
    }
    stats.elapsed = time_ms();
    return stats;
}
} // namespace cb
