# Diagnostic replay of the four pilot losses

Only the frozen independent engine searches these positions. Keep this directory and all match inputs outside training and parameter selection.

## Exploratory design

The first scan replayed each independent decision after the supplied opening and before the first own score of −400 cp or worse or a mate announcement. It retained every disagreement for a matched root comparison. For a second pass, select the decision preceding the first fall of at least 125 cp in successive own scores or the first transition into a losing mate announcement, whichever comes first. These are descriptive markers selected after inspecting the pilot. They may follow earlier errors. Expect a deeper independent search to expose at least one tactical loss. A failure mode is that the same evaluator and move ordering preserve a blind spot.

Recheck each selected position at depth 8 or 3,000,000 visited nodes. Compare the actual move with the deepest distinct root choice seen in the independent replay iterations. Search each in isolation at depth 9 or 3,000,000 nodes. Interpret at the deepest equal completed depth and inspect the preceding depth for reversals. If every iteration chooses the actual move, record that lack of an alternative.

## Inputs and method

The [game records](../pilot/direct.pgn), [game summaries](../pilot/direct.csv) and [match settings](../pilot/direct.json) cover two color-reversed opening pairs at 3 s + 30 ms. Both White games and both Black games ended in checkmate losses. There were zero timeouts, illegal moves, crashes, wins or draws. No win or missed draw conversion could be reviewed. These development games supply only histories and timing context. No opponent score, analysis or proposed move is used for evaluation. All continuations below come from the independent engine.

Use the first native pilot binary with SHA-256 `e30278ff21e7ea50592e67bd7b7be1ca7b5ba647b8c39608b6c6386a940db77b`. From the project root with this binary in `../pilot`, produce fresh outputs as follows.

```sh
taskset -c 8 python3 -B tools/diagnose.py --engine ../pilot results/v9/pilot/direct scan.jsonl
taskset -c 8 python3 -B tools/diagnose.py --engine ../pilot --focus results/v9/pilot/direct deep.jsonl
```

The tool checks executable, PGN and CSV hashes against the match manifest. The bundled chess module parses PGN. Each search uses a new-game reset, full start-position history, 256 MiB hash, one thread and one PV. The clock fields in milliseconds describe the game before the move. Replay uses depth and node ceilings, so its duration can exceed the original thinking time. Scores are from the perspective of the side playing the decision. Ply numbers include the 14 opening plies.

## Scan

[All 83 replayed decisions](replay.jsonl) used depth 6 with a 375,000-node cap. The engine completed depth 6 on 54 and depth 5 on 29. It exceeded the recorded game depth on 70. It changed its first choice on 23. Each disagreement triggered separate `searchmoves` runs for both moves to depth 7 with a 700,000-node cap each. Across these 129 searches the engine visited 44,920,182 nodes in 44.58 CPU seconds, with 9,997,286 cutoffs, 251,595 reported hits and zero reductions.

As an exploratory check, five of the 23 alternatives led by at least 50 cp at both of the deepest shared depths. The earliest per game was ply 41 (93170 White), 57 (93171 White) and 18 (93171 Black). The other two were plies 61 (93171 White) and 30 (93171 Black). No such signal appeared for 93170 Black. At 93171 Black ply 18 the isolated searches preferred `b6b2` to `e6f5` by 50 and 52 cp at depths 6 and 7. This modest difference could reflect a transient evaluation error. The scan does not establish an earliest losing move.

## First large score drops

The [focused replay](focus.jsonl) records complete histories and alternative lines. The comparison uses the last depth completed by both isolated searches. Match nodes refer to the last reported iteration. They exclude any unreported work in a subsequent interrupted iteration.

| Pair, cerebrum side, ply | W/B ms | Game depth, nodes, elapsed ms | Game cp | Played / alternative | Equal depth | Played / alternative score |
| --- | --- | --- | --- | --- | --- | --- |
| 93170 Black 52 | 1283 / 1869 | 5, 61,993, 54 | −47 | a8d8 / e6e5 | 8 | −329 / −255 |
| 93170 White 41 | 2065 / 2324 | 4, 3,451, 97 | +29 | e3e4 / h1c1 | 8 | −146 / −99 |
| 93171 White 57 | 1811 / 1204 | 1, 98, 106 | −4 | a2a4 / b2d2 | 8 | −268 / −146 |
| 93171 Black 46 | 2055 / 1835 | 4, 37,391, 57 | +158 | h8c8 / b6c8 | 6 | mate against in 3 / −137 |

The game choice remained the top move at the recorded depth in each unrestricted replay. All four choices changed later. The first three alternatives also led at depth 7 by 36, 111 and 95 cp respectively. The last case reversed between depth 5 (+156 versus −30) and 6. Its unrestricted root choice progressed from `a2c2` at depths 1–3 to `h8c8` at 4–5 and `b6c8` at 6–8. After forcing the game move, the engine found `h8c8 e1e7 f6e7 d6g6 g7h8 g5f7` in 190,776 nodes and 172 ms. It reported 41,352 cutoffs, 786 hits and zero reductions in that search. The alternative fell to −361 cp by depth 8. Avoiding that immediate line does not establish a draw.

A fresh process repeated the four focused replays in 34.34 CPU seconds. All fields except timing matched exactly, including every reported PV and node count. The first focused searches visited 32,808,238 nodes in 31.01 CPU seconds with 6,204,064 cutoffs, 361,855 hits and zero reductions. Each trace records the static evaluation, PV order across iterations, depth, selective depth, cumulative iteration nodes, timing and final counters. The interface does not expose every internal move order or individual pruning reason. The match did not record incomplete-iteration work. These replays cannot reconstruct exact warm-table or scheduling effects.

## Next test

The clearest failure is a shallow tactical horizon. At 93171 White ply 57 the root still selected the pawn push through depth 4. On the forced line the score fell from −40 to −218 at depth 5 following `a2a4 c5c4 d3e1 e6f4`. The other concrete case missed a mating attack at depth 5. Test ordering forcing replies earlier and tracking incomplete iterations on freshly generated positions, then compare equal-clock paired games. Record the share of searches finishing only one or two plies, the distribution of unfinished nodes and any new time forfeits. The small sample and shared evaluator leave the underlying cause and recoverable game points uncertain.
