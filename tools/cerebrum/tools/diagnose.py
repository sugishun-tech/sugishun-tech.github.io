#!/usr/bin/env python3
"""Replay a development match with the pinned independent engine. Never train from it."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gui"))
import chess.pgn  # noqa: E402

ENGINE = ROOT / "cerebrum-native"
HEADER = re.compile(r"wtime (\d+) btime (\d+) depth (\d+) nodes (\d+) score (cp|mate) (-?\d+)")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def receive(proc, marker):
    for line in proc.stdout:
        yield line.strip()
        if line.startswith(marker):
            return
    raise RuntimeError("Engine closed before " + marker)


def request(proc, command, marker):
    print(command, file=proc.stdin, flush=True)
    return list(receive(proc, marker))


def replay(proc, moves, depth, cap, forced=None):
    """Use fresh state for each comparison. Keep all completed iterations."""
    go = f"go depth {depth} nodes {cap}"
    if forced:
        go += " searchmoves " + forced
    request(proc, "ucinewgame\nisready", "readyok")
    command = "position startpos moves " + " ".join(moves) + "\neval\n" + go
    start = time.monotonic()
    lines = request(proc, command, "bestmove")
    trace = {"go": go, "wall_ms": round(1000 * (time.monotonic() - start), 3), "iterations": []}
    for line in lines:
        tokens = line.split()
        if line.startswith("info string evaluation cp "):
            trace["static_cp"] = int(tokens[-1])
        elif line.startswith("info depth "):
            i = tokens.index("score")
            entry = {k: int(tokens[tokens.index(k) + 1]) for k in ("depth", "seldepth", "time", "nodes")}
            entry[tokens[i + 1]] = int(tokens[i + 2])
            entry["pv"] = " ".join(tokens[tokens.index("pv") + 1:])
            if forced and entry["pv"].split()[0] != forced:
                raise ValueError("searchmoves was ignored")
            trace["iterations"].append(entry)
        elif line.startswith("info string cutoffs "):
            trace.update({key: int(v) for key, v in zip(tokens[2::2], tokens[3::2])})
        elif line.startswith("bestmove "):
            trace["move"] = tokens[1]
    if not trace["iterations"] or trace["move"] != trace["iterations"][-1]["pv"].split()[0]:
        raise ValueError(lines)
    return trace


def first_drop(game, side, opening_plies):
    previous = None
    for ply, node in enumerate(game.mainline(), 1):
        if ply <= opening_plies or (ply % 2 == 1) != (side == "White"):
            continue
        _, _, _, _, kind, raw = HEADER.fullmatch(node.comments[0]).groups()
        if previous is not None:
            if (kind == "mate" and int(raw) < 0) or (kind == "cp" and previous - int(raw) >= 125):
                return ply - 2
        previous = int(raw) if kind == "cp" else None
    return None


def scan(proc, game, row, out, focus):
    history = []
    side = "White" if row["a_white"] == "True" else "Black"
    opening = row["opening"].split()
    if game.errors or game.headers["Result"] != row["result"] or not game.headers[side].startswith("A "):
        raise ValueError("PGN and CSV disagree")
    selection = first_drop(game, side, len(opening)) if focus else None
    for ply, node in enumerate(game.mainline(), 1):
        move = node.move.uci()
        if ply <= len(opening):
            if move != opening[ply - 1]:
                raise ValueError("Opening mismatch")
        elif (ply % 2 == 1) == (side == "White") and (not focus or ply == selection):
            w, b, d, n, unit, score = HEADER.fullmatch(node.comments[0]).groups()
            if unit == "mate" or (not focus and int(score) <= -400):
                break
            entry = dict(pair=row["seed"], side=side, ply=ply, history=" ".join(history),
                         played=move, white_ms=int(w), black_ms=int(b), match_depth=int(d),
                         match_nodes=int(n), match_cp=int(score), match_ms=round(1000 * node.emt()))
            root = replay(proc, history, 8, 3000000) if focus else replay(proc, history, 6, 375000)
            entry["root"] = root
            choice = root["move"]
            if focus:
                moves = (t["pv"].split()[0] for t in reversed(root["iterations"]))
                choice = next((m for m in moves if m != move), move)
            if choice != move:
                depth, cap = (9, 3000000) if focus else (7, 700000)
                entry["actual"] = replay(proc, history, depth, cap, move)
                entry["alternative"] = replay(proc, history, depth, cap, choice)
            print(json.dumps(entry, separators=(",", ":")), file=out, flush=True)
        history.append(move)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("match", type=Path, help="match stem with .json, .csv and .pgn companions")
    parser.add_argument("output", type=Path, help="fresh diagnostics JSON Lines path")
    parser.add_argument("--engine", type=Path, default=ENGINE, help="pinned cerebrum pilot executable")
    parser.add_argument("--focus", action="store_true", help="deepen the first own score collapse")
    args = parser.parse_args()
    meta = json.loads(args.match.with_suffix(".json").read_text())
    expected = meta["engines"]["A"]["name"]
    if not expected.startswith("cerebrum ") or not meta["finished"] or meta["settings"]["threads"] != 1:
        raise ValueError("Requires a completed single-threaded cerebrum match")
    if sha(args.engine) != meta["sha256_a"]:
        raise ValueError("Rebuild the exact pilot binary first")
    for ext in ("csv", "pgn"):
        if sha(args.match.with_suffix("." + ext)) != meta["sha256_" + ext]:
            raise ValueError("Match evidence mismatch")
    print("Engine", meta["sha256_a"], "affinity", sorted(os.sched_getaffinity(0)))
    with args.match.with_suffix(".csv").open() as c, args.match.with_suffix(".pgn").open() as p, \
            args.output.open("x") as out, subprocess.Popen(
                [str(args.engine.resolve())], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
            ) as proc:
        try:
            if f"id name {expected}" not in request(proc, "uci", "uciok"):
                raise ValueError("Wrong independent engine")
            request(proc, f"setoption name Hash value {meta['settings']['hash']}\nisready", "readyok")
            for row in csv.DictReader(c):
                game = chess.pgn.read_game(p)
                if row["score"] == "0.0" and row["termination"] == "checkmate":
                    scan(proc, game, row, out, args.focus)
            if chess.pgn.read_game(p):
                raise ValueError("Extra PGN")
        finally:
            print("quit", file=proc.stdin, flush=True)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    print("Engine CPU seconds", usage.ru_utime + usage.ru_stime)


if __name__ == "__main__":
    main()
