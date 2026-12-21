# 0.8.1 experiments, 2026-12-20

> Historical derivative. Reproduce these experiments at their recorded revisions. See the [independent engine](README.md) for current instructions.

**Unverified against official Stockfish 19.** The best supported search policy
remains the one from 0.8.0 (`main`, tag `0.8.0`, commit
`ba91cd1c39eabc228b8aeec756c704b9b3fb9107`). Keep that reference. The new
default fixes draw handling. No experimental strength change passed the
[selection rule](../results/v801/plan.txt). No confirmation positions were opened.

## Direct results

The two independent [confirmation controls](confirmation.md) each still need
500 fresh pairs, 1,000 games at 60+0.6 and another 1,000 at 600+6. Both
require at least 65%, a one-sided 95% lower bound above 60% and zero Cerebrum
faults. Neither control has an eligible result. At 60 moves per side using
both clocks in full, budget about 53 and 533 serial board-hours plus setup.
The two parallel development pairs at 60+0.6 took 288 and 365 seconds.
They came from v2 and share a virtual machine. At 2+0.02 one board completed
574 games/hour in the native release block.

[All records](../results/v801/) use the block ID as the basename of the
PGN, CSV and JSON. The table gives Cerebrum wins/draws/losses and time
forfeits by Cerebrum/opponent. The first four v3 variants ran concurrently
with CPU rotation over four blocks. C ran later. The two native v4 arms
ran concurrently on separate CPU sets, with the same colors and order.
The first v4 sample was excluded from the second. The portable experiment
excluded both, used two blocks and swapped CPU sets between old and compact.
The final portable arm started later on a third set. Never pool these runs.

| ID | Build | Clock | Pairs | W/D/L | Score | Lower 95% | Gap to 65, pp | Forfeits |
|---|---|---|---:|---|---:|---:|---:|---|
| base | 0.8.0 native | 2+0.02 | 24 | 2/40/6 | 45.83% | 41.67% | 19.17 | 0/0 |
| trial-baseline-* | 0.8.0 native | 1+0.01 | 24 | 11/24/13 | 47.92% | 39.58% | 17.08 | 0/0 |
| trial-A-* | root ordering | 1+0.01 | 24 | 6/27/15 | 40.63% | 33.33% | 24.38 | 0/0 |
| trial-B-* | time cap | 1+0.01 | 24 | 8/28/12 | 45.83% | 39.58% | 19.17 | 0/0 |
| trial-AB-* | both | 1+0.01 | 24 | 6/27/15 | 40.63% | 33.33% | 24.38 | 1/0 |
| trial-C-* | quiet defense | 1+0.01 | 24 | 5/28/15 | 39.58% | 32.29% | 25.42 | 0/0 |
| old | 0.8.0 native | 2+0.02 | 32 | 4/41/19 | 38.28% | 33.59% | 26.72 | 1/1 |
| release | 0.8.1 native | 2+0.02 | 32 | 7/46/11 | 46.88% | 42.19% | 18.13 | 1/0 |
| rapid-* | 0.8.1 native | 60+0.6 | 2 | 0/4/0 | 50% | 50%* | 15 | 0/0 |
| portable-old-* | 0.8.0 standard | 2+0.02 | 24 | 0/38/10 | 39.58% | 34.38% | 25.42 | 0/0 |
| portable-new-* | 0.8.1 compact | 2+0.02 | 24 | 2/34/12 | 39.58% | 33.33% | 25.42 | 0/0 |
| portable-final-* | 0.8.1 standard | 2+0.02 | 24 | 1/34/13 | 37.50% | 31.25% | 27.50 | 0/0 |

[Verification](../results/v801/qa/records.log) checked all 724 timed games,
including self-play. There were five time forfeits across both sides,
no illegal moves, no crashes and no ply-cap draws. PGN import, notation,
re-export and roster checks passed for the 724 records. An eight-game
forced-mate fixture tested the confirmation runner with the actual engines
and a restart within a pair. It contributes zero competitive games.

The [analysis](../results/v801/summarize.py) resamples intact opening
pairs 20,000 times with seed 80115 and uses the 1,000th smallest mean.
These descriptive bounds ignore possible family dependence. The asterisk
marks a degenerate bootstrap. Both pair scores were exactly 0.5, so all
resamples are identical. The conservative two-sided 95% KL interval for
two independent pairs is 0.63–99.37%. It illustrates the limited precision.

