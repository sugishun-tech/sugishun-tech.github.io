# Migration and development allocation

Declared before playing. Debian 13 amd64 VM, nine logical CPUs, about 9.7 GiB RAM.
Allow up to 0.5 wall hours × 9 vCPUs for development experiments (4.5 vCPU hours
upper budget), in addition to engineering, packaging and tests. No second
machine or guaranteed exclusive physical cores. Preserve all completed games.
There is no long-control confirmation allocation on this host.

* HEAD is the first legal timed release candidate with the handcrafted evaluator.
  Start with two pairs at 3+0.03 against full Stockfish 19, then interleave
  four matched development pairs per build using the same Stockfish, reversing
  colors. Use development pool v4, seed 93170 for the pilot, 93171 for screening.
  Use single-threaded native builds, 256 MiB each, no tablebases. Pilot and
  screening are separate. Count clock or move failures as losses. Do not
  replace them with replays. Abort a broken harness and restart under a new ID.
* Test A, a one-ply reduction of late quiet moves with a full retry on any
  improvement. Expect more depth in quiet positions, risk missing a quiet
  defense. Test B, extra depth for forcing checks near the horizon. Expect
  fewer tactical losses at the cost of less breadth. AB may trade some
  savings for better forcing lines. Measure each independently against HEAD.
  Test learned weights L for better static estimates at the risk of fitting
  shallow noise. Training uses its own positions and no opponent input.
* Self matches A/B/AB/L against HEAD, 12 distinct pairs per comparison,
  1+0.01, v3 seed 93172, 16 MiB each. Development opponent screens at
  1+0.01. Reuse processes only with a new game/reset between games.
  No optional stopping or merging across builds. If a correction invalidates
  a build, keep diagnostic data apart and rerun the affected comparisons.
  A change qualifies for replication only if both the self match and direct
  paired improvement pass a one-sided exact sign test over non-tied pairs,
  each at 0.05/4, with positive aggregate changes, no illegal moves, crashes or
  time losses. These short screens are underpowered by design. Require fresh
  replication on at least 64 development pairs in both tests for promotion.
  Keep HEAD otherwise. Correctness and safety fixes stand separately.
* Diagnosis uses only own search on test positions. Do not feed match games,
  moves, scores or positions to training. Compare portable/native three times
  on identical inputs, cold and warm. Re-run release checks on an extracted ZIP.
* Future certification is separate, 500 entirely fresh pairs per control,
  one analysis at completion per control, 20,000 or more pair bootstrap draws,
  one candidate frozen before sampling. Both required controls and the
  full threshold in the confirmation protocol apply.

## Additional clock diagnostic

After the first pilot pair, before sampling this separate opening, allocate
one color-reversed pair at 60+0.6 against SF19 on v2 seed 93173, 256 MiB
hash, logical CPUs 0 and 1. No qualification use. The v2 set is historical,
not held out. Keep both outcomes regardless of result.

## External measurement of migration cost

After the native pilot, allocate a separate four-game comparison for each
portable build. Use the published 0.8.2 engine deb as a black box and the
new portable default. Use 3+0.03, seed 93170, v4, 256 MiB, same pinned
CPUs 4 and 5 against the same SF19 opponent, running sequentially.
This is a descriptive cost measurement on two previously exposed pairs.
Exclude these games from selection, fitting and confirmation.

## Safety follow-up after screening

In self2/AB the baseline ran out of time as Black on seed 93183 with
43 ms left. The previous two black searches used 12 and 65 ms, well above
the intended budget in the latter case. A scheduler delay is possible.
Give clocks below 50 ms a synchronous emergency path and scale spending
down below 200 ms. Count worker startup against the budget and report total
visited nodes in addition to the last completed iteration. Risk: an abrupt
drop in search quality at very low time. This is an operational change.
Retest fixed samples on the final build, without pooling earlier results:

* Against screen HEAD, replay all 12 pairs at 1+0.01, v3 93172, 16 MiB.
* Against Stockfish 19, replay the two portable migration pairs at 3+0.03,
  v4 93170, and the native diagnostic pair at 60+0.6, v2 93173, 256 MiB.
* Count all faults and require zero final-build forfeits for this local
  safety check. A pass makes no strength or time-loss guarantee elsewhere.

The first safety build (directory final/) accidentally applied the emergency
cap to GUI movetime-only commands too. Neither clock-based game path used
movetime. Fix this and reject empty searchmoves without reporting a false mate.
Use a separate release/ directory for all three fixed samples on the actual
delivery build. Do not pool the two builds. No other chess changes.

## Second timing correction

The release/ timed self match failed its safety criterion on seed 93182.
Black forfeited with about 129 ms remaining after ply 183. No evidence
establishes the cause of the stall. Protect a larger scheduling reserve:
scale down the budget over the last half-second and enter the synchronous
emergency path below 150 ms. Hypothesis: a larger reserve absorbs isolated
delays. Risk: a loss of depth on fast clocks. Preserve the failed run.
Check the changed version in guard/ against screen HEAD on the same
12 pairs at 1+0.01 and the same two SF19 portable pairs at 3+0.03, plus
one SF19 native pair at 60+0.6. Use one logical CPU per engine, 16 MiB
for self games, 256 MiB for SF19, 2 GiB address-space cap. Require zero
new-version faults. No strength adoption based on these observations.
