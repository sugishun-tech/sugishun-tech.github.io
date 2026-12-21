# Cerebrum 0.2.0 test report

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

On 17 December 2026, Cerebrum 0.2.0 searched 49.9% faster than 0.1.0 and scored 64.1% against it on equal clocks. It scored 38.0% against Stockfish 19 and reached 66.3% of its search speed, falling short of both targets. Match and speed tests were separate observations under the conditions below.

## Search speed on the same machine

Debian 13 amd64 VM, AMD EPYC 9V74, GCC 14.2. Both Cerebrum versions used `make native`, Stockfish the official sf_19 Linux x86-64 universal build. Each used one thread, 16 MiB hash, pondering off, no tablebases and the same official NNUE weights. Match JSON files give executable SHA-256 values. The distributed package used a separate generic x86-64 build.

| Median | Cerebrum 0.2.0 | Cerebrum 0.1.0 | Stockfish 19 |
|---|---:|---:|---:|
| Search nodes/s | 619,368 | 413,161.5 | 933,691.5 |
| Reported depth | 17.5 | 15 | 19 |
| Starting position perft 6 leaves/s | 285,775,505 | 285,153,388 | 179,735,134 |

[Measurements](../results/three.csv) and [summary](../results/three.log) used logical CPU 1. Each engine warmed up for 100 ms and received `ucinewgame` and `isready` per position. The first 12 test positions ran three times at 400 ms each in rotating engine order. Rates use the median of 36 reported node counts divided individually by wall time from `go` to `bestmove`. Node and depth definitions vary. Perft checked legal move enumeration and make/unmake, returning 119,060,324 leaves on all three runs. It cannot establish strength or search speed with evaluation and pruning.

During timed matches on other cores, a second test used logical CPU 0, 12 positions and five runs of 500 ms each. `results/speed-*.csv` records 565,226.5 versus 837,620.5 NPS against Stockfish and 595,311.5 versus 421,003 against the prior version. The [portable versus native test](../results/portable.csv) used eight positions, three runs of 300 ms each and yielded 614,876.5 versus 586,754.5 NPS. The portable build also selects SIMD instructions at runtime. Rankings can change with hardware, load and compiler.

## Final match results

Scores are from Cerebrum 0.2.0's perspective, calculated as (wins + draws / 2) / games. Timed games gave both engines the same base and increment. Node budgets applied per move per player. [Results](../results/) contains CSV, PGN and JSON for each ID.

| ID | Opponent | Control | W | D | L | Score | Conservative 95% pair interval |
|---|---|---|---:|---:|---:|---:|---:|
| previous | 0.1.0 | 1 s + 0.01 s | 34 | 55 | 7 | 64.1% | 44.5–80.8% |
| stockfish | Stockfish 19 | 1 s + 0.01 s | 3 | 67 | 26 | 38.0% | 20.9–57.5% |
| longer | Stockfish 19 | 10 s + 0.1 s | 0 | 8 | 4 | 33.3% | 2.5–83.2% |
| fixed-old | 0.1.0 | 4,800 nodes | 59 | 29 | 8 | 76.6% | 57.9–90.1% |
| fixed-sf | Stockfish 19 | 4,800 nodes | 20 | 43 | 33 | 43.2% | 25.2–62.6% |

Neither engine forfeited on time, crashed or played an illegal move across 396 games. Each 96-game test drew the same 48 of 128 new opening positions with seed 731 and exchanged colors. The 12-game test drew six positions with seed 1731. All three timed tests ran concurrently on distinct CPU sets with two boards each. Node tests ran four boards each. Fixed nodes allow different elapsed times, counting methods and some overshoot.

Restricting openings to a Stockfish 19 evaluation range biases the population. The KL bounds on mean pair score are indicative, with no adjustment for sampling without replacement or testing several conditions. The 10-second control had only six pairs. These runs cannot establish long-clock or general Elo superiority. See [matches and opening generation](match.md).

## Additional measurements and regressions

- At 100 ms per KQvK problem with tablebases disabled, Cerebrum found the first move of the shortest mate in 23 of 36 cases and Stockfish 19 in 25. This narrow [test](../results/accuracy.csv) cannot predict accuracy across general positions.
- Nine-run [microbenchmark](../results/micro.csv) medians were 63.509 ns for legal move generation, 21.327 ns for make/unmake and 1,212.626 ns for NNUE evaluation. Different inputs prevent summing them to estimate node cost.
- Types, defaults and ranges of 19 standard UCI options matched Stockfish 19. Bounds were tested for 66 extended options. Full behavioral and diagnostic compatibility and empirical UCI_Elo calibration remain open.
- Each portable and native build passed 1,972 legal move comparisons including all 960 Chess960 starts, 1,487,245 leaves, 150 stop/ponder cycles and 400 generated command sequences. Raw and final static scores matched the official engine in 2,914 cases per build. Incremental features matched recomputation in 100,003 cases. A separate comparison checked feature IDs on 100,000 synthetic boards against the C++ reference.
- Tests covered 1,279 position restorations, 507 invalid FENs, KQvK Syzygy, the node clock and stalemate with a pinned pawn. ASan and UBSan reported no issues within scope. Leak checks were disabled and TSan was skipped for these changes.
- Kifu Chess ran under Debian 13 `/usr/bin/python3` with Qt 5 offscreen. Tests covered two real engines, 11 UCI connection cases including malformed replies, clicks, board reversal, side exchange, undo and branching, promotion, PGN, position loading and preference restoration. Extracting the deb allowed file hash, desktop entry, bundled engine detection and reply checks. Real desktop use, apt installation and Debian 12 hardware remained untested. See [logs](../results/qa/).

## Rebuilding and measuring the previous version

Use the historical 0.2.0 source root and its README dependencies including patch. Adjust the opponent path and taskset CPU. Only the sources needed to reconstruct the older build go into the separate directory. The old native binary hash matched the one used for the earlier match on the test machine.

```sh
make -j4 native
mkdir old
cp -r Makefile config.toml src nn-*.nnue old/
(cd old && patch -p1 < ../tools/reconstruct-010.patch && make -j4 native)
sf=/path/to/stockfish-19
mkdir local
taskset -c 1 python3 tools/compare.py ./cerebrum-native "$sf" \
    --third ./old/cerebrum-native --positions 12 --ms 400 --repeats 3 >local/three.csv

play_match() {
    python3 tools/match.py --engine ./cerebrum-native --baseline "$1" \
        --suite v2 --pairs-unique --threads 1 --hash 16 --out "local/$2" \
        --seed "$3" --games "$4" --jobs "$5" "$6" "$7"
}
play_match ./old/cerebrum-native previous 731 96 2 --tc 1+0.01
play_match "$sf" stockfish 731 96 2 --tc 1+0.01
play_match "$sf" longer 1731 12 2 --tc 10+0.1
play_match ./old/cerebrum-native fixed-old 731 96 4 --nodes 4800
play_match "$sf" fixed-sf 731 96 4 --nodes 4800
python3 tools/audit.py
```

## Development measurements

Before the node clock, monotonic time, pinned pawn and glibc fixes, `results/rc1` recorded W/D/L of 48/45/3 against the previous version, 3/59/34 against Stockfish 19 and 0/10/2 at ten seconds. Scheduling and search order vary in clocked games, so the effect of the fixes remains unclear. PGO failed to beat ordinary native. The search-only trials in `results/search` remain separate from the 396 final games. See [NNUE](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue-v2.md), [search](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/search-v2.md) and [move ordering](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/movepick-v2.md) for component measurements.
