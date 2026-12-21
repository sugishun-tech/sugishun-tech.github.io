#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the sampler and archived L2 trace. Fit only synthetic arithmetic examples."""
from dataclasses import replace
import json
import tempfile
import unittest
from pathlib import Path

import train


class SamplerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = train.ROOT / "results/v901/learning"
        cls.report = json.loads((folder / "report.json").read_text())
        cls.trace = (folder / "samples.tsv").read_text()
        cls.weights, cls.rows, cls.games = train.parse(cls.trace)
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.exe = train.build(Path(cls.temp.name), "probe",
                              ["learning/check.cpp", "engine/board.cpp", "engine/eval.cpp"])

    def test_hashes_and_ledger(self):
        folder = train.ROOT / "results/v901/learning"
        for name in ("samples.tsv", "positions.sha256", "validation.csv"):
            self.assertEqual(train.digest((folder / name).read_bytes()),
                             self.report["outputs_sha256"][name])
        ids = sorted({train.digest(r.key.encode("ascii")) for r in self.rows})
        self.assertEqual(ids, (folder / "positions.sha256").read_text().splitlines())
        prior = train.ROOT / "results/v9/learning/positions.sha256"
        self.assertFalse(set(ids).intersection(prior.read_text().splitlines()))

    def test_replay(self):
        self.assertEqual(train.verify_trace(self.exe, self.rows, self.games),
                         self.report["replayed_plies"])
        row = self.rows[0]
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            train.verify_trace(self.exe, [replace(row, key=self.rows[1].key)], self.games)

    def test_features(self):
        self.assertEqual(train.check(self.exe, self.rows, self.weights, True),
                         self.report["checks_per_evaluator"]["children"])
        row = self.rows[0]
        with self.assertRaisesRegex(ValueError, "parity failed"):
            train.check(self.exe, [replace(row, x=(row.x[0] + 1, *row.x[1:]))],
                        self.weights, True)

    def test_schedule(self):
        lines = self.trace.splitlines()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            train.parse("\n".join(lines[:-1]))
        i = next(i for i, line in enumerate(lines) if line.startswith("S\t"))
        with self.assertRaisesRegex(ValueError, "schedule"):
            train.parse("\n".join(lines[:i+1] + lines[i:]))

    def test_incremental_fit(self):
        # Exactly one active coefficient, with 24 identical rows. Twice Huber
        # is quadratic here. For displacement d, 24(d-6)^2 + 48d^2 is
        # minimized at d=2.
        start = [0] * 64
        start[16] = 10
        x = (0,) * 16 + (24,) + (0,) * 47
        rows = [train.Sample(1, 13, "", "", 3, 16, 10, x)] * 24
        self.assertEqual(train.fit(rows, start), start[:16] + [12] + start[17:])
        self.assertEqual(train.fit(rows, start, terms=(9,)), start)
        self.assertEqual(train.quantize(-47), -1)

    def test_cross_split_duplicate(self):
        rows = [replace(self.rows[0], game=g, key=k)
                for g, k in [(0, "a"), (1, "b"), (2, "a"), (5, "c")]]
        self.assertEqual(train.split(rows), ([rows[1]], [rows[3]]))
        with self.assertRaisesRegex(ValueError, "empty"):
            train.split(rows[:3])


if __name__ == "__main__":
    unittest.main()
