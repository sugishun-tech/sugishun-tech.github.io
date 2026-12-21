# Reproducing the 0.9.1 measurements

Read the [report](../../docs/results-v901.md), [experiment plan](plan.md),
[build identities](builds.json), [game diagnosis](diagnosis/README.md)
and [L2 notes](learning/README.md). These records describe development
only. Do not combine separate players, time controls or runs.

## Check the evidence offline

Run in the source root. Use Python 3.11+ and the bundled rules library.
No engine, network or download is needed to replay the game records.

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/gui"
python3 tools/verify901.py
python3 tools/verify_migration.py
python3 tools/check_matches.py results/v901/minute --clocks
python3 tools/check_matches.py results/v901/long --clocks
```

The first verifier checks paired openings, assigned colors, clocks, exact
engine identities, options, driver and opening hashes, result totals,
PGNs, learning exclusions and profile signatures. It prints one-sided
sign tests on non-tied pairs. For self comparisons the reference value
is one half. For paired external comparisons the reference is HEAD on
the same opening and colors. The second verifier checks the separate
historical migration records.

## Rebuild experiments without Git

Work in a disposable copy. Starting with a clean 0.9.1 tree, install
the [build dependencies](../../docs/distribution.md), `patch` and
`util-linux`. Never put these experiments in a release package.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/gui"
make all native audit
bash tools/rebuild901.sh
taskset -c 7 python3 tools/compare_work.py build/lab/base-portable build/lab/HEAD ./cerebrum ./cerebrum-native
taskset -c 7 python3 tools/measure.py ./cerebrum ./cerebrum-native \
    --against build/lab/base-portable build/lab/HEAD --cycles 12
taskset -c 2 python3 tools/measure.py build/lab/base-portable build/lab/HEAD
taskset -c 2 python3 tools/measure.py build/lab/fast-portable build/lab/fast
taskset -c 2 python3 tools/measure.py ./cerebrum ./cerebrum-native
```

The [rebuild script](../../tools/rebuild901.sh) writes to a new build/lab
directory. Specify an unused destination as its first argument to repeat
the build. It reconstructs the baseline from [base.patch](dev/base.patch)
and checks it against [the original ledger](dev/base.sha256). The patches
[A](dev/A.patch), [B](dev/B.patch), [AB](dev/AB.patch), [C](dev/C.patch)
and [AC](dev/AC.patch) each apply **alone to 0.9.0**. The temporary L2
variant replaces just the evaluator during compilation. All variants
report the base version, so identify them by digest. The separate
[fast patch](dev/fast.patch) removes the mixed clock fix and learning
test from 0.9.1 for the speed-only comparison. Release targets use none
of these patches. Native binaries depend on CPU and compiler.

The first three-cycle profiles ran before CPU time reporting was added.
The paired run uses a Linux child process clock across all its threads.
Wall time includes the search request, scheduling, communication and
reply. Initialization and hash clear are separate. Exact timings and
timed game outcomes will vary. Use the actual digests of each new build.

## Re-run development schedules

Use an external [Stockfish 19 universal binary](https://stockfishchess.org/download/)
matching the digest in [builds.json](builds.json). Check the extracted
executable before use. The commands assume CPU IDs 0 through 8 are
available. Avoid concurrent jobs on the same CPU. The helper uses
`prlimit` semantics via Python's resource module. The address-space
limit also applies to its child engines. All games use fresh processes.
Change paths for another host. Keep outputs in a new directory.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/gui"
sf=../opponent/stockfish-linux-x86-64-universal
out=$(mktemp -d)
python3 tools/match.py --help
for mode in base final external external2 compare; do
    python3 tools/screen901.py "$mode" --sf "$sf" --out "$out"
done
for v in A B AB; do
    python3 tools/screen901.py self --variant "$v" --out "$out"
done
python3 tools/screen901.py self --variant L --first-cpu 0 --out "$out"
for v in C AC; do
    python3 tools/screen901.py self2 --variant "$v" --out "$out"
done
(
    ulimit -v 2097152
    python3 tools/match.py --engine ./cerebrum-native --baseline build/lab/HEAD \
        --games 48 --pairs-unique --suite v3 --seed 901323 --threads 1 --hash 16 \
        --tc 1+0.01 --cpus 5 6 --out "$out/self/final"
    python3 tools/match.py --engine build/lab/AC --baseline build/lab/HEAD \
        --games 64 --pairs-unique --suite results/v901/longer/fresh.txt --seed 901923 \
        --threads 1 --hash 16 --tc 2+0.02 --cpus 0 1 --out "$out/longer/AC"
    python3 tools/match.py --engine ./cerebrum-native --baseline "$sf" --games 2 \
        --suite v2 --pairs-unique --seed 901324 --hash 256 --threads 1 \
        --pair-cpus 3 4 2 8 --tc 600+6 --out "$out/long/final"
)
python3 tools/screen901.py replicate --out "$out"
```

The commands use the current driver. The original baseline minute pair,
first external screen and A, B and L self tests used the 0.9.0 driver.
To restore it in a separate temporary tree, apply
[driver090.patch](dev/driver090.patch) with `patch -p1`. Those jobs used
the serial path, unchanged apart from recording a model-free identity
for the new version. The L experiment uses compiled scalar parameters,
no network. Its [report](learning/report.json) pins the fitted header.
The archived per-game CSV contains options and active UCI messages.
Independent [Cerebrum](probeA.json) and [Stockfish](probeB.json) probes
also exercised the stricter confirmation settings without playing a
confirmation game. Commands to replay individual turns are in the
[diagnosis](diagnosis/README.md).

Reproduce the main mixed-time regression by sending
`go wtime 230 btime 1000 movetime 600 nodes 1000000` to a new native
process of each version. In [clock.jsonl](clock.jsonl), the command
was sent as a single line followed by EOF. The clock suite also covers
exhaustion of either limit. The black-box tests include Black to move
and the missing moving-side clock with only the opponent's clock supplied.
