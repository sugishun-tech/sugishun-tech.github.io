#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run or resume the two fixed Stockfish 19 controls. See docs/confirmation.md."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import csv
import fcntl
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import platform
import random
import re
import sys
import time

import chess
import chess.pgn

import check_matches
import match

CONTROLS = {"short": "60+0.6", "long": "600+6"}
RESAMPLES = 20000
COMMON = {"Threads": 1, "Hash": 256, "MultiPV": 1}
SF_OPTIONS = COMMON | {"Ponder": False, "Skill Level": 20, "UCI_LimitStrength": False,
                       "UCI_Chess960": False, "nodestime": 0, "SyzygyPath": "<empty>",
                       "SyzygyProbeLimit": 0, "Move Overhead": 10}
ROOT = Path(__file__).resolve().parents[1]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def canonical_hash(data):
    return sha(json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":")))


SAMPLE_IDS = ROOT / "results/v9/learning/positions.sha256"
FIT_IDS = ROOT / "results/v901/learning/positions.sha256"


def ledgers():
    """Require both published runs and also include any later fit directories."""
    return sorted({SAMPLE_IDS, FIT_IDS, *(ROOT / "results").rglob("positions.sha256")})


def development_suites():
    return sorted((ROOT / "tools").glob("openings-*.txt"))


def plan(files, pairs, seed):
    """Exclude transpositions across both controls and the repository suites."""
    training = set()
    for path in ledgers():
        keys = path.read_text().splitlines()
        if not keys or not all(re.fullmatch("[0-9a-f]{64}", key) for key in keys):
            raise ValueError(f"Missing or invalid training position ledger: {path}")
        training.update(keys)
    seen = set()
    for path in development_suites():
        for line in path.read_text().splitlines():
            b = chess.Board()
            for move in line.partition("#")[0].split():
                b.push_uci(move)
            seen.add(b.epd())
    schedule = []
    for control, path in files.items():
        rng = random.Random(f"{seed}-{control}")
        entries = []
        for line in path.read_text(encoding="utf-8").splitlines():
            family, moves = line.split("\t")
            moves = " ".join(moves.split())
            if not family.strip() or not moves:
                raise ValueError(f"Empty family or moves: {line}")
            b = chess.Board()
            for move in moves.split():
                if not b.push_uci(move) or b.is_game_over(claim_draw=True):
                    raise ValueError(f"Null move or terminal opening: {line}")
            if sha(b.epd()) in training:
                raise ValueError("Opening overlaps a learning sample")
            if b.epd() in seen:
                raise ValueError(f"Duplicate or previously used opening: {line}")
            seen.add(b.epd())
            entries.append((family.strip(), moves))
        counts = Counter(f for f, _ in entries)
        if len(entries) != pairs or len(counts) < 2 or max(counts.values()) - min(counts.values()) > 1:
            raise ValueError(f"{path}: expected {pairs} openings balanced across families")
        rng.shuffle(entries)
        for family, moves in entries:
            pair = len(schedule) // 2 + 1
            first = bool(rng.getrandbits(1))
            for color in (first, not first):
                schedule.append(dict(control=control, pair=pair, family=family,
                                     opening=moves, a_white=color, cpu_a=len(schedule) % 2))
    return schedule


def hardware(cpus):
    allowed = sorted(os.sched_getaffinity(0))
    topology = {}
    for record in Path("/proc/cpuinfo").read_text().strip().split("\n\n"):
        fields = dict(line.split(":", 1) for line in record.splitlines() if ":" in line)
        fields = {k.strip(): v.strip() for k, v in fields.items()}
        if int(fields["processor"]) in cpus:
            topology[int(fields["processor"])] = [fields[k] for k in
                ("physical id", "core id", "model name", "flags")]
    if not set(cpus) <= set(allowed) or len({tuple(v[:2]) for v in topology.values()}) != 2:
        raise ValueError("Select two allowed CPUs on distinct physical cores")
    return dict(platform=platform.platform(), python=sys.version, chess=chess.__version__,
                affinity=allowed, topology=[topology[cpu] for cpu in cpus],
                ram_bytes=os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))


