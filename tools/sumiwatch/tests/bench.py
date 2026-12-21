"""Measure both daemon processes, local synthetic workload, and injected file delivery."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from soak import ROOT, sample


def lines(state, stream):
    return [json.loads(s) for p in state.glob(stream+".jsonl*") for s in p.read_bytes().splitlines()]


def phase(name, seconds, rate=40, count=0):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        config, watched, state = base/"config", base/"observed", base/"state"
        watched.mkdir()
        config.write_text(json.dumps(dict(watch_extra=[str(watched)], events_per_second=rate,
                                          segment_kib=4096)))
        cmd = [sys.executable, "-B", "-m", "sumiwatch", "--config", str(config),
               "--state", str(state), "run"]
        with subprocess.Popen(cmd, cwd=ROOT) as p:
            try:
                time.sleep(3)
                health = lines(state, "health")
                child = health[0]["pid"]
                injections = {}
                victims, sockets = [], []
                peak = 0
                def snap():
                    return sample(p.pid, child, state)
                first = snap()
                start = time.monotonic()
                if name == "normal":
                    for _ in range(12):
                        victims.append(subprocess.Popen([sys.executable, "-I", "-c",
                            "import json,math,time;sum(math.sqrt(i) for i in range(50000));time.sleep(9)"]))
                    for af, ip in ((2, "127.0.0.1"), (10, "::1")):
                        listener = socket.socket(af)
                        listener.bind((ip, 0))
                        listener.listen()
                        sockets.append(listener)
                        for _ in range(10):
                            client = socket.socket(af)
                            client.connect(listener.getsockname())
                            server = listener.accept()[0]
                            client.sendall(b"x"*4096)
                            assert server.recv(4096, socket.MSG_WAITALL) == b"x"*4096
                            sockets.extend((client, server))
                if count:
                    for i in range(count):
                        f = base/"scratch"
                        f.write_bytes(str(i).encode())
                        target = str(watched/str(i))
                        injections[target] = time.time()
                        f.rename(target)
                        if name == "normal":
                            time.sleep(.15)
                        if i % 250 == 0:
                            peak = max(peak, snap()[1])
                pushed = time.monotonic()-start
                while time.monotonic()-start < seconds:
                    peak = max(peak, snap()[1])
                    time.sleep(.2)
                last = snap()
                duration = time.monotonic()-start
            finally:
                p.terminate()
                assert p.wait(timeout=20) == 0
        for s in sockets:
            s.close()
        for v in victims:
            v.wait()
        health = lines(state, "health")
        events = lines(state, "events")
        got, written = {}, {}
        for e in events:
            if e["kind"] == "file" and e["path"] in injections:
                got.setdefault(e["path"], (e["t"]-injections[e["path"]])*1000)
                written.setdefault(e["path"], e["written"])
        lat = sorted(got.values())
        delay = sorted((v-injections[k])*1000 for k,v in written.items())
        processing = max(written.values())-min(injections.values()) if written else None
        cpu, _, rd, wr, rc, wc, _, log = [b-a for a, b in zip(first, last)]
        return dict(phase=name, seconds=round(duration, 3), cpu_one_core_pct=round(cpu*100/duration, 3),
                    peak_sampled_rss_sum_bytes=peak, block_read_bytes=rd, block_write_bytes=wr,
                    rchar=rc, wchar=wc, log_growth_bytes=log, injected=count,
                    push_seconds=round(pushed, 4), delivered=len(lat), missing=count-len(lat),
                    loss_pct=round(100*(count-len(lat))/count, 3) if count else None,
                    delay_ms_p50_p95_max=[round(lat[int((len(lat)-1)*q)], 3) for q in (.50, .95, 1)] if lat else None,
                    log_ms_p50_p95_max=[round(delay[int((len(delay)-1)*q)],3) for q in (.50,.95,1)] if delay else None,
                    saved_per_second=round(len(written)/processing,1) if processing and processing>0 else None,
                    load_processes_logged=len({e["pid"] for e in events if e.get("pid") in {v.pid for v in victims}}),
                    loopback_new_connections=sum(e["kind"]=="connect" and e.get("pid")==os.getpid() for e in events),
                    alert_counts=len(lines(state, "alerts")),
                    health=[e["counts"] for e in health if e.get("counts")])


if __name__ == "__main__":
    assert os.getuid() != 0
    for params in [("idle", 24), ("normal", 18, 40, 60), ("stress", 6, 10000, 6000),
                   ("rate_cap", 5, 40, 1500)]:
        print(json.dumps(phase(*params)), flush=True)
