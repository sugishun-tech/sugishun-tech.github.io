#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Small, deliberately noncompetitive fixtures for the confirmation driver."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import confirm


class Mate:
    name = "Stub"

    def send(self, line):
        pass

    def ready(self):
        pass

    def play(self, command, budget):
        return "d8h4", 0.5, {}


def fixture(run, game):
    row = confirm.match._game(dict(A=Mate(), B=Mate()), game["a_white"], game["opening"],
                              game["pair"], None, confirm.CONTROLS[game["control"]], 512, 1.)
    return dict(row=row, sha256_pgn=confirm.sha(row["pgn"]), probe={"A": ["uciok"]})


class Confirmation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.files = {key: self.root / key for key in confirm.CONTROLS}
        for key, move in zip(self.files, ("e7e5", "e7e6")):
            self.files[key].write_text(f"alpha\tf2f3 {move} g2g4\nbeta\tf2f4 {move} g2g4\n")
        self.games = confirm.plan(self.files, 2, 41)
        self.run_args = dict(seed=41, pairs_per_control=2, schedule=self.games)
        self.log = self.root / "journal.jsonl"

    def resume(self, n=0, reason="", **changes):
        with self.log.open("a+") as journal, redirect_stdout(StringIO()), patch.object(confirm, "play", fixture):
            rows, self.decisions = confirm.resume(journal, self.run_args | changes, n, reason, self.root)
            return rows

    def test_schedule(self):
        self.assertEqual(len(self.games), 8)
        self.assertEqual(self.games, confirm.plan(self.files, 2, 41))
        for a, b in zip(self.games[::2], self.games[1::2]):
            self.assertEqual(a["pair"], b["pair"])
            self.assertEqual(a["opening"], b["opening"])
            self.assertNotEqual(a["a_white"], b["a_white"])
            self.assertNotEqual(a["cpu_a"], b["cpu_a"])
        self.files["short"].write_text("alpha\tg1f3 g8f6 b1c3 b8c6\nbeta\te2e4 e7e6\n")
        self.files["long"].write_text("alpha\tb1c3 b8c6 g1f3 g8f6\nbeta\td2d4 d7d5\n")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            confirm.plan(self.files, 2, 41)
        with self.assertRaisesRegex(ValueError, "500 openings"):
            confirm.plan(self.files, 500, 41)

    def test_resume_and_check_export(self):
        row = self.resume(1)[0]
        self.assertEqual(self.decisions, [])
        self.assertFalse((self.root / "short.json").exists())
        with self.assertRaisesRegex(ValueError, "Conditions changed"):
            self.resume(seed=42)
        rows = self.resume(3)
        self.assertEqual(row, rows[0])
        self.assertEqual(self.resume(), rows)
        self.assertEqual(self.decisions, [False])
        self.assertEqual(json.loads((self.root / "short.json").read_text())["score"], .5)
        with patch.object(confirm, "summary", side_effect=AssertionError("recomputed")):
            self.assertEqual(self.resume(), rows)
        with (self.root / "short.csv").open("a") as stream:
            stream.write("extra row\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            confirm.check_matches.verify(self.root / "short")
        with self.assertRaisesRegex(ValueError, "differs from journal"):
            self.resume(1)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            confirm.summary(self.run_args, rows[:-1], self.games[:4])
        with self.log.open("a") as journal:
            confirm.append(journal, event="start", id=0)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.resume()

    def test_report_must_match_journal_before_more_play(self):
        self.resume(4)
        path = self.root / "short.json"
        result = json.loads(path.read_text())
        result["lower95"] = .45
        path.write_text(json.dumps(result, indent=2) + "\n")
        prior = self.log.read_bytes()
        with self.assertRaisesRegex(ValueError, "differs from journal"):
            self.resume(1)
        self.assertEqual(self.log.read_bytes(), prior)

    def test_single_analysis_and_recovery_after_interrupted_export(self):
        with patch.object(confirm, "report", side_effect=OSError("disk full")), self.assertRaises(OSError):
            self.resume(8)
        self.assertFalse((self.root / "short.json").exists())
        with patch.object(confirm, "summary", wraps=confirm.summary) as analyze:
            self.assertEqual(len(self.resume(4)), 8)
            self.assertEqual(self.decisions, [False, False])
            self.assertEqual(analyze.call_count, 1)
            self.assertEqual(analyze.call_args.args[2][0]["control"], "long")
            self.assertTrue((self.root / "short.json").exists())
            self.assertTrue((self.root / "long.json").exists())
            self.resume()
            self.assertEqual(analyze.call_count, 1)
        with self.log.open("a") as journal:
            confirm.append(journal, event="report", control="long", summary={})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.resume()

    def test_probe_corruption(self):
        self.resume(1)
        self.log.write_text(self.log.read_text().replace("uciok", "error"))
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.resume()

    def test_older_journal_cannot_replay_completed_control(self):
        self.resume(3)
        old = self.log.read_bytes()
        self.resume(1)
        self.log.write_bytes(old)
        with self.assertRaisesRegex(ValueError, "without a journal report"):
            self.resume(1)
        self.assertEqual(self.log.read_bytes(), old)

    def test_training_exclusion(self):
        ids = self.root / "excluded"
        b = confirm.chess.Board()
        for token in "f2f3 e7e5 g2g4".split():
            b.push_uci(token)
        ids.write_text(confirm.sha(b.epd()) + "\n")
        for name in ("SAMPLE_IDS", "FIT_IDS"):
            with self.subTest(ledger=name), patch.object(confirm, name, ids), \
                    self.assertRaisesRegex(ValueError, "learning"):
                confirm.plan(self.files, 2, 41)
        ids.write_text("invalid\n")
        with patch.object(confirm, "FIT_IDS", ids), self.assertRaisesRegex(ValueError, "ledger"):
            confirm.plan(self.files, 2, 41)

    def test_independent_inputs(self):
        args = SimpleNamespace(**self.files, engine=self.root / "a", stockfish=self.root / "b",
                               engine_sha256="d" * 64, revision="a" * 40, cpus=[2, 4],
                               pairs=2, seed=41)
        def digest(path):
            return confirm.match.SF19["sha256"] if str(path) == str(args.stockfish) else "d" * 64
        with patch.object(confirm.match, "_digest", digest), patch.object(confirm, "hardware", return_value={}):
            run = confirm.manifest(args)
            self.assertEqual(run["A"]["args"], [])
            self.assertEqual(run["A"]["options"], {"Threads": 1, "Hash": 256, "MultiPV": 1})
            self.assertIsNone(run["A"]["network"])
            for path in (confirm.SAMPLE_IDS, confirm.FIT_IDS):
                self.assertIn(str(path), run["training_ids_sha256"])
            self.assertIn("openings-v4.txt", run["development_sha256"])
            self.assertEqual(run["B"]["network"], confirm.match.SF19["network"])
            self.assertEqual(run["B"]["options"]["Skill Level"], 20)
            self.assertFalse(run["B"]["options"]["UCI_LimitStrength"])
            args.engine_sha256 = "e" * 64
            with self.assertRaisesRegex(ValueError, "precommitted"):
                confirm.manifest(args)

    def test_model_free_probe(self):
        player = SimpleNamespace(send=lambda _: None, play=lambda *args: ("d2d4", 0, {}),
                                 name="cerebrum 0.9.0", settings=dict(Threads="1", Hash="256", MultiPV="1"),
                                 proc=SimpleNamespace(pid=os.getpid()),
                                 transcript=[f"option name {k} type spin" for k in confirm.COMMON] +
                                            ["option name Clear Hash type button"])
        spec = dict(options=confirm.COMMON, version="0.9.0")
        with patch.object(os, "sched_getaffinity", return_value={1}):
            confirm.Player.probe(player, "A", 1, spec)
            player.transcript.append("option name EvalFile type string")
            with self.assertRaisesRegex(ValueError, "model-free"):
                confirm.Player.probe(player, "A", 1, spec)

    def test_reject_corrupt_row_even_with_valid_pgn(self):
        self.resume(1)
        records = self.log.read_text().splitlines()
        event = json.loads(records[-1])
        event["row"]["score"] = .5
        records[-1] = json.dumps(event)
        self.log.write_text("\n".join(records) + "\n")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.resume()

    def test_interrupt_and_corruption(self):
        self.resume(1)
        with self.log.open("a") as journal:
            confirm.append(journal, event="start", id=1)
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.resume(1)
        self.assertEqual(len(self.resume(1, "Host stopped")), 2)
        self.assertEqual(len(self.resume()), 2)
        self.log.write_text(self.log.read_text().replace("Qh4#", "Qh5"))
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.resume()

    def test_verdict_and_clusters(self):
        self.assertEqual(confirm.verdict([]), "unverified")
        self.assertEqual(confirm.verdict([True]), "unverified")
        self.assertEqual(confirm.verdict([True, True]), "achieved")
        self.assertEqual(confirm.verdict([False]), "below target")
        self.assertEqual(confirm.verdict([True, False]), "below target")
        self.assertEqual(confirm.lower_bound([("a", 0.), ("b", 1.)] * 100, 19), 0.)
        scores = [dict(score=1., termination="checkmate", fault="") for _ in range(4)]
        self.assertFalse(confirm.summary(self.run_args, scores, self.games[:4])["passed"])
        scores = [dict(score=1., termination="checkmate", fault="") for _ in range(1000)]
        sample = dict(seed=81, pairs_per_control=500)
        games = [dict(family=str(i // 40), control="short") for i in range(1000)]
        self.assertTrue(confirm.summary(sample, scores, games)["passed"])
        scores[-1].update(score=0., termination="time forfeit", fault="A")
        with patch.object(confirm, "lower_bound", return_value=.7):
            self.assertFalse(confirm.summary(sample, scores, games)["passed"])
        scores[-1].update(termination="checkmate", fault="")
        with patch.object(confirm, "lower_bound", return_value=.60):
            self.assertFalse(confirm.summary(sample, scores, games)["passed"])


if __name__ == "__main__":
    unittest.main()
