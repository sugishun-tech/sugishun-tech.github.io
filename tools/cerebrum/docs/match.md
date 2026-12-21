# Paired UCI matches and statistics

Use `tools/match.py` for development and regression tests. For a long, resumable Stockfish match with a frozen build and fresh openings, follow [the confirmation protocol](confirmation.md). The small suites and exploratory tests here cannot certify a decisive win.

On Linux with Python 3.11 or later, run from the repository root. The external match manager can use the bundled `gui/chess`. The standalone engine runs without Python. The `train` and `test` names refer to historical opening suites. Keep every suite, result, position and annotation here outside the independent learning pipeline.

```sh
export PYTHONPATH="$PWD/gui"
make -j4
python3 tools/match.py --help
sf=/path/to/stockfish
python3 tools/match.py --engine ./cerebrum --baseline "$sf" \
    --games 20 --threads 1 --hash 16 --jobs 2 --nodes 5000 --out results/n5k
```

Player A is `--engine` and B is `--baseline`. Each pair starts from the same opening and reverses colors for the second game. This fixed-node example checks operation. Engines count nodes and poll limits differently. To measure strength at equal wall time, use a clock.

```sh
python3 tools/match.py --engine ./cerebrum --baseline "$sf" \
    --games 200 --tc 10+0.1 --threads 1 --hash 64 --jobs 1 \
    --suite v3 --pairs-unique --seed 42 --out results/clock
```

Use equal clocks throughout. The legacy `--time-ratio` flag defaults to 1. Any other setting disqualifies a comparison. Here is a small development example with distinct positions.

```sh
make native
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" \
  --games 8 --suite v4 --seed 9001 --pairs-unique --threads 1 --hash 256 \
  --tc 5+0.05 --out results/local-clock/screen
python3 tools/check_matches.py results/local-clock --clocks
```

## Conditions and outcomes

- `--threads` and `--hash` set search threads and hash MiB per engine. `--jobs` sets parallel boards. Pondering is disabled for both. Provide sufficient CPU and memory and comparable CPU optimizations. The manager leaves CPU placement to the OS by default.
- On Linux, `--cpus A B` pins each engine with `taskset` from startup. For example, use `--threads 1 --jobs 1 --cpus 2 4` when CPUs 2 and 4 are available. Both IDs must be distinct and allowed by the current affinity mask. Check it using `taskset -pc $$`. Pinning requires a single board and one thread per engine. IDs stay with engines A and B when colors reverse. Choose equally fast physical cores, keep their SMT siblings idle and record background load. Distinct logical IDs alone do not establish physical isolation. Swap assignments across development runs to check for placement effects.
- On a four-core machine, `--pair-cpus A1 B1 A2 B2` runs both colors of a development pair at once. Each color gets its own two UCI processes on distinct allowed CPUs, with one thread, one job and fresh processes. Output follows the seeded order regardless of completion order. A new pair starts after both games finish. Do not combine with `--cpus` or `--reuse-processes`. Distinct virtual CPU IDs do not establish physical isolation. The separate confirmation driver still journals one game at a time.
- The 0.9.1 engine has one thread, MultiPV 1, an adjustable hash and no book, tablebase, ponder or external network options. Each side receives only supported options. When available the runner sets Skill Level to its advertised maximum, UCI_LimitStrength and Ponder to false, MultiPV to 1 and SyzygyProbeLimit to 0. Keep these settings for Stockfish. The `--arg-a`, `--arg-b`, `--set-a` and `--set-b` overrides are for experiments with compatible players. Changing strength settings invalidates the comparison.
- By default each game starts fresh processes. Initialization, options, `ucinewgame` and the `isready` barrier precede play. A monotonic clock measures from just before sending `go` until receiving `bestmove`, including communication and scheduling delays. There is no grace period. A timely legal move earns the increment. Fixed-node games use a 300-second watchdog per move.
- A timeout, engine failure during play or illegal move loses the game. Initialization failures stop the experiment. The manager draws at a current threefold repetition or 50-move threshold without prospective claims based on an intended move. It uses `chess.Board.outcome()` for other normal endings. There is no score-based resignation. The `--max-plies` limit, default 512 after the opening, produces a separate `ply cap` draw.
- `--suite test` defaults to 20 historical test openings. `--suite train` provides 30 development openings. For `--suite path/to/openings.txt`, supply one line per opening with space-separated UCI moves from the standard start. A `#` starts a comment. By default the manager samples uniformly with replacement. `--pairs-unique` samples without replacement. Seeding fixes the planned sample and color order. Clock and multithreaded results can still vary. Use unique positions and group related openings for inference. Treat repeated and identical games as diagnostics only.
- Generalization depends on opening distribution, clock, CPU, weights and settings. Use larger independent suites outside development and replicate before making strength claims.

