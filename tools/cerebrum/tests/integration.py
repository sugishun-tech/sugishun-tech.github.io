# SPDX-License-Identifier: GPL-3.0-only
"""Black-box standard-chess checks. The oracle lives only in this test process."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from io import StringIO
from pathlib import Path
from queue import Empty, Queue
from random import Random
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gui"))
import chess
import chess.pgn
from game import Game

SEED = 90371


class Session:
    def __init__(self, child):
        self.child = child
        self.lines = Queue()
        self.reader = Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        for line in self.child.stdout:
            self.lines.put(line.decode().strip())
        self.lines.put(None)

    def send(self, commands):
        # Short, atomic pipe writes allow simultaneous stop requests.
        data = (commands + "\n").encode()
        size = os.write(self.child.stdin.fileno(), data)
        assert size == len(data)

    def until(self, prefix, timeout=10.0):
        deadline = monotonic() + timeout
        lines = []
        while True:
            try:
                line = self.lines.get(timeout=max(0, deadline - monotonic()))
            except Empty:
                raise AssertionError(("timeout", prefix, lines[-4:])) from None
            assert line is not None, ("unexpected EOF", prefix, lines[-4:])
            lines.append(line)
            if line.startswith(prefix):
                return lines
            assert not line.startswith("bestmove "), ("stale move", lines[-4:])

    def ready(self):
        self.send("isready")
        return self.until("readyok")

    def position(self, board, history=False):
        if history:
            command = "position fen " + board.root().fen(en_passant="fen")
            if board.move_stack:
                command += " moves " + " ".join(m.uci() for m in board.move_stack)
        else:
            command = "position fen " + board.fen(en_passant="fen")
        self.send(command)

    def best(self, board, limits, timeout=10.0):
        if limits:
            self.send("go " + limits)
        lines = self.until("bestmove ", timeout)
        assert not any("Invalid " in line for line in lines), lines
        move = lines[-1].split()[1]
        if any(board.legal_moves):
            assert chess.Move.from_uci(move) in board.legal_moves, (board.fen(), move)
        else:
            assert move == "0000", lines
        scores = re.findall(r"\bscore (cp|mate) (-?\d+)", "\n".join(lines))
        return move, scores[-1] if scores else None

    def divide(self, board, depth):
        self.send(f"go perft {depth}")
        lines = self.until("Nodes searched:", timeout=30)
        assert not any("Invalid " in line for line in lines), lines
        rows = [s.split(": ") for s in lines[:-1] if ": " in s]
        counts = {m: int(n) for m, n in rows}
        expected = {m.uci() for m in board.legal_moves}
        assert set(counts) == expected and len(rows) == len(expected), (
            board.fen(), expected ^ set(counts), rows)
        total = int(lines[-1].split()[-1])
        assert sum(counts.values()) == total, (counts, total)
        if depth == 1:
            assert set(counts.values()) <= {1}
        if depth == 2:
            for move, count in counts.items():
                board.push_uci(move)
                assert count == board.legal_moves.count(), (board.fen(), move, count)
                board.pop()
        self.send("d")
        assert self.until("Fen: ")[-1][5:] == board.fen(en_passant="fen"), board.fen()
        return total


@contextmanager
def session(path):
    # No GUI, chess modules, installed engines or data paths in the child's environment.
    with TemporaryDirectory() as tmp:
        env = {"HOME": tmp, "PATH": ""}
        for key in ("ASAN_OPTIONS", "UBSAN_OPTIONS", "LSAN_OPTIONS"):
            if key in os.environ:
                env[key] = os.environ[key]
        with subprocess.Popen([str(Path(path).resolve())], cwd=tmp, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
            io = Session(p)
            try:
                io.send("uci")
                lines = io.until("uciok")
                assert any(s.lower().startswith("id name cerebrum ") for s in lines), lines
                assert any(s.startswith("option name Hash type spin ") for s in lines)
                io.send("setoption name Hash value 8\nsetoption name Clear Hash\nucinewgame")
                io.ready()
                yield io
                io.send("quit")
                assert p.wait(timeout=5) == 0
            finally:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=5)
                # Drain the pipe before Popen closes stdout on the main thread.
                io.reader.join(timeout=5)
                assert not io.reader.is_alive(), "UCI reader did not shut down"


def differential(io):
    io.send("position startpos")
    assert io.divide(chess.Board(), 4) == 197281
    # Castling rights, EP capture, illegal horizontal EP discovery and promotions.
    for fen in ("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 71",
                "k7/8/8/3pP3/8/8/8/4K3 w - d6 0 2",
                "k7/8/8/r4pPK/8/8/8/8 w - f6 0 2",
                "7k/P7/8/8/8/8/7p/K7 w - - 0 1"):
        board = chess.Board(fen)
        io.position(board)
        io.divide(board, 2)
        for move in list(board.legal_moves):
            if move.promotion or board.is_castling(move) or board.is_en_passant(move):
                assert io.best(board, "depth 2 searchmoves " + move.uci())[0] == move.uci()
                board.push(move)
                io.position(board, history=True)
                io.divide(board, 1)
                board.pop()
                io.position(board)
    rng = Random(SEED)
    board = chess.Board()
    for i in range(1024):
        if board.is_game_over() or i % 128 == 0:
            board.reset()
        board.push(rng.choice(sorted(board.legal_moves, key=lambda m: m.uci())))
        io.position(board, history=i % 2 == 0)
        io.divide(board, 2 if i % 32 == 0 else 1)
    print(f"PASS perft, special moves, FEN and history, 1024 random positions, seed {SEED}")


def outcomes(io):
    board = chess.Board("7k/8/5KQ1/8/8/8/8/8 w - - 149 75")
    io.position(board)
    move, score = io.best(board, "depth 2")
    assert score == ("mate", "1"), (move, score)
    board.push_uci(move)
    assert board.is_checkmate()
    io.position(board)
    io.best(board, "depth 2")
    board = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 1 72")
    assert board.is_stalemate()
    io.position(board)
    io.best(board, "depth 2")
    for count in (99, 100, 149, 150):
        board = chess.Board(f"6k1/8/3q4/8/8/8/8/K7 w - - {count} 75")
        io.position(board)
        assert io.best(board, "depth 2")[1] == ("cp", "0"), count
    board = chess.Board("6k1/8/3q4/8/8/8/8/K7 w - - 0 1")
    for n in range(1, 6):
        io.position(board, history=True)
        move, score = io.best(board, "depth 2")
        assert score and score[0] == "cp" and (int(score[1]) < 0 if n < 3 else int(score[1]) == 0), (
            n, move, score)
        if n < 5:
            for token in "a1b1 g8h8 b1a1 h8g8".split():
                board.push_uci(token)
    io.position(board)  # Same final position without prior occurrences.
    assert int(io.best(board, "depth 2")[1][1]) < 0
    board = chess.Board("6k1/8/3q4/8/8/8/8/K7 b - - 0 1")
    for token in "g8h8 a1b1 h8g8 b1a1 g8h8 a1b1 h8g8".split():
        board.push_uci(token)
    assert not board.is_repetition(3) and board.can_claim_threefold_repetition()
    io.position(board, history=True)
    assert io.best(board, "depth 2 searchmoves b1a1") == ("b1a1", ("cp", "0"))
    assert int(io.best(board, "depth 2 searchmoves b1b2")[1][1]) < 0
    print("PASS mate precedence, stalemate, draw claims, history isolation")


def export(io):
    # Replay Kifu Chess output through the PGN parser, then through Cerebrum's
    # independent rule implementation from a black-to-move position.
    root = "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 71"
    record = Game.parse(f'[FEN "{root}"] 71... O-O 72. O-O-O Rfb8 1/2-1/2')
    text = record.pgn("山田", "佐藤")
    assert "72. O-O-O Rfb8 1/2-1/2" in text
    parsed = chess.pgn.read_game(StringIO(text))
    assert not parsed.errors and parsed.board().fen() == root
    assert tuple(parsed.headers[k] for k in ("White", "Black", "Result")) == (
        "山田", "佐藤", "1/2-1/2")
    board = parsed.end().board()
    assert board.fen() == "rr4k1/8/8/8/8/8/8/2KR3R w - - 3 73"
    io.position(board, history=True)
    io.divide(board, 2)
    print("PASS Kifu Chess PGN, Japanese names, black start, disambiguation and UCI replay")


def protocol(io):
    io.send("position startpos moves e2e4 e7e5 e1e8")
    assert any(line.startswith("info string Invalid ") for line in io.ready())
    io.send("position fen 8/8/8/8/8/8/8/8 w - - 0 1")
    assert any(line.startswith("info string Invalid ") for line in io.ready())
    board = chess.Board()
    io.send("position startpos")
    for controls in ("nodes 1", "movetime 1", "wtime 1 btime 1", "wtime 60 btime 60 winc 5 binc 5",
                     "movetime -1", "wtime -1 btime 100 winc 5 binc 5", "btime 100"):
        io.best(board, controls, timeout=2)
    # The shortest active limit wins, including a missing or empty own clock.
    for limits in ("wtime 0 btime 800 movetime 3000", "movetime 3000 btime 800",
                   "movetime 0 wtime 10000 btime 10000"):
        io.send("go " + limits)
        lines = io.until("bestmove ", timeout=2)
        assert "visited 0" in "\n".join(lines), lines
        assert chess.Move.from_uci(lines[-1].split()[1]) in board.legal_moves
    # A non-emergency clock must also cap a much larger fixed request.
    io.best(board, "wtime 230 btime 1000 movetime 5000", timeout=2)
    io.send("go depth 1 searchmoves 0000")
    lines = io.until("bestmove ")
    assert lines[-1] == "bestmove 0000" and not any("score mate" in line for line in lines)
    io.send("go movetime 2000 nodes 2000")
    lines = io.until("bestmove ")
    assert "visited 2000" in "\n".join(lines), lines
    # Regression for a 43 ms remaining clock in self2/AB, seed 93183.
    for remaining in (43, 129) * 6:
        io.send(f"go wtime {remaining} btime 200 winc 10 binc 10")
        lines = io.until("bestmove ", timeout=2)
        assert chess.Move.from_uci(lines[-1].split()[1]) in board.legal_moves
        assert int(re.search(r"visited (\d+)", "\n".join(lines))[1]) <= 256
    board.push_uci("e2e4")
    io.position(board)
    io.best(board, "wtime 100 btime -1", timeout=2)
    io.best(board, "wtime 100", timeout=2)
    io.send("go wtime 1200 movetime 5000 btime 0")
    assert "visited 0" in "\n".join(io.until("bestmove ", timeout=2))
    board.reset()
    io.send("position startpos")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in range(8):
            io.send("go infinite")
            io.ready()
            list(pool.map(io.send, ["stop"] * 4))
            io.best(board, None)
            io.send("ucinewgame")
            io.ready()
            io.send("position startpos")
    io.send("go infinite")
    # The context exits this search via quit. The next process must start cleanly.
    print("PASS short clocks, increments, overlapping stops and resets")


def eof(path):
    # A closed GUI may only drop its pipes. Infinite analysis has no natural
    # end, whereas a piped finite command must still deliver its result.
    for command in ("go infinite", "go depth 2"):
        result = subprocess.run([str(Path(path).resolve())], input=command + "\n", text=True,
                                capture_output=True, timeout=3, check=True)
        if command == "go depth 2":
            assert "info depth 2 " in result.stdout and "bestmove " in result.stdout
    print("PASS EOF during infinite and bounded analysis")


def game(io):
    board = chess.Board()
    while not board.outcome(claim_draw=True):
        assert len(board.move_stack) < 1000, "game did not terminate"
        io.position(board, history=True)
        move, _ = io.best(board, "nodes 128")
        board.push_uci(move)
    result = board.outcome(claim_draw=True)
    print("PASS restart and complete standalone game", len(board.move_stack), "plies",
          result.result(), result.termination.name)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions to run this test")
    with session(sys.argv[1]) as client:
        differential(client)
        outcomes(client)
        export(client)
        protocol(client)
    with session(sys.argv[1]) as client:
        game(client)
    eof(sys.argv[1])
