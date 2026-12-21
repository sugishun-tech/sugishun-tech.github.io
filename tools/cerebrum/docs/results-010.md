> Archive of release 0.1.0. The original `results/` is now [results-010/](../results-010/). See the [0.2.0 report](results.md) for the next comparison.

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

# Cerebrum 0.1.0 test report

Cerebrum fell short of Stockfish 19. It enumerated legal moves faster from the initial position but searched more slowly. Even with identical static evaluations the engines explored different positions and depths, allocated time differently and played different moves.

## Conditions

Debian 13 x86-64 VM, AMD EPYC 9V74, 9 logical CPUs available, GCC 14.2, Python 3.12, chess 2.0.0. A was Cerebrum built with `make native`, B the official [sf_19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) Linux x86-64 universal release. NOTICE identifies the Stockfish and Cfish sources. Both used nn-1a298aa575a0.nnue, 16 MiB hash, one thread unless specified, no pondering and no tablebases. The original ZIP shipped a portable executable separate from the native benchmark build.

| File | SHA-256 |
|---|---|
| Stockfish release tar.gz | 9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f |
| Stockfish executable | 0f83d24cc46d2c66c60f16001af5444873bc112b7d028594513426894c12da19 |
| Cerebrum native benchmark | 95db963e53616ef3ffc9a63594b6f89ef46662fe319249e68c16f58239d8afe7 |
| Bundled portable Cerebrum | 6665a71369ebb54915ca701a0a6d941e4cc3d6e9372f94b0f51e741ea6e5daad |

## Matches

Each opening drawn with replacement from 20 test positions was played twice with colors reversed. Score = (wins + half the draws) / games. Relative Elo applies only to these conditions. Its 95% interval comes from a conservative KL bound on pair scores. Each run used a fixed sample with no SPRT stopping.

| Control | Distinct lines | W | D | L | Score | Elo difference and 95% interval |
|---|---:|---:|---:|---:|---:|---|
| 1 s + 0.01 s | 15 | 0 | 15 | 33 | 15.63% | −293 [−622, −61] |
| 10 s + 0.1 s | 4 | 0 | 6 | 2 | 37.50% | −89 [−727, +416] |
| 6,000 nodes per move | 10 | 3 | 10 | 11 | 33.33% | −120 [−455, +158] |

No time forfeits, illegal moves or crashes occurred in 80 games. Node definitions and stop granularity differ, so fixed nodes cannot establish equal-time strength. Very short games also depend on VM load and communication latency. Several matches and tests ran concurrently. Few openings were sampled. Long-clock strength, a general rating, results at 60 s + 0.6 s or longer, winning with less time and +30 Elo remain unverified. The CSV, PGN and JSON series in the archive use experiment IDs `blitz`, `rapid` and `nodes` respectively.

## Speed

Both engines returned 119,060,324 leaves on each of four initial-position perft 6 runs. Search used the first eight test positions, four runs of 350 ms each on one pinned logical CPU, alternating order and sending `ucinewgame` between positions. Rates are medians using wall time from `go` to reply and the last `info` node count. Scheduling and report timing affect the results.

| Metric | Cerebrum | Stockfish 19 | Ratio |
|---|---:|---:|---:|
| Perft leaves/s | 300,939,719 | 199,061,549 | 1.51 |
| Search nodes/s | 459,603 | 957,904 | 0.48 |
| Median startup through configuration, ms | 246.15 | 364.66 | 0.68 |
| Median VmHWM after 400 ms initial-position search, KiB | 236,872 | 324,414 | 0.73 |

[Startup and peak RSS](../results-010/resources.csv) used four alternating runs each, retaining the OS page cache. VmHWM covers the entire process including memory outside the heap.

A separate unpinned test ran the first four positions twice each. Below are median search nodes per second from `results-010/scale-*`. The machine lacked enough CPUs for 16 or 32 threads.

| Threads | Cerebrum | Stockfish 19 |
|---:|---:|---:|
| 1 | 431,628 | 967,712 |
| 2 | 884,112 | 1,881,062 |
| 4 | 1,824,216 | 3,584,818 |
| 8 | 3,909,337 | 7,009,924 |

Seven-run internal medians were 64.466 ns for legal move generation per position, 21.861 ns per make/unmake pair and 1,682.976 ns per SF19 static evaluation. Different input sets prevent attribution of total search time. No direct comparison against Stockfish internals or hardware IPC, branch prediction and cache miss measurements was made.

## First move of the shortest mate

Six KQvK positions at each of 5, 7, 9, 11, 13 and 15 ply had a unique shortest move according to Syzygy. Neither engine could probe tables. In these wins losing White's queen prevents victory, so distance to the next zeroing event can measure mate distance. At 100 ms per position A found the shortest move in 27/36 cases and B in 26/36. A gave the correct final answer with a PV that kept the right first move from 10 ms onward in 19 cases, B in 11. The final margin was a single problem. The narrow endgame and PV reporting cadence limit conclusions about time to equal accuracy in general play.

