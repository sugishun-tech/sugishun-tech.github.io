# Independent migration, 0.9.0

**Stockfish victory is unverified.** The first independent playing line
loses decisively in the available direct tests. No qualifying sample has
been opened. It would be misleading to transfer the derivative's results
or to pool multiple builds or repeat openings as independent observations.

## Decision and scope

The delivered source uses the original hand-set evaluator and the full
search in [engine/](../engine/), with the second clock safety correction
(`guard`). On 2026-12-20 a fresh Git clone of
`https://github.com/sugishun-tech/cerebrum.git` with tags resolved
`origin/main` to `f819683d8f58be9a4f84b046f48c48498752ddb5`, tag
0.8.2. The new tree was developed in a detached second worktree. No
0.9.0 tag existed. The initial clone needed the environment CA bundle.
TLS verification stayed enabled. The [ledger](origin.md) discloses prior
exposure, implementation boundaries and the limits of authorship evidence.

Build identifiers on the test VM, with Debian GCC 14.2.0, C++20, -O3,
default portable x86-64 or native instruction selection:

| Build | SHA-256 |
| --- | --- |
| Delivered portable | `023ca285ceb3b02cc4798aeb68d9de16b5ddcd8036e803b9f46597d848180fad` |
| Delivered native | `d1823ee239be9ee5205ca1427883dcf456d6a837999022ae593defe5319ee4dc` |
| First independent native pilot | `e30278ff21e7ea50592e67bd7b7be1ca7b5ba647b8c39608b6c6386a940db77b` |
| Independent native screen HEAD | `7148d6b54c291fce2d6dfcded5201d2de6bf97b52b6c60cefe6a7d38b96fdfb0` |

See the [predeclared plan and follow-ups](../results/v9/plan.md),
[Stockfish 19 verification](../results/v9/opponent.md) and [reproduction commands](development.md).
The official x86-64 universal build selected AVX512ICL with the embedded
network. Skill was 20, limiting off and pondering off. Both sides had one
thread, MultiPV 1, 256 MiB hash and no external book or tablebase in all
direct games. The VM exposed nine logical CPUs on an AMD EPYC 9V74.
The two guard external tests inherited a 2 GiB per-process virtual memory
limit. The earlier pilot and screen shared the VM's ordinary memory limit.
CPU affinity and concurrent load appear in the JSON logs. Exclusive physical
cores and a reservation of actual RAM could not be established.

## Direct games

Guard used one sample of two exposed v4 pairs at 3+0.03 and a separate
exposed v2 pair at 60+0.6. These historical openings had previously been
filtered with Stockfish. No game contributed to learning. W/D/L is from
Cerebrum's side. The final column shows the observed point shortfall per
100 games relative to a 65% target. A small development shortfall cannot
estimate the missing confirmation score.

| Delivery build and clock | Pairs | W/D/L | Score | Faults | Shortfall |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Portable 3+0.03](../results/v9/guard/portable.json) | 2 | 0/0/4 | 0% | 0 | 65 |
| [Native 60+0.6](../results/v9/guard/minute.json) | 1 | 0/0/2 | 0% | 0 | 65 |
| Native 600+6 | 0 | No games | — | — | — |

At 60+0.6 the two games took 203.73 seconds (35.3 games/hour on this
one opening). White lost at ply 98, Black at ply 59, both by mate.
Resampling this single zero-score pair 20,000 times can only return zero.
That degenerate lower bound says nothing useful about unseen openings.
The nominal conservative two-sided 95% interval is 0–97.5%. The official
one-sided 95% lower bound remains unmeasured. The four portable losses
were also by mate, two per color. Across both descriptive clocks, four
games ended at plies 25–80 and two later. No game ended by ply 24. These
are coarse length buckets, not claims about the material on the board.
No direct conversion opportunity from a win or draw could be reviewed.

Use the [short game records](../results/v9/guard/portable.pgn) and
[minute game records](../results/v9/guard/minute.pgn) with their companion
CSV and JSON. The short pair sample has a conservative nominal two-sided
95% score interval of 0–84.19%. Even these bounds assume independent
opening draws. Reuse, selection and VM load preclude a population claim.