class Player(match._Engine):
    """Check UCI capabilities, settings barrier and active network before the game."""
    def __init__(self, command, options):
        self.probing = True
        self.transcript = []
        super().__init__(command, options, options["Threads"], options["Hash"])

    def read(self, deadline):
        line = super().read(deadline)
        if self.probing:
            self.transcript.append(line)
        return line

    def probe(self, side, cpu, spec):
        self.send("position startpos")
        move, _, _ = self.play("go depth 1", 30)
        self.probing = False
        expected = {k.lower(): str(v).lower() for k, v in spec["options"].items()}
        sent = {k.lower(): v.lower() for k, v in self.settings.items()}
        if (not chess.Board().parse_uci(move) or sent != expected or
                any("error" in line.lower() for line in self.transcript)):
            raise ValueError(f"Unexpected probe response or options: {self.transcript}")
        if side == "A":
            options = {line.split(" type ")[0][12:].lower() for line in self.transcript
                       if line.startswith("option name ")}
            if (self.name.lower().split()[:2] != ["cerebrum", spec["version"]] or
                    options != {"threads", "hash", "multipv", "clear hash"} or
                    any("NNUE" in line for line in self.transcript)):
                raise ValueError(f"Expected model-free cerebrum: {self.transcript}")
        elif (self.name != "Stockfish 19" or "info string Using 1 thread" not in self.transcript or
              not any(re.fullmatch("option name Skill Level .* max 20", line)
                      for line in self.transcript) or
              not any("NNUE evaluation using " + spec["network"] + " " in line
                      for line in self.transcript)):
            raise ValueError(f"Unexpected Stockfish identity, skill or network: {self.transcript}")
        for thread in Path(f"/proc/{self.proc.pid}/task").iterdir():
            if os.sched_getaffinity(int(thread.name)) != {cpu}:
                raise ValueError("Engine affinity mismatch")


def play(run, game):
    players = {}
    with ExitStack() as stack:
        for side in "AB":
            spec = run[side]
            if match._digest(spec["path"]) != spec["sha256"]:
                raise ValueError("Engine changed during run")
            cpu = run["cpus"][game["cpu_a"] ^ (side == "B")]
            cmd = ["taskset", "-c", str(cpu), "prlimit", "--as=2147483648", "--", spec["path"]]
            player = Player(cmd + spec["args"], spec["options"])
            stack.callback(player.close)
            player.probe(side, cpu, spec)
            players[side] = player
        # Fifty-move claims bound every possible game long before this sentinel.
        row = match._game(players, game["a_white"], game["opening"], game["pair"],
                          None, CONTROLS[game["control"]], sys.maxsize - 1, 1.)
        if row["termination"] == "ply cap":
            raise ValueError("Unexpected truncation")
        return dict(row=row, sha256_pgn=sha(row["pgn"]),
                    probe={s: p.transcript for s, p in players.items()})


def manifest(args):
    files = {"short": args.short, "long": args.long}
    engine, sf = str(args.engine.resolve()), str(args.stockfish.resolve())
    if match._digest(sf) != match.SF19["sha256"]:
        raise ValueError("Expected the official SF19 Linux x86-64 universal binary")
    if match._digest(engine) != args.engine_sha256:
        raise ValueError("Candidate differs from the precommitted executable")
    sources = [__file__, match.__file__, check_matches.__file__, chess.__file__, chess.pgn.__file__]
    return dict(A=dict(path=engine, sha256=args.engine_sha256, revision=args.revision,
                       version=(ROOT / "VERSION").read_text().strip(),
                       args=[], options=COMMON, network=None, sha256_network=None),
                B=dict(path=sf, args=[], options=SF_OPTIONS, **match.SF19),
                cpus=args.cpus, host=hardware(args.cpus), address_space_mib=2048,
                controls=CONTROLS, training_ids_sha256={str(p): match._digest(p) for p in ledgers()},
                development_sha256={p.name: match._digest(p) for p in development_suites()},
                scripts={str(path): match._digest(path) for path in sources},
                sha256_openings={k: match._digest(p) for k, p in files.items()},
                pairs_per_control=args.pairs, seed=args.seed, resamples=RESAMPLES,
                schedule=plan(files, args.pairs, args.seed))


def append(journal, **event):
    event["sha256_record"] = canonical_hash(event)
    journal.write(json.dumps(event, allow_nan=False) + "\n")
    journal.flush()
    os.fsync(journal.fileno())