[Opening-level results](../results/v801/paired.csv) show 14 improved, 12
equal and six worse native pair scores. The difference is +8.59 points
per 100 games, paired lower bound +1.56, one-sided exact sign-flip
p=0.04485. This misses the planned 0.05/3 threshold and lacks replication.
All 64 games diverged before the first forced reply or had no such reply.
The standard portable comparison went the other way, −2.08 points per
100 games (six improved, 11 equal, seven worse, p=0.76990). Neither
portable layout established a strength gain. These were different
opening sets from the native sample.
Timing and CPU placement can change the tree before a draw boundary.
In the simultaneous old run Stockfish lost one game on time. All forfeits
count, even when the last evaluation was close to equal.

## What lost points

The [phase and clock counts](../results/v801/decisions.txt) define early
as plies 1–30, middle as 31–80 and late as 81 onward. Low time means at most
a quarter of the initial clock. The native release scored 7/21/4 as White
and 0/25/7 as Black. Even converting all eleven losses to draws would give
35.5/64 (55.47%). The 46 draws account for 23 of 34 points left on the
table. Even perfect defense would still require conversion of draws.

- The initial sample lost five games as Black. The first flagged decision
  in each came before low time. In the release sample, ten losses finished
  with a low clock, yet six of the seven flagged Black decisions occurred
  with over 500 ms left. Two came early, four in the middle. One White loss
  had no verified alternative and game 16 ended on time. Of the 46 draws,
  43 finished late and 17 had low time at the last Cerebrum search.
- [Base scans](../results/v801/base-turns.csv) used 4,500/100,000 nodes,
  [release scans](../results/v801/release-turns.csv) 3,500/80,000. These
  identify candidates among sampled decisions. The earliest true error
  can precede the scan. [Base](../results/v801/revisit.jsonl) and
  [release replays](../results/v801/release-replay.jsonl) force both choices
  at 350,000 nodes with Stockfish 19. Scores below are the last unbounded
  centipawn values from the original mover's perspective. Each record gives
  FEN, time, PV and a second comparison with the original history, fresh
  engines, identical time charged for either choice and 12 more timed plies.
  Clocks are accurate to about a millisecond. No tablebase proof is inferred.
- Base 3, Black had 1,716 ms. After 15...dxe4 the evaluation was −138
  versus −61 for 15...Rb8. In base 44, the shallow suggestion 19...Qd7
  reversed at greater depth (−95 versus −30 for the played 19...Qc8).
  In the win in base 37, Stockfish's 27.Nxc5 allowed ...Be8 (−303 versus
  −37 for 27.Rg3). In release 34, 38...Ra2 let the d-pawn through.
- Release 33, 14...Na6 versus 14...Nc4, −107 versus −18 with 1,199 ms
  left. In release 2, 60...Be4 scored −282 versus 0 for 60...Rxb3
  after only 706 nodes in 22 ms with 284 ms left. Release 9 saw just
  115 nodes at depth four, 58.Re5 scored −262 versus −43 for 58.Kg1.
  The records support short searches and tactical misses. They cannot
  separate scheduling delays, pruning and evaluation error by themselves.
- [Draw flags](../results/v801/decisions.py) compare the lower of two
  adjacent favorable evaluations with the reply, in Cerebrum's perspective.
  The three native release flags were White moves with plenty of time.
  In base 31 the flagged 30...Rxd4 actually scored +50 versus −4 for
  30...Qa5 on review. In the draw in trial-baseline-3 game 6, the first
  large gap in the [reviewed segment](../results/v801/dev/draw-scan.csv)
  was 36.Rxe6. With 388 ms left White spent 9 ms. The
  [500,000-node replays](../results/v801/conversion.jsonl) rated it +223
  versus +368 for 36.bxc4. Both still looked good. A forced win and the
  exact point of its loss remain unresolved.

## Search experiments and next test

We prioritized repeated fail-low searches in the previous ledger, then
late clock pressure and quiet defense. [Root traces](../results/v801/dev/root_trace.csv)
recreated the earlier searches using the recorded node counts. Three to six
prior decisions changed per replay and only four of seven target choices
matched. Alternatives were visited in the reconstruction. Some were reduced
and others received full depth. In particular 15...Rb8 was searched at full
depth in a final iteration. The traces cannot establish which alternatives
were skipped in the original timed search.

A changed the retry order by promoting the strongest competing scout bound
to second place after a fail-low. B capped soft time spikes with few increments
left. C removed one ply of root reduction on quiet moves when slightly worse.
The [summary](../results/v801/summary.txt) gives matched deltas and tests.
At 4,000 nodes A scored 25/47/24 and C 25/46/25 against 0.8.0. B and AB
scored 11/28/9 and 9/33/6 at 1+0.01 in self-play. All four trailed 0.8.0 in
direct games. The native release scored 9/47/8 against 0.8.0 in `duel`
at 2+0.02 including an opponent timeout, 50.78%, lower bound 46.09%.