## Reusing processes in short tests

With `--reuse-processes` each worker keeps one A and one B process, avoiding repeated startup and network loading. Every game, including the reversed game, still sends `ucinewgame` and `isready` and waits for `readyok`. A time loss, watchdog timeout, crash or illegal move counts as a loss and forces both processes to restart for the worker's next game.

```sh
export PYTHONPATH="$PWD/gui"
python3 tests/test_match.py
python3 tools/match.py --engine ./cerebrum-native --baseline /path/to/previous \
    --suite train --pairs-unique --games 60 --jobs 2 --nodes 4000 \
    --reuse-processes --out results/local-reuse/direct
python3 tools/check_matches.py results/local-reuse
```

JSON sets `settings.reuse_processes` to `true`. Reuse preserves the planned openings, colors and record order. Search state can survive resets in some engines. Worker assignment also depends on speed. Compare fixed-node PGNs with and without reuse for the selected binaries. Use fresh processes to isolate games.

## Outputs

`--out results/clock` creates `results/clock.csv`, `results/clock.pgn` and `results/clock.json`. Only `--force` permits overwriting an existing output.

- CSV contains one row per game with colors, opening sequence, score, termination and faulting player. For each engine, `moves` counts completed moves, `ms` sums elapsed time and `nodes` sums the last node reports. `infos` counts moves reporting both depth and NPS. `depth` and `nps` sum these values. An unplayed move on timeout contributes nothing to the totals.
- PGN contains the full history. `WhiteClockMs` and `BlackClockMs` record initial clock and increment in milliseconds. From 0.8.1, each completed engine move in a clock game includes the `wtime` and `btime` sent to `go`, the last reported depth and nodes, and the latest principal-line score from the mover's perspective when available. Preserve `upperbound` and `lowerbound` as bounds. The final report need not represent a completed iteration. For replay, use the recorded `go` values. Displayed clocks round to milliseconds while `go` truncates the remaining clock to whole milliseconds. `[%clk]` is the mover's clock after the increment and `[%emt]` is elapsed move time. Use the original match PGN for replay because the board's PGN export omits comments.
- JSON updates after each completed pair. It records arguments, SHA-256 digests of both binaries and the suite, distinct opening lines, A's results, statistics and average time, depth and NPS for each engine. For `sha256_openings` strip comments and blank lines, join moves with single spaces and lines with newlines, and omit the final newline. NPS averages engine-reported values arithmetically. Rounding matters for short searches. Check `finished` after interruption. Choosing when to stop from interim results invalidates a fixed-sample confidence interpretation.
- Each CSV row records the UCI settings sent to each process and any observed thread and network messages. The JSON adds the controller hash, affinity, load, elapsed wall time, final CSV and PGN hashes, and the known embedded network digest when a binary matches the pinned official Stockfish 19 executable. `network: null` for cerebrum 0.9.0 and 0.9.1 means no external neural model. Record the experimental build flags and separate parameter hashes for any learned variant. UCI does not provide general setting readback.

## Interpreting the statistics

One observation is A's total across a color-reversed pair divided by two. `pentanomial` counts observations at 0, 0.25, 0.5, 0.75 and 1. For mean p, the Elo difference is `400 log10(p / (1-p))`. All wins and all losses have no finite Elo estimate. JSON uses null for such `elo` values and infinite interval endpoints.

`score_ci95` assumes independent identically distributed bounded pair scores. It conservatively inverts the Chernoff bound `n D(p || q) ≤ log(2/α)` for the true mean q using binary KL divergence D. This gives a nonzero interval even for identical pair scores. Fixed samples use α = 0.05. The Elo interval transforms both endpoints. The interval does not adjust for selecting the best of many tests.

