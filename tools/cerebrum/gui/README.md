# Kifu Chess

Kifu Chess is a Japanese desktop board for standard chess on Debian. You start with White against the bundled Cerebrum. Games, records and engine communication stay on your PC. The board has no server connection, screen capture or automatic online play.

## Launch

From the directory containing the Debian amd64 package, install and start the board. You can also launch it from the Games menu.

```sh
sudo apt install ./cerebrum-board_0.9.1_amd64.deb
kifu-chess
```

For Debian's version of Stockfish, run the command below. To use Stockfish 19 specifically, unpack the official Linux release, make its binary executable and select it in `エンジン設定`.

```sh
sudo apt install stockfish
```

## Controls

- Click a piece to see legal destinations marked with dots or rings. Click a destination or drag the piece. Choose a piece when promoting. To castle, move the king to its destination.
- To play Black, select `担当を交換` to give White to the engine, then `盤を反転` to bring Black to the bottom. Flipping alone preserves both roles and the turn.
- Choose `プレイヤー`, `CPU  ·  Cerebrum` or `CPU  ·  Stockfish` above and below the board for each color. Assign two engines for automatic play or two humans for manual control.
- `戻す` and `進む` move one ply. Click a move in the score sheet to go just after it, or its number to go just before the first move in the row. Navigating or loading a game pauses the engines. While paused you can play either color. Playing a new continuation replaces the later history.
- `CPU を再開` restores the selected roles. An engine on move starts thinking immediately. The `CPU の思考時間` setting sends a separate `go movetime` budget for each engine move. Use the match tool for game clocks with increments. Changing it during a search restarts the search from the same position. A positive score favors White and a negative score favors Black.
- Use `棋譜・局面の読み書き` to paste FEN or PGN, open a file, copy a position or game, or save PGN. Only copy commands change the clipboard.
- A live game draws automatically at threefold repetition or the 50-move threshold. Imported PGN with a continuation or another recorded result is treated as play without such a claim.

| Shortcut | Action |
|---|---|
| F | Flip board |
| Left or Ctrl+Z | Back one ply |
| Right, Ctrl+Y or Ctrl+Shift+Z | Forward one ply |
| Home / End | First / last position |
| Space | Pause or resume engines |
| Ctrl+N | New game |
| Ctrl+O / Ctrl+S | Open / save game |
| Esc | Deselect piece |

## Engine settings

Select a local UCI executable in `エンジン設定`. The path field takes no arguments. Cerebrum discovery checks only the board directory and its parent. This avoids silently picking up an older engine from `PATH`. If Cerebrum is missing, a fresh installation starts in manual mode. Stockfish remains a separate, optional slot. It is searched for in the board directory, the parent's `bin`, the parent itself, `/usr/games`, `/usr/local/bin`, `/usr/bin` and `PATH`. Selecting a missing Stockfish opens the settings dialog.

An upgrade preserves custom executable paths. When a player uses a saved Cerebrum path outside the default location, the board starts paused so you can check for an older engine. Clear that field and save to select the bundled program, or resume to keep your chosen path.

Cerebrum 0.9.1 uses one search thread, with no opening book, tablebases or external weights. The board sends each engine only the settings it advertises, clamped to its supported range. The defaults per process are one thread and 64 MiB of hash. Settings normally live in `~/.config/kifu-chess/settings.json`. With both roles assigned to engines, the next session starts paused.

## Saving and importing games

Save with Ctrl+S before opening a file, starting another game or quitting. Import reads the main line of the first game only. Export stops at the selected move and discards variations, annotations and extra tags such as time controls. Inputs are limited to one million characters and PGN to 2,048 plies. Orientation and roles are independent of the game record.

Copy and save preserve the imported event, site, date, round and player names. A result such as resignation is preserved at the final move. An earlier save records `*`. Playing a new move manually or with an engine clears the imported roster and result. Export then uses the current names and continuation.

`SetUp "1"` requires a FEN. `SetUp "0"` means the normal starting position. An en passant target implies a pawn just moved, so the halfmove clock must be zero. A pasted game can put the first move on the same line as the final header tag, even if the entire game occupies one line. Import rejects unterminated `{...}` comments, unclosed variations, results inconsistent with a terminal board, and moves after automatic draws by insufficient material, fivefold repetition or the 75-move rule.

## Running from source

Use Python 3.11 or newer, PyQt5 and QtSvg. The `chess` package is bundled. From the unpacked repository root, run these commands.

```sh
sudo apt install build-essential python3 python3-pyqt5 python3-pyqt5.qtsvg fonts-noto-cjk
make -j4
/usr/bin/python3 gui/kifu.py
```

To optimize for the local CPU, run `make native` in the source root and select `cerebrum-native` in the Cerebrum settings. The source tree’s [distribution guide](../docs/distribution.md) covers amd64 packages. The following tests use two instances of Cerebrum. To also exercise a separate opponent, append its executable path to the `test_engine.py` and `test_gui.py` commands.

```sh
make -j"$(nproc)"
bash scripts/debs.sh 0.9.1
/usr/bin/python3 gui/test_engine.py ./cerebrum
/usr/bin/python3 gui/test_gui.py ./cerebrum
/usr/bin/python3 gui/test_history.py
/usr/bin/python3 gui/test_pgn.py > pgn-export.csv
```

The tests use temporary settings. `test_gui.py` drives Qt mouse and keyboard input offscreen. For redistribution and licensing see the source tree’s [NOTICE](NOTICE) and [LICENSE](LICENSE). Installed copies carry board credits in `NOTICE.board` alongside the board license.

`test_history.py` checks both starting colors and main-line replacements. It measures navigation and score-sheet updates one ply at a time using a long game from `results/v7/fish.pgn`. Timing excludes painting and scrolling. Supply another release's `gui` directory as an argument to compare versions.

`test_pgn.py` defaults to all games in `results/v6`. It compares cached notation byte for byte against a full replay with specified player names, checks the result, moves and final position after reimport, and verifies the imported roster round trip. The CSV reports string generation time in microseconds, excluding parsing and file I/O.
