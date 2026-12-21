#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Describe clock exposure and adjacent UCI scores. CP swings are review flags only."""
from collections import Counter
import csv
from pathlib import Path
import re
import chess.pgn

ROOT = Path(__file__).resolve().parent
for name in ("base", "release", "rapid-0", "rapid-1"):
    marks = {}
    if (ROOT / (name + "-turns.csv")).exists():
        with (ROOT / (name + "-turns.csv")).open() as f:
            marks = {int(r["game"]): int(r["ply"]) for r in csv.DictReader(f) if r["ply"]}
    final, choices, flags = Counter(), Counter(), []
    with (ROOT / (name + ".pgn")).open() as f:
        n = 0
        while g := chess.pgn.read_game(f):
            n += 1
            if g.errors:
                raise ValueError(name)
            white = g.headers["White"].startswith("A ")
            result = g.headers["Result"]
            outcome = "D" if result == "1/2-1/2" else "W" if (result == "1-0") == white else "L"
            phase = lambda p: "early" if p <= 30 else "middle" if p <= 80 else "late"
            color = "W" if white else "B"
            last = None
            score = {}
            review = []
            nodes = list(g.mainline())
            for ply, node in enumerate(nodes, 1):
                comment = " ".join(node.comments) if hasattr(node, "comments") else node.comment
                m = re.search(r"wtime (\d+) btime (\d+)", comment)
                if not m:
                    continue
                turn = bool(ply % 2)
                clock = int(m[1 if turn else 2])
                base = int(g.headers[("White" if turn else "Black") + "ClockMs"].split("+")[0])
                pressure = "low" if clock <= base / 4 else "normal"
                if turn == white:
                    last = pressure
                if marks.get(n) == ply:
                    choices[(outcome, color, phase(ply), pressure)] += 1
                cp = re.search(r"score cp (-?\d+)", comment)
                if not cp or "bound" in comment:
                    continue
                score[ply] = int(cp[1]) * (1 if turn == white else -1)
                if outcome == "D" and turn != white and all(j in score for j in [ply-1, ply-2]):
                    before = min(score[ply-2], score[ply-1])
                    if before >= 35:
                        review.append((before - max(score[ply], 0), ply-1, before, score[ply]))
            if review:
                drop, p, before, after = max(review)
                if drop >= 25:
                    c = nodes[p-1]
                    text = " ".join(c.comments) if hasattr(c, "comments") else c.comment
                    clock = int(re.search(r"wtime (\d+) btime (\d+)", text)[1 if white else 2])
                    flags.append((n, color, phase(p), p, clock, c.san(), before, after))
            final[(outcome, color, phase(len(nodes)), last)] += 1
    print(name, "endpoints grouped by result, A color, final phase, last A search clock")
    for group in sorted(final):
        print(*group, final[group])
    print("reviewed loser decisions grouped by result, A color, phase, mover clock")
    for group in sorted(choices):
        print(*group, choices[group])
    print("draw flags by game, A color, phase, ply, ms, move, advantage, reply")
    for row in flags:
        print(*row)
