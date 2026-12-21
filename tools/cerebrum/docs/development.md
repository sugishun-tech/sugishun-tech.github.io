# Development

## Isolated engine

The [origin ledger](origin.md) accounts for every playing module and the
[learning notes](learning.md) describe each evaluation term. C++20 provides
portable population counts, bit scanning, compile-time ray geometry and
value semantics for undo. A 64-bit mask covers the entire board. The new
program has four translation units and seven engine files. It needs only
a compiler, the C++ runtime and Make.

```sh
make clean
make
make native
make audit
make test test-gui PYTHON=/usr/bin/python3
taskset -c 8 python3 tools/measure.py ./cerebrum ./cerebrum-native
```

Choose a permitted CPU ID in the last command. The measurements check that
the two targets visit exactly the same nodes, choose the same move and emit
the same score/PV signature at fixed depth. The warm pass immediately
repeats the position with the same hash and ordering state. See the
[measurements](results-v901.md) and [test guide](../tests/README.md).
Only the generic x86-64 binary enters packages. The optional native target
enables host instructions and can be incompatible with other machines.

## Rules and search

The board stores piece and side masks plus a square array. Legal targets
intersect the checking rays and pin constraints. King moves use occupancy
without the moving king. En passant simulates both disappearing pawns.
Keys omit an en passant square when the capture is illegal. Generation
uses no external table or file. Undo discards a child copy. Legal history
and the halfmove clock are separate from the position key.

Search applies iterative deepening and a full first move followed by
narrow-window probes. An improving bound inside the window triggers a
full search. Checks force evasions even in quiescence. Otherwise the
horizon considers captures, promotions and announced draw claims.
The search checks mate before automatic fivefold, 75-move and detected
dead-material draws. It permits threefold and 50-move claims, including
an intended move, while continuing to look for better outcomes. A client
can choose to adjudicate claims immediately. The detector covers bare
kings, a lone minor and bishops confined to one square color. It does
not prove every possible dead position, including general blocked fortresses.
The ply cap and static evaluation can miss a forced mate. The table can
reuse a legal move suggestion across histories, but requires a matching
reversible-path fingerprint before using the value. Hash collisions remain
possible. Entries are local to a single search worker.

The UCI reader joins a canceled job before changing board state. An atomic
flag interrupts search. New games clear cached moves and scores. Under
clock pressure the worker uses a fallback from the legal root list. The
clock reserve increases proportionally over the final half second. At
150 ms or less the reader computes a bounded reply directly, with at most
256 nodes and 1 ms of requested search. Operating system delays can exceed
this budget. Fixed movetime requests have their own allowance.

## Reproduce the 0.9.1 experiments

See the [run ledger](results-v901.md) and the [commands](../results/v901/README.md).
The fast path first proves mobility with an unblocked pawn on a file
that can advance without uncovering a king attack. A file pin blocks
the same ray after a straight push. Pawns on a non-file ray through
the king are excluded. In check or when this witness fails, generate
all legal moves. Also use the full path with seven or more reversible
halfmoves. Reaching a position a third time takes at least two four-ply
cycles, so the eighth move can already justify a claim by announcement.
Elsewhere, outside check at quiescence depth, defer generation until the
stand-pat score fails to cut off. Generate only legal captures and
promotions, retaining their original order including en passant.

## Reproduce the 0.9.0 experiments

Use a clean **0.9.0 checkout** for this section, including that release's
trainer, test driver and engine. Keep it separate from 0.9.1 experiments.

The [plan](../results/v9/plan.md) identifies the independent pilot, screen,
time corrections and selection rule. The [developer matches](match.md)
and [confirmation driver](confirmation.md) are separate from training.
Never import games or external engine decisions into learning.

Use temporary source copies for historical experimental builds. From the
repository root run the following commands. The zero-context patches apply
to the final source, **one at a time**. The native hashes depend on the CPU
and exact compiler. Do not ship an experimental build.

```sh
set -eu
root=$PWD
tmp=$(mktemp -d)
for step in pilot screen clock release; do
    mkdir "$tmp/$step"
    cp -R Makefile VERSION engine "$tmp/$step"
    (cd "$tmp/$step" && patch -p1 < "$root/results/v9/dev/$step.patch" && make native && make)
    sha256sum "$tmp/$step"/cerebrum*
done
python3 learning/train.py "$tmp/fit"
mkdir "$tmp/screen/tools"
cp tools/variants.py "$tmp/screen/tools"
(cd "$tmp/screen" && python3 tools/variants.py "$tmp/fit")
mkdir -p build/lab
cp "$tmp/screen/cerebrum-native" build/lab/HEAD
for name in A B AB L; do cp "$tmp/screen/build/lab/$name" build/lab/; done
sha256sum build/lab/HEAD build/lab/A build/lab/B build/lab/AB build/lab/L
```

A, B and AB can also be applied as separate patches to search.cpp in a
fresh screen copy. L replaces only the evaluation translation unit during
the experimental build. Use the pinned opponent recorded in the
[verification log](../results/v9/opponent.md). These commands assume
logical CPUs 2 through 7 exist. Change affinity for another host and keep
the new results separate.

```sh
export PYTHONPATH="$PWD/gui"
python3 tools/development.py external --sf ../opponent/sf19 --out "$tmp/external"
python3 tools/development.py self1 --out "$tmp/self1"
python3 tools/development.py self2 --out "$tmp/self2"
python3 tools/verify_migration.py
```

The last command checks the archived 0.9.0 records against the archived
driver hash, game clocks, counts, opening identities and the learning
exclusions. Use the 0.9.0 driver when revisiting these historical results.
The [diagnostic replays](../results/v9/diagnosis/README.md) use the pilot
executable from the first step. Use fresh destinations for new trials.
