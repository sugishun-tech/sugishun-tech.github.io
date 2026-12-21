#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check paired game records independently of the match driver."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import re
from pathlib import Path
import chess
import chess.pgn


def verify_clocks(game, row):
    """Allow millisecond rounding of PGN clocks and truncation in UCI go."""
    opening = len(row['opening'].split())
    times, increments = [], []
    for color in ("White", "Black"):
        base, inc = map(int, game.headers[color + "ClockMs"].split("+"))
        times.append(base)
        increments.append(inc)
    initial = times.copy()
    sides = ("A", "B") if str(row["a_white"]) == "True" else ("B", "A")
    counts = [0, 0]
    nodes = [0, 0]
    for i, node in enumerate(game.mainline()):
        if i < opening:
            continue
        text = " ".join(node.comments) if hasattr(node, "comments") else node.comment
        trace = re.search(r"\bwtime (\d+) btime (\d+) depth (?:\d+|\?) nodes (\d+|\?)", text)
        if not trace or node.clock() is None or node.emt() is None:
            raise ValueError(f"Missing clock or search record at ply {i+1}")
        for side, sent in enumerate(map(int, trace.groups()[:2])):
            if sent < 1 or not 0 <= max(1, times[side]) - sent <= 1:
                raise ValueError(f"Incorrect input clock at ply {i+1}")
        side = i % 2
        after = round(node.clock() * 1000)
        elapsed = round(node.emt() * 1000)
        if abs(times[side] + increments[side] - elapsed - after) > 1:
            raise ValueError(f"Incorrect elapsed time at ply {i+1}")
        times[side] = after
        counts[side] += 1
        nodes[side] += 0 if trace[3] == "?" else int(trace[3])
    for i, side in enumerate(sides):
        total = initial[i] + increments[i] * counts[i] - times[i]
        if (abs(total - float(row[side + "_ms"])) > .501 or
                counts[i] != int(row[side + "_moves"]) or nodes[i] != int(row[side + "_nodes"])):
            raise ValueError(f"Incorrect clock or search totals for {side}")