The [confirmation protocol](confirmation.md) still requires **1,000 games
per control**, with 500 fresh pairs each, zero Cerebrum faults, score ≥65%
and a one-sided 95% lower bound >60% in each control. Neither qualifying
score nor lower bound is available. With 60 moves per side at full clock
use, budget approximately 53.3 plus 533.3 serial board-hours, or 1,173
reserved core-hours plus start-up and testing. Multicore scaling is
unavailable in the single-worker release.

## Measured migration cost

The [published 0.8.2 executable](../results/v9/migration/old.json) was
extracted as an external reference from the verified engine package,
SHA-256 `20eb3590575ead39a292823b53cd7c87f502062f1371a8413368573e2b92b210`.
Against identical SF19, 3+0.03, v4 seed 93170, both colors, logical CPUs
4/5 and the same resource settings, it scored 0 wins, 3 draws and 1 loss
(37.5%). The [portable screen build](../results/v9/migration/new.json)
and the portable delivery build each lost all four, a 37.5 percentage
point drop for these openings. No Elo extrapolation is warranted. Counts
and depth definitions differ across engines. The previous executable was
99,486,816 bytes and the replacement is 166,920 bytes. The move generator,
evaluator and search changed together. Nothing here isolates an individual
cause of the migration cost. The guard repeat used cores 6/7.
The release records include all 240 development games, counting replays
and historical controls separately. Run `PYTHONPATH=gui python3 tools/verify_migration.py`
to check every PGN and recompute the sign tests. None count toward the
2,000 confirmation games.

## Competing changes

[First pilot](../results/v9/pilot/direct.json) and
[pilot minute test](../results/v9/pilot/minute.json) lost 4/4 and 2/2.
The screen corrected invalid clocks and EOF before experiments. Each
candidate faced the same four paired openings at 1+0.01, v4 seed 93171.
Every one of the [five direct screens](../results/v9/external/) lost 0/0/8,
four losses per color, all by mate. Pair differences were zero, so every
direct one-sided sign-test p-value was 1. The following separate 12-pair
self tests used v3 seed 93172, 16 MiB each. Positive and negative count
non-tied pair differences from 50%.

| Isolated change | Self W/D/L | Score | Positive/negative | One-sided p |
| --- | ---: | ---: | ---: | ---: |
| [A, reduce late quiet searches](../results/v9/self1/A.json) | 11/6/7 | 58.33% | 5/3 | 0.3633 |
| [B, extend forcing checks](../results/v9/self1/B.json) | 7/4/13 | 37.50% | 2/6 | 0.9648 |
| [AB combined](../results/v9/self2/AB.json) | 16/0/8 | 66.67% | 5/1 | 0.1094 |
| [L, own fitted terms](../results/v9/self2/L.json) | 10/2/12 | 45.83% | 3/5 | 0.8555 |

Screen HEAD forfeited once in AB and once in L. Those wins count, with
faults kept in the record. None passed both p ≤0.0125 requirements.
Four direct pairs cannot attain this threshold even if every pair improves.
No promotion or replication was triggered. Keep [the patches](../results/v9/dev/)
for larger trials. The [48-game learning run](../results/v9/learning/README.md)
used only homemade searches. Held-out absolute error rose 75.40 → 76.56 cp.
No fitted input is shipped in the executable. All 419 sampled position
identities were disjoint from the v2, v3 and v4 opening endpoints.

## Time management

All three follow-ups repeated the same development clocks and openings.
Directory names record the order of work, including two superseded builds.
These are operational tests. No game has been removed for a fault.

| Build | Change | Self W/D/L at 1+0.01 | Own / HEAD time losses | SF19 W/D/L at 3+0.03 and 60+0.6 |
| --- | --- | ---: | ---: | --- |
| [final](../results/v9/final/) | Guard under 50 ms, include worker startup and report interrupted work | 8/4/12 | 0 / 0 | 0/0/4 and 0/0/2 |
| [release](../results/v9/release/) | Fix movetime-only requests and empty searchmoves | 10/6/8 | 1 / 0 | 0/0/4 and 0/0/2 |
| [guard](../results/v9/guard/) | Larger reserve and synchronous emergency reply | 8/2/14 | 0 / 3 | 0/0/4 and 0/0/2 |

