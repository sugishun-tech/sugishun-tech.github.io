#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# CI upgrade fixture only. Never run by a build or by the installed software.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 1 && $1 == /* && -d $1 ]]
version=$(bash scripts/version.sh)
tags=$(git tag --merged HEAD --sort=-version:refname)
while read -r tag; do
    [[ $tag =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] || continue
    dpkg --compare-versions "$tag" lt "$version" || continue
    if [[ $tag == 0.9.0 ]]; then
        # Test the first independent release as installed by existing users.
        [[ $(git rev-parse --verify "refs/tags/$tag^{commit}") == e62957ffad5c98cc28d0feced4eea7fa7723a0b9 ]]
        cd "$1"
        url="https://github.com/sugishun-tech/cerebrum/releases/download/$tag"
        curl -fsSL --retry 3 "$url/SHA256SUMS" -o SHA256SUMS
        echo 'ddf6ffaf5d544e7f7c9da864f4d32d7622bbce25ef966324e5c967afccfa2ae8  SHA256SUMS' | sha256sum -c -
        for file in cerebrum-{board,engine}_"$tag"_amd64.deb; do
            curl -fsSL --retry 3 "$url/$file" -o "$file"
        done
        sha256sum -c SHA256SUMS
    else
        dpkg --compare-versions "$tag" gt 0.9.0 || exit 1
        tree=$(mktemp -d)
        trap 'rm -rf "$tree"' EXIT
        git archive "refs/tags/$tag" | tar -xC "$tree"
        (cd "$tree" && bash scripts/debs.sh "$tag")
        cp "$tree"/dist/{*.deb,SHA256SUMS} "$1/"
    fi
    exit 0
done <<< "$tags"
echo 'Missing previous version in the release history.' >&2
exit 1
