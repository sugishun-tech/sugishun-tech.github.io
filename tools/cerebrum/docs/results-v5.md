# Cerebrum 0.5.0 test report

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

On 17 December 2026, the baseline was 0.4.0 from [sugishun-tech/cerebrum 7e5f491](https://github.com/sugishun-tech/cerebrum/tree/7e5f491242ddf0f83e273e7aa92ae277fa5855b9). The opponent was [official Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) Linux x86-64 universal. Scores improved at fixed nodes. Ultra-fast clock play remained a weakness, and overall superiority over Stockfish was unproven.

## Final build

Each row scores the first engine, with half a point per draw. Parentheses give the match tool's conservative 95% intervals over color-reversed pairs. These assume independent identically distributed pair means, whereas the test sampled a finite opening set without replacement. They give no guarantee across unseen positions.

| Engine | Opponent | Control | W | D | L | Score | Games |
|---|---|---|---:|---:|---:|---:|---|
| 0.4.0 | Stockfish 19 | 6,500 nodes | 19 | 64 | 45 | 39.84% (24.4–56.8%) | [128 games](../results/v5/base-sf.pgn) |
| 0.5.0 | Stockfish 19 | 6,500 nodes | 28 | 63 | 37 | 46.48% (30.3–63.2%) | [128 games](../results/release/sf.pgn) |
| 0.4.0 | Stockfish 19 | 1 s + 10 ms | 6 | 67 | 23 | 41.15% (23.4–60.6%) | [96 games](../results/v5/base-clock.pgn) |
| 0.5.0 | Stockfish 19 | 1 s + 10 ms | 6 | 64 | 26 | 39.58% (22.1–59.1%) | [96 games](../results/release/clock.pgn) |
| 0.5.0 | Stockfish 19 | 5 s + 50 ms | 0 | 21 | 3 | 43.75% (12.2–79.5%) | [24 games](../results/release/long.pgn) |
| 0.5.0 | 0.4.0 | 1 s + 10 ms | 23 | 91 | 14 | 53.52% (36.8–69.7%) | [128 games](../results/release/direct.pgn) |

Of the same 64 fixed-node pairs, 28 improved, 19 tied and 17 declined. The total rose by 8.5 points or 6.64 percentage points. Of 48 timed pairs, 12 improved, 21 tied and 15 declined, losing 1.5 points overall. Direct play against the baseline finished just 4.5 points above 50%. Sampling noise leaves persistent strength and Elo gains uncertain. Five seconds is also too short to extrapolate to normal clocks.

Both engines used one thread, 16 MiB hash, pondering off, unlimited strength, Move Overhead 10 ms and no external books or tablebases. Cerebrum used three-piece tables generated at build time. New processes played each game from v2 positions in both colors. Termination included mate, stalemate, insufficient material, current threefold repetition, the 50-move rule and a 512-ply cap with no evaluation adjudication. The external clock charged elapsed time from `go` to `bestmove`.

Node definitions and stop checks differ. Timed pairs ran concurrently under variable host load and frequency, separately in time from the baseline. The final 376 games had zero illegal moves, time forfeits or engine failures. Matching CSV and JSON files store per-game times, move counts, totals, settings and binary and opening SHA-256 values.

## Changes prompted by losses

Numbers count games from 1 within the PGN including draws. Round identifies the pair. Unless specified, evaluations are Stockfish 19 searches restricted to a first move, in centipawns from the mover's perspective. They are estimates.

### Keep rook checks in quiescence

In baseline fixed-node game 12, Black doubled rooks with 73...Rhh2 and White forced mate after 74.Rb3+ Ka4 75.Bc6+. The re-evaluation was M−7 for Black. Disabling selective quiescence produced 73...Rc3 with the same game and search history. That setting affects multiple pruning rules, leaving the specific cause unclear.

To catch noncapturing checks in endings, the first quiescence layer considered them with nine or fewer pieces and a rook or queen for the mover. Full search also limited reductions on late checks. The final build countered with 73...Rf1+ 74.Kc2 Rf2+, evaluated at −2 after a 200,000-node recheck. The alternative 73...Rc3 scored 0.

- [Rerun with selection off](../results/v5/no-qselect.csv)
- [Final moves](../results/release/new-replay.csv) and [rechecks](../results/release/recheck.csv)

### Account for the bishop behind a queen sacrifice

[Pilot game 119](../results/v5/sf.pgn) ended 18.Bf3? Qg1+ 19.Rxg1 Nf2#. Vacating d4 uncovers the c5 bishop's defense of g1. The black pawn on h3 denies the white king g2. Drawing the rook onto g1 seals the escape.

For queen contact checks where other adjacent squares are blocked by enemy pieces or friendly pawn attacks, support for the landing square is checked after removing the queen's origin from occupancy. Full search retains qualifying checks despite material loss and orders quiet ones earlier. This attack test is a move ordering approximation. Legal move search establishes mate.

Relaxing material pruning alone left 18.Bf3. Changing ordering and post-move attack detection produced 18.Bxg4 at 6,500 nodes [with and without history](../results/release/contact.csv), capturing the mating knight. A color-reversed regression was added. In actual play the final version diverged earlier with 16.g4 and lost the game from this opening. The gap between 16.g4 at −59 and 16.g3 at −26 was small.

### Resolved and outstanding cases

Each of 45 baseline fixed-node losses was replayed from the end of the opening, searching on every losing-side turn and restoring the recorded continuation even after disagreement. The old build reproduced all 45 target moves with history and only 12 when cleared just beforehand. History includes the transposition table and several move scoring histories.

The final version matched the alternative 17 times, repeated the old move 14 times and chose a third move 14 times. At 200,000 nodes, 29 improved, 14 tied and two worsened. Treating ±19 cp as equivalent gave 27 improvements, 16 ties and two declines. Mate scores fell outside finite values. These selected losses were consulted in development, so the count of 29 cannot predict avoided losses in play.

| Old game | Played | Final replay | Alternative |
|---|---|---|---|
| 3 | 17...Rb8 −56 | 17...b5 −4 | 17...b5 −4 |
| 16 | 53.Qh3 −244 | 53.Rxa8 +5 | 53.Rh6 +256 |
| 55 | 34...Rg6 −402 | 34...Rd5 −756 | 34...c5 +483 |
| 59 | 57...Rd5 −533 | 57...Rd5 −533 | 57...Rb2+ +1 |
| 64 | 21...Bd5 −888 | 21...Bd5 −888 | 21...Nd5 −6 |

In [0.4.0 game 8 at 4,800 nodes](../results/v4/fixed-sf.pgn), 39...Bxh2 scored −128 and 39...Bxb7 +549 at 600,000 nodes. [Final replay](../results/release/legacy-replay.csv) chose Bxb7 with history and Bxh2 after a reset. Prior searches mattered here too.

## Final wins and losses

- In fixed-node game 127, Cerebrum won as White. After Stockfish's 12...e5, 13.fxe5 Bxe5 14.d4 attacked the bishop. Then 14...Bxh2 15.Kxh2 Ne4 16.Rxf5 took another black bishop. From Black's perspective 12...e5 scored −524 and 12...Qe7 −38. White capitalized on a short-search oversight.
- Cerebrum won game 30 as Black. White's 26.fxe5+ scored −233 versus +216 for 26.Qxg7. Black escaped via 26...Kc7 and by the time the queen took g7, Black had 28...Nxd5. Giving check too early changed the sequence.
- In game 76 Black's 26...Qxd2 allowed 27.h7. After 30.h8=Q Rxh8 31.Rxc7+ Cerebrum lost. The capture scored −498 versus 0 for 26...Nd3, moving the c1 knight out of the white rook's attack. Promotion races and forcing replies remain difficult.
- Black's position collapsed after 15...exf3 16.Qxf3 Be7 17.Rxd4 in game 90. Cerebrum's 15...exf3 scored −472 versus +89 for 15...Qb4. This comparison cannot identify a single cause of defeat.

### Method and data

Stockfish 19 scanned each decisive game at about 6,000 nodes per position. The four largest swings with alternatives for the loser were shortlisted. Fresh searches at 90,000 nodes each compared unrestricted play, the recorded move and the alternative. Scores were mapped to tanh(cp / 130) with forced mates at ±1. The largest difference was kept. This ranking downweights swings in already lopsided positions and gives no win probability.

Of 137 decisive final games, 128 yielded alternatives and nine lacked a confirmed improvement by this method. Further 200,000-node rechecks of 62 fixed-node games compared both moves and examined the winner's reply. Each of the 62 alternatives scored higher. Reply scores are from the responding side's perspective after the move. The last PV without a bound was used, so reported node counts can fall below the requested budget.

- [Final rechecks](../results/release/sf-recheck.csv) and [position PVs](../results/release/sf-turns.csv)
- [Baseline and pilot](../results/v5/qa/turns.log) and [baseline and final](../results/release/qa/turns.log) audits include the same 224 baseline games.
- [Pilot games and measurements](../results/v5/) predate the queen sacrifice fix. The version strings match, so compare binary SHA-256 values. Pilot W/D/L against Stockfish was 25/63/40 at fixed nodes, 6/67/23 at one second and 0/20/4 at five seconds. Against 0.4.0 it was 22/98/8. Game 9 at one second had a time forfeit of unknown cause, excluded from on-board blunder analysis.
- Apply the [pilot patch](../results/v5/reproduce-pilot.patch) to a separate historical copy with `patch -p1 < results/v5/reproduce-pilot.patch`. The pilot fails the final mate avoidance test.

## Speed and resources

Debian 13 amd64, AMD EPYC 9V74, GCC 14.2.0, both Cerebrum versions built with `make native`. All engines ran on logical CPU 7, one thread and 16 MiB hash, for three passes over 12 separate positions. After warmup, `ucinewgame` cleared history for each position. Tests ran serially in alternating order. The median of reported nodes divided by external elapsed time was taken across runs, avoiding inversion of the median elapsed time.

| Metric | 0.4.0 | 0.5.0 | Stockfish 19 |
|---|---:|---:|---:|
| 200,000 nodes per position, NPS | 689,330 | 748,413 | 825,269 |
| Same test, elapsed ms | 290.1 | 267.2 | 242.4 |
| 300 ms per position, NPS | 689,804 | 752,270 | 847,986 |
| Startup to ready, ms | 265.6 | 124.6 | 519.5 |
| Peak RSS after 400 ms search, KiB | 237,344 | 237,412 | 324,728 |

At 200,000 nodes the new build was +8.57% versus 0.4.0 and −9.31% versus Stockfish 19. At 300 ms it was +9.06% versus 0.4.0. Median startup including first load fell about 53% over four runs each, subject to storage and page cache effects. Memory was nearly unchanged. Processing `position` with a 100-ply repeating line fell from 10.364 to 5.692 µs per position, median of eight batches of 20,000 commands without per-command transport latency.

All initial perft 6 runs returned 119,060,324 leaves. First three-pass medians were 299 million leaves/s for 0.5.0 and 356 million for 0.4.0. Another 15 passes reversed this at 342 million versus 331 million, leaving any move enumeration gain uncertain. The baseline was measured alongside each pilot and final run.

- For [fixed nodes](../results/release/nodes.csv) and [fixed time](../results/release/speed.csv), A is final, B 0.4.0, C Stockfish 19.
- [Perft rerun](../results/release/perft.csv), [startup and memory](../results/release/resources.csv), [game loading](../results/release/qa/replay-speed.log).

## Other changes and validation

- Static exchange evaluation fixed pinned movement directions, en passant victims and recapture promotions. Search checks all capture promotions and Syzygy avoids duplicates. From `k1r5/1P6/8/1K6/8/8/8/8 b - - 0 1` with a8a7 forced at depth 1, 0.4.0 saw b7c8q stalemate. The final build found b7c8r with M−5 for Black.
- KPK examines earlier pawn pushes according to plies before the 50-move limit. `8/8/8/7k/8/7K/1P6/8 b - - 76 1` gives M−28, halfmove 77 gives M−30 and 81 draws. All 662,704 legal placements at 26 clock values gave 17,230,304 checks. External Syzygy DTZ matched 165,676 normalized KPK, 57,557 KQK and 62,320 KRK cases. KPK mate distances were checked separately by internal transitions. Tables omit repetition history. Search checks history draws first.
- All-zero Polyglot weights caused division by zero. Zero weights and illegal moves are skipped, falling through to another book or search if no candidate remains. Also tested weight totals, promotion, searchmoves and BookDepth.
- Fixed UCI ponder/infinite waiting, mate handling with multiple lines and threads, unfinished depth reporting, combined node clocks and explicit nodes, and board reversal across halfmove 255. Parallel searches can overshoot. Very short clocks can stop search on the first time check.
- UCI narrows moves by coordinates then validates legality. NNUE signed LEB128 gained a one- to two-byte decoding path. Linux can request huge pages while unpacking weights depending on settings and OS support. Network weights stayed unchanged.
- Search trials compared reductions, null move, singular extensions and static correction. Defaults changed from LMRScale 112→100, LMRCutBonus 2→3, NullEval 159→70, SingularDepth 7→6 and Correction 75→110. A short-run winner was dropped after 22 wins, 64 draws and 34 losses in 120 games under other conditions. Final measurements cover the combination and cannot isolate coefficients.

[Final checks](../results/release/qa/) cover portable, native, GUI, ASan, UBSan, TSan and packages. They tested 486,670,336 16-bit candidate moves across 7,426 positions, per-move leaves in 3,172 positions, 3,954 Chess960 castling positions and UCI parsing for 25,362 legal moves. All 4,818 NNUE comparisons matched Stockfish 19. Portable, native, AVX2 and frozen builds returned 270,945 nodes for `bench 16 1 9`. No sanitizer findings within scope. ASan leak detection was off. PyQt5 used Debian system Python offscreen. Unchanged three-piece tables share the pilot's [KPK](../results/v5/qa/kpk-syzygy.log) and [KQK and KRK](../results/v5/qa/kxk-syzygy.log) external checks.

## Reproduction

Run from the historical source root. Build the cited 0.4.0 commit separately with make native in the same environment. First build fetches the weights in [network.sha256](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/network.sha256). Place them in the root for offline builds. Both deb tests used locally hash-verified weights. The ZIP omits external Stockfish, Syzygy tables, NNUE files and built executables.

```sh
export PYTHONPATH="$PWD/gui"
make -j4 native
make -j4 test
python3 tools/check_matches.py results/v5
python3 tools/check_matches.py results/release
python3 tools/check_turns.py results/v5
python3 tools/check_turns.py results/release

E=./cerebrum-native
OLD=../base/cerebrum-native
SF=../sf19
D=$(mktemp -d)
play_pair_set() {
    name=$1 opponent=$2 games=$3 seed=$4 jobs=$5
    shift 5
    python3 tools/match.py --engine "$E" --baseline "$opponent" --games "$games" \
        --hash 16 --threads 1 --suite v2 --pairs-unique --seed "$seed" --jobs "$jobs" \
        --out "$D/$name" "$@"
}
play_pair_set sf "$SF" 128 54321 3 --nodes 6500
play_pair_set clock "$SF" 96 29031 2 --tc 1+0.01
play_pair_set long "$SF" 24 22074 2 --tc 5+0.05
play_pair_set direct "$OLD" 128 76183 2 --tc 1+0.01
python3 tools/check_matches.py "$D"

python3 tools/postmortem.py "$SF" "$D/sf.pgn" --jobs 3 >"$D/sf-turns.csv"
python3 tools/recheck.py "$SF" "$D/sf.pgn" "$D/sf-turns.csv" >"$D/sf-recheck.csv"
python3 tools/postmortem.py "$E" results/v5/base-sf.pgn --replay results/v5/base-turns.csv >"$D/new-replay.csv"
python3 tools/recheck.py "$SF" results/v5/base-sf.pgn results/v5/base-turns.csv \
    --replay "$D/new-replay.csv" >"$D/recheck.csv"
python3 tools/postmortem.py "$E" results/v5/sf.pgn --games 119 --replay results/v5/sf-turns.csv

python3 tools/compare.py "$E" "$OLD" --third "$SF" --positions 12 --nodes 200000 --repeats 3 --perft 6 >"$D/nodes.csv"
python3 tools/compare.py "$E" "$OLD" --third "$SF" --positions 12 --ms 300 --repeats 3 --perft 0 >"$D/speed.csv"
python3 tools/compare.py "$E" "$OLD" --third "$SF" --positions 1 --nodes 10000 --repeats 15 --perft 6 >"$D/perft.csv"
python3 tests/uci_limits.py "$E" --compare "$OLD"
python3 tools/resources.py "$E" "$OLD" "$SF"
```

Timed outcomes vary. Benchmark runs used pinned CPUs separately from matches. Adapt taskset to available cores. See [regression details](../tests/README.md).