## Implementation and experiments

- Board representation, iterative deepening, PVS, null move, ProbCut, LMR, singular extension, quiescence, history, transposition table and parallel search derive from Cfish. Stockfish 19 search was never ported in full.
- NNUE updates feature multiset differences. Adding blocked AVX-512 accumulation and activation raised median search speed from 410,491 to 466,946 NPS across eight positions, three repeats each at 220 ms. These development builds were compared separately and the earlier binary was omitted.
- A separate static evaluation cache showed no detectable gain at 418,715 versus 419,542 NPS and remained off by default.
- Volatility estimates use the absolute change in best score between completed depths, capped at 240, with exponential moving average weight 1/4. Volatility adjusts the search window and UncertaintyTime the optimal time. Correction stores the static and search score difference by side to move and pawn structure. It updates when search bounds support the direction of correction. The transposition table stores the uncorrected evaluation.
- A development build with Correction=90, Volatility=40 and UncertaintyTime=60 scored 7 wins, 5 draws and 20 losses in 32 games. Fixed 3,500-node searches disable time adjustment. Individual effects remained uncertain, so defaults stayed at 0. See [preliminary trials](../results-010/exploration/).
- SPSA used 48 training, 16 selection and 16 validation games. All four coefficients retained their initial values. No improvement emerged and no new network was trained. See the [settings, history and games](../results-010/tune/).
- Next targets were branch- and weight-intensive feature delta generation and search position selection. Every evaluation enumerated all features. Tracking only attacks changed by a move requires separate delta checks covering blocked sliders, castling, promotion and en passant.

## Regression tests

- Checked 19 standard UCI option declarations. Drove standard chess and Chess960 through python-chess and checked pondering, MultiPV and WDL.
- Compared 2,972 divides with python-chess and Stockfish 19 including the standard start and all 960 Chess960 starts. Exercised stop/ponder 500 times and 1,000 random UCI operations. Separate checks covered 1,779 FEN/key restorations and 1,007 bad FENs.
- Raw NNUE and final static scores had zero mismatches across 4,818 native and 1,600 portable cases, with overlapping positions. Feature IDs matched official source on 100,000 synthetic boards.
- External Syzygy KQvK returned WDL=2 and DTZ=3. Search hits and preservation of the win were checked. Other material combinations remain unverified.
- A race at parallel search termination led to atomic state variables. TSan gave no warnings on a four-thread depth-6 rerun. Regression tests ran under ASan and UBSan. Environment constraints stopped LeakSanitizer, so it was disabled. Race freedom, continuous long-term operation and exhaustive static safety remain unverified.
- `build-tests.log` covers ASan and UBSan, frozen, AVX2, PGO and Clang 19 builds in order. `thread.log` covers TSan and `verification.log` routine tests. The Makefile fixed the default SOURCE_DATE_EPOCH to avoid build date differences in rebuild comparisons.

## Reproduction

These commands target the historical tree and use `local` to preserve existing results. Set the opponent path for the host.

```sh
sf=/path/to/stockfish
mkdir -p local
make native
taskset -c 1 python3 tools/compare.py ./cerebrum-native "$sf" --ms 350 --positions 8 --repeats 4 > local/compare.csv
for n in 1 2 4 8; do
    python3 tools/compare.py ./cerebrum-native "$sf" --threads "$n" --perft 0 --positions 4 --ms 350 --repeats 2 > "local/scale-$n.csv"
done
python3 tools/resources.py ./cerebrum-native "$sf" > local/resources.csv
python3 tools/accuracy.py ./cerebrum-native "$sf" > local/accuracy.csv
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" --tc 1+0.01 --games 48 --jobs 4 --seed 2431 --out local/blitz
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" --tc 10+0.1 --games 8 --jobs 2 --seed 7281 --out local/rapid
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" --nodes 6000 --games 24 --jobs 2 --seed 329 --out local/nodes
python3 tools/tune.py --engine ./cerebrum-native --games 48 --jobs 2 --batch 8 --select-every 3 --select-games 8 --holdout-games 16 --nodes 3000 --pgn --output local/tuned.toml
python3 tests/check.py ./cerebrum-native --reference "$sf" --strict-options --seed 38927 --random 2000 --all960 --stress 500 --fuzz 1000
python3 tests/nnue.py ./cerebrum-native "$sf" --random 2000 --all960 --final
python3 tests/state.py ./cerebrum --all960 --random 800 --malformed 1000
python3 tests/syzygy.py ./cerebrum /path/to/syzygy
python3 tools/audit.py
```
