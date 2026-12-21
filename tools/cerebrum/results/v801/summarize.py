#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Descriptive analysis for the 0.8.1 development games. Run from any directory."""
from collections import Counter
import csv
from pathlib import Path
import random
from statistics import mean

HERE = Path(__file__).resolve().parent


def lower(values):
    rng = random.Random(80115)
    n = len(values)
    return sorted(sum(rng.choices(values, k=n)) / n for _ in range(20000))[999]


def sign_flip(delta):
    # Exact one-sided randomization test, including tied samples.
    ways = Counter({0: 1})
    for d in delta:
        prev, ways = ways, Counter()
        for x, count in prev.items():
            ways[x+d] += count
            ways[x-d] += count
    return sum(c for s, c in ways.items() if s >= sum(delta)) / 2**len(delta)


def wdl(rows):
    return "/".join(str(sum(float(r["score"]) == s for r in rows)) for s in (1, .5, 0))


def analyze(names):
    rows = []
    for name in names:
        with (HERE / (name + ".csv")).open() as f:
            rows.extend(csv.DictReader(f))
    pairs = {}
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        key = a["opening"]
        if key != b["opening"] or a["a_white"] == b["a_white"] or key in pairs:
            raise ValueError(name)
        pairs[key] = (float(a["score"]) + float(b["score"])) / 2
    print(f"{names[0]:19} {len(pairs):3} {wdl(rows):10}", end=" ")
    for color in ("True", "False"):
        print(f"{wdl([r for r in rows if r['a_white'] == color]):10}", end=" ")
    faults = Counter(r["fault"] for r in rows)
    print(f'{faults["A"]}/{faults["B"]} {mean(pairs.values()):9.3%} {lower(list(pairs.values())):9.3%}')
    return pairs


def contrast(name, old, new):
    if old.keys() != new.keys():
        raise ValueError(name)
    diff = [new[k] - old[k] for k in old]
    print(f"{name:12} {mean(diff):+9.3%} {lower(diff):+9.3%} {sign_flip(diff):.5f}",
          sum(d > 0 for d in diff), diff.count(0), sum(d < 0 for d in diff))


if __name__ == "__main__":
    print("First block ID      pairs W/D/L      White      Black      A/B     Score   Lower95")
    scores = {n: analyze([n]) for n in ("base", "old", "release", "duel", "duel-b", "duel-ab")}
    analyze(["rapid-0", "rapid-1"])
    trials = {n: analyze([f"trial-{n}-{i}" for i in range(4)]) for n in ("baseline", "A", "B", "AB", "C")}
    portable = {n: analyze([f"portable-{n}-{i}" for i in range(2)]) for n in ("old", "new", "final")}
    print("Paired delta     Mean   Lower95   p(+)   better/tied/worse")
    contrast("release", scores["old"], scores["release"])
    for n in ("A", "B", "AB", "C"):
        contrast(n, trials["baseline"], trials[n])
    contrast("compact", portable["old"], portable["new"])
    contrast("portable", portable["old"], portable["final"])
    for letter in "ac":
        with (HERE / "dev" / f"nodes-{letter}.csv").open() as f:
            print("4000 nodes", letter.upper(), wdl(list(csv.DictReader(f))))
