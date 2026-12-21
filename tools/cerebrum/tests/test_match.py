#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise both process lifetimes with a minimal scripted UCI opponent."""

from collections import Counter
import io
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import match
import check_matches


# Both sides see the same forced-mate opening. Only black needs to move.
OPENING = "f2f3 e7e5 g2g4"
CLIENT = """
import os
import sys
from pathlib import Path
log = Path(sys.argv[1]) / str(os.getpid())
def record(text):
    with log.open('a') as out:
        print(text, file=out)
ready = False
for line in sys.stdin:
    line = line.strip()
    if line == 'uci':
        record('start')
        print('id name Stub')
        print('option name Hash type spin default 16 min 1 max 64')
        print('option name Threads type spin default 1 min 1 max 8')
        print('option name MultiPV type spin default 1 min 1 max 1')
        if sys.argv[2] == 'opponent':
            print('option name Ponder type check default true')
            print('option name UCI_LimitStrength type check default true')
            print('option name Skill Level type spin default 10 min 0 max 20')
            print('option name SyzygyProbeLimit type spin default 7 min 0 max 7')
        print('uciok', flush=True)
    elif line == 'ucinewgame':
        record('reset')
        ready = False
    elif line == 'isready':
        record('ready')
        ready = True
        print('readyok', flush=True)
    elif line.startswith('go '):
        assert ready
        if sys.argv[2] == 'crash':
            record('crash')
            sys.exit(1)
        if sys.argv[2] == 'timeout':
            import time
            time.sleep(0.04)
            print('bestmove d8h4', flush=True)
        else:
            print('info depth 2 score cp 18 lowerbound nodes 27 nps 1000 pv d8h4')
            print('info depth 3 score mate 1 nodes 31 nps 2000 pv d8h4')
            print('bestmove ' + ('d8h4' if sys.argv[2] == 'opponent' else sys.argv[2]), flush=True)
    elif line == 'quit':
        record('quit')
        break
"""


class ProcessTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_match(self, reuse, jobs=1, move="d8h4", early_stop=False):
        folder = self.root / f"{reuse}-{jobs}-{move}"
        folder.mkdir()
        engine_args = ["-c", CLIENT, str(folder), move]
        args = SimpleNamespace(engine=sys.executable, baseline=sys.executable,
                               arg_a=engine_args, arg_b=engine_args, set_a=[], set_b=[],
                               threads=1, hash=16, nodes=32, tc=None, games=8,
                               max_plies=8, time_ratio=1., jobs=jobs, seed=18,
                               pairs_unique=False)
        if move == "timeout":
            args.nodes, args.tc = None, "0.005"
        if reuse:
            args.reuse_processes = True
        pending = match._pairs(args, [OPENING])
        try:
            games = next(pending) if early_stop else [game for pair in pending for game in pair]
        finally:
            pending.close()
        logs = [p.read_text().splitlines() for p in folder.iterdir()]
        for lines in logs:
            self.assertEqual(lines[:2], ["start", "ready"])
            self.assertIn(lines[-1], ("quit", "crash"))
            self.assertEqual(lines[2:-1], ["reset", "ready"] * lines.count("reset"))
        return games, logs

    def test_identical_games_and_resets(self):
        baseline, logs = self.run_match(False)
        self.assertEqual(len(logs), 16)
        self.assertTrue(all(r["termination"] == "checkmate" for r in baseline))
        for jobs in (1, 2):
            games, logs = self.run_match(True, jobs)
            self.assertEqual([g["pgn"] for g in games], [g["pgn"] for g in baseline])
            self.assertLessEqual(len(logs), 2 * jobs)
            self.assertEqual(sum(lines.count("reset") for lines in logs), 16)

    def test_discard_both_on_fault(self):
        for move, reason in [("0000", "illegal move"), ("crash", "engine failure"),
                             ("timeout", "time forfeit")]:
            games, logs = self.run_match(True, move=move)
            self.assertEqual(len(logs), 16)
            self.assertEqual(Counter(g["fault"] for g in games), {"A": 4, "B": 4})
            self.assertTrue(all(g["termination"] == reason for g in games))

    def test_cleanup_after_stop(self):
        for jobs in (1, 2):
            games, logs = self.run_match(True, jobs, early_stop=True)
            self.assertEqual(len(games), 2)
            self.assertTrue(all(lines[-1] == "quit" for lines in logs))

    def test_timed_game_trace(self):
        cmd = [sys.executable, "-c", CLIENT, str(self.root), "d8h4"]
        for row in match.pair(cmd, cmd, {}, {}, OPENING, 1, 1, 16, tc="2+0.02"):
            game = match.chess.pgn.read_game(io.StringIO(row["pgn"]))
            def comment(node):
                return " ".join(node.comments) if hasattr(node, "comments") else node.comment
            self.assertFalse(comment(game.end().parent))
            self.assertIn("wtime 2000 btime 2000", comment(game.end()))
            self.assertIn("depth 3 nodes 31 score mate 1", comment(game.end()))
            self.assertNotIn("lowerbound", comment(game.end()))
            self.assertAlmostEqual(game.end().clock(),
                                   (2020 - row["A_ms"] - row["B_ms"])/1000, places=3)

            check_matches.verify_clocks(game, row)
            self.assertEqual(game.end().move.uci(), "d8h4")
            self.assertEqual(len(game.end().parent.board().move_stack), 3)
            self.assertEqual(game.headers["BlackClockMs"], "2000+20")
            game.end().set_clock(0.5)
            with self.assertRaises(ValueError):
                check_matches.verify_clocks(game, row)

    def test_distinct_options(self):
        cmd = [sys.executable, "-c", CLIENT, str(self.root)]
        for row in match.pair(cmd + ["d8h4"], cmd + ["opponent"], {}, {},
                              OPENING, 1, 1, 16, nodes=32):
            shared = dict(Threads="1", Hash="16", MultiPV="1")
            self.assertEqual(json.loads(row["A_options"]), shared)
            self.assertEqual(json.loads(row["B_options"]),
                             shared | {"UCI_LimitStrength": "false", "Skill Level": "20",
                                       "Ponder": "false", "SyzygyProbeLimit": "0"})
        with self.assertRaisesRegex(ValueError, "no UCI option"):
            match._Engine(cmd + ["d8h4"], {"Skill Level": 20}, 1, 16)

    @unittest.skipUnless(hasattr(os, "sched_getaffinity"), "Linux CPU affinity")
    def test_parallel_colors(self):
        # One child per color and side. The request order is independent
        # of which game finishes first. Exercise the internal path even on
        # a VM with fewer than four processors. The CLI rejects CPU reuse.
        cpus = sorted(os.sched_getaffinity(0))
        ids = (cpus * 4)[:4]
        script = CLIENT.replace("record('start')", "record(str(sorted(os.sched_getaffinity(0))))")
        args = [sys.executable, "-c", script, str(self.root), "d8h4"]
        config = SimpleNamespace(engine=args[0], baseline=args[0], arg_a=args[1:], arg_b=args[1:],
                                 set_a=[], set_b=[], threads=1, hash=16, nodes=32, tc=None,
                                 games=2, max_plies=8, time_ratio=1., jobs=1, seed=20,
                                 pairs_unique=True, pair_cpus=ids)
        games, = match._pairs(config, [OPENING])
        expected = match.pair(args, args, {}, {}, OPENING, 20, 1, 16, nodes=32)
        self.assertEqual([g["pgn"] for g in games], [g["pgn"] for g in expected])
        masks = [path.read_text().splitlines()[0] for path in self.root.iterdir()]
        self.assertEqual(Counter(masks), Counter([str([cpu]) for cpu in ids] + [str(cpus)] * 4))

    def test_reject_overlapping_pair_cpus(self):
        result = subprocess.run([sys.executable, match.__file__, "--baseline", "unused",
                                 "--pair-cpus", "0", "1", "2", "0"],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--pair-cpus requires four distinct", result.stderr)

    def test_reject_limits(self):
        with self.assertRaises(ValueError):
            match.pair(None, None, {}, {}, OPENING, 1, 1, 16, nodes=0)


if __name__ == "__main__":
    unittest.main()
