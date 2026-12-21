"""Cold and warm single-core measurements with exact work signatures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time


def request(proc, lines, token):
    print(*lines, sep="\n", file=proc.stdin, flush=True)
    answer = []
    for line in proc.stdout:
        answer.append(line.strip())
        if line.startswith(token):
            return answer
    raise RuntimeError("unexpected EOF")


def profile(path, cycle, index, position, cpu_time=False):
    start = time.perf_counter_ns()
    with subprocess.Popen([str(path.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as p:
        request(p, ["uci"], "uciok")
        request(p, ["ucinewgame", "isready"], "readyok")
        startup = round((time.perf_counter_ns()-start)/1e6, 3)
        if cpu_time:
            # POSIX clock_getcpuclockid covers all threads of this child,
            # including the short-lived search worker that already exited.
            import ctypes
            value = ctypes.c_int()
            error = ctypes.CDLL(None).clock_getcpuclockid(p.pid, ctypes.byref(value))
            if error:
                raise OSError(error, os.strerror(error))
            clock_id = value.value
        for trial in ["cold","warm"]:
            extra = {}
            if cpu_time:
                cpu_start = time.clock_gettime_ns(clock_id)
            start = time.perf_counter_ns()
            lines = request(p, [position, "go depth 7"], "bestmove")
            elapsed = (time.perf_counter_ns()-start)/1e6
            if cpu_time:
                extra["cpu_ms"] = round((time.clock_gettime_ns(clock_id) - cpu_start)/1e6, 4)
            info = [s for s in lines if s.startswith("info depth")][-1].split()
            values = {k:int(info[info.index(k)+1]) for k in ("depth","nodes","seldepth","time")}
            assert values["depth"] == 7 and lines[-1].startswith("bestmove ")
            signature = [s.split(" time ")[0]+" pv "+s.split(" pv ")[-1]
                         for s in lines if s.startswith("info depth ")]
            rss = int(next(line.split()[1] for line in Path(f"/proc/{p.pid}/status").read_text().splitlines()
                           if line.startswith("VmHWM:")))
            yield dict(exe=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                       cycle=cycle, fixture=index, state=trial, affinity=sorted(os.sched_getaffinity(0)),
                       start_ms=startup, wall_ms=round(elapsed,3), nps=round(1000*values["nodes"]/elapsed),
                       peak_kib=rss, best=lines[-1].split()[1], **values, **extra,
                       pv_sha256=hashlib.sha256("\n".join(signature).encode()).hexdigest())
        print("quit",file=p.stdin,flush=True)
        assert p.wait(timeout=3) == 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("portable", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("--against", nargs=2, type=Path, metavar=("OLD_PORTABLE", "OLD_NATIVE"),
                        help="interleave old and new builds and record Linux process CPU times")
    parser.add_argument("--cycles", type=int, default=3)
    args = parser.parse_args()
    if args.cycles < 1:
        parser.error("--cycles must be positive")
    expected = {}
    for cycle in range(args.cycles):
        for i, pos in enumerate(("position startpos",
                                 "position startpos moves d2d4 d7d5 c2c4 e7e6 b1c3 g8f6")):
            order = [args.portable, args.native]
            if args.against:
                order = [binary for duo in zip(args.against, order) for binary in duo]
            if (cycle+i)%2:
                order.reverse()
            for path in order:
                for row in profile(path, cycle, i, pos, bool(args.against)):
                    key = (i, row["state"])
                    sig = (row["best"],row["nodes"],row["pv_sha256"])
                    if expected.setdefault(key,sig) != sig:
                        raise SystemExit("fixed-depth work differs between builds")
                    print(json.dumps(row),flush=True)