def verify(prefix, clocks=False):
    with prefix.with_suffix('.json').open() as f:
        summary = json.load(f)
    for ext in ("pgn", "csv"):
        digest = summary.get("sha256_" + ext)
        if digest and hashlib.sha256(prefix.with_suffix("." + ext).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{prefix}: {ext} checksum mismatch")
    with prefix.with_suffix('.csv').open() as f:
        games = list(csv.DictReader(f))
    target = summary["settings"]["games"]
    stopped = summary.get("sprt", {}).get("decision") in ("H0", "H1")
    if (not summary['finished'] or not games or len(games) % 2 or len(games) > target
            or (not stopped and len(games) != target)):
        raise ValueError(f'{prefix}: incomplete match')
    scores = []
    pairs = [0] * 5
    openings = set()
    ids = set()
    positions = set()
    ends = Counter()
    faults = {"A": Counter(), "B": Counter()}
    with prefix.with_suffix('.pgn').open() as f:
        for i, row in enumerate(games):
            def require(cond, problem):
                if not cond:
                    raise ValueError(f'{prefix}, game {i+1}: {problem}')
            g = chess.pgn.read_game(f)
            require(g and not g.errors, 'PGN parse failure')
            if clocks:
                try:
                    verify_clocks(g, row)
                except (KeyError, ValueError) as err:
                    raise ValueError(f"{prefix}, game {i+1}: {err}") from err
            h = g.headers
            require(row["a_white"] in {"True", "False"}, "color")
            a_white = row['a_white'] == 'True'
            require(h['White'].startswith('A ' if a_white else 'B '), 'white assignment')
            require(h['Black'].startswith('B ' if a_white else 'A '), 'black assignment')
            require(h['Round'] == row['seed'] and h['OpeningMoves'] == row['opening'], 'opening metadata')
            if i % 2:
                last = games[i-1]
                require(row['opening'] == last['opening'] and row['seed'] == last['seed']
                        and row['a_white'] != last['a_white'], 'pairing')
            else:
                require(row["seed"] not in ids, "duplicate pair ID")
                ids.add(row["seed"])
                openings.add(row['opening'])
            board = g.board()
            require(board.fen() == chess.STARTING_FEN, "unexpected initial position")
            moves = []
            opening = row['opening'].split()
            for move in g.mainline_moves():
                require(move in board.legal_moves, 'illegal move')
                moves.append(move.uci())
                board.push(move)
                if i % 2 == 0 and len(moves) == len(opening) and summary["settings"]["pairs_unique"]:
                    require(board.epd() not in positions, "duplicate opening position")
                    positions.add(board.epd())
            require(moves[:len(opening)] == opening and len(moves) == int(row['plies']), 'move sequence')
            result = h['Result']
            reason = row['termination']
            ends[reason] += 1
            require(h['EndReason'] == reason and result == row['result'], 'PGN versus CSV')
            if row['fault']:
                require(row["fault"] in faults and result in {"1-0", "0-1"}, "invalid forfeit")
                faults[row["fault"]][reason] += 1
                require(row["fault"] == ("A" if a_white == board.turn else "B"), "forfeit turn")
                require(reason in {'time forfeit', 'watchdog', 'engine failure', 'illegal move'}, 'fault type')
                require((result == '1-0') == (a_white != (row['fault'] == 'A')), 'forfeit score')
            elif reason == 'ply cap':
                require(len(moves) - len(opening) == summary['settings']['max_plies'] and
                        result == '1/2-1/2', 'ply cap')
            elif reason in {'threefold_repetition', 'fifty_moves'}:
                require(result == '1/2-1/2' and (board.is_repetition(3) if reason == 'threefold_repetition'
                        else board.is_fifty_moves()), 'draw claim')
            else:
                outcome = board.outcome()
                require(outcome and result == outcome.result() and
                        reason == outcome.termination.name.lower(), 'terminal position')
            score = 0.5 if result == '1/2-1/2' else float((result == '1-0') == a_white)
            require(score == float(row['score']), 'score')
            scores.append(score)
            if i % 2:
                pairs[int(2 * sum(scores[-2:]))] += 1
        if chess.pgn.read_game(f) is not None:
            raise ValueError(f'{prefix}: extra PGN')
    if (summary.get("faults", faults) != faults or
        any(summary.get("engines", {}).get(k, {}).get("faults", sum(v.values())) != sum(v.values())
            for k, v in faults.items()) or
        summary['pentanomial'] != pairs or abs(summary['score'] - sum(scores)/len(scores)) > 1e-9
        or summary['terminations'] != ends or len(openings) != summary['distinct_openings']
        or (summary['settings']['pairs_unique'] and len(openings) * 2 != len(scores))
        or [scores.count(x) for x in (1,.5,0)] != [summary[k] for k in ('wins','draws','losses')]):
        raise ValueError(f'{prefix}: inconsistent summary')
    if "lower95" in summary:
        expected = (len(scores) >= 1000 and summary["score"] >= .65 and
                    summary["lower95"] > .60 and not faults["A"])
        if (summary["passed"] != expected or summary["resamples"] < 20000
                or not summary["settings"]["pairs_unique"]):
            raise ValueError(f"{prefix}: inconsistent confirmation decision")
    print(f"PASS {prefix.name}: {len(scores)} games, {len(openings)} openings, "
          f"+{scores.count(1)} ={scores.count(.5)} -{scores.count(0)}, "
          f"score {sum(scores)/len(scores):.3%}, faults {sum(bool(r['fault']) for r in games)}")
    return len(scores)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path('results/v4'))
    parser.add_argument("--clocks", action="store_true", help="require annotated timed games")
    args = parser.parse_args()
    files = sorted(args.directory.glob('*.pgn'))
    if not files:
        parser.error('No PGNs')
    print('Total verified games', sum(verify(f, args.clocks) for f in files))
