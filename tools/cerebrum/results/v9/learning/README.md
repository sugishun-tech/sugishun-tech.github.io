# L1 measurements

See the [plan](plan.md), [implementation and reproduction instructions](../../../docs/learning.md)
and [machine-readable manifest](report.json). The teacher and player both
used the hand-set evaluator at the source hashes in the manifest. The only
training input was the freshly compiled generator's standard output. The
[recorded trace](samples.tsv) preserves all trajectories for review. The
trainer does not read it.

Two complete invocations of `python3 learning/train.py` with distinct new
output directories on an amd64 environment reporting AMD EPYC 9V74, g++
14.2.0 and Python 3.12.16 produced byte-identical traces, distinct-position
lists, exported headers, evaluator translation units and reports. Generation
took 4.138 and 3.006 s, fitting took 2.119 and 2.324 s, and total wall times
including builds and checks were 24.423 and 23.151 s. CPU affinity and
concurrent load were uncontrolled. These measurements give reproduction
costs only.

| Quantity | Result |
| --- | ---: |
| Seeded trajectories | 48 |
| Mate / repetition / truncated | 27 / 5 / 16 |
| Player / teacher nodes | 1,443,759 / 1,923,277 |
| Eligible samples | 423 |
| Distinct sample identities | 419 |
| Rows excluded as repeats | 8 |
| Training games / rows | 38 / 329 |
| Validation games / rows | 10 / 86 |
| Changed integer coefficients | 56 of 64 |
| Score discrepancies per evaluator | 0 of 423 |
| Child FEN checks per evaluator | 13,340 |
| Extra special-move checks per evaluator | 7 |

| Error against own search, centipawns | Initial | L1 |
| --- | ---: | ---: |
| Training mean absolute | 61.81 | 58.96 |
| Training root mean square | 129.50 | 124.85 |
| Validation mean absolute | 75.40 | 76.56 |
| Validation root mean square | 166.30 | 162.95 |

Validation mean absolute error rose by 1.16 centipawns despite the drop in
root mean square error. The prediction of lower validation absolute error
failed. With only ten held-out games and 396 of 423 estimates at completed
depths two or three, this experiment establishes pipeline functionality
only. Keep the initial evaluator under the learning protocol. Competitive
strength decisions belong to the separate paired matches. A future test
could use more games, deeper targets and a smaller set of free coefficients
to reduce the ratio of parameters to independent observations.

## Trace format

The first TSV row starts with `W` and lists the 32 pairs of hand-set
coefficients in declaration order. An `S` row contains game ID, ply, the
position identity, full FEN, completed teacher depth, mover-relative
target and initial static score, phase, then the 32 white-minus-black
feature values. A `G` row closes a game with its ID, stopping reason,
actual player nodes, actual teacher nodes and space-separated UCI moves
from the normal starting position.

[Position hashes](positions.sha256) are sorted lowercase SHA-256 values,
one per distinct sampled identity, including repeats once. Hash the first
four FEN fields encoded in ASCII, separated by one space without a final
newline. Substitute `-` for the en passant target if no legal capture
exists. Match generators can exclude these identities without sending
external openings or competitor traces to the trainer.

## Additional local checks

Reflecting ranks, exchanging colors and side to move, swapping castling
rights and reflecting en passant targets preserved the side-relative score
and legal move count in all 423 rows for each evaluator. An extra build of
the baseline checker with AddressSanitizer and UndefinedBehaviorSanitizer
returned the same scores and move counts as the optimized checker. The
sandbox failed during LeakSanitizer initialization on the first attempt.
Leak detection was disabled on the successful rerun and remains unverified.

```sh
set -eu
tmp="$(mktemp -d)"
g++ -std=c++20 -g -O1 -no-pie -fno-omit-frame-pointer \
    -fsanitize=address,undefined -fno-sanitize-recover=all -Iengine \
    learning/check.cpp engine/eval.cpp engine/board.cpp -o "$tmp/check"
awk -F '\t' '$1=="S" {print $5}' results/v9/learning/samples.tsv |
    ASAN_OPTIONS=detect_leaks=0 "$tmp/check" > "$tmp/scores"
```
