# Replaying the 0.9.0 minute pair

Both games ended in checkmate against Cerebrum, White at ply 94 and
Black at ply 91. No wins or draws were available for conversion review.
The replay recovered all 29 prior decisions and the two marked choices.
**Neither marked search left a partial iteration in the original game.**
The node count at the end of each completed depth exactly matches
the game's final node count. With four times that work neither warm
search finished another depth.

| Side, ply | Clock W/B ms | Game move | Depth | Nodes | Elapsed ms | Static cp | Own score now → next turn |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| White 57 | 33,845 / 24,838 | 29.Nxd4 | 8 | 1,484,686 | 1,103 | −54 | −52 → −154 |
| Black 24 | 49,599 / 51,210 | 12...Ne7 | 7 | 1,891,917 | 2,217 | +62 | 0 → −100 |

## White

At depth eight the hash move `f3d4` led, while `e1d2` came 13th of 27.
One depth later the first branch alone took the cumulative count to
3,891,905 and scored −150 cp. The replay stopped in the twelfth branch
before trying `e1d2` at this depth. Excluding the played move yielded
29.Qd2. In equal-depth isolated searches the ranking reversed.

| Depth | 29.Nxd4 | 29.Qd2 | Difference for Qd2 |
| ---: | ---: | ---: | ---: |
| 8 | −52 | −128 | −76 |
| 9 | −150 | −117 | +33 |
| 10, [exploratory follow-up](white10.json) | −172 | −112 | +60 |

The follow-up repeated the PVs, scores and node counts through depth
nine. At depth ten the independent line switched from 29...Qb6 to
29...Rc4 30.Qf1 Rxa4 31.Rxa4 Bxf1 32.Kxf1 Qh1+ 33.Kf2 Qxh2+ 34.Kf3.
The competing line began 29.Qd2 Rc3 30.Ne1 Re3 31.Rc5 Qe4. These lines
cost 14,488,737 and 15,805,857 nodes respectively. Even the preferred
alternative remained more than a pawn below equality by this evaluator.

## Black

At depth seven the hash move `c6e7` came first and `h7h6` fourth.
The latter led at depths two through four. At depth eight the replay
stopped in branch 22 of 38. Separate searches still favored 12...Ne7
over 12...h6 at depths seven (0 versus −15) and eight (−7 versus −18).
At depth eight the independent line after 12...Ne7 continued
13.Nxd7 Qxd7 14.Ne5 Bxe5 15.fxe5 Ne8 16.Bf4. The later score fall
does not show that this choice caused the loss.

## What to test next

The primary replay used 95,371,854 nodes and 167.71 child CPU seconds
including compilation. The two fourfold warm searches made 1,528,252
and 1,246,237 cutoffs, with 93,630 and 77,683 table hits and no reductions.
Both examples show high cost per extra depth. Only White showed a
repeatable change in move preference at greater depth. Neither example
establishes a recoverable point. On fresh independent positions, test
whether prioritizing quiet forcing replies after a large score change
improves the share of completed next iterations and the agreement with
deeper searches under a fixed clock. Check for lost defensive resources.

## Decision rule recorded before inspecting this pair

Look at the first of the following changes between consecutive **own**
searches after the opening. Select the earlier decision if its score
drops at least 75 cp on the next turn, crosses from above −100 cp to
−100 cp or less, or turns into a losing mate announcement. Back up to
the most recent root with two legal choices in case of a forced move.
If there is no trigger, use the largest own centipawn decline. The
thresholds flag a possible pawn loss or comparable positional change.
The first trigger could follow earlier errors. Use both colors. No game
or part of this diagnostic may be used to train or fit a parameter.

We predicted that incomplete iterations would conceal an alternative whose score
holds up in isolated searches at greater depth. A failure mode is a
shift in root ordering or an unstable evaluation that changes sign at
the next depth. Recover the baseline hash and history state by replaying
each earlier own search to its recorded visited-node limit. Compare
the played move to the deepest distinct choice from a fourfold budget
at that root. If there is no such choice, search excluding the played
move for the same budget. Then constrain each of the two moves in
separate cold searches, each with four times the recorded node budget.
Compare the last two depths completed by both. Never rank alternatives
by the opponent's evaluation or continuation.

## Reproduction and scope

Use the verified independent checkout and the original native compiler
and CPU target. The diagnostic builds only in a temporary directory.

```sh
git worktree add --detach ../base090 e62957ffad5c98cc28d0feced4eea7fa7723a0b9
taskset -c 7 python3 -B tools/replay901.py ../base090 /tmp/replay901.jsonl
```

The [tool](../../../tools/replay901.py) verifies the source ledger, native
executable, [PGN](../minute/base.pgn) and [CSV](../minute/base.csv) against
the [manifest](../minute/base.json). It compiles one additional copy with
root logging. Neither the logging code nor the diagnostic positions are
part of the playing program. The opponent's past moves only establish
the historical board. All evaluations and continuations come from
independent Cerebrum searches. Each process uses one worker and a 256 MiB
hash. The original 60+0.6 game clocks appear in milliseconds before
the decision, together with the rounded elapsed time. Node limits replace
clocks on replay to avoid scheduler-dependent stopping.

