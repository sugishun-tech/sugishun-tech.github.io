import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def wait_until(fun, timeout=5):
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        try:
            if fun():
                return True
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        time.sleep(.05)
    raise AssertionError("deadline elapsed")


class Service(unittest.TestCase):
    def setUp(self):
        self.assertNotEqual(os.geteuid(), 0)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.base, self.state, self.config, self.files = base, base/"state", base/"cfg", base/"watch"
        self.files.mkdir()
        self.config.write_text(json.dumps(dict(watch_defaults=False, watch_extra=[str(self.files)],
                                                proc_seconds=.25, net_seconds=.5)))
        self.cmd = [sys.executable, "-B", "-m", "sumiwatch", "--state", str(self.state),
                    "--config", str(self.config)]

    def records(self, stream="health"):
        return [json.loads(line) for line in (self.state/(stream+".jsonl")).read_bytes().splitlines()]

    def start(self):
        p = subprocess.Popen(self.cmd+["run"], cwd=ROOT, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        def stop():
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=4)
        self.addCleanup(stop)
        wait_until(lambda: any(r.get("status", {}).get("collector") == p.pid for r in self.records()))
        return p

    def test_stops_and_recovers(self):
        p = self.start()
        child = self.records()[0]["pid"]
        os.kill(child, signal.SIGKILL)
        self.assertNotEqual(p.wait(timeout=5), 0)
        p2 = self.start()
        wait_until(lambda: any("previous_analyzer_unclean" in r.get("counts", {}) for r in self.records()))
        (self.files/"newfile").touch()
        wait_until(lambda: self.records("alerts"))
        p2.terminate()
        self.assertEqual(p2.wait(timeout=5), 0)
        self.assertEqual(self.records()[-1]["kind"], "shutdown")

    def test_collector_crash(self):
        p = self.start()
        p.kill()
        p.wait(timeout=3)
        wait_until(lambda: any(r["kind"]=="collector_disconnected" for r in self.records()))
        p2 = self.start()
        p2.terminate()
        self.assertEqual(p2.wait(timeout=5), 0)

    def test_duplicate(self):
        p = self.start()
        res = subprocess.run(self.cmd+["run"], cwd=ROOT, capture_output=True, timeout=5)
        self.assertNotEqual(res.returncode, 0)
        res = subprocess.run(self.cmd+["reset", "--yes"], cwd=ROOT, capture_output=True, timeout=5)
        self.assertNotEqual(res.returncode, 0)
        self.assertIsNone(p.poll())

    def test_permission(self):
        path = self.files/"denied"
        path.write_text("do not log this")
        path.chmod(0)
        self.start()
        self.assertIn("file_unreadable", str(self.records()))
        self.assertNotIn("do not log this", str(self.records()))

    def test_secret_omission(self):
        self.start()
        key = "VALUE_NEVER_LOG_321"
        with subprocess.Popen([sys.executable, "-c", "import time;time.sleep(.9)", "--token", key],
                              env=dict(os.environ, TOKEN=key)) as sub:
            sub.wait()
        events = self.records("events")
        self.assertIn(sub.pid, {r.get("pid") for r in events})
        self.assertNotIn(key, str(events))

    def test_restart_integrity(self):
        path = self.files/"test"
        path.write_text("abc")
        p = self.start()
        wait_until(lambda: (self.state/"model.json").exists())
        p.terminate()
        self.assertEqual(p.wait(timeout=5), 0)
        path.write_text("def")
        self.start()
        wait_until(lambda: any(r["kind"]=="offline" for r in self.records("alerts")))

    def test_local_rule_cli(self):
        self.start()
        (self.files/"example").write_text("hi")
        wait_until(lambda: self.records("alerts"))
        result = subprocess.run(self.cmd+["alerts", "--min", "MEDIUM", "--json", "--since", "2000-01-01"], cwd=ROOT,
                                capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)["rule"], "integrity")
