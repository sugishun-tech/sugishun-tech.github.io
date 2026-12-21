# 0.9.1 development protocol, 2026-12-20

Base e62957ffad5c98cc28d0feced4eea7fa7723a0b9, 0.9.0 native.
Allow about 30 minutes wall, up to 4.5 logical CPU hours on nine vCPUs,
including 10 minutes for release checks, with work in parallel. CPU IDs
do not establish isolated physical cores. Full confirmation would require
roughly 1,173 reserved core-hours. Do not open a confirmation sample here.

Use the full official Stockfish 19 universal executable, one worker each,
256 MiB hash both, default embedded network, both with the same 2 GiB
virtual address limit, no books or tablebases. First play one 60+0.6
development pair with the baseline, v2 seed 901321, cores 0 and 1.
Repeat for the shipping native build with assignments reversed. Never pool.
Check all records and replay the two baseline losses or other outcomes with
independent searches. Keep even forfeits. Interrupted infrastructure jobs
retain all records and can only restart as separately labeled runs.

## Screens

The prior pilot had four reversals at deeper search. Try to buy depth
without sacrificing tactics. Measure a semantics-preserving quiescence
fast path separately. Require identical moves, PV signatures, scores and
node counts across both fixtures, both builds and cache states, plus rules,
differential, terminal and interrupt tests. Accept a median cold wall-time
gain over both fixtures in both builds. Reject if inconsistent or slower.
Use three cycles per executable on CPU 2 with tools/measure.py, depth 7,
16 MiB, unchanged compiler options. Verify any accepted optimization by
a direct timed pair. Corrections and equivalent optimizations carry no
playing strength claim.

Test the following alternatives on native HEAD in isolation and together.

- A. Retry reduced late quiet moves, protecting forcing checks and evasions.
  Expect more completed plies but possible missed quiet defensive resources.
- B. Reorder defended expensive captures and immediate replies. Expect
  fewer wasted branches, at the risk of delaying sound sacrifices.
- AB. Both changes. A bad ordering can amplify a reduction error.
- L. Independent L2 refit diagnostic if available. Better numerical fit
  may harm decisions. Keep it experimental regardless of score.

Interleave HEAD, A, B, AB against Stockfish on eight v4 development pairs
drawn without replacement with Python random seed 901322. Rotate order and
CPU IDs 3/4 by pair. Use 1+0.01, seed 901322 + pair index for color,
two games per opening, fresh processes. Separately run each variant
against HEAD at 1+0.01, 16 MiB each, v3 seed 901323, 24 pairs,
cores 5/6 or 0/1 when available. L only gets the self diagnostic.
Hold samples fixed. Sign tests on non-tied pair differences from HEAD on
the same openings and on self pair differences from 50%. To promote,
require positive mean differences and one-sided p <= 0.05/4 on BOTH
endpoints, no candidate faults and a second passing run on unused pairs
(v4 and v3 complements, seeds incremented by 500). No statistical pooling
across builds. Report fault counts, even on losses, and keep negatives.
If the external screen is at the floor, test for reproducible self gains
separately using a second 24-pair nonoverlapping sample for any self pass.
Retain such changes as opt-in only. Test release independently.

## Additional checks committed after the base minute pair

The baseline lost both 60+0.6 games. With the fast path passing the
initial profile and 0.9.1 frozen (native SHA-256
1a8dae845e0628821c528127a6bffe391c48eacb422b1b009b7bb00609856d65),
run one additional development pair at 600+6, v2 seed 901324,
fresh processes in parallel on logical CPUs 3/4 and 2/8. The hypothesis
is that more time per move permits deeper completed iterations. The
opponent gets the same resources and may gain even more. No early stop,
pooling or promotion. Keep all results. Allow another 15 minutes of wall
time if required to finish both games. Compare nodes, completed depths,
outcomes and forfeits with the shorter clock, acknowledging different
openings. Repeat the same profile on the combined release before this
long test. For the fast path also compare 256 seeded reachable positions
against HEAD at 12000 nodes (seed 901325) with the same hash and history.

## Resolving measurement noise

Three-cycle profiles were run sequentially. The fast path won in isolation,
but the combined release was slower under concurrent package builds.
Separate scheduling variability from computational cost using 12 cycles
on CPU 7, alternating the order of HEAD and release per fixture and
architecture. Use fresh processes and immediate warm repeats. Measure
child CPU time and wall time per search. Require matching signatures and
a lower median cold paired wall-time ratio and CPU-time ratio for each
architecture and fixture. If this fails, do not infer a stable speed gain
and investigate before shipping. Keep all three initial profiles.

## Second screen after the initial 0/16 direct scores

Both early replay positions exhausted fourfold node budgets without
finishing the next iteration. Try a structurally different search
shortcut. Hypothesis C tests a virtual pass in a material-rich position
at a narrow-window node that already evaluates above beta. A cheap
refutation can spare a wide tree. The risk is a false cutoff when making
any move weakens the position. AC combines this with the A reductions.
No opponent positions, continuations or evaluations enter either design.

Use 0.9.0 native HEAD again. Draw eight more v4 pairs uniformly from
the remainder with seed 901422, interleave HEAD, A, C and AC in rotating
order, 1+0.01, 256 MiB, CPUs 0/1 after the minute match. Also test C
and AC against HEAD on 32 new v3 pairs, seed 901423, 16 MiB, 1+0.01
on 5/6. Same rules and sign threshold as before, diagnostic only for the
next release because 0.9.1 is frozen. If a variant passes the self
threshold, replicate it on another unused 32 v3 pairs with seed 901923.
Run one fixed 24-pair release versus HEAD sample (v3 seed 901323,
1+0.01, 16 MiB) as a clock and speed diagnostic only. No optional stops.

## Replicating the wall-clock comparison

The release scored 31/4/13 against HEAD with an exploratory one-sided
pair sign p = 0.00317. This result could reflect short-clock scheduling.
Repeat with 24 new v3 pairs, seed 901823, excluding both initial samples
and the reserved 32-pair repeat2 sample. Exchange logical CPU assignments
(6/5). Record all faults. As a distinct direct check interleave HEAD
and the final native build at 1+0.01 over eight new v4 opening pairs
(seed 901522, exclude both earlier sets). Reverse the order on alternate
pairs, use 0/1 and 1/0 alternately. Identical hash and memory per side
as before. Require p <= 0.0125 and no candidate faults as before.
These post-screen development checks cannot justify a Stockfish claim.

## Replay the shipping build

Use the baseline diagnostic's unchanged decision rule on each of the two
0.9.1 minute games. Check the warm search against the recorded own nodes,
depth and score. Re-test with four times as many nodes and compare separate
forced searches for the played move and the candidate alternative. Test
whether the same depth instability appears. A change in preferred move
does not establish any change in outcome.

## Exploratory follow-up after AC missed the gate

AC scored 38/7/19 against 0.9.0 but missed the one-sided self threshold
(0.01330 > 0.0125) and lost every direct game. It is rejected for
promotion. Use the reserved 32 fresh v3 pairs (seed 901923) for a separate
diagnostic with both clocks doubled to 2+0.02. Does its point advantage
over 0.9.0 survive with longer searches, or were shallow decisions driving
the result? Expect more completed plies but watch for false virtual-pass
cutoffs. One pre-set run on CPUs 0/1, 16 MiB, all games retained, no pooling,
no change to the earlier rejection or the frozen candidate. A repeat
advantage warrants a later 0.9.1-specific patch and independent trial.
