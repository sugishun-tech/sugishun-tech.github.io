#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Reproduce one block in a fresh output directory. See docs/results-v801.md.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD/gui"
if (( $# != 4 )); then
  echo "Usage: bash results/v801/repeat.sh ID ENGINE OPPONENT NEW_PREFIX" >&2
  exit 2
fi
python3 - "$@" <<'PY'
from pathlib import Path
import json
import os
import sys

name, a, b, out = sys.argv[1:]
path = Path("results/v801") / (name + ".json")
if name != Path(name).name or not path.is_file():
    raise ValueError("Expected a development ID, e.g. release")
params = json.loads(path.read_text())["settings"]
cmd = [sys.executable, "tools/match.py", "--engine", a, "--baseline", b, "--out", out]
for key in ("tc", "threads", "hash", "jobs", "suite", "seed", "games", "max_plies"):
    cmd.extend(["--" + key.replace("_", "-"), str(params[key])])
for side in "ab":
    for option in params["set_" + side]:
        cmd.extend(["--set-" + side, option])
for flag in ("pairs_unique", "reuse_processes"):
    if params[flag]:
        cmd.append("--" + flag.replace("_", "-"))
if params.get("cpus"):
    cmd.extend(["--cpus", *map(str, params["cpus"])])
    os.sched_setaffinity(0, params["cpus"])
os.execv(sys.executable, cmd)
PY
