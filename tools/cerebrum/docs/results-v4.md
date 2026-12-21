# Cerebrum 0.4.0 measurements and fixes

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

On 17 December 2026 the baseline was [sugishun-tech/cerebrum 73403ba](https://github.com/sugishun-tech/cerebrum/commit/73403ba5fabb855abf3a7233381aabd92001a663). The old build from this source, tagged 0.3.0, reported 0.2.0 over UCI. The new version was assigned 0.4.0.

## Findings

At 1 s + 10 ms per move the old engine scored 34.4% against Stockfish 19 and the new one 43.2%. The difference was **8.85 percentage points** across 96 games each, reversing colors on the same 48 openings. At 9 wins, 65 draws and 22 losses the new engine still trailed Stockfish 19. It scored 29 wins, 205 draws and 22 losses in 256 games against the old engine at the same control, or 51.4%. This small margin leaves the size of any lasting gain uncertain.

Median search speed rose 13.4% to 79.4% of Stockfish 19. Perft measured legal move generation at about 1.92 times Stockfish 19's speed. Evaluation, move ordering, pruning, the transposition table and time management also affect search.

## Matches

A's score = (wins + draws / 2) / games. Clocks use base seconds + increment per move in seconds. Each linked JSON contains settings and totals, with matching CSVs and PGNs in [results/v4](../results/v4/). Of 1,048 games, 472 paired 0.4.0 with SF19, 480 paired 0.4.0 with the baseline, and 96 paired the baseline with SF19.

| ID | A vs B | Control | Games | W | D | L | Score | Indicative 95% interval | Seed | Boards |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [base-sf](../results/v4/base-sf.json) | Old vs SF19 | 1+0.01 | 96 | 6 | 54 | 36 | 34.4% | 17.9–53.9% | 2643 | 3 |
| [sf19](../results/v4/sf19.json) | New vs SF19 | 1+0.01 | 96 | 9 | 65 | 22 | 43.2% | 25.2–62.6% | 2643 | 3 |
| [long](../results/v4/long.json) | New vs SF19 | 5+0.05 | 24 | 0 | 22 | 2 | 45.8% | 13.5–81.0% | 12561 | 3 |
| [fast](../results/v4/fast.json) | New vs SF19 | 0.5+0.005 | 128 | 39 | 76 | 13 | 60.2% | 43.2–75.6% | 7529 | 2 |
| [fast-low-overhead](../results/v4/fast-low-overhead.json) | New vs SF19 | 0.5+0.005 † | 128 | 12 | 77 | 39 | 39.5% | 24.1–56.4% | 7529 | 1 |
| [fixed-sf](../results/v4/fixed-sf.json) | New vs SF19 | 4,800 nodes | 96 | 16 | 51 | 29 | 43.2% | 25.2–62.6% | 10657 | 2 |
| [fast-old](../results/v4/fast-old.json) | New vs Old | 0.5+0.005 | 128 | 28 | 91 | 9 | 57.4% | 40.6–73.2% | 7529 | 3 |
| [previous](../results/v4/previous.json) | New vs Old | 1+0.01 | 96 | 12 | 73 | 11 | 50.5% | 31.6–69.3% | 2643 | 2 |
| [previous-rest](../results/v4/previous-rest.json) | New vs Old | 1+0.01 | 160 | 17 | 132 | 11 | 51.9% | 36.9–66.6% | 4113 | 4 |
| [fixed-old](../results/v4/fixed-old.json) | New vs Old | 4,800 nodes | 96 | 28 | 54 | 14 | 57.3% | 37.9–75.3% | 10657 | 2 |

† Both used `Move Overhead=10` except in the marked rerun at 1 ms. On the same 64 openings at 0.5 s + 5 ms, the default gave 60.2% versus 39.5% at 1 ms. Mean times per move were 9.65 ms for 0.4.0 and 7.71 ms for SF19 at default, 10.12 ms and 9.81 ms at 1 ms. Time use may matter a great deal. Concurrent board count and load differed, limiting attribution. The new engine lost once on time at 1 ms (seed 7547), counted as a loss. No engine crashed or made an illegal move in any test.

- After examining 48 openings in `previous`, the remaining 80 were saved to [remaining.txt](../results/v4/remaining.txt) for `previous-rest`. Together they cover all 128 positions in both colors. The extension was a post hoc decision and cannot support a preregistered test.
- Identical UCI node limits allow differing counting and polling methods and early finishes such as mate. Use clocks to compare strength per unit time.
- The [match tool](match.md) uses a conservative KL bound treating each two-game opening score as one observation. Shared lines and sampling without replacement make independence and identical distribution approximate. No adjustment for selection among conditions was applied. Only 12 pairs ran at 5 s + 50 ms. Long-clock and multithreaded rankings remain unknown.

### Conditions

- Linux x86-64 on AMD EPYC 9V74. Both Cerebrum builds used GCC 14.2.0 and `make native`. The opponent was [official Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) Linux x86-64 universal (AVX-512 ICL at runtime). Match JSON includes executable SHA-256 values. All used `nn-1a298aa575a0.nnue`. Neither engine called another engine as a subprocess.
- One thread, 16 MiB hash, no pondering, no strength limits, no external Syzygy. Both engines restarted each game. Cerebrum's internal three-piece tables were active. Concurrent trials ran on separate CPU sets with variable system load and CPU frequency.
- Each trial sampled without replacement from [128 openings](../tools/openings-v2.txt) previously screened by SF19 and exchanged colors. Trials could share openings. Both versions used identical order and colors against SF19 at one second.
- Python 3.12 and chess 2.0.0 managed games. A monotonic clock measured from just before sending `go` until receiving `bestmove`, including latency with no time grace. Current-position threefold repetition and the 50-move rule applied automatically. No resignation threshold. Zero games hit the 512-ply post-opening cap.
- [Replay audit](../results/v4/qa/records.log) checked every PGN from the initial position against CSV and JSON for legality, color reversal, termination, scores and pair frequencies. Time forfeits were counted as recorded. Replay cannot recover elapsed time.

## Speed

`tools/compare.py` ran one engine at a time on CPU 2. Each warmed up for 100 ms and cleared its table via `ucinewgame` for each test. Three passes over 12 positions rotated engine order per position. NPS divides reported nodes by externally measured seconds. The table shows medians for 36 searches and three perft runs, with depth the arithmetic mean of final reported depths.

| Metric | New A | Old B | Stockfish 19 C |
|---|---:|---:|---:|
| 400 ms search NPS | 784,395 | 691,981 | 987,455 |
| 400 ms mean depth | 19.14 | 18.17 | 19.81 |
| 200,000-node search NPS | 792,230 | 707,358 | 998,329 |
| Time for 200,000 nodes | 252.45 ms | 282.94 ms | 200.50 ms |
| Starting position perft 6 leaves/s | 378,630,896 | 307,822,156 | 196,773,165 |

Raw [timed](../results/v4/speed.csv) and [node-limited](../results/v4/speed-nodes.csv) runs returned 119,060,324 perft leaves for every engine. Actual search counts were 200,000 for 0.4.0, 200,067–200,232 for the baseline and 200,040–200,290 for SF19. Selective search depth and NPS depend on the engine. Match results were measured separately.

[Changing only NNUE](../results/v4/nnue-micro.csv) reduced median evaluation time from 1,328.07 to 1,195.36 ns across 18 runs each with identical checksums. Search speed also includes tree changes, so component gains cannot be summed.

[PGO versus native](../results/v4/pgo.csv) alternated four passes on the same 12 positions at 200,000 nodes. Median rates were 825,325 and 830,731 NPS respectively. PGO showed no advantage within this test. The native build played the matches.

## Fixes and tests

### Board and protocol

- Chess960 castling could miss a check masked before the move. In `1n6/8/8/8/8/8/8/k1KR4 w D - 0 1`, White castles by `c1d1` and the rook on f1 checks the king on a1. The old engine counted five black replies. The fix leaves two, a1a2 and a1b2. Castling hashes now include the eligible rook file.
- Strengthened validation of illegal promotions and corrupt table moves. Fixed ply counter wrap from 255 to 0, insufficient material, stalemates with only pinned pieces able to move pseudo-legally and checkmate on the 50-move boundary.
- Staged `position` validation preserves the previous board and repetition history on invalid moves. Added checks on search limits and option values and corrected handling of unrelated input, `stop` and `ponderhit` during analysis.
- Single-thread quiescence checks the node limit. The old engine reached 21 nodes on `go nodes 1` from the start. Multithreaded search can still overshoot. Restricted `searchmoves` root values are no longer saved as exact scores for all legal moves.

### Search, evaluation and parallelism

- [NNUE](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue.md) added 16 search history slots to a 64-slot king-square cache. It chooses a reference with a small position delta and skips zero input groups on AVX2 and AVX-512 VNNI. Legal generation avoids redundant checks for ordinary unpinned moves.
- Per-side correction uses pawn structure and separate white and black non-pawn placement to model the gap between static and search evaluations. Updates stay thread-local. The table stores uncorrected static evaluations. There are 66 [adjustable parameters](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/parameters.md).
- Move ordering now considers threats from attacks, promotions and en passant. Changes covered history pruning, late move reductions, singular extensions and out-of-window scores. Iterative deepening allocates time using best-move stability across depths and the fraction of nodes spent on that move.
- A 32-byte cluster still stores three entries. Reads use 64-bit units. A revision counter independent of generation turns detected overlapping writes into misses. Search keeps a snapshot. Reducing threads frees redundant history and allocation failures are handled. Finite signatures still allow collisions.
- A separate `train` set screened candidates. Joint window and reduction changes scored 20 wins, 43 draws and 37 losses against the previous selection. Pawn-dependent move history with pruning scored 21 wins, 36 draws and 43 losses. Both were rejected after preliminary 3,600-node games. Bundled changes obscure individual effects. These trials are separate from the 1,048 games above.

### Three-piece endings

`tools/kxkgen.c` uses retrograde analysis and board symmetry at build time to generate 160 KiB of shortest-mate tables for KQvK and KRvK without castling rights. The engine considers repetition and the 50-move rule and prints the mating line. The existing KPK table detects draws while winning positions continue searching.

- Best replies and the 50-move boundary were checked across 1,535,128 legal placements including both colors. Longest mates took 20 plies in KQvK and 32 in KRvK.
- [Normalized positions](../results/v4/qa/syzygy.log) matched [python-chess Syzygy data](https://github.com/niklasf/python-chess/tree/0ae24c0791c05276a67fa1f54b8170f051168ce3/data/syzygy/regular) in 57,557 KQvK and 62,320 KRvK cases. Capturing the stronger side's major piece draws. Winning lines have no pawn moves or captures, allowing comparison of DTZ and shortest mate after adjusting terminal conventions.
- For [36 KQvK problems](../results/v4/accuracy.csv) with a unique shortest first move, the new engine solved 36 and SF19 solved 25 at 100 ms each. Both had external Syzygy disabled. Internal tables favored Cerebrum. Other moves may still win, so the result cannot establish general tactical ability.

### Coverage and limitations

| Record | Main checks |
|---|---|
| [Portable](../results/v4/qa/portable.log) | 7,426 positions × 65,536 move encodings, 3 million parallel table probes and saves, three-piece tables, all 66 parameters, GUI client |
| [Native](../results/v4/qa/native.log) | Per-root counts in 2,572 positions including all 960 starts, 3,954 special castling positions, 1,007 malformed FENs, 150 stop/ponder cycles, 500 random input sequences |
| [Evaluation](../results/v4/qa/native.log) | Zero mismatches against SF19 for 3,670 raw and final static scores, 100,003 incremental updates compared with full recomputation |
| [Sanitizers](../results/v4/qa/sanitizers.log) | ASan and UBSan regressions and two-thread search, TSan stop/restart and four-thread search. LeakSanitizer disabled |
| [Builds and GUI](../results/v4/qa/builds.log) | Portable, native, frozen, forced AVX2 and scalar builds each returned 352,275 bench nodes at depth 10. Headless Qt and 11 engine control tests |
| [Debian packages](../results/v4/qa/packages.log) | Built engine-only and board bundles. Verified SHA-256, identical extracted executables, UCI and search. No OS installation |

Bugs and concurrency issues may remain. No new weights were trained. Long official rating tests and cross-architecture benchmarks were omitted. Very short controls require `Move Overhead` to account for real latency.

## Reproduction

Run in the extracted historical root. Build the cited commit in a sibling `baseline` directory the same way and place official Stockfish 19 at `../sf19`. Preload [the same weights](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue.md) in both roots to skip downloading. Only independent validation needs external tables.

```sh
export PYTHONPATH="$PWD/gui"
make -j4 all native
make test
python3 tests/board.py ./cerebrum-native --full
python3 tests/check.py ./cerebrum-native --reference ../sf19 --strict-options --all960 --random 1600 --stress 150 --fuzz 500 --timeout 40
python3 tests/nnue.py ./cerebrum-native ../sf19 --final --all960 --random 1400
python3 tools/check_matches.py results/v4
mkdir -p results/local
python3 tools/compare.py ./cerebrum-native ../baseline/cerebrum-native --third ../sf19 --positions 12 --ms 400 --repeats 3 >results/local/speed.csv
python3 tools/compare.py ./cerebrum-native ../baseline/cerebrum-native --third ../sf19 --positions 12 --nodes 200000 --repeats 3 --perft 0 >results/local/nodes.csv
python3 tools/accuracy.py ./cerebrum-native ../sf19 --ms 100 >results/local/accuracy.csv
python3 tools/match.py --engine ./cerebrum-native --baseline ../sf19 --threads 1 --hash 16 --suite v2 --pairs-unique --seed 2643 --games 96 --jobs 3 --tc 1+0.01 --out results/local/sf19
```

For other rows match seed, game count, parallel boards and control to the table. Use `--baseline ../baseline/cerebrum-native` against the baseline, replace `--tc` with `--nodes 4800` for fixed nodes and use `--suite results/v4/remaining.txt` for the additional 160 games. Add `--set-a 'Move Overhead=1' --set-b 'Move Overhead=1'` for the 1 ms test. Change the output prefix per run. Elapsed time and timed results will vary.
