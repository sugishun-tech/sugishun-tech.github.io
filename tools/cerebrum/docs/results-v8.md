# Cerebrum 0.8.0 test report

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

The baseline was [0.7.0 commit 4651fa3](https://github.com/sugishun-tech/cerebrum/commit/4651fa3b5cf5886b57566531c11277cd17af1dbe). See the [measurements](../results/v8/) and [changelog](../CHANGELOG.md).

Version 0.8.0 fixed a missed win due to repetition in three-piece endings and cut response time for forced moves, weight decoding, legal move counting and game display. A playing strength gain remained unverified. Cerebrum still fell short of Stockfish 19. Keep the 0.7.0 match records as a reference for the next comparison.

## Matches

| Cerebrum | Opponent | Control | W | D | L | Score | Record |
|---|---|---|---:|---:|---:|---:|---|
| 0.7.0 | Stockfish 19 | 7,000 nodes | 23 | 65 | 40 | 43.36% | [base.pgn](../results/v8/base.pgn) · [summary](../results/v8/base.json) |
| 0.8.0 | Stockfish 19 | 7,000 nodes | 23 | 65 | 40 | 43.36% | [fish.pgn](../results/v8/fish.pgn) · [summary](../results/v8/fish.json) |
| 0.8.0 | Stockfish 19 | 30,000 nodes | 3 | 51 | 10 | 44.53% | [deep.pgn](../results/v8/deep.pgn) · [summary](../results/v8/deep.json) |
| 0.7.0 | Stockfish 19 | 1 s + 10 ms | 20 | 62 | 14 | 53.12% | [baseclock.pgn](../results/v8/baseclock.pgn) · [summary](../results/v8/baseclock.json) |
| 0.8.0 | Stockfish 19 | 1 s + 10 ms | 4 | 75 | 17 | 43.23% | [clock.pgn](../results/v8/clock.pgn) · [summary](../results/v8/clock.json) |
| 0.7.0 | Stockfish 19 | 1 s + 10 ms | 17 | 95 | 16 | 50.39% | [oldcheck.pgn](../results/v8/oldcheck.pgn) · [summary](../results/v8/oldcheck.json) |
| 0.8.0 | Stockfish 19 | 1 s + 10 ms | 12 | 90 | 26 | 44.53% | [newcheck.pgn](../results/v8/newcheck.pgn) · [summary](../results/v8/newcheck.json) |
| 0.7.0 | Stockfish 19 | 1 s + 10 ms | 37 | 204 | 47 | 48.26% | [oldfinal.pgn](../results/v8/oldfinal.pgn) · [summary](../results/v8/oldfinal.json) |
| 0.8.0 | Stockfish 19 | 1 s + 10 ms | 35 | 206 | 47 | 47.92% | [newfinal.pgn](../results/v8/newfinal.pgn) · [summary](../results/v8/newfinal.json) |
| 0.8.0 | 0.7.0 | 1 s + 10 ms | 22 | 149 | 21 | 50.26% | [duel.pgn](../results/v8/duel.pgn) · [summary](../results/v8/duel.json) |

Both Cerebrum versions used GCC 14.2 and `make native` on a Debian 13 AMD EPYC 9V74 VM. The opponent was [official Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) Linux x86-64 universal, executable SHA-256 `0f83d24cc46d2c66c60f16001af5444873bc112b7d028594513426894c12da19`. JSON files record executable and opening hashes. The NNUE weights matched the [expected digest](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/network.sha256). Each engine used one thread, 16 MiB hash and no pondering, book, external tablebases or strength limits. Processes received `ucinewgame` before each game and were reused. Each opening was played in both colors with a 512-ply cap. Score averages 1 per win, 0.5 per draw and 0 per loss.

- At 7,000 nodes both versions played identical moves throughout all 128 games. Do not count them as 256 independent games. The 30,000-node trial also changed some openings, confounding budget effects.
- The 1 s + 10 ms Stockfish runs partitioned all 256 [v4](../tools/openings-v4.txt) positions into sets of 48, 64 and 144, matching positions, colors and order across versions. The first set ran at different times for each version. The remaining two ran both versions concurrently. More samples were added after reviewing the first results. CPU load, scheduling and millisecond timing affect outcomes. Avoid pooling these with node tests or direct games to estimate Elo.
- Direct score against 0.7.0 was 50.26%. The match tool's conservative 95% interval over opening pairs was 36.65–63.85%. This establishes neither superiority nor equivalence.

Across 512 short Stockfish games each, 0.7.0 scored 74 wins, 361 draws and 77 losses (49.71%), 0.8.0 scored 51 wins, 371 draws and 90 losses (46.19%). New minus old averaged −3.52 percentage points across two-game opening means. Assuming 256 independent openings, mean ± 1.96 × sample standard deviation / √openings gave −6.60 to −0.43 points. Restricting to 208 concurrent openings gave −2.04 points (−5.45 to +1.36). Post hoc sample expansion makes both estimates exploratory. A short-clock regression remains possible.

[Clock and move review](../results/v8/clock-review.csv) found all 512 games diverged. In 511 games Cerebrum had no forced move before the first difference. In 80 of the 82 new losses with alternatives there was no forced move before the suspected turning point either. Early stopping on forced moves alone cannot explain the gap. These PGNs lack per-move elapsed times. Record remaining time, nodes and final iteration state on every move next time, alternating versions on the same CPU.

## Turning points

The [game and analysis audit](../results/v8/qa/audit.log) verified legality and outcomes for 1,536 games with zero illegal moves, time forfeits or engine failures. Stockfish 19 scanned the losing side's post-opening moves in all 474 decisive games. At 6,000 nodes each, up to four swings were shortlisted. After clearing the table, unrestricted, played-move and alternative searches each used up to 90,000 nodes. Mapping scores to tanh(cp / 130) downweighted swings in already lopsided positions. Higher-scoring alternatives appeared in 432 games and were absent in 42. See corresponding `*-turns.csv` files. Using Stockfish 19 again for evaluation limits inference about the cause of defeat.

[Rechecking the 7,000-node games](../results/v8/fish-recheck.csv) compared played moves, alternatives and actual replies at up to 200,000 nodes each for 60 games with candidates. Positive centipawns favor the mover. Games are numbered from 1 in [fish.pgn](../results/v8/fish.pgn).

| Game | Cerebrum | Played move and alternative | Outcome |
|---|---|---|---|
| 5 | Black loss | 16...h6 −497, 16...f5 −67 | White's 17.Nxd5! exd5 18.Nxd7 broke the defense. Depth 9 expected just 17.Nxd7. At depth 10 the score dropped and the budget ran out before the re-search finished. |
| 96 | White loss | 41.Qxe5 −858, 41.Rd7 0 | Taking the pawn allowed 41...Qd1+ 42.Kh2 Bd6, pinning the queen against the king. 43.Nf3 Bxe5+ followed. Rd7 allows repeated checks beginning 42.Nf7+ against 41...e4. |
| 94 | White win | Black 22...Nxg4 −303, 22...Nd7 +10 | 23.f5 attacks the black queen. After 23...Qxf5 24.Qxg4 Qxg4 25.hxg4 White has taken a knight and kept a material edge. |
| 124 | Black win | White 38.Ra7 −595, 38.Rbe7 0 | 38...Rc8 39.Ra8 Bc2+ 40.Kxd2 Be4+. Black let White take the d-pawn, kept checking and won a rook with 41.Ke3 Bxa8. |

Matching [iterations](../results/v8/iterations.csv) to [game replays](../results/v8/fish-replay.csv) showed all 38 losses with alternatives reproduced the same moves when prior searches were repeated. Final reports gave 17 upper bounds, four lower bounds and 17 scores without bounds. Recovering from a drop since the last iteration remains difficult as in game 5. Game 96 shows that even a search inside the window can miss tactics.

[Fresh searches](../results/v8/depths.csv) on the same 38 positions kept game history while clearing table and search history. They matched the Stockfish alternative 12 times at 7,000 nodes, 29 at 35,000 and 28 at 140,000. Depth alone is no guarantee. Alternative matches did not count toward game scores.

## Search decision

Keep iterative deepening and alpha-beta search. Major failure modes included late retries after a score collapse, short tactical misses and ordering changes driven by table and history. A complete search redesign was never tested head to head. Testing retry budget and alternative selection separately should help isolate causes and gains first.

The [experimental patches and results](../results/v8/dev/) are separate from release builds. Each candidate played 192 games against 0.7.0 on the same 96 v2 openings at 3,000 nodes per move. The table scores the candidate. Selecting the best of many trials biases the ranking, so use it only for exploration.

| ID | Change | W | D | L | Score |
|---|---|---:|---:|---:|---:|
| 1 | Add knight checks forking the queen at quiescence entry | 54 | 87 | 51 | 50.78% |
| 2 | Fix the multiplier for adding static score changes to history | 53 | 97 | 42 | 52.86% |
| 3 | Drop the improving test for static evaluation ≥ β | 32 | 88 | 72 | 39.58% |
| 4 | Add history for combinations with the move three plies earlier | 51 | 95 | 46 | 51.30% |
| 5 | Reduce quiet moves with good history less | 61 | 77 | 54 | 51.82% |
| 6 | Skip subsequent quiet evasions outside the PV in quiescence | 62 | 74 | 56 | 51.56% |
| 7 | Correct static error using the last two moves | 55 | 92 | 45 | 52.60% |
| 8 | Index move history by pawn structure | 53 | 83 | 56 | 49.22% |
| 9 | Retry once at reduced depth after a score collapse | 56 | 83 | 53 | 50.78% |
| 10 | Widen the lower window fourfold after a collapse | 58 | 85 | 49 | 52.34% |
| 11 | Search later moves less deeply when the first scores ≤ α | 47 | 89 | 56 | 47.66% |
| 12 | Also search knight forks immediately after losing the queen | 52 | 86 | 54 | 49.48% |
| 13 | Search queen sacrifices luring the enemy queen into a knight fork | 45 | 95 | 52 | 48.18% |

Even the top candidate 2 gave p = 0.156 in a one-sided sign-flip test over openings before multiple-testing adjustment. Candidates 9, 10 and 11 switched to the alternative in seven, nine and six of the 17 upper-bound losses respectively. Search history also changed, preventing isolation of the local effect.

Candidate 13 followed up game 35 from the [previous report](results-v7.md). Under the conditions below it saw 26...Nxd5? 27.Qxd5+ Qxd5 28.Ne7+ Kh8 29.Nxd5 and the score changed from −52 to −521. Another 128 pairs on v3 at 5,500 nodes produced 63 wins, 126 draws and 67 losses (49.22%). The 2,496 games across 13 candidates plus 256 extra games left default search unchanged.

```text
position fen 5rk1/2R3bp/pBNp1n2/1p1P1q2/4pp2/5P2/PP4PP/3Q2K1 b - - 1 26
go depth 1 searchmoves f6d5
```

Next separate upper-bound returns from ordinary positions and measure time to check an alternative with identical search history. Screen on v2, decide adoption on unused openings, and precommit sample size and stopping conditions. Reserve all v4 for regressions.

## Repetition costing a win

[Positions and moves](../results/v8/draws.csv) include the starting FEN and history per row. This White-to-move example requires history beyond the board FEN.

```text
position fen 8/8/4KP2/8/8/2k5/8/8 w - - 0 1 moves e6f7 c3c4 f7e6 c4c3 e6f7 c3c4
go depth 4
```

Version 0.7.0 reported mate in 10 after Ke6, but Black could claim a third occurrence with Kc3. Version 0.8.0 chose Kg6 and reported mate in 11. Both the internal three-piece and external Syzygy root logic now check for repetition claims by the opponent's next move.

The [generator](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tests/draw_replies.py) extends a four-ply cycle by two plies and selects positions with both repetition-allowing and winning choices. Neither engine used external tables. The judge used python-chess repetition checks and Syzygy WDL. In 2,048 positions each, immediate draw concessions fell from 2 → 0 for KQvK, 4 → 0 for KRvK and 12 → 0 for KPK. Version 0.8.0 preserved winning WDL in all 6,144 cases. This targeted sample cannot estimate normal frequency or guarantee all future repetitions are handled.

## Speed

In [fixed nodes and perft](../results/v8/nodes.csv) and [fixed time](../results/v8/speed.csv), A denotes 0.8.0, B denotes 0.7.0 and C denotes Stockfish 19. Warm engines ran serially in rotating order per position, pinned to one logical CPU with one thread and 16 MiB hash. Other CPUs ran other tests. Units are median nodes per externally timed second.

| Control | 0.7.0 | 0.8.0 | Stockfish 19 |
|---|---:|---:|---:|
| 150,000 nodes, 20 positions × 6 | 492,102 | 498,087 | 550,398 |
| 250 ms, 12 positions × 3 | 458,198 | 492,944 | 562,487 |
| Initial perft 6, 6 runs | 214,879,176 | 330,276,982 | 105,700,149 |

All 120 fixed-node pairs matched on best move and depth. Median new/old NPS ratios were 1.018 by wall time and 1.020 by process CPU time. Version 0.8.0 was faster in 66/120 pairs. This small difference cannot establish replication on other hosts or greater speed than Stockfish. Engines also count nodes differently.

- All versions returned 119,060,324 leaves at `perft 6`. Version 0.8.0 counts last-ply moves directly in the absence of check, pins, promotion candidates and en passant, testing king moves and castling individually. The roughly 54% gain applies only to enumeration.
- [Clocked responses](../results/v8/choices.csv) used the first forced move after each opening and pre-mate positions with multiple legal moves from 128 games between 0.7.0 and Stockfish. With cleared hash and 1 s + 10 ms each, median `go` to `bestmove` for 79 forced replies fell from 3.048 to 0.108 ms (2,221 → 2 nodes), and for 63 mates in one from 3.740 to 0.195 ms (8,092 → 45 nodes). Both solved all cases. Stopping after the first iteration gives shallow forced-move scores and PVs. Analysis can specify depth, time or nodes.
- [Weight decoding](../results/v8/leb.csv) checked 23,068,672 values in the largest block against the reference. Median CPU times across 20 alternating runs each were 18.65 ms SSSE3 and 8.10 ms AVX-512 VBMI2. Other CPUs keep the existing path. [Startup to UCI readiness](../results/v8/resources.csv) fell from 58.39 to 51.30 ms over four runs each. Decoder speedup alone overstates the startup gain.
- The [NNUE update screen](../results/v8/dev/nnue-screen.csv) initially showed a 7.6% difference for compressing nonzero groups. Remeasuring 80 pairs with CPU time gave 0.1%. Prefetch, cache range, pawn weighting and PGO trials were also archived and excluded from normal builds.
- [Game history](../results/v8/qa/history8.log) avoided rebuilding all moves at each step while navigating a 341-ply game. Aggregating run medians across two old/new/new/old cycles gave 277.2 → 59.6 µs per ply, excluding Qt drawing and scrolling. PGN keeps event, players and date. The [board guide](../gui/README.md) describes edits after resuming.

## Regression checks

See [test logs](../results/v8/qa/) and [individual commands](../tests/README.md).

- Portable `make test` checked 486,670,336 16-bit moves, 165,056 final-ply counts, 157,630 static exchanges and 13,920 incremental NNUE cache cases. Three-piece, transposition table and time management unit tests passed.
- Native per-move leaf counts matched in 1,072 cases including standard chess and all Chess960 starts. An additional 8,594 static evaluations matched Stockfish 19. Real Syzygy WDL and DTZ matched in 6,235 cases.
- ASan and UBSan covered UCI, board, search, clock and book. TSan covered UCI and clock. Instrumentation caused a timeout in an explicit depth plus wall clock test. A rerun used a node clock to check both limits. ASan leaks were disabled. Rejection of intentionally corrupt tables was expected.
- Qt tests covered both engines, side reversal, branching history, PGN, stop and exit. One Stockfish process warning at shutdown failed to recur. Reloading all 1,536 games checked agreement with PGN generated from every move and event metadata round trips.
- Built engine-only and board Debian packages, comparing SHA-256, versions, executables, changelog and GUI sources. The source ZIP excluded binaries and NNUE weights.

## Reproduction

Run in the historical source root. Build the baseline on the same host with `make native`. Adjust `OLD`, `SF` and `TB`. See [NNUE](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue.md) for weights and the [board guide](../gui/README.md) for GUI dependencies. Work separately to preserve archived records.

```bash
export PYTHONPATH="$PWD/gui"
OLD=/path/to/0.7.0/cerebrum-native
SF=/path/to/stockfish-19
TB=/path/to/syzygy
NEW=./cerebrum-native
D=results/v8
OUT=$(mktemp -d)
make -j4 native
make -j4 test
python3 tests/check.py "$NEW" --reference "$SF" --strict-options --all960 --random 100 --stress 30 --fuzz 100
python3 tests/nnue.py "$NEW" "$SF" --random 4000 --all960 --final
python3 tests/board.py "$NEW" --full
python3 tests/uci_limits.py "$NEW" --full
python3 tests/draw_replies.py "$OLD" "$NEW" "$TB" --count 2048 > "$OUT/draws.csv"
python3 tools/check_matches.py "$D"
python3 tools/check_turns.py "$D"
python3 tools/clock_review.py "$D" > "$OUT/clock-review.csv"
python3 tools/screen_stats.py "$D"/dev/t*.csv "$D"/dev/confirm13.csv
/usr/bin/python3 gui/test_pgn.py "$D" > "$OUT/pgn.csv"
/usr/bin/python3 gui/test_history.py
```

Replace CPU 7 with an available logical CPU. `bench-leb` exits 77 on unsupported CPUs.

```bash
taskset -c 7 python3 tools/compare.py "$NEW" "$OLD" --third "$SF" --positions 20 --nodes 150000 --repeats 6 --perft 6 --cpu > "$OUT/nodes.csv"
taskset -c 7 python3 tools/compare.py "$NEW" "$OLD" --third "$SF" --positions 12 --ms 250 --repeats 3 --perft 0 --cpu > "$OUT/speed.csv"
python3 tools/clock_choices.py "$D/base.pgn" "$OLD" "$NEW" > "$OUT/choices.csv"
python3 tools/resources.py "$NEW" "$OLD" > "$OUT/resources.csv"
sha256sum -c network.sha256
cc -std=c17 -O3 -D_GNU_SOURCE -DIS_64BIT -DUSE_SSE2 -DNNUE -pthread \
   -ffunction-sections -Wl,--gc-sections tools/bench_leb.c -o build/bench-leb
./build/bench-leb > "$OUT/leb.csv"
```

Example games and reanalysis follow. Match conditions are in JSON `settings`. Seeds were 81722 for 7,000 nodes and 84142 for 30,000. Timed sets used v4 with 83001 for 96 games, holdout.txt with 84307 for 128 and remainder.txt with 85150 for 288. Direct play used v4 with 83123 for 192 games. For clocks replace `--nodes 7000` with `--tc 1+0.01`.

```bash
python3 tools/match.py --engine "$NEW" --baseline "$SF" --nodes 7000 \
  --threads 1 --hash 16 --suite v4 --pairs-unique --seed 81722 \
  --games 128 --jobs 2 --reuse-processes --out "$OUT/fish"
python3 tools/postmortem.py "$SF" "$D/fish.pgn" --jobs 2 > "$OUT/fish-turns.csv"
python3 tools/postmortem.py "$NEW" "$D/fish.pgn" --replay "$D/fish-turns.csv" > "$OUT/replay.csv"
python3 tools/recheck.py "$SF" "$D/fish.pgn" "$D/fish-turns.csv" > "$OUT/recheck.csv"
python3 tools/turn_depths.py "$NEW" "$D/fish.pgn" "$D/fish-turns.csv" > "$OUT/depths.csv"
python3 tools/trace_turns.py "$D/base.pgn" "$D/base-turns.csv" "$OLD" > "$OUT/iterations.csv"
```

For each candidate apply a single patch with `patch -p1` to a fresh 0.7.0 copy and run `make clean && make -j4 native`. Use `lab.patch` for 1–8 and `rescue.patch` for 9–12, choosing the number via `TRIAL` at runtime. Use only `fork.patch` for 13. Replace the paths below with the corresponding patched executables. For speed, apply `cache.patch` alone to 0.7.0 and set `SPAN` and `WEIGHT` according to the filename, e.g. 4 and 2 for `cache-4-2.csv`.

```bash
TRIAL=10 python3 tools/screen.py /path/to/rescue/cerebrum-native "$OLD" \
  --pairs 96 --nodes 3000 --suite v2 --seed 80035 --jobs 1 > "$OUT/t10.csv"
python3 tools/screen.py /path/to/fork/cerebrum-native "$OLD" \
  --pairs 128 --nodes 5500 --suite v3 --seed 815104 --jobs 4 > "$OUT/confirm13.csv"
```
