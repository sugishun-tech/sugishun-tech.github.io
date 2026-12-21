# Cerebrum 0.6.0 matches and tests

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

On 17 December 2026 the baseline was [0.5.0](https://github.com/sugishun-tech/cerebrum/commit/03d7c02ced05659e5c521d4b686d70467492aa27). [Changelog](../CHANGELOG.md) · [Games and summaries](../results/v6/) · [Test logs](../results/v6/qa/)

Cerebrum still trailed Stockfish 19. It scored 22 wins, 75 draws and 31 losses over 128 games at 13,000 nodes per move from fresh openings. It also lost both direct matches against 0.5.0 by one game each. Re-evaluation improved in 21 of 29 positions selected from old losses. Overall strength gains remain unproven.

## Match conditions and results

AMD EPYC 9V74 VM, Debian x86-64, GCC 14.2.0. Both Cerebrum versions used `make native`. The opponent was Stockfish 19 Linux x86-64 universal. Each used one thread, 16 MiB hash and the same Stockfish 19 NNUE weights, with no strength limits, external books, pondering or external Syzygy. JSON files give engine and opening SHA-256 values.

| Cerebrum | Opponent | Suite | Per-move limit or clock | W | D | L | Score | Records |
|---|---|---|---|---:|---:|---:|---:|---|
| 0.5.0 | Stockfish 19 | v2 | 6,500 nodes | 27 | 40 | 29 | 48.96% | [PGN](../results/v6/dev/base.pgn) · [JSON](../results/v6/dev/base.json) |
| 0.6.0 | Stockfish 19 | v2 | 6,500 nodes | 26 | 40 | 30 | 47.92% | [PGN](../results/v6/sf.pgn) · [JSON](../results/v6/sf.json) |
| 0.5.0 | Stockfish 19 | v2 | 1 s + 0.01 s | 4 | 74 | 18 | 42.71% | [PGN](../results/v6/dev/baseclock.pgn) · [JSON](../results/v6/dev/baseclock.json) |
| 0.6.0 | Stockfish 19 | v2 | 1 s + 0.01 s | 6 | 70 | 20 | 42.71% | [PGN](../results/v6/clock.pgn) · [JSON](../results/v6/clock.json) |
| 0.6.0 | Stockfish 19 | v3 | 13,000 nodes | 22 | 75 | 31 | 46.48% | [PGN](../results/v6/fresh.pgn) · [JSON](../results/v6/fresh.json) |
| 0.6.0 | Stockfish 19 | v3 | 5 s + 0.05 s | 0 | 22 | 2 | 45.83% | [PGN](../results/v6/long.pgn) · [JSON](../results/v6/long.json) |
| 0.6.0 | 0.5.0 | v3 | 6,500 nodes | 27 | 73 | 28 | 49.61% | [PGN](../results/v6/directnodes.pgn) · [JSON](../results/v6/directnodes.json) |
| 0.6.0 | 0.5.0 | v3 | 1 s + 0.01 s | 20 | 87 | 21 | 49.61% | [PGN](../results/v6/direct.pgn) · [JSON](../results/v6/direct.json) |

Each test drew positions without replacement, pairing games with colors reversed. Score = (wins + draws / 2) / games. Both versions used identical positions and colors within each v2 test. The pilot also used v2. The v3 set was generated after freezing engine changes and excluded earlier starting positions. Different conditions can share positions. Opponent Stockfish 19 also helped generate and select openings.

A simple total for 0.6.0 against Stockfish was **54 wins, 207 draws and 83 losses in 344 games, 45.78%**. Compare individual rows by opponent and control. Conservative 95% intervals for paired scores were 30.3–63.2% at 13,000 nodes on v3 and 33.1–66.1% in both direct matches. All included 50%. Node counts and limit enforcement vary by engine. Short clocks measure a different quantity affected by communication, concurrent jobs and VM load. See [match design and statistical limits](match.md).

The [audit](../results/v6/qa/audit.log) verified records, sides, openings, moves, terminations and totals for 192 games for 0.5.0 and 600 for 0.6.0. Zero illegal moves, time forfeits or crashes occurred.

## Lessons from baseline games

Game numbers start at 1 in each PGN and include draws. Scores are generally Stockfish 19 estimates in centipawns for the mover. UCI `mate 8` means mate after eight more moves by the attacker. Comparisons use [200,000-node rechecks](../results/v6/recheck.csv) and depend on those conditions.

### A missed knight fork in game 27

Black played `31...Ka8?`. White's `32.Nb6+` attacks both the king on a8 and queen on d7. After `32...axb6 33.axb6`, the a-file opens for White's rook. Reanalysis gave Black M−8 after `Ka8` versus +17 cp after `Qc7`. Material counting alone sees a lost knight on b6.

Checking knight moves attacking a queen now receive priority and survive material pruning. Some history pruning while in check was relaxed. Tests forced only `Ka8` at depth 2, checking the next three plies in both color orientations. Replaying the original history produced `Qc7` in the new build. A fresh game 27 from the same opening diverged earlier and still ended in a loss.

### Why game 33 kept a move after an evaluation collapse

After Black's `15...exf3? 16.Qxf3 Be7 17.Rxd4 cxd4`, White took the queen for a rook. For Black, `exf3` scored −472 cp against +89 cp after moving the queen with `Qb4`. The baseline still valued `exf3` at +173 cp through depth 9. At 6,500 nodes depth 10 reported an upper bound of **−16 cp**. Time ran out before switching moves. See [iteration logs](../results/v6/iterations.csv).

The new window uses the last score and a smoothed score. After a fail-low it sets the upper bound to the previous lower bound for the retry. Given the original prior searches and game, the new build returned `Qb4` at +49 cp and depth 11. Replaying game 33 from the opening yielded a draw. A fresh 6,500-node search of the FEN alone still chose `exf3`, showing history dependence.

### Attacking wins and unresolved positions

- In baseline game 4, `15...Bd6?` allowed `16.Bxh7+!` and `16...Kxh7 17.Ng5+ Kg6 18.Qg4`. For Black, `Bd6` scored −433 cp and `Rxc3` −18 cp. The new version checks quiet forcing moves when king escapes are few, following up a queen sacrifice with knight checks if the reply closes all escapes. A separate mating position was tested from depth 1 and `Bxh7+` added to the 52,000-node test.
- In baseline game 29 White rushed `26.fxe5+`, letting Cerebrum survive with `26...Kc7`. White's `fxe5+` scored −233 cp while delaying check with `Qxg7` gave +216 cp. An unconditional extension for checks was avoided.
- The baseline reproduced the played move in all 29 losses. Version 0.6.0 matched the alternative 19 times, repeated four played moves and chose a third move six times. At 200,000 nodes, 21 improved, five tied and three worsened. Declines were games 64, 72 and 96. In game 72 White's `34.b4` scored −101 cp, the new `Kg2` −186 cp and `Rec4` −27 cp. White missed doubling rooks on the c-file.
- From the same openings as the 29 old losses, 0.6.0 scored four wins, nine draws and 16 losses. The 27 old wins became eight wins, 12 draws and seven losses. Gains on selected positions need not translate to higher match scores.

[Old turning points](../results/v6/dev/base-turns.csv) · [Old replay](../results/v6/dev/base-replay.csv) · [New replay](../results/v6/new-replay.csv)

## Wins and losses on fresh openings

[13,000-node turning points](../results/v6/fresh-turns.csv) · [200,000-node rechecks](../results/v6/fresh-recheck.csv) · [With and without prior searches](../results/v6/fresh-replay.csv)

- White won game 13. Black's `27...Nd6` scored −350 cp, while capturing the attacking knight with `Bxf5` scored +63 cp. In `28.e7 Rxe7 29.Nxe7+ Bxe7 30.Bxh7+`, a promotion threat drew the rook onto e7 for a knight capture with check.
- Black won game 82. White's `23.Be7` scored −236 cp versus +210 cp for `Kd1`. With `23...Na5 24.Qc7 Rc8 25.Qd6 Nb3+ 26.cxb3 cxb3`, Black chased the queen while creating a dangerous passed b-pawn.
- Black lost game 36. `34...Na6?` scored −357 cp versus −32 cp for `Nc6`. After `35.Rxh5 Kg7 36.Rb5 Qxa2 37.h5`, White's rook penetrated laterally and the passer advanced. Reproducing the searches yielded `Na6`, while entering the same moves without prior searches gave `Nc6`.
- In v2 game 50, `55.f6?` with history became `Kg3` after reset. Against Black's shortest line, `f6` scored M−6 and `Kg3` 0 cp. See [replies and reanalysis](../results/v6/sf-recheck.csv).
- Across both fixed-node Stockfish trials, 58 losses had alternatives. Prior searches reproduced all 58 played moves. Without them, 41 choices changed and 21 matched the alternative. Of the alternatives 45 were quiet, giving no check or capture. Next, reset table and move history separately. Studying losses alone cannot establish a benefit from clearing caches every move.

## Finding turning points

[postmortem.py](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tools/postmortem.py) scanned post-opening positions in all 311 decisive games with Stockfish 19 at 6,000 nodes each. It shortlisted up to four large declines for the loser, clearing the hash for unrestricted, played-move and alternative searches at 90,000 nodes each. Mates mapped to ±1 and other scores to tanh(cp/130). Keeping the largest positive difference yielded 295 games, leaving 16 without a verified improvement. The procedure cannot establish sole causation.

For three fixed-node Stockfish matches, [recheck.py](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tools/recheck.py) reanalyzed each candidate and the winner's actual reply at 200,000 nodes each. Depth and nodes come from the last PV without bounds. Reply evaluation reverses perspective. The alternative retained an advantage in 54/55 baseline cases, 53/54 v2 cases for 0.6.0 and 45/49 v3 cases for 0.6.0. Using Stockfish 19 as both analyst and opponent adds engine and depth bias. Replays restore recorded moves after disagreement.

## Performance

[compare.py](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tools/compare.py) starts engines in advance, searches serially in alternating order and sends `ucinewgame` per position. Rates below are median final reported nodes divided by measured seconds for each of the first 12 test positions, in NPS. The files label 0.6.0 A, 0.5.0 B and Stockfish 19 C, except in the rerun where C denotes 0.6.0 with PGO.

| Build, budget and repeats | 0.5.0 | 0.6.0 | Change | Stockfish 19 |
|---|---:|---:|---:|---:|
| [native, 200,000 nodes × 5](../results/v6/nodes.csv) | 551,197 | 518,639 | −5.9% | 606,402 |
| [native, 300 ms × 3](../results/v6/speed.csv) | 537,196 | 529,079 | −1.5% | 565,694 |
| [native, 200,000 nodes × 6, rerun](../results/v6/repeat.csv) | 574,860 | 586,573 | +2.0% | — |
| [native, 300,000 nodes × 3](../results/v6/serial.csv) | 599,565 | 539,326 | −10.0% | 642,351 |
| [portable, 100,000 nodes × 4](../results/v6/portable.csv) | 562,562 | 541,302 | −3.8% | — |

Overall speedup remained unverified. The PGO rerun yielded 584,468 NPS. The first two rows used logical CPU 7 and subsequent rows CPU 2. Other VM work continued, and search trees differed. All three engines agreed on 119,060,324 leaves at initial perft 6. Perft omits evaluation and pruning.

- **Startup** to UCI readiness had medians of 122.675 ms for 0.5.0, 66.670 ms for 0.6.0 and 656.445 ms for Stockfish 19. Each had 20 measurements across five sets of four, retaining file caches. SSSE3 batch decoding was added for compressed weights. Sets [1](../results/v6/resources.csv) · [2](../results/v6/resources-repeat.csv) · [3](../results/v6/resources-1.csv) · [4](../results/v6/resources-2.csv) · [5](../results/v6/resources-3.csv)
- **Evaluation** combined AVX-512 delta updates and activation, adding weight prefetching and a cache candidate two plies back. [Microbenchmark](../results/v6/micro.csv) medians across 30 runs each were 1,370 ns for 0.5.0 and 1,606 ns for 0.6.0. The test did not isolate the incremental update change and showed no gain. See [method](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/micro.md).
- **PGN** loading fell from 5.793 to 3.489 ms median per game on [the same 792 games](../results/v6/pgn-times.csv). The new loader streams the main line into the board, combining notation and move handling. Order alternated per game, excluding file I/O and rendering. All moves, notation, results and final positions matched. Version 0.6.0 also passed export and reimport checks. See [checks](../results/v6/qa/pgn.log).

## Fixes and regression tests

- [Exchange tests](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tests/exchange.c) regenerated legal moves at each recapture, choosing the cheapest piece then lowest source-square number and allowing either player to stop. Across 157,630 moves from 7,426 positions, mismatches fell from 114 to zero. Separate fixes covered two pins arising during exchange and one null move advancing the 50-move counter. The 559 missing castling checks arose during quiet check generation. Full legal generation still included castling. [Old 676 failures](../results/v6/qa/old-exchange.log) · [After fixes](../results/v6/qa/test-final.log)
- At `nodestime=10000`, 0.5.0 truncated 600 s + 5 s to about 107.374 s + 2.147 s at input. Converted clock, increment and carry now use 64 bits and split quotient and remainder before multiplying by large factors. See [clock tests](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tests/clock.c).
- Added detection of impossible double checks and inconsistent en passant fields. Syzygy now separates win/draw/loss (WDL) and distance to zeroing (DTZ) load state, allowing WDL after DTZ failure. Castling and replies matched in 3,954 Chess960 positions.
- [Native](../results/v6/qa/native.log) compared legal moves in 1,472 positions and matched 4,906 Stockfish 19 static scores. NNUE accumulators matched full recomputation 13,920 times. [Generic C and AVX2 builds](../results/v6/qa/fallback.log) also matched in 1,998 cases each. Equal static evaluations cannot establish equal search or strength.
- [ASan and UBSan](../results/v6/qa/asan.log) ran separately from [TSan](../results/v6/qa/tsan.log), with ASan leaks disabled. In budgeted multithreaded searches a helper can exhaust the budget before the last PV appears. This occurred once in an additional small-budget test and did not recur in 300 retries. No wrong move was observed.
- [Portable, native, AVX2, frozen and PGO](../results/v6/qa/builds.log) each gave 720,003 nodes for `bench 16 1 11 default depth`. [Nine builds](../results/v6/qa/tactics.log) tested six more positions from wins and losses, checking rediscovery of strong moves under budget separately from mate tests. Other good moves may exist.
- [Offscreen board tests](../results/v6/qa/qt.log) covered real engine play, discarding responses, history, records and settings. [Both deb files](../results/v6/qa/debs.log) passed SHA-256, byte comparisons of extracted engine and changelog, UCI response and board checks.

## Reproduction

Follow [build and development instructions](development.md) at the historical source root. Auditing bundled records needs neither engine nor network.

```sh
export PYTHONPATH="$PWD/gui"
python3 tools/check_matches.py results/v6/dev
python3 tools/check_matches.py results/v6
python3 tools/check_turns.py results/v6
python3 tools/generate_openings.py --fresh
```

Example fresh matches and analysis follow. Build the old commit separately with `make native`. Adapt the CPU number to the host. Additional match conditions appear in each JSON file's `settings`.

```sh
sf=/path/to/stockfish
old=/path/to/Cerebrum-0.5.0
make -j4 native
make -j4 test
out=$(mktemp -d)
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" \
  --games 128 --threads 1 --hash 16 --jobs 3 --suite v3 --pairs-unique \
  --seed 92312 --nodes 13000 --out "$out/fresh"
python3 tools/postmortem.py "$sf" "$out/fresh.pgn" --jobs 3 > "$out/turns.csv"
python3 tools/recheck.py "$sf" "$out/fresh.pgn" "$out/turns.csv" > "$out/recheck.csv"
python3 tools/postmortem.py ./cerebrum-native "$out/fresh.pgn" \
  --replay "$out/turns.csv" > "$out/replay.csv"
python3 tools/trace_turns.py results/v6/dev/base.pgn results/v6/dev/base-turns.csv \
  "$old/cerebrum-native" ./cerebrum-native --games 4,6,27,29,33,64,68,72,96 > "$out/iterations.csv"
taskset -c 2 python3 tools/compare.py ./cerebrum-native "$old/cerebrum-native" \
  --third "$sf" --positions 12 --nodes 300000 --repeats 3 --perft 0 > "$out/serial.csv"
taskset -c 2 python3 tools/resources.py ./cerebrum-native "$old/cerebrum-native" "$sf"
taskset -c 2 python3 tools/compare_pgn.py "$old/gui/game.py" > "$out/pgn-times.csv"
```

[Regression details](../tests/README.md) · [Evaluation](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue.md) · [Search parameters](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/parameters.md)
