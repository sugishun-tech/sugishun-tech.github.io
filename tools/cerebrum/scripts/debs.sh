#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $# == 1 ]] || { echo 'Usage: bash scripts/debs.sh X.Y.Z' >&2; exit 2; }
version=$(bash scripts/version.sh "$1")
[[ $(dpkg --print-architecture) == amd64 ]]
umask 022
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-1797724800}
# Always package the default x86-64 target with the system toolchain.
env -i PATH=/usr/bin:/bin SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" make clean
env -i PATH=/usr/bin:/bin SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" make -j"${JOBS:-4}"
env -i PATH=/usr/bin:/bin SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" make audit
[[ $(./cerebrum --version) == "cerebrum $version" ]]
deps=$(bash scripts/engine-deps.sh ./cerebrum)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
pkg=$tmp/engine
doc=$pkg/usr/share/doc/cerebrum-engine
mkdir -p "$pkg/DEBIAN" "$doc" "$tmp/out" dist
install -Dm755 cerebrum "$pkg/usr/bin/cerebrum"
install -m644 AUTHORS LICENSE NOTICE docs/origin.md docs/origin.sha256 "$doc/"
gzip -9nc CHANGELOG.md > "$doc/changelog.gz"
cp NOTICE "$doc/copyright"
cat >"$pkg/DEBIAN/control" <<CONTROL
Package: cerebrum-engine
Version: $version
Architecture: amd64
Section: games
Priority: optional
Maintainer: Cerebrum contributors <cerebrum@localhost.invalid>
Depends: $deps
Installed-Size: $(sh scripts/installed-size.sh "$pkg/usr")
Description: standalone Cerebrum UCI chess engine
 Play standard chess with an offline, single-threaded engine.
 The Japanese Kifu Chess board is available separately.
CONTROL
(cd "$pkg" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum >DEBIAN/md5sums)
find "$pkg" -exec touch -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group -Zxz -z2 --build "$pkg" "$tmp/out/cerebrum-engine_${version}_amd64.deb"
gui/build-deb.sh ./cerebrum "$tmp/out" "$version"
(cd "$tmp/out" && sha256sum -- *.deb >SHA256SUMS)
mv "$tmp/out/"* dist/
