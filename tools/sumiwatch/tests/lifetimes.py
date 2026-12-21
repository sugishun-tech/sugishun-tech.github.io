"""Quantify process sampling gaps without a connector on local synthetic children."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def trial(seconds):
    with tempfile.TemporaryDirectory() as tmp:
        config, state = Path(tmp)/"config", Path(tmp)/"state"
        config.write_text(json.dumps(dict(proc_connector=False, proc_seconds=seconds,
                                          watch_defaults=False, events_per_second=1000)))
        cmd = [sys.executable, "-B", "-m", "sumiwatch", "--config", str(config), "--state", str(state), "run"]
        with subprocess.Popen(cmd, cwd=ROOT) as service:
            try:
                time.sleep(.5)
                held, short = [], []
                for i in range(80):
                    if i % 4 == 0:
                        held.append(subprocess.Popen(["/usr/bin/sleep", "5"]))
                    short.append(subprocess.Popen(["/usr/bin/sleep", "0.05"]))
                    time.sleep(.073)
                    for p in short:
                        p.poll()
                for p in held+short:
                    p.wait()
                time.sleep(seconds+.5)
            finally:
                service.terminate()
                assert service.wait(timeout=10)==0
        events = [json.loads(s) for s in (state/"events.jsonl").read_bytes().splitlines()]
        pids = {e["pid"] for e in events if e["kind"] == "exec" and e.get("exe") == "/usr/bin/sleep"}
        health = [json.loads(s) for s in (state/"health.jsonl").read_bytes().splitlines()]
        assert not any("events_rate_limited" in e.get("counts", {}) or "ipc_drop" in e.get("counts", {}) for e in health)
        print(json.dumps(dict(poll_seconds=seconds, injected_50ms=len(short), injected_5s=len(held),
                              seen_50ms=sum(p.pid in pids for p in short), seen_5s=sum(p.pid in pids for p in held))),
              flush=True)


if __name__ == "__main__":
    assert os.getuid() != 0
    trial(4)
    trial(.25)
