# 0.9.1 measurements

**Independent origin is supported by the source audit. Stockfish victory
is unverified.** All completed direct screens were decisive defeats.
There is no qualifying sample or rating estimate. The release keeps the
independent, hand-set evaluator and full-depth search. It spends less
time enumerating moves at the horizon and handles simultaneous time
limits safely. No experimental pruning, fitted weights or legacy code
entered either binary.

## Reference and conditions

On 2026-12-20 a new Git clone of
`https://github.com/sugishun-tech/cerebrum.git` and a tag fetch resolved
origin/main and 0.9.0 to `e62957ffad5c98cc28d0feced4eea7fa7723a0b9`.
The clone required the environment CA bundle with TLS checks enabled.
A subsequent remote query still showed that commit and no 0.9.1.
The untouched base matched the [release inputs](../results/v901/dev/base.sha256)
and both historical 0.9.0 executable hashes. Development used a detached
worktree. The [origin account](origin.md) describes prior exposure,
authorship limits and the modules continued from the original line.
The [migration record](results-v9.md) measured a 37.5 percentage point
drop on just four games when moving from the derivative to the independent
line. The derivative was neither played nor credited here.

- The [plan](../results/v901/plan.md) records the initial decisions and
  subsequent separately declared checks. See the [commands](../results/v901/README.md),
  [hardware and hashes](../results/v901/builds.json) and
  [per-turn diagnosis](../results/v901/diagnosis/README.md).
