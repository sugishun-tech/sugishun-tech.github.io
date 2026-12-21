#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Fixed L2 self-play experiment. Run from a trusted local source checkout."""
import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"
INPUTS = [ENGINE / f"{part}.{ext}" for part in ("board", "eval", "search")
          for ext in ("cpp", "hpp")] + [ROOT / "learning" / f
                                      for f in ("selfplay.cpp", "check.cpp", "train.py")]
FLAGS = ["g++", "-std=c++20", "-O3", "-Wall", "-Wextra", "-Wpedantic", "-Iengine"]


# Term indices in eval.hpp. Each feature has an opening and an ending weight.
RESTRICTED = (8, 9, 10, 11, 25, 28, 30, 31)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def source_hashes():
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in INPUTS}


@dataclass(frozen=True)
class Sample:
    game: int
    ply: int
    key: str
    fen: str
    depth: int
    target: int
    baseline: int
    x: tuple


def vector(fen, phase, diff):
    sign = 1 if fen.split()[1] == "w" else -1
    return tuple(int(v) * sign * p for v in diff for p in (phase, 24 - phase))


def parse(data):
    first, *rows = data.splitlines()
    tag, *weights = first.split("\t")
    if tag != "W" or len(weights) != 64:
        raise ValueError("wrong model layout")
    samples, games = [], {}
    for line in rows:
        kind, num, *columns = line.split("\t")
        game = int(num)
        if game != len(games):
            raise ValueError("game order, duplication or provenance error")
        if kind == "G":
            reason, actual, labels, moves = columns
            games[game] = (reason, int(actual), int(labels), moves)
            continue
        ply, key, fen, depth, score, base, phase, *diff = columns
        phase = int(phase)
        if (kind != "S" or len(diff) != 32 or not 0 <= phase <= 24
                or not 12 <= int(ply) < 96 or int(ply) % 4 != game % 4
                or int(depth) < 3 or abs(int(score)) > 1500
                or (samples and samples[-1].game == game and int(ply) <= samples[-1].ply)):
            raise ValueError("unexpected feature dimensions or sample schedule")
        x = vector(fen, phase, diff)
        samples.append(Sample(game, int(ply), key, fen, int(depth), int(score), int(base), x))
    if set(games) != set(range(160)):
        raise ValueError("incomplete games")
    return list(map(int, weights)), samples, games


def predict(row, weights):
    return quantize(dot(row, weights))


def dot(row, weights):
    return sum(a * b for a, b in zip(row.x, weights, strict=True))


