# Using the engine

Build from the directory containing VERSION with `make` on Debian 13 amd64
or install [the engine package](distribution.md). In a UCI client, register
the absolute path to `cerebrum` or `/usr/bin/cerebrum`. The
[board package](../gui/README.md) runs its own identical executable in
`/usr/lib/kifu-chess`. The desktop launcher is `kifu-chess`.

## First session

Run `./cerebrum` and send the following lines. Wait for `uciok` after
`uci` and for `readyok` after `isready`.

```text
uci
setoption name Hash value 64
ucinewgame
isready
position startpos moves e2e4 c7c5 g1f3
go movetime 1000
```

Wait for `bestmove` before sending another position. Send `quit` to exit.
A command-line search such as `./cerebrum go depth 6` starts from the
initial position. For a custom position, give all six FEN fields.

```text
position fen 7k/8/5KQ1/8/8/8/8/8 w - - 149 75
go depth 2
```

- `position` validates the whole sequence before committing. An error retains
  the preceding position. Always send the history to preserve repetition rights.
- `go depth N`, `go nodes N`, `go movetime MS`, `go infinite`, `stop`,
  `searchmoves`, both clocks, increments and `movestogo` are supported.
  Clock values are milliseconds. With both a finite clock and a fixed
  movetime, 0.9.1 uses the shorter of the calculated clock allowance and
  the fixed allowance. Supplying only the opponent's clock assumes zero
  remaining time for the player to move. A bare `go` requests infinite analysis.
- `d` prints the FEN. `eval` reports the static score from the mover's
  perspective. `go perft 4` lists root counts and the total. Perft counts
  legal move sequences without applying draw adjudication.
- Hash defaults to 16 MiB and accepts 1–1,024. Clear Hash resets search
  state. Threads and MultiPV are fixed at 1. Leave headroom when resizing.
  The new-game command clears the table, history and board.
- The worker returns the last completed iteration or a legal fallback.
  A final statistics line includes work in any incomplete iteration.
  The score and PV refer to the completed depth. Terminal positions
  without moves and an empty requested move set return `0000`.
  The client must end games and make draw claims. A drawn position with
  legal moves can still yield a move. The search scores optional claims as
  a floor of zero and checks for mate before automatic draws.
- Invalid FEN, clock or option input can indicate an obsolete engine
  profile. Recreate the profile and confirm `./cerebrum --version`.
  The FEN parser checks local consistency, not full game reachability.

## Moving from 0.8.2

Start from a clean tree. Remove all [retired tracked paths](removed-0.9.0.txt)
when replacing a checkout. Keep backups of your profiles and games. A saved
custom engine path may refer to the derivative. In the Kifu Chess engine
settings, clear it to use the bundled version. A missing executable leaves
a new board in manual mode. Stockfish is an optional separate selection.

The previous config file, weights, analysis commands, strength controls,
parallel search, multiple PVs, pondering, Chess960, opening books,
tablebases and generated exact three-man tables have no equivalents here.
The replacement is substantially weaker. For historical behavior use a
separate checkout of tag 0.8.2 and its matching package. Never mix files
from the two trees. No network access is needed to build or play 0.9.1.
