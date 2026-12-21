# Cerebrum 0.7.0 matches and tests

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

On 17 December 2026 the baseline was [0.6.0 on GitHub](https://github.com/sugishun-tech/cerebrum/commit/a5bff8a8d46427a32980a3876cd786c689d8e475). [Changelog](../CHANGELOG.md) · [Games, totals and reanalysis](../results/v7/) · [Test logs](../results/v7/qa/)

**Cerebrum still trailed Stockfish 19.** In 352 games against Stockfish 19, 0.7.0 scored 48 wins, 239 draws and 65 losses, or 47.59%. In 416 games against 0.6.0 it scored 79 wins, 255 draws and 82 losses, or 49.64%. Improvements covered mate in one under tiny budgets, position input and game export. General strength and search speed gains remain unverified.

## Match conditions

AMD EPYC 9V74 VM, Debian x86-64, GCC 14.2.0. Both Cerebrum versions used `make native`, Stockfish 19 the official Linux x86-64 universal build. One thread and 16 MiB hash each, with identical Stockfish 19 NNUE weights and no strength limits, external books, external tablebases or pondering. Each JSON file records executable SHA-256 and match settings.

| Engine | Opponent | Per-move limit or clock | W | D | L | Score | Records |
|---|---|---|---:|---:|---:|---:|---|
| 0.6.0 | Stockfish 19 | 8,000 nodes | 31 | 92 | 37 | 48.13% | [PGN](../results/v7/base.pgn) · [JSON](../results/v7/base.json) |
| 0.7.0 | Stockfish 19 | 8,000 nodes | 36 | 89 | 35 | 50.31% | [PGN](../results/v7/fish.pgn) · [JSON](../results/v7/fish.json) |
| 0.7.0 | Stockfish 19 | 30,000 nodes | 5 | 53 | 6 | 49.22% | [PGN](../results/v7/deep.pgn) · [JSON](../results/v7/deep.json) |
| 0.6.0 | Stockfish 19 | 1 s + 0.01 s | 8 | 72 | 16 | 45.83% | [PGN](../results/v7/baseclock.pgn) · [JSON](../results/v7/baseclock.json) |
| 0.7.0 | Stockfish 19 | 1 s + 0.01 s | 7 | 72 | 17 | 44.79% | [PGN](../results/v7/clock.pgn) · [JSON](../results/v7/clock.json) |
| 0.7.0 | Stockfish 19 | 5 s + 0.05 s | 0 | 25 | 7 | 39.06% | [PGN](../results/v7/long.pgn) · [JSON](../results/v7/long.json) |
| 0.7.0 | 0.6.0 | 6,500 nodes | 52 | 152 | 52 | 50.00% | [PGN](../results/v7/duel.pgn) · [JSON](../results/v7/duel.json) |
| 0.7.0 | 0.6.0 | 1 s + 0.01 s | 27 | 103 | 30 | 49.06% | [PGN](../results/v7/time.pgn) · [JSON](../results/v7/time.json) |

Score = (wins + draws / 2) / games. Each condition sampled without replacement from [256 v4 positions](../tools/openings-v4.txt) and reversed colors. Stockfish helped generate and select v4, which excluded starting positions from prior suites. Both versions used matched positions and colors in the 8,000-node and one-second tests. Old v4 games also served mate tests. Positions can recur across trials.

The 8,000-node margin was one win. The conservative 95% interval over color pairs was 35.5–65.1%. Direct matches against 0.6.0 gave 38.2–61.8% at fixed nodes and 34.3–64.0% on clocks. All include 50%. The headline totals mix conditions. Node counting and stop precision differ between engines. Timed matches include communication, other jobs and virtual CPU load. The baseline ran one board. Version 0.7.0 ran two against Stockfish and three against 0.6.0. Workers reused processes with `ucinewgame` each game. See [methods and statistical limitations](match.md).

## Turning points

Of 1,024 games including baseline, 366 ended in mate, 389 in threefold repetition, 217 in insufficient material, 41 by the 50-move rule and 11 in stalemate. No time forfeits, illegal moves, crashes or ply caps occurred. See the [audit](../results/v7/qa/audit.log).

[Postmortem analysis](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tools/postmortem.py) checked positions where the loser had several legal moves. Stockfish 19 searched to 6,000 nodes per move and shortlisted the four largest swings. At each point fresh unrestricted, played-move and alternative searches ran to 90,000 nodes each. Scores mapped to tanh(cp/130). At most one position per game was kept, the largest improvement. This gave alternatives in 348 games, leaving 18 without identified improvements. A selected move is only a possible cause.

The examples count from the beginning of the [8,000-node PGN](../results/v7/fish.pgn). [200,000-node rechecks](../results/v7/fish-recheck.csv) compare both moves on the same board from the mover's perspective in cp. The mover here lost the game. The last PV without bounds supplied each value.

| Game and Cerebrum result | Played | Alternative | Line and interpretation |
|---|---|---|---|
| 35 loss | Black 26...Nxd5 (−598) | 26...Kh8 (−10) | 27.Qxd5+ Qxd5 28.Ne7+ forks the king and queen. After Kh8 the knight move would give no check. |
| 47 loss | Black 33...Qe4 (−334) | 33...Qxc1 (−2) | 34.dxc6 wins a bishop and the pawn reaches b7. Taking the rook on c1 first allows 34.Qxe2 Qc5+ 35.Kh2 Qxd5 to stop it. |
| 58 win | White 30.g4 (−480) | 30.Bc1 (−6) | Black's 30...Nb4 attacks the queen. 31.cxb4 removes a defender of d4 and 31...Rxd4 lets the rook invade. |
| 123 win | Black 19...Bxd1 (−473) | 19...Ke8 (+163) | Taking the rook allowed 20.Nxe6+. After 20...Rxe6 21.Bxe6 Black also lost the c8 rook. |

In [game 16 at 30,000 nodes](../results/v7/deep-turns.csv), White's 16.Rad1 undefended a2. With 16.Rfd1, 16...Nb4 17.Qc1 Nxa2 allows 18.Rxa2. Rechecks gave −246 and −30 cp respectively. In game 44 deeper search reversed the ranking. See [all rechecks](../results/v7/deep-recheck.csv).

### Improvements and open questions

- [Game 35 iterations](../results/v7/iterations.csv) valued 26...Nxd5 at +9 cp at depth 10. Depth 11 found 27.Qxd5+ and a bound of at most −28 cp before the 8,000-node stop. There was insufficient time to recheck alternatives. [Regression tests](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tests/search.py) check Kh8 at 40,000 nodes and attacking moves from games 58 and 123.
- Of 34 losses with alternatives at 8,000 nodes, 27 alternatives were neither checks, captures nor promotions. Clearing the table and passing the game history produced 12 matches at 8,000 nodes, 25 at 40,000 and 28 at 160,000. Reproducing the original search history recovered all 34 played moves. [Depth tests](../results/v7/depths.csv) · [Replay](../results/v7/fish-replay.csv)
- At the original history and node limit the new version repeated 33 of 35 old losing moves with alternatives. Game 160 improved from −50 to −35 cp and game 65 fell from −59 to −60 cp. Middlegame progress was limited. [Replay](../results/v7/new-replay.csv) · [Comparison](../results/v7/recheck.csv)

### Mate under immediate interruption

Previously, stopping before the first evaluation could return the first generated move. Version 0.7.0 first checks for king escapes after candidate checks. Only with none found does it make the move and test legal replies including blocks and captures. A move leaving none is ordered first. All moves made count toward the node budget, including failed attempts. This step is skipped for a chosen book move or an external tablebase ranking.

Tests loaded the FEN immediately before each final move with the table cleared and accepted any mating move. Entries are correct counts for **0.6.0 → 0.7.0**.

| Source | 1 node | 8 nodes | 32 nodes | 128 nodes |
|---|---:|---:|---:|---:|
| [68 positions from 0.6.0 versus Stockfish](../results/v7/mates.csv) | 5 → 67 | 44 → 68 | 64 → 68 | 68 → 68 |
| [53 separate positions](../results/v7/holdout-mates.csv) | 4 → 53 | 33 → 53 | 48 → 53 | 53 → 53 |

In the remaining one-node miss, game 19, checking Qxe4 against Be4+ exhausted the budget. Two nodes found Rg7#. This mate-only sample cannot isolate the contribution to normal match scores.

## Screening search changes

Twelve changes applied individually to 0.6.0 played 2,304 games, using 96 pairs from v2 at 2,800 nodes per move with seed 707. [Experimental patch](../results/v7/dev/experiments.patch) variants 1–8 covered move history decay, side adjustment in history updates, evaluation floor during pruning, table move penalty, history-based reduction, improving detection, quiescence candidate count and shallow table cutoffs respectively. The remaining four were individual changes to `LMRCutBonus=1`, `RFPPercent=45`, `Correction=40` and `LMRScale=74`.

| Candidate | Screen, 192 games W/D/L | v3 follow-up, 256 games W/D/L |
|---|---|---|
| Decay history to 75% per move | 59/98/35, 56.25% | 55/137/64, 48.24% |
| Set LMRScale to 74 | 57/101/34, 55.99% | 57/114/85, 44.53% |

Follow-up used 128 v3 pairs at 4,500 nodes per move with seed 70027. Both positions and budget changed, confounding the cause of decline. Initial one-sided p-values of 0.00517 and 0.01547 failed the Bonferroni threshold of 0.05/12 across 12 candidates. Neither won the follow-up or became a default. [Scores and p-values](../results/v7/dev/summary.txt) · [Sign-flip test by color pair](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tools/screen_stats.py)

## Speed and memory

Search ran pinned to one logical CPU in alternating order on the same positions. Values are wall-time medians. Processes were already running with the table cleared per position. UCI input and PGN output exclude search.

| Metric | 0.6.0 | 0.7.0 | Stockfish 19 | Record |
|---|---:|---:|---:|---|
| Append game plies 1–100 in order, μs/input | 3.694 | 0.596 | — | [UCI](../results/v7/qa/uci.log) |
| Resend 100-ply repetition, μs/input | 8.874 | 2.105 | — | [UCI](../results/v7/qa/uci.log) |
| Start position, μs/input | 0.639 | 0.671 | — | [UCI](../results/v7/qa/uci.log) |
| PGN string generation, μs/game | 3,498 | 153 | — | [1,024 games](../results/v7/pgn-all.csv) |
| 160,000 nodes, 12 positions × 5, NPS | 624,961 | 604,781 | 722,246 | [Fixed nodes](../results/v7/nodes.csv) |
| 160,000 nodes, 20 positions × 6, NPS | 699,004 | 670,275 | — | [Other CPU rerun](../results/v7/replicate.csv) |
| 300 ms, 12 positions × 3, NPS | 615,307 | 625,752 | 755,642 | [Fixed time](../results/v7/time-speed.csv) |
| Start position perft 6, 5 runs, leaves/s | 247,890,872 | 240,907,497 | 134,041,891 | [Move enumeration](../results/v7/nodes.csv) |

Long position input reuses validated moves and repetition keys, replaying only the suffix. Game input sped up about 6.2 times. Reusing main-line SAN made PGN generation about 23 times faster on identical inputs. All 1,024 output byte sequences matched, as did moves, results and final positions after reload. File I/O was excluded. [Prior 792-game comparison](../results/v7/pgn-export.csv)

Fixed-node NPS fell about 3.2% and 4.1%, while timed NPS rose about 1.7%. Search workload, generated code layout and VM variation were confounded. Perft counts 119,060,324 leaves without evaluation or pruning and measures a different workload.

[Startup and memory](../results/v7/resources.csv) give four-run medians at 16 MiB hash, timing startup through readyok and reading Linux VmHWM after a 400 ms initial search. Standard old and new builds took 59.1 and 75.7 ms, each at about 232 MiB peak RSS. The 0.7.0 `make shared` build took 44.1 ms and about 153 MiB. Standard startup ranged from 51 to 95 ms. A [separate test](../results/v7/shared-speed.csv) at 110,000 nodes × 12 positions × three runs gave median NPS of 593,455 standard and 614,493 shared. The median paired ratio was near one, leaving the faster build uncertain. [Weight layout](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue.md)

## Fixes and regressions

- Tested incremental position input, branching, history buffer wrap, invalid suffixes and Chess960 castling notation switches. Invalid input preserves the prior board and repetition history.
- If the first evaluation cannot finish, for example at one node, positions with legal moves return a PV without score. White and black node clocks are independent and canceled pondering earns no increment. Regressions used one, two and four threads.
- Syzygy WDL and distance-to-zeroing probes account for 50-move and repetition draws. Mate on the next move takes precedence at halfmove 99. In addition to simulated corruption and material mismatches, 5,845 cases were checked with real three-piece tables.
- [Standard tests](../results/v7/qa/test.log) checked 486,670,336 16-bit candidates across 7,426 positions and 157,630 exchange evaluations. [Extended tests](../results/v7/qa/native.log) covered all 960 Chess960 starts, 3,954 castling positions and 2,507 malformed FENs. Final NNUE scores matched Stockfish 19 in all 4,906 cases.
- [ASan and UBSan](../results/v7/qa/asan.log) and [TSan](../results/v7/qa/tsan.log) passed with ASan leak detection off. Bugs outside coverage and thread races remain possible.
- [Six builds](../results/v7/qa/builds.log) each gave 680,854 nodes for `bench 16 1 11 default depth`. Tests also covered [shared build](../results/v7/qa/shared.log) weight export and reload, [offscreen board](../results/v7/qa/qt.log) games and records, and [two Debian packages](../results/v7/qa/debs.log) built, extracted and checked for contents.

## Reproduction

[Build](guide.md) the historical tree and adapt paths to the test host. Choose a new output directory to preserve archived results.

```sh
export PYTHONPATH="$PWD/gui"
old=../work/cerebrum-native
sf=../sf
make -j4 native shared
make -j4 test
python3 tools/generate_openings.py --v4
python3 tools/check_matches.py results/v7
python3 tools/check_turns.py results/v7
python3 tools/screen_stats.py results/v7/dev/*.csv
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" \
    --suite v4 --pairs-unique --reuse-processes --seed 751642 \
    --threads 1 --hash 16 --jobs 2 --nodes 8000 --games 160 --out results/local/fish
python3 tools/postmortem.py "$sf" results/local/fish.pgn --jobs 2 > results/local/fish-turns.csv
python3 tools/turn_depths.py ./cerebrum-native results/local/fish.pgn results/local/fish-turns.csv
python3 tools/mate_test.py results/v7/base.pgn "$old" ./cerebrum-native
python3 tools/compare.py ./cerebrum-native "$old" --third "$sf" \
    --positions 12 --nodes 160000 --repeats 5 --perft 6
python3 tests/uci_limits.py ./cerebrum-native --compare "$old"
python3 gui/test_pgn.py results/v7 > results/local/pgn.csv
```

For search experiments apply `results/v7/dev/experiments.patch` with `patch -p1` to a separate working copy of 0.6.0 and run `make native`. The environment variable selecting one change at a time applies only to that copy. Run this example from the 0.7.0 root.

```sh
python3 tools/screen.py "env EXPERIMENT=1 ../lab7/cerebrum-native" "$old" > /tmp/decay.csv
python3 tools/screen.py "$old --set LMRScale=74" "$old" \
    --suite v3 --pairs 128 --seed 70027 --nodes 4500 > /tmp/lmr.csv
python3 tools/screen_stats.py /tmp/decay.csv /tmp/lmr.csv
```
