#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Reproduce historical diagnostics in isolated copies. Never patch the release.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
root=$PWD
dev=$root/results/v901/dev
out=${1:-build/lab}
mkdir -p "$(dirname "$out")"
mkdir "$out"
out=$(cd "$out" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sha256sum -c docs/origin.sha256
for version in base fast; do
    mkdir "$tmp/$version"
    cp -R Makefile VERSION engine "$tmp/$version"
    (
        cd "$tmp/$version"
        patch -s -p1 < "$dev/$version.patch"
        if [[ $version == base ]]; then sha256sum -c "$dev/base.sha256"; fi
        make all native
        cp cerebrum "$out/$version-portable"
        cp cerebrum-native "$out/$version"
    )
done
mv "$out/base" "$out/HEAD"
for id in A B AB C AC; do
    cp -R "$tmp/base" "$tmp/$id"
    (
        cd "$tmp/$id"
        patch -s -p1 < "$dev/$id.patch"
        make -B native
        cp cerebrum-native "$out/$id"
    )
done
cp -R learning "$tmp/base/"
(
    cd "$tmp/base"
    python3 learning/train.py "$tmp/fit"
    for file in samples.tsv report.json validation.csv positions.sha256; do
        cmp "$tmp/fit/$file" "$root/results/v901/learning/$file"
    done
    g++ -std=c++20 -pthread -Iengine -Wall -Wextra -Wpedantic '-DCB_VERSION="0.9.0"' \
        -O3 -march=native engine/main.cpp engine/board.cpp "$tmp/fit/eval.cpp" \
        engine/search.cpp -o "$out/L"
)
python3 - "$out" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

digests = json.loads(Path("results/v901/builds.json").read_text())["builds_sha256"]
for p in sorted(Path(sys.argv[1]).iterdir()):
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    print(p.name, sha, "matched" if sha == digests[p.name] else "different build")
PY
