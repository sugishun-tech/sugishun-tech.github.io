# Evaluation and independent training

The default evaluator consists entirely of the handwritten coefficients in
`engine/eval.cpp`. The playing program has no training step, model argument,
file loader, book or connection to the offline optimizer.

## Origin and scale

I wrote the feature definitions, geometry, coefficient estimates, sampler,
fitting code and checks for this migration, using the new board and search.
I used no prior project implementation, chess-specific third-party software,
games, model, evaluation table, paper implementation or external chess data
to design them. Historical engine names and the project's migration goals
were known. General prior knowledge of chess and mathematical methods is
unavoidable. This account and the recorded source hashes are evidence of
the workflow, not legal clean-room certification. The new code is under
GPL-3.0-only.

The design uses familiar chess concepts of material, space, activity,
king safety and passed pawns. Phase interpolation, coordinate descent and
robust regression are established methods. The robust loss is the piecewise
quadratic/linear objective described by Peter J. Huber, *Robust Estimation
of a Location Parameter* (1964). No reference implementation was used.

The exact initial numbers are estimates, not empirical claims. The following
choices explain the order of magnitude and signs in the source.

- Use 100 units for an opening pawn. In rough exchanges, a minor piece
  trades for about three pawns, a rook for five, a queen for a rook and a
  minor plus some flexibility. Give the bishop a small premium for range
  and the two bishops about a quarter to two fifths of a pawn for
  complementary square colors. As exchanges clear files, promote rook
  activity and value promotion potential more highly.
- Count minor pieces once, rooks twice and queens four times. This assigns
  each of the minor, rook and queen groups one third of the initial 24
  phase units. Cap promotions at 24. For each piece, derive centrality
  geometrically from the sum of distances to the nearer file and rank
  edges. Knights lose reach near edges. Bishops retain long diagonals.
  Give central kings a penalty in the opening and a comparable bonus in
  endings. Reward local pawn cover and penalize a bare forward file.
- Measure destinations that are free of friendly pieces and enemy pawn
  control, ignoring pins for speed. Subtract an approximate ordinary reach
  per piece so the material terms do most of the counting. A couple of
  additional minor-piece destinations should be worth about a tenth of a
  pawn. Discount undeveloped minors and early queen excursions. Favor open
  rook files and pressure along the seventh rank. Reward distinct squares
  controlled on the opposing half. For attacks near the enemy king, scale
  contacts by the number of participating pieces, capped at four, and
  double the factor with a queen. This term can overvalue speculative attacks.
- Give connected, central and supported pawns modest single-digit or
  low double-digit bonuses and isolated or rear doubled pawns similar
  penalties. A passed pawn gets a quadratic advance bonus. On the seventh
  rank in an ending this alone is 130 units. Include both kings' relative
  distances to its next square, measured in king steps. Penalize pieces
  already targeted by a pawn. Give the player to move about one eighth of
  a pawn initially, half as much in the ending.

The 32 white-minus-black features have two integer coefficients each. Compute
the two dot products, interpolate by phase with integer truncation toward zero,
apply the side-to-move sign and clamp to ±20,000. Search handles terminal
outcomes separately. Features are fully recomputed. There is no incremental
evaluation cache to invalidate.

## Reproduce L2

The [L2 plan](../results/v901/learning/plan.md) committed to a second,
disjoint experiment using the 0.9.0 independent engine as both player and
teacher, with the 0.9.1 trainer. Recreate that combination in a disposable
copy. Apply the [reverse patch](../results/v901/dev/base.patch) only to
that copy. For a new experiment using the current engine, omit the patch,
use fresh seeds and a new holdout, and keep the report separate.

Use a new output directory on each attempt. Run from the repository root
with Python 3.10+ and a C++20 g++ compiler. The example compares the trace,
inference input hashes and deterministic report before compiling the opt-in
experiment.

```sh
set -eu
root=$PWD
tmp=$(mktemp -d)
cp -R Makefile VERSION engine learning "$tmp"
cd "$tmp"
patch -p1 < "$root/results/v901/dev/base.patch"
out=$tmp/L2
python3 learning/train.py "$out"
for f in samples.tsv positions.sha256 validation.csv report.json
do
    cmp "$out/$f" "$root/results/v901/learning/$f"
done
g++ -std=c++20 -O3 -pthread '-DCB_VERSION="L2-local"' -Iengine engine/main.cpp engine/board.cpp \
    engine/search.cpp "$out/eval.cpp" -o "$out/cerebrum-L2"
cd "$root"
python3 -B learning/test_train.py
```

The example builds a local test executable. For comparative matches use
the same flags as the corresponding control. The release build uses its
own original `engine/eval.cpp`. The experiment replaces only the marked
initializer in a temporary source copy with an include of the locally
generated `fitted.hpp`. The trainer accepts no games, labels, checkpoints
or previous outputs. To resume an interrupted run, start this small
deterministic job again in a fresh directory. A source change invalidates
comparison with the original report. Use the frozen source revision for
reproduction. Any revised experiment needs its own report and holdout.

## Sampling and validation

The [protocol](../results/v901/learning/plan.md) specifies sampling,
cutoffs, split, loss and the decision rule. Each self-play game starts
at the standard initial position. Random legal prefixes use deterministic
rejection sampling. The player and labeler each keep their own search
history within that game. Labels are the engine's deeper search estimates,
in mover-relative centipawns. No result or mate score is used as a label.
The sparse schedule avoids long runs of adjacent samples. It cannot make
samples from one game independent.

The optimizer visits coefficients in declaration order, tests integer
increments 0, −1, +1, −2, +2, and keeps the first minimum. Squared
displacement penalizes movement from the starting evaluator. Integer
training uses the same quantization as inference. L2 keeps one running
dot product per row and verifies the final sums by complete recomputation.
A full 64-coefficient fit provides an ablation of the restricted 16-scalar
fit. Only the latter is exported for diagnostics. Validation estimates
error on separate games only. A smaller error need not imply more wins.

Before fitting, the verifier replays each trajectory from the initial
position. It checks each FEN against the exact ply and reconstructs legal
en passant rights separately by looking for legal diagonal pawn moves
to empty squares. This prevents a misrecorded identity from bypassing
deduplication. Remove every occurrence of a repeated key and reserve
complete games before fitting. The position ledger includes even the
discarded identities to keep confirmation separate.

The C++ verifier recomputes all sample positions and their legal children
from FEN, checks unchanged parents after discarding each child and tests
both castlings, en passant and all four promotions separately. Python
recomputes inference from the exported feature vectors using arbitrary-
precision integer arithmetic. This checks weight export, signs, rounding
and the C++ dot product. The reference shares the feature definition, so
it cannot detect every systematic chess error.

## Evidence

- [L2 results](../results/v901/learning/README.md) and
  [manifest](../results/v901/learning/report.json). Reproduction above
  includes the independent 0.9.0 engine and the revised sampler.
- [L1 results](../results/v9/learning/README.md), [protocol](../results/v9/learning/plan.md)
  and [manifest](../results/v9/learning/report.json). Reproduce L1 using
  both the engine and the trainer from tag 0.9.0 at
  `e62957ffad5c98cc28d0feced4eea7fa7723a0b9`. In that checkout run
  `python3 learning/train.py "$(mktemp -d)/L1"` as documented there.

Neither experiment establishes competitive playing strength.
