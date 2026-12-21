# Changelog

## 0.9.1

- Limit timed searches by both the remaining clock and any explicit
  movetime. An exhausted or missing moving-side clock now takes precedence
  over a longer movetime. Standalone movetime behavior is unchanged.
- Skip quiet move generation in quiescence when a legal pawn push proves
  mobility and an announced draw claim cannot matter. Preserve move order
  and keep the full generator for checks and possible stalemates.
  The evaluator stays model-free. No gain in playing strength is established.
- Validate the independent L2 self-play trace, features and game splits.
  Keep the refit and the selective search variants experimental.
- Verify confirmation records and exported decisions on resume. Recover
  missing exports without repeating an analysis. Keep existing confirmation
  jobs on their original 0.9.0 checkout. Development matches can run the
  two colors concurrently on separate CPU sets.
- Check every Debian package path and both upgrade orders. Upgrade either
  package in place from 0.9.0. No UCI profile or saved game changes are
  needed.

[Measurements and match evidence](docs/results-v901.md) · [Provenance](docs/origin.md)

## 0.9.0

- Replace the Cfish-derived engine and external evaluation weights with a
  new single-threaded C++20 standard-chess engine. Build and play offline.
  This is a breaking change before 1.0. Playing strength drops substantially.
- Recreate UCI profiles. Keep only Hash, Clear Hash and the single supported
  Threads and MultiPV settings. The old config, pondering, parallel search,
  Chess960, books and tablebases are retired. See [migration](docs/guide.md).
- Kifu Chess uses the bundled engine. It pauses for a saved custom path and
  avoids silently selecting an older or external program. Keep existing PGNs.
- Add native rules and black-box checks, a self-play optimizer, audited
  source inputs, independent UCI match settings and resumable confirmation.
  Fix search cancellation on EOF, missing or negative clocks, empty root
  filters and the emergency budget for short clocks. Keep normal movetime
  searches independent of that emergency limit.
- Ship the same portable engine in both Debian packages. Verify release
  inputs and rebuild the complete corresponding source before publishing.

[Evidence and remaining gap](docs/results-v9.md) · [Origin ledger](docs/origin.md)

## 0.8.2

- Fix Git exit 128 in the Debian container when the runner owns the checkout. Trust only the checked-out workspace and fail immediately if Git cannot resolve the commit.
- Keep the same search, network, board and package layout. No migration is required.

## 0.8.1

- Search legal replies when a pre-root repetition can be claimed at the quiescence horizon or the halfmove clock is 99. Preserve winning alternatives and mate precedence. Separate transposition table keys for each halfmove from 90 onward so a cached draw evaluation cannot contaminate a position with more time to mate.
- Add `make compact` for portable builds with read-only embedded NNUE matrices. This saves memory at a measured throughput cost. The regular engine and Debian packages retain the previous layout.
- Keep movetext pasted on the same line as PGN headers in Kifu Chess. Reject unterminated brace comments that previously let a truncated game inherit a result.
- Record both input clocks and per-move time, depth, nodes and UCI scores with bounds in timed development games. Add CPU pinning and a resumable two-control Stockfish 19 match with paired analysis.
- Accept only a bare numeric release tag matching the engine version. Test both Debian packages and verify the inputs before publication. No configuration migration is required.

[Experiments and limitations](docs/results-v801.md) · [Release steps](docs/distribution.md)

## 0.8.0

- Corrected false wins in KQvK, KRvK and KPK when the opponent could claim threefold repetition by the next move. Root Syzygy and `bench current` now consider game history.
- End ordinary timed searches after the first iteration for forced replies and proven mates in one. Explicit analysis limits and pondering retain their behavior.
- Included pinned en passant pawns in Polyglot keys. Fixed loss of node time on `Clear Hash`, charges for pre-hit pondering and pondering without a moving-side clock.
- Accelerated AVX-512 VBMI2 decoding and conditional bitboard counting at perft leaves.
- Made Kifu Chess history updates faster. Fixed PGN event and player retention, variation and start checks, automatic-draw controls and UCI diagnostics.
- Screened 13 search changes. Left pruning and ordering experiments as separate patches because playing-strength gains were unconfirmed.