def quantize(total):
    return max(-20000, min(20000, (1 if total >= 0 else -1) * (abs(total) // 24)))


def loss(error):
    # Twice Huber to keep the full optimization in exact integer arithmetic.
    a = abs(error)
    return a * a if a <= 64 else 128 * (a - 32)


def fit(rows, start, terms=RESTRICTED):
    weights = start.copy()
    totals = [dot(r, start) for r in rows]
    for _ in range(4):
        for i, w in enumerate(weights):
            if i // 2 not in terms:
                continue
            radius = max(1, abs(start[i]) // 5)
            costs = []
            for delta in (0, -1, 1, -2, 2):
                value = w + delta
                if abs(value - start[i]) > radius:
                    continue
                cost = sum(loss(quantize(t + delta * r.x[i]) - r.target)
                           for t, r in zip(totals, rows, strict=True))
                cost += 48 * (value - start[i]) ** 2
                costs.append((cost, value))
            weights[i] = min(costs, key=lambda c: c[0])[1]
            if weights[i] != w:
                totals = [t + (weights[i] - w) * r.x[i]
                          for t, r in zip(totals, rows, strict=True)]
    if totals != [dot(r, weights) for r in rows]:
        raise ValueError("incremental optimizer diverged")
    return weights


def metrics(rows, weights):
    errors = [predict(r, weights) - r.target for r in rows]
    return {"count": len(errors), "mae_cp": sum(map(abs, errors)) / len(errors),
            "rmse_cp": (sum(e * e for e in errors) / len(errors)) ** 0.5}


def export(folder, fitted):
    pairs = [f"    {{{a}, {b}}}" for a, b in zip(fitted[::2], fitted[1::2], strict=True)]
    header = ("// SPDX-License-Identifier: GPL-3.0-only\n"
              "constexpr std::array<Weight, TermCount> weights{{\n"
              + ",\n".join(pairs) + "\n}};\n")
    (folder / "fitted.hpp").write_text(header)
    text = (ENGINE / "eval.cpp").read_text()
    begin, end = "// BEGIN COEFFICIENTS", "// END COEFFICIENTS"
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError("missing coefficient boundaries")
    source = text[:text.index(begin)] + '#include "fitted.hpp"\n' + text[text.index(end) + len(end):]
    (folder / "eval.cpp").write_text(source)


def build(folder, name, sources):
    binary = folder / name
    subprocess.run([*FLAGS, *sources, "-o", binary], cwd=ROOT, check=True)
    return binary


def verify_trace(exe, samples, games):
    moves = "".join(g[3] + "\n" for g in games.values())
    rows = subprocess.check_output([exe, "--replay"], input=moves, text=True).splitlines()
    schedule = ((game, ply) for game, g in games.items() for ply in range(len(g[3].split())))
    positions = dict(zip(schedule, rows, strict=True))
    for r in samples:
        fen, ep = positions[(r.game, r.ply)].split("\t")
        fields = fen.split()[:4]
        if ep == "0":
            fields[-1] = "-"
        if r.fen != fen or r.key != " ".join(fields):
            raise ValueError(f"sample identity mismatch in game {r.game}, ply {r.ply}")
    return len(positions)


def check(exe, samples, weights, base):
    probes = "".join(r.fen + "\n" for r in samples)
    scores = subprocess.check_output([exe], input=probes, text=True)
    children = 0
    for row, line in zip(samples, scores.splitlines(), strict=True):
        score, n, phase, *diff = map(int, line.split())
        if (vector(row.fen, phase, diff) != row.x or score != predict(row, weights)
                or (base and score != row.baseline)):
            raise ValueError(f"{exe.name} parity failed at {row.fen}")
        children += n
    return children


def split(samples):
    counts = Counter(r.key for r in samples)
    unique = [r for r in samples if counts[r.key] == 1]
    train = [r for r in unique if r.game % 5]
    valid = [r for r in unique if not r.game % 5]
    if (not train or not valid or {r.key for r in train} & {r.key for r in valid}
            or {r.game for r in train} & {r.game for r in valid}):
        raise ValueError("empty split or leakage")
    return train, valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a new directory")
    folder = parser.parse_args().output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    sources = source_hashes()
    exe = build(folder, "selfplay", ["learning/selfplay.cpp", "engine/board.cpp",
                                     "engine/eval.cpp", "engine/search.cpp"])
    start = time.monotonic()
    raw = subprocess.check_output([exe])
    seconds = time.monotonic() - start
    (folder / "samples.tsv").write_bytes(raw)
    initial, samples, games = parse(raw.decode("ascii"))
    base = build(folder, "base", ["learning/check.cpp", "engine/board.cpp", "engine/eval.cpp"])
    plies = verify_trace(base, samples, games)
    children = check(base, samples, initial, True)
    train, valid = split(samples)
    hashes = sorted({digest(r.key.encode("ascii")) for r in samples})
    (folder / "positions.sha256").write_text("".join(h + "\n" for h in hashes))
    start = time.monotonic()
    weights = fit(train, initial)
    full = fit(train, initial, range(32))
    fit_seconds = time.monotonic() - start
    export(folder, weights)
    learned = build(folder, "learned", ["learning/check.cpp", "engine/board.cpp", folder / "eval.cpp"])
    if check(learned, samples, weights, False) != children:
        raise ValueError("changed move count")
    models = {"base": initial, "restricted": weights, "full": full}
    per_game = ["game,rows,base_abs_cp_sum,restricted_abs_cp_sum,full_abs_cp_sum"]
    for game in sorted({r.game for r in valid}):
        group = [r for r in valid if r.game == game]
        totals = [sum(abs(predict(r, w) - r.target) for r in group) for w in models.values()]
        per_game.append(",".join(map(str, [game, len(group), *totals])))
    (folder / "validation.csv").write_text("\n".join(per_game) + "\n")
    if sources != source_hashes():
        raise ValueError("source drifted during training, discard this run")
    report = {
        "experiment": "L2", "sources_sha256": sources, "flags": FLAGS,
        "seed_plus_game_id": 217001, "games": len(games),
        "termination": dict(Counter(g[0] for g in games.values())),
        "player_nodes": sum(g[1] for g in games.values()),
        "teacher_nodes": sum(g[2] for g in games.values()),
        "completed_label_depth": dict(Counter(r.depth for r in samples)),
        "samples": len(samples), "repeated_rows_excluded": len(samples) - len(train) - len(valid),
        "training_game_ids": sorted({r.game for r in train}),
        "validation_game_ids": sorted({r.game for r in valid}),
        "replayed_plies": plies, "unlocked_term_indices": RESTRICTED,
        "checks_per_evaluator": {"parents": len(samples), "children": children,
                                 "special_moves": 7, "score_mismatches": 0},
        "coefficients_changed": sum(a != b for a, b in zip(initial, weights, strict=True)),
        "training": {name: metrics(train, w) for name, w in models.items()},
        "validation": {name: metrics(valid, w) for name, w in models.items()},
        "outputs_sha256": {f: digest((folder / f).read_bytes())
                           for f in ("samples.tsv", "positions.sha256", "fitted.hpp", "eval.cpp",
                                     "validation.csv")},
    }
    (folder / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"generation {seconds:.3f}s, fit {fit_seconds:.3f}s")
    print("validation", report["validation"])


if __name__ == "__main__":
    main()
