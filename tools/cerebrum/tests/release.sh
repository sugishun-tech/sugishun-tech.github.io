#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")/.."
v=$(bash scripts/version.sh)
[[ $(bash scripts/version.sh "$v") == "$v" ]]
for bad in "" "v$v" "$v-1" "$v+meta" "0$v" " $v" "$v " "$v/" "$v"$'\n' 1.2 1.2.3.4 '*.*.*' "${v%.*}.1${v##*.}"; do
    if bash scripts/version.sh "$bad" 2>/dev/null; then
        echo 'Unexpectedly accepted a bad tag.' >&2
        exit 1
    fi
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/scripts"
cp scripts/version.sh "$tmp/scripts/"
for tag in 0.0.0 1.2.3 100.20.300; do
    printf '%s\n' "$tag" > "$tmp/VERSION"
    [[ $(bash "$tmp/scripts/version.sh" "$tag") == "$tag" ]]
done
for tag in 01.0.1 1.00.3 1.2.03 v1.2.3 1.2.3-1 1x2x3 $'1.2.3\n' $'1.2.3\n1.2.3'; do
    printf '%s\n' "$tag" > "$tmp/VERSION"
    if bash "$tmp/scripts/version.sh" "$tag" 2>/dev/null; then exit 1; fi
done
dpkg --compare-versions 0.9.0-99 lt "$v"
dpkg --compare-versions "$v" lt "$v-1"
for s in scripts/*.sh tests/{release,packages}.sh; do bash -n "$s"; done
sh -n gui/build-deb.sh
sha256sum --quiet -c scripts/board-inputs.sha256
# Run negative checks on a temporary copy only. Require the same copy to pass
# before each simulated input can count as a successful rejection.
if [[ -x cerebrum && -f build/portable.map ]]; then
    mkdir -p "$tmp"/{build,tools,docs}
    cp -R VERSION Makefile engine cerebrum "$tmp/"
    cp docs/origin.sha256 "$tmp/docs/"
    cp tools/audit.py "$tmp/tools/"
    cp build/portable.map "$tmp/build/"
    (
        cd "$tmp"
        python3 tools/audit.py >/dev/null
        for extra in stray.nnue extra.onnx network.sha256 src fallback; do
            if [[ $extra == fallback ]]; then
                cp cerebrum "$extra"
            else
                touch "$extra"
            fi
            if python3 tools/audit.py > log 2>&1; then exit 1; fi
            grep -Fq 'Origin check failed:' log
            rm "$extra"
        done
        echo '// test local edit' >> engine/board.hpp
        if python3 tools/audit.py > log 2>&1; then exit 1; fi
        grep -Fq 'engine/board.hpp changed' log
    )
fi
echo "PASS release version $v and rejection of invalid or mismatched tags"