[Games, speed, endings and reproduction](docs/results-v8.md)

## 0.7.0

- Investigated missed mates in one against Stockfish 19. Check king escapes before prioritizing a proven mate at the root, charging every evasion probe to the node budget.
- Applied rule 50 and repetition at Syzygy roots with mate precedence. Strengthened table-file validation.
- Reused verified prefixes in consecutive UCI position commands. Fixed early-stop PVs, separate node clocks, increments on abandoned ponders and Chess960 castling notation after mode changes.
- Added the low-memory `make shared` option alongside `make native`.
- Sped up Kifu Chess PGN export. Corrected conflicting results, moves after automatic draws, missing FEN en passant fields and UCI response processing.
- Added 256 openings, worker process reuse, isolated search screening and mate regressions. Neither of the two leading ideas from 12 trials established superiority on a separate suite. Kept the defaults.

[Games, speed and turning points](docs/results-v7.md)

## 0.6.0

- Excluded newly pinned recaptures in static exchange evaluation. Added checking castling moves to quiescence in standard chess and Chess960.
- Stopped null moves from consuming rule-50 plies. Made WDL usable when a DTZ table cannot be opened.
- Investigated missed knight forks and queen sacrifices against Stockfish 19. Changed check ordering, pruning and re-searches after falling scores.
- Used 64-bit clock and increment conversion. Fixed MultiPV time allocation, forced replies and mate stopping conditions. Tightened checks for contradictory FEN fields.
- Accelerated NNUE loading and incremental evaluation. Fused AVX-512 updates with activation and enabled LTO for PGO.
- Preserved PGN results and separated main lines from variations. Discarded stale replies after an engine rejects a position.
- Shortened the quick start, moved development and measurement details into docs and included this changelog in both Debian packages.

[Games, speed and turning points](docs/results-v6.md)

## 0.5.0

- Corrected exchange evaluation for en passant, pins and promotion on recapture. Included underpromotions in quiescence.
- Investigated missed checking sequences and queen sacrifices. Changed late-game quiescence and check ordering.
- Added the shortest-mate KPK table with rule-50 awareness.
- Fixed a crash on all-zero Polyglot weights and UCI waiting, stopping and depth reporting.
- Accelerated NNUE loading and GUI move replay.

[Report](docs/results-v5.md) · [Final games](results/release/) · [Baselines and prototypes](results/v5/)

## 0.4.0

- Fixed Chess960 castling and position keys, draw handling, malformed UCI input and concurrent transposition table access.
- Added a recent-position cache for NNUE updates and sparse AVX2 and AVX-512 VNNI inference.
- Changed static evaluation correction, ordering, pruning and time management.
- Generated KQvK and KRvK shortest-mate tables at build time.

[Report](docs/results-v4.md) · [Games](results/v4/)

## 0.3.0

- Added engine-only and board Debian packages and GitHub Releases publication from tags.
- Moved evaluation weights out of the source tree and verified their SHA-256 at build time.

The [tagged source](https://github.com/sugishun-tech/cerebrum/tree/73403ba5fabb855abf3a7233381aabd92001a663) reports 0.2.0 after a plain `make`. Packaging overrode that version at build time.

## 0.2.0

- Added incremental NNUE features and vectorized accumulators and dense layers.
- Changed quiescence, pruning, search depth, transposition table updates and replacement, and short-clock allocation. Added AVX-512 move ordering.
- Expanded tuning to 66 parameters and added sampling without replacement across 128 positions.
- Bundled the Japanese Kifu Chess board.

[Report](docs/results.md) · [NNUE](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/nnue-v2.md) · [Search](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/search-v2.md) · [Ordering](https://github.com/sugishun-tech/cerebrum/blob/f819683d8f58be9a4f84b046f48c48498752ddb5/docs/movepick-v2.md)

## 0.1.0

- Implemented a UCI engine based on Cfish board and search code with the Stockfish 19 evaluation network in C17.
- Added search configuration, self-play tuning, color-reversed matches and checks for legal moves and evaluation parity.

[Report](docs/results-010.md) · [Games](results-010/) · [Provenance](NOTICE)
