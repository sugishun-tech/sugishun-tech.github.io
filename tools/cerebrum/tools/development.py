"""Run predeclared timed comparisons. Invoke from the root with PYTHONPATH=gui."""
import argparse
import itertools
from pathlib import Path
import random
import subprocess
import sys
import match

p = argparse.ArgumentParser()
p.add_argument("mode", choices=("external", "self1", "self2"))
p.add_argument("--sf", default="../opponent/sf19")
p.add_argument("--out", type=Path, required=True)
args = p.parse_args()
out = args.out
out.mkdir(parents=True, exist_ok=False)
variants = ["HEAD", "A", "B", "AB", "L"]


def play(a, b, path, count, suite, seed, cpu, memory):
    cmd = [sys.executable, "tools/match.py", "--engine", "build/lab/"+a, "--baseline", b,
           "--tc", "1+0.01", "--hash", str(memory), "--pairs-unique", "--threads", "1",
           "--cpus", str(cpu), str(cpu+1), "--games", str(count), "--seed", str(seed),
           "--suite", str(suite), "--out", str(out / path), "--reuse-processes"]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, check=True)
    print(path, result.stdout.splitlines()[count//2-1], flush=True)


if args.mode == "external":
    for i, line in enumerate(random.Random(93171).sample(match.openings("v4"), 4)):
        suite = out / f"pair{i}.txt"
        suite.write_text(line+"\n")
        for name in itertools.islice(itertools.cycle(variants), i, i+len(variants)):
            play(name, args.sf, f"p{i}-{name}", 2, suite, 93171+i, 2, 256)
else:
    for name in (["A", "B"] if args.mode=="self1" else ["AB", "L"]):
        play(name, "build/lab/HEAD", name, 24, "v3", 93172, 4 if args.mode=="self1" else 6, 16)