**Next experiment.** Record root move depth, bound and effort directly
during timed games, including the last incomplete iteration. In a fresh
development set, verify one competing move only when the incumbent loses
its advantage and the alternative has only a reduced bound. Measure missed
conversions, missed defenses and cost in depth separately. Start with the
tactical positions above as diagnostics. Require independent, matched timed
gains against the full opponent before promotion. Avoid blanket changes to
quiet reductions or time reserves.

## Release checks

A depth-one search after the following history gave +759 cp in 0.8.0
and zero in 0.8.1. Black can repeat on the next move.

```text
position fen 7k/8/8/8/Q7/8/8/1KR5 w - - 0 1 moves a4a5 h8g8 a5a4 g8h8 a4a5 h8g8
go depth 1 searchmoves a5a4
```

The quiescence search now checks legal replies before relying on static
evaluation when the next move can complete a historical repetition or
the clock reaches 99. Clock-specific TT keys from 90 onward separate a
cached draw from a winning line. In [512 synthetic cases](../results/v801/draw_horizon.csv)
nonzero draw scores fell from 193 to zero at the 50-move boundary and
209 to zero on repetition. These deliberately targeted positions say
nothing about real-game frequency. [Search tests](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/tests/search.py)
also cover the forced 94/98 clock example, mate precedence, zeroing moves,
the second occurrence and mirrors. The new branch can expand more nodes.

- [Final portable legality](../results/v801/qa/final-legal.log) and
  [NNUE](../results/v801/qa/final-nnue.log) matched 1,072 independent
  divide checks and 2,914 static evaluations. Native results are in
  `qa/legal.log` and `qa/nnue.log`. Incremental updates matched full refresh
  in 100,003 feature checks and 13,920 accumulator comparisons.
  The isolated [ASan and UBSan run](../results/v801/qa/sanitizers.log)
  used `make asan`, leak checks off, abort on first error. It covered
  search, protocol, check, board, state, UCI limits and the draw differential.
  No TSan or real tablebase campaign ran.
- Kifu Chess retained zero of three plies for the single-line header and
  moves fixture in 0.8.0. The new parser keeps all three and rejects a
  truncated brace comment. An [offscreen board run](../results/v801/qa/final-games.log)
  played both colors to completion and replayed exported PGNs through
  python-chess and the independent Stockfish board display, including Japanese
  names, castling from a Black FEN and disambiguated SAN. These per-move GUI
  games are outside the match samples. Game clocks and increments are tested
  through UCI. The graphical board uses a fixed budget per move.
- The [Debian 13.8 amd64 checks](../results/v801/qa/trixie.log) used a
  disposable stable-slim filesystem with GCC 14.2.0-19, libc6
  2.41-12+deb13u6 and dpkg 1.22.22. Both [packages](../results/v801/qa/packages.sha256)
  used the same portable executable. The separate board build matched.
  The original filesystem-dependent size calculation produced identical
  payloads with different control metadata on two hosts. Both builders
  now use the same per-file KiB calculation and the installation test
  checks it independently against each archive.
  The test covered installation, ownership, both switches, upgrade from
  0.8.0, purge and profile and game retention. APT warned about the
  unmapped adm group on its own log in the rootless environment.
  Local release checks covered tag syntax and mismatches, damaged weights,
  actionlint and ShellCheck. Hosted Actions and release publication remain
  outstanding.

## Performance

Debian 13.7 guest, AMD EPYC 9V74, nine visible vCPUs, GCC 14.2.0, Python
with bundled chess 2.0.0. Portable uses `make`, native uses `make native`
with `-march=native -flto`. The three-way [final comparison](../results/v801/final-speed.csv)
ran on CPU 8 with warmed processes, fresh 16 MiB TT per position, rotating
order, 12 positions × six repetitions at 100,000 nodes. Moves, depths
and node counts matched in every triple. Median paired ratios use each
position and repetition, independently of the marginal medians.

| Portable engine | Wall NPS | Wall ms | Depth | Paired NPS vs old | Fresh ready ms | Peak RSS KiB |
|---|---:|---:|---:|---:|---:|---:|
| B, 0.8.0 | 524,007 | 190.84 | 15 | 1.000 | 58.01 | 237,996 |
| A, 0.8.1 standard | 520,912 | 191.98 | 15 | 0.998 | 57.51 | 238,034 |
| C, 0.8.1 compact | 493,490 | 202.64 | 15 | 0.955 | 54.12 | 152,780 |