The second build lost on time at roughly 129 ms remaining. The final
policy addresses the observed risk at the cost of depth near flag fall.
The 37.5% self score, including three wins from HEAD timeouts, is poor.
There is no evidence of a strength gain. The operational test cannot
guarantee future clock compliance. Use a separate timing trial to improve
the reserve without increasing timeouts.

## Profile and priorities

[Raw measurements](../results/v9/profile.jsonl) use one logical CPU (8),
16 MiB hash and depth 7. Each cell is the median of three runs. Ranges
are wall-clock minima and maxima. Each cold trial follows new-game reset.
Warm search repeats the same position without clearing the table.
Move, node counts and all score/PV signatures were identical between
targets at the same cache state. Peak process high-water RSS was 18,424
KiB. Concurrent activity makes the speed comparison noisy.

| Position and state | Best | Nodes | Portable ms (range) | Native ms (range) | Portable / native median NPS |
| --- | --- | ---: | ---: | ---: | ---: |
| Start cold | b1c3 | 286,709 | 435 (283–609) | 258 (229–334) | 659,495 / 1,109,221 |
| Start warm | b1c3 | 147 | 0.333 (0.317–0.377) | 0.329 (0.296–0.337) | 441,174 / 447,278 |
| After 1.d4 d5 2.c4 e6 3.Nc3 Nf6 cold | c4d5 | 981,216 | 1,610 (1,342–2,827) | 1,406 (1,068–2,187) | 609,474 / 697,792 |
| Same warm | c4d5 | 287 | 0.485 (0.276–0.797) | 1.087 (0.326–6.654) | 591,740 / 264,052 |

The [pilot replay](../results/v9/diagnosis/README.md) changed 23 of 83
choices at greater search effort. In all four first large evaluation
drops a deeper search chose another move. At ply 46 in one Black game,
the choice h8c8 scored +156 cp at depth 5 and allowed mate in three at
depth 6. The alternative still evaluated badly. This implicates tactical
horizon and ordering, with no proof that any of the four points was
recoverable. No direct wins or draws were available for conversion review
in the independent pilot.

1. First test ordering of threats and forcing replies with a selective
   quiet-move retry on fresh independent positions. The four reversals
   and the AB self score make this the most promising modest-cost trial.
   Use larger direct samples with adequate sign-test power.
2. Measure interruption, queuing and wall-clock jitter on short controls
   before increasing the time spent in volatile positions. This can only
   recover clock losses directly, of which there were none against SF19.
3. Increase self-play diversity and teacher depth after throughput improves.
   The current training set has only ten validation games. The expected
   benefit is uncertain and the search cost is much higher.

## Release checks

The [test guide](../tests/README.md) and [distribution notes](distribution.md)
give commands. Portable and native UCI tests passed with 1,024 external
random positions. Native rules checked six perft fixtures and 9,272
random plies. ASan and UBSan passed in a separate build with leak detection
disabled because the sandbox blocked LeakSanitizer initialization. Local
offscreen checks included 15 engine tests, history, board controls and
792 PGN round trips. The match and confirmation test groups passed 6 and
8 tests respectively. Test-only synthetic schedules are excluded from play.

Two offline Debian 13.8 amd64 builds produced identical packages.
Both installed paths returned the same engine. Switching, coexistence,
upgrades from both real 0.8.2 packages, removal, purge and profile retention
passed in the disposable system. Local workflow lint passed. Hosted Actions,
publication and independent match replication remain outstanding.

| Package | Bytes | SHA-256 |
| --- | ---: | --- |
| Engine | 85,216 | `e7d4a6ae3dfdf19431835b834ae8a2b8bcec4875ba00ed1b6a634699d7852101` |
| Board | 269,812 | `64ca679d28a3878cb2f5881ea725397cad7f68223f3e43dcaa52c9f7aca23635` |
