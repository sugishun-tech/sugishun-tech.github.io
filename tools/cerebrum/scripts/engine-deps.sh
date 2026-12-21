#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Support the Debian 13 baseline compiler and runtime, including unwinding.
set -euo pipefail
export LC_ALL=C
dynamic=$(readelf -d "$1")
grep -Fq 'Shared library: [libc.so.6]' <<<"$dynamic"
grep -Fq 'Shared library: [libstdc++.so.6]' <<<"$dynamic"
if grep -E '\((RUNPATH|RPATH)\)' <<<"$dynamic" >&2 ||
   grep '(NEEDED)' <<<"$dynamic" | grep -Ev '\[(libstdc\+\+\.so\.6|libgcc_s\.so\.1|libc\.so\.6|libm\.so\.6)\]$' >&2; then
    echo 'Unexpected runtime dependency.' >&2
    exit 1
fi
echo 'libc6 (>= 2.41), libstdc++6 (>= 14), libgcc-s1 (>= 14)'