[Startup and RSS](../results/v801/final-resources.csv) use four fresh
processes each, alternating order with a 400 ms search for peak RSS.
The filesystem cache was left warm. In those files and the portable match
JSON, `./cerebrum` was the compact prototype and `../final/cerebrum` the
standard binary. `make compact` reproduced the prototype byte for byte.
The first `portable.csv` and `layout-repeat.csv` put compact in A and
0.8.0 in B. C in the repeat was 0.8.0 with only `EXTRA=-DSFNET_SHARED`.
The compact ratios were 0.928 and 0.951. The isolated layout ratio was
0.905. The last standard comparison had interquartile range 0.919–1.086.
A portable memory saving of about 83 MiB remains opt-in.

[Native](../results/v801/native.csv) paired wall NPS was 0.993 of 0.8.0
(IQR 0.847–1.246), all 48 move/depth comparisons identical at 90,000 nodes.
At 220 ms on eight positions repeated three times with 256 MiB hash,
0.8.1 native produced 420k, 865k and 1,861k median wall NPS with one,
two and four workers (`threads-*.csv`). This measures throughput only.
[Depth-eight bench](../results/v801/bench.csv) changed from 147,163 to
147,150 nodes with the same 51 bestmove lines, median 262 to 325 ms over
three standard runs. The first six rows include heavily contended compact
measurements. Five native micro runs per version show median legal generation
93.35 to 92.49 ns, make/undo 42.15 to 41.12 ns and SFNet evaluation 2,641
to 1,960 ns. VM load varied considerably. No general speedup is established.

## Reproduce

Use [the official opponent](confirmation.md), Linux x86-64 universal
SHA-256 `0f83d24cc46d2c66c60f16001af5444873bc112b7d028594513426894c12da19`
from archive `9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f`.
Both engines used the verified [network](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/network.sha256), one thread,
256 MiB TT, MultiPV 1, skill 20, no limiting, pondering, books or tablebases.
The driver checked UCI options, sent settings, waited for readiness and
reset state each game. Processes shared the host RAM pool. There was no
per-engine hard limit or physical isolation guarantee. The first base,
duel-b and duel-ab runs used two-CPU masks without individual affinity,
and duel used two boards across CPUs 0–3. Later direct runs pinned each
process. Block JSON contains options, opening and executable digests,
seeds and counts. [Timing](../results/v801/timing.csv) includes startup.

From the updated Git tree with the reference commit available, use a
new worktree and unused output prefix. The [block runner](../results/v801/repeat.sh)
reads the original settings for any ID, including the numbered v3 blocks.
Set SF to the verified executable. Match the recorded CPU IDs on this host.

```sh
export PYTHONPATH="$PWD/gui"
SF=/path/to/stockfish-linux-x86-64-universal
D=results/v801
git worktree add --detach ../reference ba91cd1c39eabc228b8aeec756c704b9b3fb9107
sh scripts/network.sh
cp nn-1a298aa575a0.nnue ../reference/
make -j4 native
make -C ../reference -j4 native
bash "$D/repeat.sh" release ./cerebrum-native "$SF" /tmp/v801-direct
git -C ../reference apply "$PWD/$D/dev/A.patch"
make -C ../reference -j4 native
bash "$D/repeat.sh" trial-A-0 ../reference/cerebrum-native "$SF" /tmp/v801-A0
python3 tools/postmortem.py "$SF" "$D/release.pgn" --jobs 2 --scan 3500 --verify 80000
python3 tools/revisit.py "$D/release.pgn" ./cerebrum-native "$SF" 2:120:b2b3 33:28:d6c4
python3 tools/check_matches.py "$D" --clocks
python3 "$D/summarize.py"
python3 "$D/decisions.py"
```

For B, C and the trace start with separate untouched reference trees.
Use both A and B for AB. For each v3 arm repeat blocks 0 through 3.
For A or C use `python3 tools/screen.py CANDIDATE REFERENCE --seed 80112 --nodes 4000 --suite v2 --pairs 48 --jobs 1`.
For the trace apply `dev/trace.patch`, rebuild native, then run
`PYTHONPATH=gui:tools python3 results/v801/dev/root_trace.py TRACE_BINARY`.
For speed use `python3 tools/compare.py ./cerebrum ../reference/cerebrum --third ./cerebrum-compact --positions 12 --nodes 100000 --repeats 6 --perft 5 --cpu`
after building all three portable binaries. The [long match procedure](confirmation.md)
uses a separate frozen journal and fresh external samples.
