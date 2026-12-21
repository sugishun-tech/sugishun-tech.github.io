# SPDX-License-Identifier: GPL-3.0-only
"""Reconstruct independent timed searches by node count. Diagnostics only, never training."""
import argparse
import csv
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import tempfile
import time

from diagnose import ROOT, HEADER, request, replay, sha
import chess.pgn

SOURCE_DIGEST = "4fe827983f683d68fdfb40ccb402a48ecda097eec69272b68447dcc69d75df2d"
MINUTE = ROOT / "results/v901/minute"
TRACE = r"""
        if (!ply) {
            // Cumulative counts at the end of each root branch.
            std::cout << "info string ordered " << depth << ' ' << uci(m) << ' '
                      << priority[i] << ' ' << stats.nodes << ' ' << stats.cutoffs << ' '
                      << stats.hits << ' ' << time_ms() << ' ';
            if (aborted) std::cout << "unfinished";
            else std::cout << (score <= alpha ? "<=" : "=") << score;
            std::cout << '\n';
        }
"""


def compile_pair(source, tmp, expected, ledger_hash):
    ledger = source / "docs/origin.sha256"
    if sha(ledger) != ledger_hash:
        raise ValueError("Unexpected source ledger")
    for line in ledger.read_text().splitlines():
        digest, name = line.split()
        if sha(source / name) != digest:
            raise ValueError(name)
        (tmp / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(source / name, tmp / name)
    subprocess.run(["make", "-s", "native"], cwd=tmp, check=True)
    original = tmp / "reference"
    (tmp / "cerebrum-native").rename(original)
    if sha(original) != expected:
        raise ValueError("The original native build must match the development pair")
    path = tmp / "engine/search.cpp"
    code = path.read_text()
    needle = "        // The mover can also claim"
    if code.count(needle) != 1:
        raise ValueError("Unknown search implementation")
    path.write_text("#include <iostream>\n" + code.replace(needle, TRACE + needle))
    subprocess.run(["make", "-s", "native"], cwd=tmp, check=True)
    return original, tmp / "cerebrum-native"


def decisions(game, side):
    board = game.board()
    opening = game.headers["OpeningMoves"].split()
    moves, relevant = [], []
    for ply, node in enumerate(game.mainline(), 1):
        if ply <= len(opening):
            if node.move.uci() != opening[ply - 1]:
                raise ValueError("Opening changed")
        elif (side == "White") == board.turn:
            w, b, depth, count, unit, score = HEADER.fullmatch(node.comments[0]).groups()
            relevant.append(dict(ply=ply, white_ms=int(w), black_ms=int(b),
                                 match_ms=round(1000 * node.emt()), depth=int(depth),
                                 nodes=int(count), unit=unit, score=int(score),
                                 played=node.move.uci(), legal=[m.uci() for m in board.legal_moves]))
        board.push(node.move)
        moves.append(node.move.uci())
    return moves, relevant


def select(own):
    worst = None
    for i, (before, after) in enumerate(zip(own, own[1:])):
        if before["unit"] != "cp":
            continue
        if after["unit"] == "mate":
            if after["score"] < 0:
                return i
            continue
        drop = before["score"] - after["score"]
        if drop >= 75 or before["score"] > -100 >= after["score"]:
            return i
        if worst is None or drop > worst[0]:
            worst = (drop, i)
    if worst is None:
        raise ValueError("No comparable pre-mate decisions")
    return worst[1]


def warm(proc, moves, root, multiplier):
    cap = root["nodes"] * multiplier
    history = " ".join(moves[:root["ply"]-1])
    start = time.monotonic()
    lines = request(proc, "position startpos moves " + history + f"\neval\ngo nodes {cap}", "bestmove")
    result = dict(cap=cap, wall_ms=round(1000 * (time.monotonic() - start), 3),
                  order=[], iterations=[])
    reports = [s for s in lines if s.startswith("info depth ")]
    for line in lines:
        tokens = line.split()
        if line.startswith("info string evaluation cp "):
            result["static_cp"] = int(tokens[-1])
        elif line.startswith("info string ordered "):
            depth, move, priority, nodes, cuts, hits, ms, bound = tokens[3:]
            result["order"].append([int(depth), move, int(priority), int(nodes),
                                    int(cuts), int(hits), int(ms), bound])
        elif line.startswith("info string cutoffs "):
            result.update({k: int(v) for k, v in zip(tokens[2::2], tokens[3::2])})
    # The last report repeats the last completed PV but includes unfinished work.
    for report in reports[:-1]:
        words = report.split()
        item = {k: int(words[words.index(k)+1]) for k in ("depth", "seldepth", "nodes", "time")}
        s = words.index("score")
        item.update(unit=words[s+1], score=int(words[s+2]), pv=" ".join(words[words.index("pv")+1:]))
        result["iterations"].append(item)
    end = [it for it in result["iterations"] if it["nodes"] <= root["nodes"]][-1]
    if (any(end[key] != root[key] for key in ("depth", "unit", "score"))
            or end["pv"].split()[0] != root["played"] or result["visited"] < root["nodes"]):
        raise ValueError(f"Could not reproduce ply {root['ply']} with its recorded work")
    return result


def analyze(trace, reference, game, side):
    moves, own = decisions(game, side)
    marker = index = select(own)
    while index >= 0 and len(own[index]["legal"]) < 2:
        index -= 1
    if index < 0:
        raise ValueError("Only forced replies")
    root = own[index]
    history, played = moves[:root["ply"]-1], root["played"]
    result = dict(side=side, marker=own[marker]["ply"], ply=root["ply"],
                  history=" ".join(history), prefix=own[:index], root=root,
                  following=own[marker+1])
    request(trace, "ucinewgame\nisready", "readyok")
    for item in result["prefix"]:
        item.pop("legal")
        previous = warm(trace, moves, item, 1)
        item.update(replayed_ms=previous["wall_ms"], pv=previous["iterations"][-1]["pv"])
    result["following"].pop("legal")
    result["deeper"] = deep = warm(trace, moves, root, 4)
    alternatives = [it["pv"].split()[0] for it in deep["iterations"][::-1]]
    alternative = next((m for m in alternatives if m != played), None)
    if not alternative:
        other = " ".join(m for m in root["legal"] if m != played)
        request(reference, "ucinewgame\nisready", "readyok")
        reports = request(reference, "position startpos moves " + result["history"]
                          + f"\ngo nodes {deep['cap']} searchmoves {other}", "bestmove")
        result["excluding_played"] = reports
        alternative = reports[-1].split()[1]
    if alternative == played or alternative not in root["legal"]:
        raise ValueError("No legal alternative")
    for label, move in (("actual", played), ("alternative", alternative)):
        result[label] = replay(reference, history, 111, deep["cap"], move)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="root of the matching independent source tree")
    parser.add_argument("output", type=Path, help="unused JSON Lines output path")
    parser.add_argument("--release", action="store_true", help="replay 0.9.1 instead of 0.9.0")
    args = parser.parse_args()
    pair = MINUTE / ("final" if args.release else "base")
    version = "0.9.1" if args.release else "0.9.0"
    builds = json.loads((MINUTE.parent / "builds.json").read_text())
    ledger = builds["source_ledger"] if args.release else SOURCE_DIGEST
    meta = json.loads(pair.with_suffix(".json").read_text())
    if not meta["finished"] or meta["pairs"] != 1 or meta["settings"]["seed"] != 901321:
        raise ValueError("Expected development pair")
    for ext in ("csv", "pgn"):
        if sha(pair.with_suffix("." + ext)) != meta["sha256_" + ext]:
            raise ValueError("Match hash mismatch")
    with tempfile.TemporaryDirectory() as tmp:
        original, traced = compile_pair(args.source, Path(tmp), meta["sha256_a"], ledger)
        common = dict(text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        with subprocess.Popen([original], **common) as ref, subprocess.Popen([traced], **common) as trace, \
                pair.with_suffix(".csv").open() as c, pair.with_suffix(".pgn").open() as p, \
                args.output.open("x") as out:
            for proc in (ref, trace):
                if f"id name cerebrum {version}" not in request(proc, "uci", "uciok"):
                    raise ValueError("Wrong engine")
                request(proc, f"setoption name Hash value {meta['settings']['hash']}\nisready", "readyok")
            for row in csv.DictReader(c):
                game = chess.pgn.read_game(p)
                side = "White" if row["a_white"] == "True" else "Black"
                if (game.errors or game.headers["Result"] != row["result"]
                        or game.headers[side] != f"A cerebrum {version}"):
                    raise ValueError("Game mismatch")
                result = analyze(trace, ref, game, side)
                result.update(sha256_a=sha(original), sha256_trace=sha(traced),
                              affinity=sorted(os.sched_getaffinity(0)))
                print(json.dumps(result, separators=(",", ":")), file=out, flush=True)
            if chess.pgn.read_game(p):
                raise ValueError("Extra game")
            for proc in (ref, trace):
                print("quit", file=proc.stdin, flush=True)
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    print("Compile and replay CPU seconds", usage.ru_utime + usage.ru_stime)


if __name__ == "__main__":
    main()
