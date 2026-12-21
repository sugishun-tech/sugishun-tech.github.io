#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixed-node reconstruction using trace.patch on 0.8.0. See docs/results-v801.md."""
import csv
import json
from pathlib import Path
import sys
import time

import chess.pgn
import match
import postmortem
from revisit import decision

root = Path(__file__).resolve().parents[1]
with (root / "base.pgn").open() as f:
    games = list(iter(lambda: chess.pgn.read_game(f), None))

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow("game ply side prior_diffs actual replay alternative depth ordinal move search_depth first_depth "
                "target_depth full_retry alpha value effort".split())
engine = match._Engine(sys.argv[1], {}, 1, 256)
try:
    for item in (root / "revisit.jsonl").read_text().splitlines():
        row = json.loads(item)
        n, ply, other = row["case"].split(":")
        g = games[int(n)-1]
        b, played, _, _, tr = decision(g, int(ply))
        if row["mover"].startswith("Stockfish"):
            continue
        engine.send("ucinewgame")
        engine.ready()
        diffs = 0
        for i, node in enumerate(g.mainline(), 1):
            if i >= int(ply):
                break
            if i <= len(g.headers["OpeningMoves"].split()) or (int(ply)-i) % 2:
                continue
            prev, move, _, _, t = decision(g, i)
            postmortem.position(engine, prev.move_stack, False)
            token, _, _ = engine.play(f"go nodes {t['nodes']}", 120)
            diffs += token != move.uci()
        postmortem.position(engine, b.move_stack, False)
        engine.send(f"go nodes {tr['nodes']}")
        deadline = time.monotonic() + 120
        traces = []
        while True:
            line = engine.read(deadline)
            if line.startswith("bestmove "):
                best = line.split()[1]
                break
            if line.startswith("info string trace "):
                fields = line.split()[3:]
                if fields[2] in (played.uci(), other):
                    traces.append(fields)
        for fields in traces:
            writer.writerow([n, ply, "white" if b.turn else "black", diffs,
                             played.uci(), best, other, *fields])
        sys.stdout.flush()
finally:
    engine.close()
