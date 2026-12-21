# SPDX-License-Identifier: GPL-3.0-only
"""Verify 0.9.1 development games, endpoints, paired tests and search signatures."""
from collections import Counter
import csv
import hashlib
from functools import lru_cache
import json
from pathlib import Path
import random
from statistics import median

import chess

import check_matches
import match
from verify_migration import pairs, points, sign

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/v901"
RUN = json.loads((DATA / "builds.json").read_text())
BUILDS = RUN["builds_sha256"]


def require(ok, name):
    if not ok:
        raise ValueError(f"Inconsistent evidence: {name}")


@lru_cache(None)
def pool(name):
    path = ROOT / name if name.endswith(".txt") else name
    return match.openings(path)


def group(folder, engine, count, clock, direct=True, parts=1):
    rows = []
    for index in range(parts):
        name = f"p{index}-{engine}" if parts > 1 else engine
        base = DATA / folder / name
        data = json.loads(base.with_suffix(".json").read_text())
        config = data["settings"]
        first = "HEAD" if engine == "base" else engine
        opponent = match.SF19["sha256"] if direct else BUILDS["HEAD"]
        require(data["sha256_a"] == BUILDS[first] and data["sha256_b"] == opponent, base)
        old = (folder == "external" or (folder == "minute" and name == "base") or
               (folder == "self" and name in ("A", "B", "L")))
        require(data["sha256_driver"] == RUN["drivers_sha256"][0 if old else 1], base)
        require(all(data.get("sha256_" + suffix) for suffix in ("pgn", "csv")), base)
        require(config["games"] == count // parts and config["tc"] == clock
                and config["time_ratio"] == 1 and config["pairs_unique"]
                and config["threads"] == 1 and config["hash"] == (256 if direct else 16), base)
        cpus = config.get("pair_cpus", config.get("cpus"))
        require(len(cpus) == len(set(cpus)) and set(cpus) <= set(data["affinity"]), base)
        source = pool(config["suite"])
        require(hashlib.sha256("\n".join(source).encode()).hexdigest() ==
                data["sha256_openings"], base)
        expected = random.Random(config["seed"]).sample(source, count // (2*parts))
        with base.with_suffix(".csv").open() as stream:
            games = list(csv.DictReader(stream))
        require([r["opening"] for r in games[::2]] == expected, base)
        for i, row in enumerate(games):
            seed = config["seed"] + i // 2
            first_white = random.Random(seed).getrandbits(1)
            require(int(row["seed"]) == seed and
                    (row["a_white"] == "True") == bool(first_white ^ (i % 2)), base)
            flags = dict(Hash=str(config["hash"]), MultiPV="1", Threads="1")
            require(json.loads(row["A_options"]) == flags, base)
            if direct:
                flags.update({"Ponder":"false", "Skill Level":"20",
                              "UCI_LimitStrength":"false", "SyzygyProbeLimit":"0"})
                require(data["engines"]["B"]["embedded"] == match.SF19, base)
            require(json.loads(row["B_options"]) == flags, base)
        check_matches.verify(base, clocks=True)
        rows.extend(games)
    require(len(rows) == count and len({r["opening"] for r in rows}) * 2 == count, folder)
    return rows


def opening_ids(rows):
    return [(r["opening"], r["a_white"]) for r in rows]


def describe(name, rows, reference=None):
    if reference:
        require(opening_ids(rows) == opening_ids(reference), name)
    scores = points(rows)
    opposite = pairs(points(reference)) if reference else [.5] * (len(rows) // 2)
    test = sign([x-y for x, y in zip(pairs(scores), opposite, strict=True)])
    loss = Counter()
    for r in rows:
        if float(r["score"]) == 0:
            length = int(r["plies"])
            loss[("W" if r["a_white"] == "True" else "B",
                  "early" if length <= 24 else "middle" if length <= 80 else "late",
                  r["termination"])] += 1
    faults = Counter(r["fault"] for r in rows if r["fault"])
    depth = [sum(int(r[k+"_depth"]) for r in rows)/sum(int(r[k+"_infos"]) for r in rows)
             for k in "AB"]
    print("SUMMARY", name, [scores.count(x) for x in [1, .5, 0]], sum(scores)/len(scores),
          "sign", test, "faults", dict(faults), "depth", depth, "losses", dict(loss))


def profiles():
    rows = [json.loads(r) for r in (DATA / "paired.jsonl").read_text().splitlines()]
    d = {(r["exe"], r["fixture"], r["state"], r["cycle"]): r for r in rows}
    require(len(d) == len(rows) == 192, "profile length")
    for fixture in [0, 1]:
        for state in ["cold", "warm"]:
            work = {(r["best"], r["nodes"], r["pv_sha256"]) for r in rows
                    if r["fixture"] == fixture and r["state"] == state}
            require(len(work) == 1, "profile work")
            for before, after in [("base-portable", "cerebrum"), ("HEAD", "cerebrum-native")]:
                a, b = [[d[name,fixture,state,i] for i in range(12)] for name in (before, after)]
                target = "final" if after == "cerebrum-native" else "portable"
                require(all(x["sha256"] == BUILDS[before] for x in a)
                        and all(x["sha256"] == BUILDS[target] for x in b), "paired digest")
                ratios = [median(y[k]/x[k] for x,y in zip(a,b)) for k in ("wall_ms", "cpu_ms")]
                print("PROFILE", after, fixture, state, ratios)
    eq = json.loads((DATA / "equivalence.json").read_text())
    require(eq["histories"] == 256 and eq["seed"] == 901325 and
            set(eq["executables"].values()) == {BUILDS[k] for k in
            ("base-portable", "HEAD", "portable", "final")}, "equivalence")


def main():
    require(match._digest(ROOT / "docs/origin.sha256") == RUN["source_ledger"], "source ledger")
    for tool, digest in RUN["verification_sha256"].items():
        require(match._digest(ROOT / "tools" / (tool + ".py")) == digest, tool)
    require(match._digest(match.__file__) == RUN["drivers_sha256"][1], "driver")
    profiles()
    training = set()
    for run in ("v9", "v901"):
        sample = ROOT / "results" / run / "learning/positions.sha256"
        training.update(sample.read_text().splitlines())
    for current in ("train", "test", "v2", "v3", "v4"):
        for moves in pool(current):
            b = chess.Board()
            for token in moves.split():
                b.push_uci(token)
            require(hashlib.sha256(b.epd().encode()).hexdigest() not in training, current)
    total = 0
    suites = set()
    for folder, variants in (("external", ["A", "B", "AB"]), ("external2", ["A", "C", "AC"]),
                             ("compare", ["final"])):
        ref = group(folder, "HEAD", 16, "1+0.01", parts=8)
        total += len(ref)
        describe(folder + "/HEAD", ref)
        require(suites.isdisjoint(opening_ids(ref)), "reused development screen")
        suites.update(opening_ids(ref))
        for name in variants:
            rows = group(folder, name, 16, "1+0.01", parts=8)
            total += len(rows)
            describe(folder + "/" + name, rows, ref)
    for folder, variants, size in [("self", ["A","B","AB","L","final"], 48),
                                   ("self2", ["C","AC"], 64), ("replicate", ["final"], 48)]:
        ref = None
        for name in variants:
            rows = group(folder, name, size, "1+0.01", False)
            if ref is None:
                require(suites.isdisjoint(opening_ids(rows)), "reused self opening")
                suites.update(opening_ids(rows))
                ref = rows
            require(opening_ids(ref) == opening_ids(rows), folder)
            total += len(rows)
            describe(folder + "/" + name, rows)
    longer = group("longer", "AC", 64, "2+0.02", False)
    require(suites.isdisjoint(opening_ids(longer)), "reused longer self-play opening")
    total += len(longer)
    describe("longer/AC", longer)
    before = group("minute", "base", 2, "60+0.6")
    after = group("minute", "final", 2, "60+0.6")
    long = group("long", "final", 2, "600+6")
    require(set(opening_ids(long)).isdisjoint(opening_ids(after)), "long pair")
    describe("minute/base", before)
    describe("minute/final", after, before)
    describe("long/final", long)
    total += len(before) + len(after) + len(long)
    require(total == 2 * sum(json.loads(p.with_suffix(".json").read_text())["pairs"]
                             for p in DATA.glob("*/*.pgn")), "unverified records")
    print("Total verified development games", total)


if __name__ == "__main__":
    main()
