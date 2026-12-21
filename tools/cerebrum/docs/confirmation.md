# Confirm a frozen engine against Stockfish 19

[confirm.py](../tools/confirm.py) runs two independent, fixed samples. It uses
the [match driver](match.md) for UCI transport, clock accounting, chess rules
and PGN generation. Use the shorter development matches to choose a candidate.
Keep the following samples sealed until that choice is final.

## Freeze and prepare

1. On Debian amd64, build the candidate from a clean, recorded commit. Save
   its build command, compiler version, source revision and binary checksum
   **before** receiving the openings. The independent 0.9.x engine has no neural model.
   Do not provide network files to either engine. Use the [official Linux x86-64 universal binary](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19).
   The driver pins its SHA-256 and records the upstream tag commit and
   embedded network digest. The latter comes from hashing the result of the
   official binary's `export_net` in a separate scratch directory. The binary
   selects its implementation on the host. A later release requires verifying
   the new binary, revision, options and networks, updating the pins, and
   starting a new campaign. Measure the same champion against both releases.
2. Reserve two equally fast physical cores on an otherwise idle machine.
   Keep their SMT siblings idle, keep the controller and other tasks off the
   reserved cores, and give each engine an equal RAM limit. The driver checks
   the reported package/core IDs and thread affinity and applies the same
   2 GiB address-space limit with `prlimit`. This limit does not reserve
   physical RAM. Virtual CPU IDs cannot prove physical isolation. Retain host
   allocation and load records.
3. Precommit the distribution, source corpus hash, selection seeds, family
   definitions, pair count and stopping rule. A reproducible design uses
   standard-start games from a previously unused human tournament corpus.
   Fix 25 sufficiently large opening families in advance, group related ECO
   branches together and take the first 16 plies of each eligible game.
   Ignore results and evaluations. Remove terminal positions, duplicates
   and transpositions by legal-en-passant EPD, including prior development,
   tuning and confirmation positions. With independent seeded shuffles draw
   20 positions per family for each control without sharing any position.
   Archive the exact selection procedure. Use a fresh sample for any new
   challenger and adjust the statistical plan in advance for multiple attempts.
   The built-in 95% procedure addresses one frozen challenger.
4. Supply UTF-8 `short.tsv` and `long.tsv`, one row per position, without a
   header. Each row has a family label, a literal tab, then space-separated
   UCI moves from startpos. Each file must have exactly `--pairs` rows
   (default 500, minimum 500). Counts by family must differ by at most one.
   The driver rejects illegal or terminal continuations and repeated final
   positions within or across controls, the bundled opening suites and the
   [0.9.0](../results/v9/learning/positions.sha256) and
   [0.9.1](../results/v901/learning/positions.sha256) learning samples.
   Both ledgers are required. Keep later sample hashes in files named
   `positions.sha256` beneath `results/`. The driver excludes every listed
   position and pins each ledger and development suite in the manifest.
   The operator must verify
   provenance, family labels, exposure outside these suites, and that the
   supplied commit produced the frozen binary.

## Run and resume

Run from a clean repository root on Linux with Python 3.11+, `taskset` and
`prlimit`. Freeze these inputs before accessing either held-out file. Preserve
the two files containing the commit and executable digest with the build log.

```sh
make native
git rev-parse HEAD > ../candidate.rev
sha256sum ./cerebrum-native > ../candidate.sha256
```

After receiving the samples, substitute the official binary, two reserved
CPU IDs and the held-out files. Use a dedicated output directory. Supply
the original frozen commit and checksum on every invocation.

```sh
export PYTHONPATH="$PWD/gui"
SF=/path/to/stockfish-linux-x86-64-universal
REV=$(cat ../candidate.rev)
DIGEST=$(cut -d' ' -f1 ../candidate.sha256)
sha256sum -c ../candidate.sha256
sha256sum "$SF"
python3 tools/confirm.py --engine ./cerebrum-native --stockfish "$SF" \
  --revision "$REV" --engine-sha256 "$DIGEST" --short short.tsv --long long.tsv --cpus 2 4 \
  --pairs 500 --seed 81019 --out results/local-confirm --quota 20
```

Repeat the same command to play another 20 games. Omit `--quota` to finish
both controls or use zero to validate and record the plan without playing.
This is a scheduling limit. Never change the sample in response to results.

The first line of `journal.jsonl` holds the frozen manifest and full schedule.
Subsequent records contain start times, load, commands, game IDs, results,
UCI probe transcripts, clock-annotated PGNs and per-game row and PGN
checksums. Each record has a checksum covering its full payload. This
detects accidental changes and provides no proof of authorship. The file
is locked for one writer and synced at each start, finish and analysis.
Back it up intact. A resumed run
verifies the manifest, order, colors, openings, clocks and checksums, then
starts with the first missing game, including the second half of a pair.
A changed build, host configuration, runner, network or suite requires a
separate directory. Keep any unfinished 0.9.0 campaign on its frozen
checkout. Its journal format predates record checksums. Do not pool versions.

An illegal move, time forfeit or engine failure in play counts as a loss.
Never retry a completed game. After a verified infrastructure interruption
such as host power loss, append `--retry-reason "recorded incident ID and cause"`
once to repeat only the unfinished game. The reason is journaled. An engine
crash at startup, unexplained abort or damaged journal invalidates the run
for certification. Investigate it and retain the evidence.

## Interpret a completed control

Both sides receive one thread, 256 MiB hash, MultiPV 1, no ponder,
no books and no external tablebases. The runner checks advertised UCI
options and ranges, sends explicit settings, waits for `readyok` and probes
a legal reply. It verifies the independent engine version and restricted
option list. It sets Stockfish to skill 20 with strength limiting off and
checks its reported embedded network and thread count. UCI
does not provide general readback of internal option values. Each game uses
fresh processes and `ucinewgame` after the probe. A pair swaps colors and
cores. Each control independently shuffles openings and first colors. The
clocks are 60 s + 0.6 s and 600 s + 6 s, respectively. The normal match
draw-claim policy applies. There is no evaluation adjudication or practical
ply cap.

At the end of each control the driver appends its summary, bootstrap result
and input checksum to the journal before writing CSV, PGN and JSON files.
On resumption it rebuilds missing exports from these records without repeating
the analysis. Any existing export requires a corresponding report and must
agree byte for byte with the journal, including the lower bound and decision.
The driver also runs
[check_matches.py](../tools/check_matches.py) before starting more games.
Recheck completed controls and run the small harness regressions as follows.

```sh
PYTHONPATH=gui python3 tools/check_matches.py results/local-confirm --clocks
PYTHONPATH=gui python3 tests/test_confirm.py
```

The score is wins plus half the draws divided by games. Average the two
scores of each opening, resample whole families with replacement 20,000
times and weight every sampled pair equally. With one pair per family
this is the ordinary pair bootstrap. The one-sided lower bound is the
1,000th smallest resampled mean. The seed for each control is in the JSON.
Treat few independent families as weak evidence even with many games.

Both controls require score ≥65%, lower bound >60% and zero Cerebrum faults.
A completed failure yields **below target**. Two passes yield **achieved**
subject to the provenance and isolation checks above. Otherwise the outcome
is **unverified**. Preserve the frozen binaries and logs for independent
replication. Longer clocks and multicore scaling are separate experiments.