- The [official stable opponent](https://stockfishchess.org/download/)
  was Stockfish 19, Git tag sf_19, Linux x86-64 universal build.
  The archive matched its official digest. The executable selected
  AVX512ICL on this AMD EPYC 9V74 VM. Exporting its embedded network
  independently reproduced the expected SHA-256. See the
  [option barrier](../results/v901/opponent.txt),
  [Cerebrum probe](../results/v901/probeA.json) and
  [Stockfish probe](../results/v901/probeB.json). UCI provides no general
  readback of all effective settings. The opponent accepted skill 20,
  strength limiting and pondering off. Search messages confirmed one
  thread and the intended network. Neither external file ships.
- Direct play used native Cerebrum, one logical CPU, one thread, 256 MiB
  hash, a 2 GiB address-space limit and MultiPV 1 per player. No external
  book, pondering, tablebase, handicap or evaluation adjudication.
  A new process pair and a new-game barrier preceded each game. The
  historical v2/v3/v4 opening pools had been filtered using an opponent.
  They serve development only. Logs include per-game clocks, settings,
  load and binary digests. We cannot verify physical core isolation or
  dedicated RAM on the VM. Search uses one worker. No multicore result
  is available.

## Direct results

W/D/L counts Cerebrum wins first. Each opening was played in both colors.
Intervals are nominal two-sided 95% Chernoff intervals for independent
bounded pair scores. These are descriptive, with no adjustment for
selection or related openings. The rightmost column is the observed
shortfall from 65 points per hundred games.

| Build and time | Pairs | W/D/L | Score | Interval | Faults | Shortfall |
|---|---:|---:|---:|---:|---:|---:|
| 0.9.0, 1+0.01 [comparison](../results/v901/compare/) | 8 | 0/0/16 | 0% | 0–36.94% | 0 | 65 |
| 0.9.1, 1+0.01 [comparison](../results/v901/compare/) | 8 | 0/0/16 | 0% | 0–36.94% | 0 | 65 |
| 0.9.0, 60+0.6 [record](../results/v901/minute/base.json) | 1 | 0/0/2 | 0% | 0–97.5% | 0 | 65 |
| 0.9.1, 60+0.6 [record](../results/v901/minute/final.json) | 1 | 0/0/2 | 0% | 0–97.5% | 0 | 65 |
| 0.9.1, 600+6 [record](../results/v901/long/final.json) | 1 | 0/0/2 | 0% | 0–97.5% | 0 | 65 |

The comparison at 1+0.01 took 56.98 board seconds for the shipping
engine, about 1,011 games/hour. It lost eight times in each color, six
games at plies 25–80 and ten later. HEAD lost eight in each length band.
These are length buckets, not an inference about material. The minute
games used identical openings with swapped CPU assignments across builds.
[HEAD](../results/v901/minute/base.pgn) lost as White at ply 94 and Black
at ply 91. [0.9.1](../results/v901/minute/final.pgn) lost as White at 78
and Black at 73. All four ended in mate. The minute pair took 262.54
versus 225.04 seconds (27.4 versus 32.0 games/hour). Mean reported depth
fell from 6.89 to 6.62 despite average NPS rising from 994,484 to 1,184,123.
The positions diverged after play started. Neither statistic establishes
superior play.

The [600+6 pair](../results/v901/long/final.pgn) ended in mate at ply
112 as White and 111 as Black, both after ply 80. The two games ran on
four virtual CPUs concurrently, taking 1,553.88 seconds in total wall
time (4.63 games/hour for two boards). Cerebrum searched 2,357,898,822
nodes over 101 moves, averaging 8.95 completed plies, versus 133,529,687
over 65 moves at 60+0.6. Different openings and loads limit comparisons.
Both clocks used the same frozen executable and Stockfish release.
Neither control had any crash, illegal move or time loss. Both are
small development probes and count for zero confirmation games.

All 646 current development games passed independent PGN, result,
opening and clock checks. This total includes self comparisons and
exploratory builds. Of these, 166 were against Stockfish across the
different builds and conditions. The remaining 480 were head-to-head
comparisons with 0.9.0. The [verifier](../tools/verify901.py) keeps
each experiment separate. Rebuilding the ten non-release binaries
using the saved patches reproduced every digest on this host.

The [confirmation protocol](confirmation.md) still requires **500 fresh
pairs per clock**, 1,000 games at each and 2,000 in total. Neither formal
score, lower bound nor remaining score gap can be measured yet. A lone pair
resampled 20,000 times gives only its own score, with no useful information
about variation between openings. At 60 moves per side with full clock
use, reserve about 53.3 plus 533.3 serial board-hours or 1,173 dedicated
core-hours before start-up and replication. Keep both sample sets sealed
until a much stronger candidate and an isolated host are available.

## Search and evaluation trials

Before testing, require positive pair differences, no candidate faults
and one-sided paired sign p ≤ 0.0125 on both self and external endpoints,
then require replication. No candidate passed. The
[first screen](../results/v901/external/) compared HEAD, A, B and AB.
The [second](../results/v901/external2/) compared HEAD, A, C and AC.
Each build in each screen lost all sixteen games to Stockfish by mate,
eight per color. Every direct difference was zero, p = 1. No direct
draw or win was available to analyze for conversion. The two screens
and the shipping comparison used mutually disjoint opening samples.

The table shows timed comparisons against native 0.9.0 on 16 MiB per
player. Each sign test drops tied opening pairs. Faults are included in
the scores. Keep disjoint samples and clocks separate.

| Variant | Clock | W/D/L | Score | Positive/negative pairs | p | Own / HEAD flags |
|---|---|---|---:|---:|---:|---:|
| [A](../results/v901/self/A.json), late quiet retries | 1+0.01 | 22/12/14 | 58.33% | 10/4 | 0.08978 | 0/0 |
| [B](../results/v901/self/B.json), reply and exchange ordering | 1+0.01 | 19/5/24 | 44.79% | 7/9 | 0.77275 | 2/0 |
| [AB](../results/v901/self/AB.json) | 1+0.01 | 18/10/20 | 47.92% | 6/7 | 0.70947 | 1/0 |
| [L](../results/v901/self/L.json), restricted L2 fit | 1+0.01 | 24/7/17 | 57.29% | 11/6 | 0.16615 | 1/0 |
| [C](../results/v901/self2/C.json), virtual pass | 1+0.01 | 25/9/30 | 46.09% | 9/12 | 0.80834 | 0/0 |
| [AC](../results/v901/self2/AC.json) | 1+0.01 | 38/7/19 | 64.84% | 16/5 | 0.01330 | 0/0 |
| [AC exploratory](../results/v901/longer/AC.json) | 2+0.02 | 39/10/15 | 68.75% | 18/2 | 0.00020 | 0/0 |
| [0.9.1](../results/v901/self/final.json) | 1+0.01 | 31/4/13 | 68.75% | 11/1 | 0.00317 | 0/0 |
| [0.9.1 repeat](../results/v901/replicate/final.json) | 1+0.01 | 30/9/9 | 71.88% | 16/5 | 0.01330 | 0/0 |

A protects checks, evasions, captures, promotions and the root, retrying
late moves at full depth if they raise alpha. B delays some defended
captures and remembers the last quiet refutation of a move. C tests a
virtual pass with a shallow search at narrow windows in material-rich
positions. It prevents nested passes, resets the reversible path and
avoids speculative table, killer and history writes. A false cutoff is
still possible, particularly in zugzwang. These are general search
ideas implemented independently. The opt-in [patches](../results/v901/dev/)
record the exact hypotheses. The hypothetical pass is never offered as
a legal move. The older experimental builds retain 0.9.0's mixed-limit
issue. These games never sent movetime with clocks.

AC increased mean reported depth to 5.22 versus 4.49, but missed the
predeclared self threshold and did not score against the opponent.
The follow-up doubled the clock on fresh positions after that rejection.
It reached mean depth 6.41 versus 5.27. The new positive result against
0.9.0 is useful for planning a separate experiment and cannot change
the original decision. The two 0.9.1 comparisons are
diagnostics for a speed optimization, outside strength selection.
The release won more games on both samples with swapped CPU assignments.
The second sign test missed the threshold. Neither the paired short
games nor the measured speed change demonstrates reproducible superiority
against Stockfish.

The [L2 run](../results/v901/learning/README.md) fitted only self-generated
data with independent 0.9.0 search labels. Validation error on 271 rows
from 32 held-out games was 59.96 cp for the initial weights, 58.71 for
the restricted fit and 56.96 for the full fit. The restricted fit failed
its preregistered comparison. No learned evaluator is distributed.

## Exact work and speed

[Baseline](../results/v901/base.jsonl), [speed-only](../results/v901/fast.jsonl)
and [combined](../results/v901/profile.jsonl) three-cycle measurements
on logical CPU 2 were noisy. Speed-only beat baseline in all four cold
medians. The combined release was slower than baseline in all four
under different concurrent loads. The next test interleaved the two
builds on CPU 7, alternating their order over 12 cycles, measuring wall
and child CPU time. Each cold measurement follows a new process and a
hash reset. Warm repeats immediately reuse the same search state.

[Raw paired measurements](../results/v901/paired.jsonl) at depth 7 and
16 MiB hash. Time columns are median wall ms and range. Ratio columns
are medians of per-cycle candidate/base ratios, not ratios of medians.
NPS is computed from nodes divided by wall time.

| Cold fixture | Best | Nodes | 0.9.0 ms | 0.9.1 ms | Median NPS old → new | Wall / CPU ratio |
|---|---|---:|---:|---:|---:|---:|
| Portable start | b1c3 | 286709 | 345.5 (192–955) | 169.7 (122–523) | 836052 → 1691544 | 0.606 / 0.605 |
| Portable after 3...Nf6 | c4d5 | 981216 | 1629.2 (900–2314) | 908.3 (575–2700) | 604930 → 1082225 | 0.555 / 0.555 |
| Native start | b1c3 | 286709 | 203.6 (157–2333) | 133.7 (94–580) | 1410177 → 2188513 | 0.576 / 0.577 |
| Native after 3...Nf6 | c4d5 | 981216 | 1157.6 (827–2985) | 653.7 (368–2650) | 849771 → 1506902 | 0.615 / 0.553 |

The second fixture follows 1.d4 d5 2.c4 e6 3.Nc3 Nf6. Warm moves
and PVs were unchanged at 147 and 287 nodes. Warm median wall ratios
in table order were 0.855, 1.087, 0.898 and 1.220. Warm searches took
under 0.55 ms at the median and sometimes regressed. Peak measured
RSS went from 18,424 to 18,428 KiB. The portable executable grew
166,920 → 171,360 bytes. No claim applies to other CPUs or all positions.
The [256-history comparison](../results/v901/equivalence.json) checked
3,038,167 nodes per binary. Across both targets and releases, all
reported iterations, PVs, best moves, cutoff counts and node counts
agreed after removing times and NPS.

## Failure analysis and next experiment

Checkmates account for the observed direct losses. The best supported
search problem is depth instability. In the
[0.9.1 replay](../results/v901/diagnosis/release.jsonl) the original White
search stopped while checking the seventeenth candidate at depth seven.
The first choice had already fallen from +6 to −166 cp. Finishing that
candidate took 47,683 more nodes and revealed 22.Nc1. At depth eight,
isolated searches scored it −125 versus −169 for the played 22.Nxc4.
Black preferred 27...Rd7 through depth seven. At depth eight 27...h6
scored −44 against −116 for Rd7. These are independent search scores,
not proof of a missed draw. The
[baseline replay](../results/v901/diagnosis/README.md) also found a
White ranking reversal at depth nine. No particular number of points
can yet be assigned to the horizon issue.

1. Test a bounded time extension when a fully searched first branch
   refutes the previous principal variation. Measure completion rates,
   false rescues and clock faults on fresh independent starts. Both
   marked 0.9.1 turns ended mid-iteration. The cost is confined to
   volatile decisions, but the search may simply confirm a loss.
2. Rebase AC in isolation and check quiet defensive misses at equal
   time. An additional completed ply could help both marked decisions.
   The external floor and risk of false cutoffs put this second.
3. Raise teacher depth only after those tests. L2 reduced the validation
   error modestly, with just two of 1,430 samples reaching depth six.
   A substantially deeper sample will be more expensive.

## Release verification

A 0.9.0 search with 230 ms remaining and a 600 ms movetime request
reported 451 ms on this host in the first observation. The
[three controlled repeats](../results/v901/clock.jsonl) on CPU 7 reported
594–595 ms for 0.9.0 and 3 ms for 0.9.1. These are engine-reported
search times, excluding process startup. Both inputs now cap the budget.
A zero clock with a positive movetime went from 64–256 nodes to immediate
legal fallback. The tests cover both colors and non-emergency clocks.
Send well-formed UCI arguments. A trailing bare time keyword can still
leave an unbounded search awaiting stop.

The [test suite](../tests/README.md) covers six perft fixtures, 9,272
random plies including ordered tactical subsets and mobility, 1,024
external differential positions, all normal end conditions, history,
promotion, interruptions and complete play. The dead-material test
cannot establish all blocked fortresses. Separate ASan and UBSan
instrumentation passed together after disabling LeakSanitizer, whose
initialization failed in the sandbox. Leak checking and syscall tracing
are outstanding. The linker map and symbol audit passed. After isolated
play the [portable](../results/v901/cerebrum-runtime.txt) and
[native](../results/v901/cerebrum-native-runtime.txt) processes showed
only the loader, engine and system C/C++ runtime mappings, with only
stdin, stdout and stderr open. These observations are limited to the
sampled instant.

[Debian stable 13.8 amd64](distribution.md) isolated checks covered
the portable build, both installed engines, offscreen board, swapping
sides, 15 engine-adapter tests, history and 792 PGN round trips. Both
upgrade orders from the two published 0.9.0 packages, coexistence, both
switches, removal, purge and retention of a test profile and game passed.
Local workflow lint and tag rejection passed. The archive has no generated
executables, networks or Debian packages. Hosted Actions, actual publication,
dedicated physical cores and independent replication remain outstanding.

| Installed source build artifact | Bytes | SHA-256 |
|---|---:|---|
| Portable engine | 171360 | `076cdc378707cc7cc87c1e8867dbecc9dbf13639f40a214a37186fbcc279daf0` |
| Engine package | 88408 | `a93f4e901d42095a3b21c4b8baa87418db91230773b196c1715289983fd11207` |
| Board package | 273016 | `e8b1581886cd6b143415ac83c7b1a4e3bf0da15357406a4fe9fc271408f48d27` |