def read_record(line):
    if not line.endswith("\n"):
        raise ValueError("Truncated journal record")
    event = json.loads(line)
    if event.pop("sha256_record", None) != canonical_hash(event):
        raise ValueError("Journal record checksum mismatch")
    return event


def resume(journal, run, quota, retry, out):
    """An append-only journal includes the frozen plan and all attempts."""
    journal.seek(0)
    first = journal.readline()
    if not first:
        append(journal, manifest=run, command=sys.argv)
    elif read_record(first)["manifest"] != run:
        raise ValueError("Conditions changed. Do not pool runs")
    size = 2 * run["pairs_per_control"]
    reports = {}
    results, pending = [], False
    for line in journal:
        event = read_record(line)
        i = len(results)
        if event["event"] == "report":
            if (pending or i != size * (len(reports) + 1) or
                    run["schedule"][i - 1]["control"] != event["control"]):
                raise ValueError("Duplicate or misplaced control report")
            reports[event["control"]] = event["summary"]
            continue
        if event["id"] != i or i >= len(run["schedule"]):
            raise ValueError("Duplicate, missing or unexpected game ID")
        if i // size != len(reports):
            raise ValueError("Missing control report before next game")
        if event["event"] == "start":
            if pending != bool(event.get("retry")):
                raise ValueError("Undocumented replay")
            pending = True
        else:
            if not pending or event["event"] != "finish":
                raise ValueError("Unmatched finish")
            game, row = run["schedule"][i], event["row"]
            clock = "%d+%d" % match._time_control(CONTROLS[game["control"]])
            if (canonical_hash(row) != event["sha256_row"] or
                    any(f'[{side}ClockMs "{clock}"]' not in row["pgn"] for side in ("White", "Black")) or
                    sha(row["pgn"]) != event["sha256_pgn"] or row["seed"] != game["pair"] or
                    row["opening"] != game["opening"] or row["a_white"] != game["a_white"] or
                    row["termination"] == "ply cap"):
                raise ValueError(f"Game {i} differs from its assignment or checksum")
            results.append(row)
            pending = False
    retry = retry.strip()
    if pending != bool(retry):
        raise ValueError("Only an interrupted game requires --retry-reason after investigation")
    for control in CONTROLS.keys() - reports.keys():
        if any((out / control).with_suffix(ext).exists() for ext in (".json", ".pgn", ".csv")):
            raise ValueError(f"{control}: output exists without a journal report")

    def complete(end):
        # Journal the analysis before export. A crash after this record only
        # requires rebuilding missing output files, never another bootstrap.
        rows = results[end-size:end]
        games = run["schedule"][end-size:end]
        control = games[0]["control"]
        inputs = canonical_hash([run, rows, games])
        if control not in reports:
            result = summary(run, rows, games)
            result["sha256_inputs"] = inputs
            append(journal, event="report", control=control, summary=result)
            reports[control] = result
            print(json.dumps(result))
        if reports[control]["sha256_inputs"] != inputs:
            raise ValueError("Recorded report differs from journal or plan")
        report(out / control, reports[control], rows)

    # Check all earlier receipts and files before spending more game time.
    for end in range(size, len(results) + 1, size):
        complete(end)
    for i in range(len(results), min(len(results) + quota, len(run["schedule"]))):
        append(journal, event="start", id=i, command=sys.argv, load=os.getloadavg(),
               timestamp=time.time(), retry=retry)
        retry = ""
        result = play(run, run["schedule"][i])
        append(journal, event="finish", id=i, timestamp=time.time(),
               sha256_row=canonical_hash(result["row"]), **result)
        results.append(result["row"])
        print(f"{i + 1}/{len(run['schedule'])} games recorded", flush=True)
        if len(results) % size == 0:
            complete(len(results))
    return results, [result["passed"] for result in reports.values()]


