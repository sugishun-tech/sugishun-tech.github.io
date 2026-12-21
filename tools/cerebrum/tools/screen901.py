# SPDX-License-Identifier: GPL-3.0-only
"""Fixed 0.9.1 development schedules. Use a new output directory per run."""
import argparse
from pathlib import Path
import random
import resource
import subprocess
import sys

import match


def play(path, exe, opponent, clock, pool, games, seed, cpu, size):
    path.parent.mkdir(exist_ok=True, parents=True)
    command = [sys.executable, "tools/match.py", "--engine", str(exe), "--baseline", str(opponent),
               "--games", str(games), "--suite", str(pool), "--pairs-unique", "--seed", str(seed),
               "--hash", str(size), "--threads", "1", "--cpus", *map(str, cpu),
               "--tc", clock, "--out", str(path)]
    res = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True)
    print(path, res.stdout.splitlines()[games//2-1], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["base", "final", "external", "self", "repeat",
                                         "external2", "self2", "repeat2", "compare", "replicate"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sf", default="../opponent/stockfish-linux-x86-64-universal")
    parser.add_argument("--variant", choices=["A", "B", "AB", "L", "C", "AC"])
    parser.add_argument("--first-cpu", type=int, default=5)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_AS, (2**31, 2**31))
    head = "build/lab/HEAD"
    if args.mode in ("base", "final"):
        base = args.mode == "base"
        play(args.out/"minute"/args.mode, head if base else "./cerebrum-native", args.sf,
             "60+0.6", "v2", 2, 901321, [0,1] if base else [1,0], 256)
    elif args.mode == "replicate":
        directory = args.out / args.mode
        directory.mkdir(parents=True, exist_ok=True)
        rest = match.openings("v3")
        for seed, count in ((901323, 24), (901423, 32), (901923, 32)):
            used = random.Random(seed).sample(rest, count)
            rest = [line for line in rest if line not in used]
        pool = directory / "fresh.txt"
        with pool.open("x") as f:
            print(*rest, sep="\n", file=f)
        play(directory/"final", "./cerebrum-native", head, "1+0.01", pool, 48, 901823, [6,5], 16)
    elif args.mode in ("external", "external2", "compare"):
        directory = args.out / args.mode
        directory.mkdir(parents=True, exist_ok=True)
        pool = match.openings("v4")
        seed, first = 901322, 3
        order = ["HEAD", "A", "B", "AB"]
        if args.mode in ("external2", "compare"):
            old = random.Random(seed).sample(pool, 8)
            pool = [line for line in pool if line not in old]
            seed, first = 901422, 0
            order = ["HEAD", "A", "C", "AC"]
        if args.mode == "compare":
            old = random.Random(seed).sample(pool, 8)
            pool = [line for line in pool if line not in old]
            seed = 901522
            order = ["HEAD", "final"]
        for i, opening in enumerate(random.Random(seed).sample(pool, 8)):
            pool = directory / f"p{i}.txt"
            with pool.open("x") as f:
                print(opening, file=f)
            for variant in order:
                exe = "./cerebrum-native" if variant == "final" else "build/lab/"+variant
                play(directory / f"p{i}-{variant}", exe, args.sf, "1+0.01",
                     pool, 2, seed+i, [first+i%2, first+1-i%2], 256)
            order = order[1:] + order[:1]
    else:
        if not args.variant:
            parser.error("Specify a variant for a self-play experiment")
        seed = 901323
        pool = "v3"
        directory = args.out / args.mode
        second = args.mode.endswith("2")
        if second != (args.variant in ("C", "AC")):
            parser.error("Use self2/repeat2 for C and AC only")
        if args.mode != "self":
            directory.mkdir(exist_ok=True, parents=True)
            seen = random.Random(seed).sample(match.openings("v3"), 24)
            if second:
                seed = 901423
                if args.mode == "repeat2":
                    seen += random.Random(seed).sample(
                        [s for s in match.openings("v3") if s not in seen], 32)
            if args.mode.startswith("repeat"):
                seed += 500
            pool = directory / (args.variant + ".txt")
            with pool.open("x") as f:
                for line in match.openings("v3"):
                    if line not in seen:
                        print(line, file=f)
        play(directory/args.variant, "build/lab/"+args.variant, head, "1+0.01", pool, 64 if second else 48,
             seed, [args.first_cpu, args.first_cpu+1], 16)


if __name__ == "__main__":
    main()
