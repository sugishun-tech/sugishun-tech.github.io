# L2 independent self-play experiment

The [predeclared prediction](plan.md) failed. Restricting the fit to 16
coefficients reduced absolute error by 1.25 cp against the hand-set
evaluation, but the full fit reduced it by 3.00 cp. Keep the hand-set
evaluation in the release. Neither estimate predicts a match score.

## Results

| Centipawn error | Hand-set | Restricted | Full |
| --- | ---: | ---: | ---: |
| Training MAE, 1,109 positions | 62.84 | 61.39 | 58.97 |
| Training RMSE | 117.33 | 114.96 | 112.91 |
| Validation MAE, 271 positions | 59.96 | 58.71 | 56.96 |
| Validation RMSE | 107.34 | 105.34 | 103.08 |
| Validation MAE, equal weight per game | 64.22 | 63.15 | 61.18 |

The [game totals](validation.csv) show lower absolute error in 19 of 32
held-out games for the restricted fit and in 22 for the full fit relative
to the initial evaluator. The full fit is a numerical control. Only the
preselected restricted fit was exported for the separate timed diagnostic.
It changed 13 of the 16 unlocked weights. Neither set of weights is in the
release build. Previous [L1](../../v9/learning/README.md) results used
different games, depth filters and node budgets. The two error scales are
not directly comparable. A useful follow-up is to preregister a full fit
on new seeds and measure whether any reduction in error survives in play.

## Inputs and checks

All games started from the normal position, with no outside opening or
chess model. The two independent searches per game used the 0.9.0 hand-set
engine, with separate caches for play and deeper labels. The
[manifest](report.json) records exact sources, hashes, game splits,
termination counts and output checksums. The [trace](samples.tsv) uses
the L1 format. See [reproduction](../../../docs/learning.md).

- 160 trajectories produced 82 mates, 19 repetitions and 59 truncations.
  The player searched 4,902,616 nodes and the teacher 21,813,116 nodes.
  Of 1,430 sampled positions, 566 labels reached at least depth four.
  All 50 rows with repeated identities were excluded. The remaining rows
  cover 126 training and 32 held-out games. Two games had no usable rows.
- The native checker replayed 11,871 plies. Each evaluator passed 1,430
  parent score checks, 45,748 legal child checks and seven explicit
  special-move tests. The external rules oracle in the board separately
  confirmed legal play, sampled FENs and canonical position identities.
  No oracle data entered the generator or trainer.
- The [1,405 position hashes](positions.sha256) cover every sample identity,
  including repeats once. There were zero overlaps with the 419 L1 identities
  or the 562 supplied opening endpoints (train, test, v2, v3 and v4).
  The confirmation driver excludes both training ledgers.

## Reproduction cost

On the Debian amd64 VM, logical CPU 8 (EPYC 9V74), g++ 14.2.0 and Python
3.12.16, two complete runs produced byte-identical traces, position lists,
evaluator sources, exported headers, validation totals and reports. Wall
times including compilation were 49.250 and 63.108 seconds, of which
generation used 28.075 and 36.106 seconds, and both fits together used
0.971 and 1.207 seconds. A preliminary generator-only run used 23.289
seconds after compilation and produced the same trace. Concurrent load
varied. The repeats provide no additional independent observations.
