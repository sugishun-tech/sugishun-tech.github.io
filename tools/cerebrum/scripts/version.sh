#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Print the sole source version. With one argument, require an exact match.
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C
version=$(cat VERSION)
if [[ ! $version =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] ||
    ! printf '%s\n' "$version" | cmp -s - VERSION; then
    echo 'Expected a single X.Y.Z line in VERSION.' >&2
    exit 2
fi
if (( $# > 1 )) || { (( $# == 1 )) && [[ $1 != "$version" ]]; }; then
    printf 'Expected the bare source version %s.\n' "$version" >&2
    exit 2
fi
printf '%s\n' "$version"
