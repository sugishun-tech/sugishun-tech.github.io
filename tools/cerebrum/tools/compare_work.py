# SPDX-License-Identifier: GPL-3.0-only
"""Compare actual UCI iterations, PV, nodes and cutoffs on legal random histories."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess

import chess

from measure import request


def compare(binaries, count, seed, nodes):
    rng = random.Random(seed)
    budget = f"go nodes {nodes}"
    transcript = hashlib.sha256()
    total = 0
    with ExitStack() as stack:
        engines = [stack.enter_context(
            subprocess.Popen([str(b.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
                   for b in binaries]
        for p in engines:
            request(p, ["uci"], "uciok")
            request(p, ["setoption name Hash value 16", "isready"], "readyok")
        board = chess.Board()
        for i in range(count):
            if i % 16 == 0 or board.is_game_over():
                board.reset()
                for p in engines:
                    request(p, ["ucinewgame", "isready"], "readyok")
            for _ in range(rng.randrange(1, 9)):
                board.push(rng.choice(sorted(board.legal_moves, key=lambda m: m.uci())))
                if board.is_game_over():
                    break
            pos = "position startpos moves " + " ".join(m.uci() for m in board.move_stack)
            expected = None
            for p in engines:
                lines = request(p, [pos, budget], "bestmove")
                signature = [re.sub(r" (time|nps) [0-9]+", "", line) for line in lines]
                if any("Invalid" in line for line in lines) or not any("visited " in s for s in lines):
                    raise ValueError(lines)
                if expected is not None and signature != expected:
                    raise ValueError((i, pos, expected, signature))
                if expected is None:
                    expected = signature
                    move = chess.Move.from_uci(lines[-1].split()[1])
                    if (move not in board.legal_moves if move else any(board.legal_moves)):
                        raise ValueError((pos, move))
                    for line in lines:
                        if " pv " in line:
                            replay = board.copy(stack=False)
                            for move in line.split(" pv ")[1].split():
                                replay.push_uci(move)
                        if line.startswith("info string cutoffs "):
                            total += int(line.split()[-1])
            transcript.update(("\n".join([pos, *expected]) + "\n").encode())
        for p in engines:
            print("quit", file=p.stdin, flush=True)
            if p.wait(timeout=5):
                raise RuntimeError("abnormal exit")
    return dict(seed=seed, histories=count, visited_per_binary=total,
                requested_nodes=nodes, hash_mib=16, trace_sha256=transcript.hexdigest(),
                executables={b.name: hashlib.sha256(b.read_bytes()).hexdigest() for b in binaries})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, nargs="+")
    parser.add_argument("--histories", type=int, default=256)
    parser.add_argument("--seed", type=int, default=901325)
    parser.add_argument("--nodes", type=int, default=12000)
    args = parser.parse_args()
    if len(args.binaries) < 2 or min(args.histories, args.nodes) < 1:
        parser.error("Need two or more players and positive budgets")
    print(json.dumps(compare(args.binaries, args.histories, args.seed, args.nodes), indent=2))