def lower_bound(pairs, seed):
    """Resample whole families with replacement, preserving scores of paired games."""
    grouped = defaultdict(list)
    for family, score in pairs:
        grouped[family].append(score)
    clusters = [(sum(values), len(values)) for values in grouped.values()]
    rng = random.Random(seed)
    samples = []
    for _ in range(RESAMPLES):
        total = count = 0
        for points, size in rng.choices(clusters, k=len(clusters)):
            total += points
            count += size
        samples.append(total / count)
    samples.sort()
    return samples[RESAMPLES // 20 - 1]


def summary(run, rows, games):
    control = games[0]["control"]
    if len(rows) != len(games) or len(rows) != 2 * run["pairs_per_control"]:
        raise ValueError("Incomplete control")
    scores = [r["score"] for r in rows]
    pairs = [(games[i]["family"], (scores[i] + scores[i + 1]) / 2)
             for i in range(0, len(scores), 2)]
    faults = {side: Counter(r["termination"] for r in rows if r["fault"] == side)
              for side in "AB"}
    seed = f"{run['seed']}-{control}-bootstrap"
    lower = lower_bound(pairs, seed)
    score = sum(scores) / len(scores)
    passed = len(pairs) >= 500 and score >= .65 and lower > .60 and not faults["A"]
    return dict(settings=dict(games=len(rows), pairs_unique=True, tc=CONTROLS[control]),
                finished=True, distinct_openings=len(pairs), score=score,
                wins=scores.count(1), draws=scores.count(.5), losses=scores.count(0),
                terminations=Counter(r["termination"] for r in rows), faults=faults,
                pentanomial=[sum(v == i / 4 for _, v in pairs) for i in range(5)],
                families=len({f for f, _ in pairs}), bootstrap_seed=seed, resamples=RESAMPLES,
                lower95=lower, gap_to_65_pp=100 * (.65 - score), passed=passed)


def report(prefix, analysis, rows):
    """Reconstruct the expected exports from the journal, including the decision."""
    pgn = "".join(row["pgn"] + "\n\n" for row in rows)
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=[k for k in rows[0] if k != "pgn"],
                            lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row[k] for k in writer.fieldnames})
    table = stream.getvalue()
    result = dict(analysis, sha256_pgn=sha(pgn), sha256_csv=sha(table))
    for suffix, text in ((".pgn", pgn), (".csv", table), (".json", json.dumps(result, indent=2) + "\n")):
        destination = prefix.with_suffix(suffix)
        if destination.exists():
            if destination.read_bytes() != text.encode():
                raise ValueError(f"{destination}: export differs from journal")
        else:
            tmp = destination.with_suffix(suffix + ".tmp")
            tmp.write_bytes(text.encode())
            tmp.replace(destination)
    check_matches.verify(prefix, clocks=True)


def verdict(results):
    if False in results:
        return "below target"
    return "achieved" if len(results) == len(CONTROLS) and all(results) else "unverified"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("engine", "stockfish", "short", "long", "out"):
        p.add_argument("--" + key, required=True, type=Path)
    p.add_argument("--revision", required=True, help="full candidate source commit SHA")
    p.add_argument("--engine-sha256", required=True, help="candidate digest frozen before opening selection")
    p.add_argument("--cpus", required=True, type=int, nargs=2)
    p.add_argument("--pairs", type=int, default=500, help="per control")
    p.add_argument("--seed", type=int, default=81019)
    p.add_argument("--quota", type=int, default=sys.maxsize, help="new games this invocation")
    p.add_argument("--retry-reason", default="", help="document a verified infrastructure interruption")
    args = p.parse_args()
    if (args.pairs < 500 or args.quota < 0 or not re.fullmatch("[0-9a-f]{40}", args.revision)
            or not re.fullmatch("[0-9a-f]{64}", args.engine_sha256)):
        p.error("Require >=500 pairs per control, nonnegative quota, full source commit and binary SHA-256")
    args.out.mkdir(parents=True, exist_ok=True)
    ledger = args.out / "journal.jsonl"
    if not ledger.exists() and any(args.out.iterdir()):
        p.error("Use an empty directory or resume an existing journal")
    with ledger.open("a+", encoding="utf-8") as journal:
        fcntl.flock(journal, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run = manifest(args)
        other_cpus = set(run["host"]["affinity"]) - set(args.cpus)
        if other_cpus:
            os.sched_setaffinity(0, other_cpus)
        rows, results = resume(journal, run, args.quota, args.retry_reason, args.out)
        for index, control in enumerate(CONTROLS):
            start = index * 2 * args.pairs
            end = start + 2 * args.pairs
            if len(rows) < end:
                print(control, max(0, end - max(start, len(rows))), "games remaining")
        print(verdict(results))


if __name__ == "__main__":
    main()