```sh
python3 tools/match.py --engine ./cerebrum --baseline "$sf" \
    --tc 10+0.1 --games 2000 --sprt 0 30 --out results/seq
```

This approximate generalized sequential probability ratio test uses H0 = 0 Elo and H1 = +30 Elo. It maximizes the five-bin multinomial likelihood under each mean constraint, adding 0.001 to each bin for stability. A log-likelihood ratio reaching either ±log(19) boundary stops at the corresponding hypothesis. The result is `inconclusive` at the game limit without a crossing. Parallel runs count pairs in planned order and discard surplus pairs after a crossing. The nominal 5% error rates are approximate because of nuisance parameters and smoothing. Choosing H1 alone cannot establish a lower bound of +30 Elo. Sequential intervals allocate α = 0.05/(n(n+1)) to pair n to account for optional stopping.

## Opening suites

| Suite | Positions | Generation seed | Original use |
|---|---:|---:|---|
| [v2](../tools/openings-v2.txt) | 128 | 20261217 | Development, cross-version comparison, loss analysis and candidate selection |
| [v3](../tools/openings-v3.txt) | 128 | 603019 | 0.6.0 validation, excluding train, test and v2 |
| [v4](../tools/openings-v4.txt) | 256 | 70423 | 0.7.0 validation, excluding train, test, v2 and v3 |

`--suite v3` chooses the pool. `--seed` controls sampled pairs and color order. The [0.6.0 Stockfish 19 match](../results/v6/fresh.json) used 64 pairs from v3. The score belongs to the historical derivative. The example below reuses that schedule to exercise a new build. These archived suites now serve only as development data.

```sh
export PYTHONPATH="$PWD/gui"
sf=/path/to/stockfish
make -j4 native
python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" \
    --suite v3 --pairs-unique --games 128 --seed 92312 --nodes 13000 \
    --threads 1 --hash 16 --jobs 3 --out results/local-v3/fresh
python3 tools/check_matches.py results/local-v3
```

Use `--pairs-unique` with `--games 256` for all 128 pairs of v2 or v3, or `--suite v4 --games 512` for all 256 pairs of v4. Odd counts, duplicate positions, excessive pair counts and combining unique sampling with `--sprt` are errors. Use a new output path for each condition. Sampling without replacement changes the independence assumption. The JSON interval has no finite-population adjustment and should be treated as indicative.

### Generation and validation

The [generator](../tools/generate_openings.py) starts from 99 opening branches. Stockfish 19 uses one thread, 16 MiB hash, MultiPV 3 and 4,096 nodes. A random move within 32 cp of the best extends the line. A 24,576-node search by the same engine must give a White score within ±60 cp. Neither results nor Cerebrum evaluations enter selection. Filtering with the opponent itself limits claims of balance and representativeness.

- Both sides have equal counts of each piece type. The generator excludes checks, repetitions and terminal positions. White moves in all v2 positions. In v3, 25, 2, 32, 32 and 37 lines have 10, 11, 12, 14 and 16 plies respectively. Only the two 11-ply lines start with Black to move. In v4 all start with White. The 12, 14, 16, 18 and 20 ply groups contain 61, 68, 46, 46 and 35 lines. Each v4 pass draws a new target length per branch.
- New lines cannot pass through an earlier suite's endpoint or end on its path. The earlier sets are train and test for v2, plus v2 for v3, plus v2 and v3 for v4. Transposed endpoints within a suite are also excluded. Earlier prefixes may overlap.
- Equality uses `board.epd()` for placement, side to move, castling rights and legal en passant. Move counters are excluded.

These commands check legality, piece counts and duplicates in existing files without reevaluating with Stockfish.

```sh
python3 tools/generate_openings.py
python3 tools/generate_openings.py --fresh
python3 tools/generate_openings.py --v4
```

The historical generator can also reproduce archived opponent-filtered sets with `--stockfish`. Reserve that mode for historical reproduction in scratch space. Freeze a fresh sample independently of both players for confirmation.
