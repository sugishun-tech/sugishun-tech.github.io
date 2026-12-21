# Origin ledger for 0.9.1

## Update from 0.9.0

The upstream main branch and its 0.9.0 tag both resolved to
e62957ffad5c98cc28d0feced4eea7fa7723a0b9. All nine release inputs
matched the tagged ledger. The two rebuilt executable digests matched
the independent migration report. The unchanged 0.9.0 checkout was
retained beside a detached development worktree. The earlier migration
account and its qualifications follow below.

The 0.9.1 changes are original work on the independent line under the same
licenses. No retired playing source, chess library, weights, book or
opponent trace was used to design or parameterize the engine. The team
reviewed this line's source, earlier experiment descriptions and aggregate
results. The historical derivative was not rebuilt or used in play.
A separate opponent check used only the official Stockfish 19 release
binary, its UCI diagnostics and its exported embedded network digest.
These files remain external. Stored competition games are for replay
and testing only. No legal certification of authorship is implied.

* board.cpp and board.hpp share the legal generator between all moves
  and tactical moves. The new mask is generated from board coordinates.
  It excludes every line through the king except its file, on which a
  one-step pawn push would still block a slider. Outside check this
  provides a sufficient mobility test for selected quiescence nodes.
* search.cpp uses the witness to defer enumeration until after stand pat.
  It retains full generation when a quiet announced draw claim could
  matter. Reaching the same side-to-move position twice more requires at
  least eight plies, hence the cutoff before the seventh prior halfmove.
  main.cpp enforces the smaller active time allowance. Neither evaluation
  coefficients nor the single-worker design changed.
* The separate development patches in results/v901/dev test late quiet
  reductions, a counter-move table and capture ordering. They use only
  general search ideas, the independent 0.9.0 interface and engineering
  guesses. One or two plies are removed for later moves with full-depth
  retries, and simple material units rank exchange risks. The patches
  are inert. No empirical parameter from another engine entered them.
* The L2 generator, reference checks and optimizer in learning/ continue
  the original L1 lineage. They used the independent 0.9.0 player and
  teacher, initialized from the hand-written evaluator. See
  results/v901/learning/report.json for all input, sample and parameter
  hashes. The fitted data are experimental. Neither Debian package nor
  either Make target reads or compiles a fitted artifact.
* docs/origin.sha256 covers the current engine and build inputs.
  scripts/board-inputs.sha256 covers the bundled chess module, license and
  icon. The test harness, matching, training and publication tooling do
  not participate in selecting moves. Package tests check an explicit
  file list and require an identical standalone and board executable.

## 0.9.0 migration account

The migration produced a fresh C++20 implementation of standard chess, licensed
under GPL-3.0-only. Its build inputs are listed in origin.sha256.
The old checkout on origin/main at f819683d8f58be9a4f84b046f48c48498752ddb5
(tag 0.8.2) was retained as a separate rollback tree. No source in the old
src directory was consulted to design this implementation. Earlier releases
were based on Cfish and Stockfish and used external networks. Their reported
scores do not measure this program.

## Inputs and boundaries

* board.hpp and board.cpp were written separately from the old checkout.
  They generate geometry by stepping along ranks, files and diagonals,
  enumerate knight and pawn offsets and build blockers, pins and legal
  en passant checks from the position. Deterministic keys use the standard
  library generator seeded by an identifier. No chess tables are imported.
  A child is a private board copy. Discarding it restores the exact parent.
* search.hpp and search.cpp implement iterative deepening, negamax,
  alpha-beta with narrow probes, tactical quiescence, history and killer
  ordering and a one-entry-per-index transposition table. A reversible path
  fingerprint guards score reuse. A mismatched path can only suggest a move
  from the list of legal moves. The 112-ply guard bounds stack space and
  mate scores sit above every static score. Capture order uses approximate
  exchange units. Quiet credits grow quadratically with remaining depth
  because an early refutation eliminates a larger subtree. They decay
  between searches. These are independently selected starting heuristics.
* eval.hpp and eval.cpp compute a fresh vector of white-minus-black terms
  from the board at each leaf. No persistent accumulator, downloaded data,
  embedded network, book, tablebase or learned input is in the release.
  Piece counts, square geometry and reachable squares determine terms.
  Endings emphasize pawn progress and king activity. The model-free
  starting coefficients are engineering judgments, not fitted parameters.
* main.cpp implements UCI, legal history replay, the command reader and one
  search worker. The default time horizon assumes roughly 28 moves remain.
  A reserve for communication, partial use of increments and a half-budget
  threshold before deepening reduce the risk of overruns. These assumptions
  need more clock data. Search is single-threaded.
* learning/ contains independently authored generators, optimizer and
  numerical checks. See learning.md and results/v9/learning/report.json
  in the source tree for seeds, training and validation hashes. Experimental
  fitted weights are excluded from both Debian builds.
* The inherited Kifu Chess application, Python chess module, artwork,
  licenses and historical author list keep their own attribution in
  gui/NOTICE, gui/LICENSE, AUTHORS and NOTICE. The board uses system Qt,
  PyQt5 and system fonts. The optional external opponent, rules oracle,
  historical opening sets, evaluation of test games and their PGNs are
  outside the playing and learning programs. No opponent artifact ships.

## Established ideas, exposure and limits

The design uses standard chess rules (FIDE Laws of Chess, articles 3, 5
and 9), the UCI command vocabulary (Huber and Meyer-Kahlen), bitboards,
pseudorandom XOR position keys (Zobrist), alpha-beta (Knuth and Moore,
1975), iterative deepening, principal variation search, quiescence and
history ordering (Schaeffer). These are intellectual references. No
reference engine implementation was used as an algorithm specification.

The implementation team had prior general knowledge of chess engines.
The integration lead reviewed release notes, notices, historical results,
the old build manifest, option names and a previous configuration file.
That file exposed previous numeric settings. None were used as inputs to
the new implementation. The board and evaluation work used separate
contexts, with only the requirements and new interfaces. The old playing
source bodies were excluded. Credit for the new code belongs to this
AI-assisted migration. There was no independent legal audit or certified
clean room. Hash checks identify reviewed inputs and cannot prove authorship.

Run `make audit` to check the release ledger, reject extra playing files,
legacy paths, unknown weights and executable artifacts, inspect the linker
map, dynamic dependencies and imports, and search with an empty working
directory and PATH. Runtime dependencies on the tested Debian system are
libc.so.6, libstdc++.so.6 and libgcc_s.so.1. No runtime chess data file
is needed. A disposable independent build must also match the board's
binary. Deliberate edits require reviewing the change and then running
`sha256sum Makefile VERSION engine/* > docs/origin.sha256`. Never refresh
the ledger just to clear an error.

Hashes for the historical comparison and 0.9.0 executables appear in
the source tree under results/v9/. The new tests, generator, optimizer
and training traces use the repository license. Earlier results, including
dormant experiments and patches, are retained solely as historical records.
No package compiles or applies them. See docs/removed-0.9.0.txt for all
removed paths. To recover the old project without rewriting history run
`git worktree add --detach ../cerebrum-082 f819683d8f58be9a4f84b046f48c48498752ddb5`.
