"""Run from project root as an unprivileged user. Samples both processes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HZ = os.sysconf("SC_CLK_TCK")


def measure(pid):
    p = Path("/proc")/str(pid)
    fields = (p/"stat").read_bytes().rsplit(b")", 1)[1].split()
    io = {k: int(v) for k, v in (line.split(":") for line in (p/"io").read_text().splitlines())}
    return [(int(fields[11])+int(fields[12]))/HZ, int(fields[21])*os.sysconf("SC_PAGE_SIZE"),
            io["read_bytes"], io["write_bytes"], io["rchar"], io["wchar"], len(list((p/"fd").iterdir()))]


def sample(pid, child, state):
    row = [a+b for a, b in zip(measure(pid), measure(child))]
    return row+[sum(p.stat().st_size for p in state.glob("*.jsonl*"))]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--fast", action="store_true")
    args = parser.parse_args()
    assert os.getuid() != 0
    with tempfile.TemporaryDirectory() as folder:
        state = Path(folder)/"state"
        cfg = Path(folder)/"config"
        cfg.write_text(json.dumps({"proc_seconds": 1, "net_seconds": 1, "checkpoint_seconds": 15,
                                   "rescan_seconds": 30} if args.fast else {}))
        start = time.monotonic()
        cmd = [sys.executable, "-B", "-m", "sumiwatch", "--config", str(cfg), "--state", str(state), "run"]
        with subprocess.Popen(cmd, cwd=ROOT) as p:
            try:
                for _ in range(100):
                    if (state/"health.jsonl").exists():
                        break
                    time.sleep(.05)
                child = json.loads((state/"health.jsonl").read_text().splitlines()[0])["pid"]
                print("elapsed,cpu_seconds,rss_bytes,block_read,block_write,rchar,wchar,fds,log_bytes", flush=True)
                while True:
                    elapsed = time.monotonic()-start
                    print(round(elapsed, 3), *sample(p.pid, child, state), sep=",", flush=True)
                    if elapsed > args.seconds:
                        break
                    time.sleep(min(args.interval, args.seconds-elapsed+.01))
            finally:
                p.terminate()
                assert p.wait(timeout=15) == 0
        health = [json.loads(line) for line in (state/"health.jsonl").read_text().splitlines()]
        assert health[-1]["kind"] == "shutdown"
        print(json.dumps(health[-2]), file=sys.stderr)


if __name__ == "__main__":
    main()
