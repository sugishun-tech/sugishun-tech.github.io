# L2 protocol, declared before generation

One logical CPU (8), at most 5 CPU minutes for training, checks and a
determinism repeat. Use 0.9.0 engine sources at
`e62957ffad5c98cc28d0feced4eea7fa7723a0b9`. Freeze the sampler, loss and
decision before looking at errors. Stop after all 160 games or report an
incomplete run. A repeat checks identity only and never adds observations.

* Predict that deeper labels and fewer adjustable terms reduce overfitting.
  Compare two fits on **the same new data**, starting with the independent
  hand-set coefficients each time. A full fit copies L1's optimization
  procedure. A restricted fit unlocks only opening and ending weights for
  rook, queen, knight and bishop reach, king location, pressure on the
  opposing king ring, space and initiative (16 scalars). These terms may
  capture systematic differences between immediate activity and activity
  after a quiet reply. Risks include tactical noise, correlated samples,
  underfitting and bias toward the teacher itself.
* Start games 0 through 159 from the rules. Use separate MT19937-64 streams
  with seeds 217001 plus game ID. Keep L1's 12 random legal plies, 500-node
  moves, sampling every fourth ply offset by game ID, 96-ply cap, separate
  16 MiB tables, draw stops and quiet-move filters. Raise teacher searches
  to 10,000 nodes, retaining completed depth at least three. The maximum
  nominal budget is 40,320,000 nodes per run. Use only the engine's own
  centipawn targets. No opponent, match opening, game result or external
  model enters the pipeline.
* Discard all copies of repeated identities. Hold out all games whose IDs
  are multiples of five. Four sweeps of integer coordinate descent, steps
  0, -1, +1, -2, +2 in tie order, movement at most the greater of one or
  one fifth of each absolute initial value rounded down. Sum Huber loss
  with transition at 64 cp and add 24 times squared displacement as in L1.
* Evaluate both fits once on held-out games. The primary prediction requires
  the restricted fit to beat both the hand-set baseline and full fit on
  sample-weighted mean absolute error. Report RMSE and game-level errors
  for context. Export only the preselected restricted variant for inference
  checks and an optional equal-clock diagnostic, regardless of the outcome.
  Do not ship either fit, use the holdout to select settings, or infer a
  strength gain from these results. Any overlap with previous sampled keys
  or development opening endpoints invalidates this diagnostic.
