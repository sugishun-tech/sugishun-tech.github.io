"""Validate all timed development records and print the predeclared sign tests."""
import csv
import json
import math
from pathlib import Path
from collections import Counter

import chess
import check_matches
import confirm
import match


root = Path(__file__).resolve().parents[1] / "results" / "v9"
subjects = {"HEAD": None, "A": "self1", "B": "self1", "AB": "self2", "L": "self2"}


def sign(results):
    better, worse = sum(a > 0 for a in results), sum(a < 0 for a in results)
    n = better + worse
    return better, worse, sum(math.comb(n, k) for k in range(better, n + 1)) / (2**n)


def pairs(results):
    return [(a+b)/2 for a,b in zip(results[::2],results[1::2])]


def observe(directory, name):
    with (root / directory / (name+".csv")).open() as f:
        return list(csv.DictReader(f))


def points(rows):
    return [float(r["score"]) for r in rows]


def main():
    excluded = set(confirm.SAMPLE_IDS.read_text().splitlines())
    for suite in ("v2","v3","v4"):
        for line in match.openings(suite):
            board = chess.Board()
            for move in line.split():
                board.push_uci(move)
            if confirm.sha(board.epd()) in excluded:
                raise ValueError("Sample overlaps opening")
    count = 0
    for path in sorted(root.glob("*/*.pgn")):
        info = json.loads(path.with_suffix(".json").read_text())
        if info["sha256_driver"] != "97e538d3491344d2ec51998075ef5e4097742c6d51fb10006ed9c5e4bf4e22eb":
            raise ValueError("Archived driver differs from tag 0.9.0")
        count += check_matches.verify(path, clocks=True)
    print("Total validated games",count)
    for variant, directory in subjects.items():
        rows = sum([observe("external", f"p{i}-{variant}") for i in range(4)], [])
        if variant == "HEAD":
            baseline = rows
            continue
        keys = lambda games: [(r["opening"],r["a_white"]) for r in games]
        if keys(rows)!=keys(baseline):
            raise ValueError("Missing corresponding external control")
        self_games = observe(directory,variant)
        direct_deltas = [a-b for a,b in zip(pairs(points(rows)),pairs(points(baseline)))]
        print(variant, "self +/-/p", sign([x-.5 for x in pairs(points(self_games))]),
              "direct +/-/p", sign(direct_deltas))
    for test in ["clock","portable","minute"]:
        rows = observe("guard",test)
        terminal = Counter()
        for row in rows:
            n = int(row["plies"])
            color = "white" if row["a_white"]=="True" else "black"
            phase = "opening" if n<=24 else "middle" if n<=80 else "late"
            terminal[(color,phase,row["termination"],row["score"])] += 1
        print(test, "terminal ply buckets", dict(terminal))


if __name__ == "__main__":
    main()