Read [one record per game](replay.jsonl). `prefix` contains each verified
prior search after the supplied opening. The first root in a game starts
with a new-game reset. Only the side being diagnosed searches between
that reset and the decision. Search memory persists across those moves.
The tool verifies the recorded best move, completed depth and score
at every preceding node cap and at the original budget within `deeper`.
The original match did not log the internal state, so agreement does
not independently prove bitwise equality of every hash slot.

In `deeper.order`, each row gives depth, move in search order, priority,
cumulative visited nodes, alpha-beta cutoffs, table hits returning a score,
elapsed replay milliseconds and branch result. A result marked `<=` is
an upper bound. A result marked `=` raised alpha. Internal mate scores
are encoded relative to 30,000. Ordering scores of 1,000,000 indicate a
table suggestion, about 50,000 a tactical move, 40,000 a killer move,
and smaller nonnegative values history credits. Quiescence excludes
ordinary quiet moves outside check except when testing draw claims.
Cutoffs here count beta cutoffs after searching a child, excluding
stand-pat exits and table hits. `reduced` counts late reductions.

The isolated `actual` and `alternative` searches use the unmodified
binary and clear the table separately. Their last UCI report repeats
the last completed PV with the final node count, including interrupted
work. Use the first occurrence of each depth for completed iterations.
A positive centipawn score favors Cerebrum at the root. A line may be
truncated at a cached result. Replays measure the engine's judgments
and cannot establish the objective value of either move.

## Follow-up for an unstable comparison

After seeing the White ranking reverse between depths eight and nine,
reserve one more cold comparison at depth ten, capped at sixteen times
the original node count per move. Keep both outcomes regardless of
whether the ranking changes again. This is a post hoc diagnostic.

```sh
make -C ../base090 native
PYTHONPATH=tools taskset -c 7 python3 -B - <<'PY'
import json
import subprocess
from pathlib import Path
from diagnose import request, replay, sha

case = json.loads(Path("results/v901/diagnosis/replay.jsonl").read_text().splitlines()[0])
engine = Path("../base090/cerebrum-native")
assert case["side"] == "White" and sha(engine) == case["sha256_a"]
with subprocess.Popen([engine], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
    request(p, "uci", "uciok")
    request(p, "setoption name Hash value 256\nisready", "readyok")
    results = {k: replay(p, case["history"].split(), 10, 16 * case["root"]["nodes"], case[k]["move"])
               for k in ("actual", "alternative")}
    print("quit", file=p.stdin, flush=True)
Path("/tmp/white10.json").write_text(json.dumps(results, indent=2) + "\n")
PY
```

## 0.9.1 follow-up on the same minute opening

From the unmodified release source, with a new output path, run the
following command. This uses the same marker and alternative rules as
the original experiment. The [two new traces](release.jsonl) include
the clock inputs and complete move histories for the selected roots.

```sh
taskset -c 7 python3 -B tools/replay901.py --release . /tmp/release901.jsonl
```

The replay verified 16 earlier White and 21 earlier Black choices plus both
marked moves. Rebuilding and replaying took 133.50 child CPU seconds.
In each game depth six was the last complete iteration. The search then
spent almost its entire budget in an incomplete depth seven. The
unmodified isolates and instrumented traces used the release evaluator.
The rows below give scores from the side to move, in centipawns.

| Root | W/B ms | Original nodes / ms | Static | Original → next turn | First move / alternative at d6 | d7 | d8 |
|---|---|---|---:|---:|---|---|---|
| White 43 | 36938 / 30611 | 1924736 / 1794 | +38 | +6 → −191 | 22.Nxc4 +6 / 22.Nc1 −124 | −166 / −125 | −169 / −125 |
| Black 54 | 31081 / 32306 | 2112576 / 1638 | +23 | +2 → −159 | 27...Rd7 +2 / 27...h6 −6 | −41 / −52 | −116 / −44 |

White reached depth six at 658 cumulative nodes with retained search
state. At depth seven the first move, Nxc4, fell to −166 at node 494481.
The original limit fell **inside the seventeenth branch**, Nc1. The
larger replay finished that branch at node 1972419, 47683 nodes beyond
the original limit. It completed the iteration at 2515227 with Nc1
at −125. Cold depth eight continued to prefer Nc1. The fourfold search
made 1212765 cutoffs, 71928 table hits and no reductions.

Black completed depth six at 592 cumulative nodes. At depth seven the
first move, Rd7, fell to −41. The fourth branch, h6, failed to improve
the bound. The original limit fell in branch 29 of 35. Depth seven
completed at 2323423 nodes with Rd7 still first. Only at depth eight
did h6 lead in the isolated tests. The fourfold search made 1644644
cutoffs, 94442 table hits and no reductions. Both fourfold searches
exhausted their budgets before finishing depth eight.

Node counts identify the work on this replay. They do not indicate what
a longer clock would have bought on a busy VM. The next experiment should
distinguish explicitly refuted principal moves from ordinary unfinished
branches and test a bounded extra allowance on new independent positions.
Both alternatives still evaluated below equality. Neither establishes
that a draw was available.
