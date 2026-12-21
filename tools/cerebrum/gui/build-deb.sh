#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -eu
umask 022
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(dirname "$here")
binary=${1:-"$root/cerebrum"}
dest=${2:-.}
if [ "$#" -ge 3 ]; then
    version=$(bash "$root/scripts/version.sh" "$3")
else
    version=$(bash "$root/scripts/version.sh")
fi
[ "$#" -le 3 ] || exit 2
name=cerebrum-board
[ -x "$binary" ] || { echo 'Build Cerebrum first or pass the executable as argument 1.' >&2; exit 2; }
[ "$(dpkg --print-architecture)" = amd64 ] || { echo 'amd64 required.' >&2; exit 2; }
binary=$(realpath -- "$binary")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Reject anything other than the audited portable build. Rebuild in a fresh
# tree before executing or copying the supplied binary, even for board-only use.
mkdir -p "$tmp/check/docs" "$tmp/check/tools"
cp -R "$root/engine" "$root/VERSION" "$root/Makefile" "$tmp/check/"
cp "$root/docs/origin.sha256" "$tmp/check/docs/"
cp "$root/tools/audit.py" "$tmp/check/tools/"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1797724800}"
env -i PATH=/usr/bin:/bin SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" make -C "$tmp/check" -j"${JOBS:-4}" audit
cmp "$tmp/check/cerebrum" "$binary"
(cd "$root" && sha256sum -c docs/origin.sha256 && sha256sum -c scripts/board-inputs.sha256)
deps=$(bash "$root/scripts/engine-deps.sh" "$binary")
printf 'uci\nisready\nquit\n' | timeout 30 "$binary" > "$tmp/uci"
if ! grep -Fxiq "id name cerebrum $version" "$tmp/uci" || ! grep -Fxq readyok "$tmp/uci"; then
    echo "Expected a working Cerebrum $version binary." >&2
    exit 2
fi
pkg="$tmp/pkg"
app="$pkg/usr/lib/kifu-chess"
doc="$pkg/usr/share/doc/$name"
mkdir -p "$dest" "$pkg/DEBIAN" "$app/chess" "$doc" "$pkg/usr/bin"
install -m755 "$binary" "$app/cerebrum"
install -m644 "$here"/board.py "$here"/engine.py "$here"/game.py "$here"/kifu.py "$app/"
# Install only the reviewed Python modules. Ignore build caches and unrelated files.
while read -r digest path; do
    case "$path" in
        gui/chess/*.py|gui/chess/py.typed) install -m644 "$root/$path" "$app/chess/" ;;
    esac
done < "$root/scripts/board-inputs.sha256"
install -m644 "$root/scripts/board-inputs.sha256" "$doc/"
install -m644 "$here/README.md" "$here/LICENSE" "$doc/"
gzip -9nc "$root/CHANGELOG.md" > "$doc/changelog.gz"
cat "$here/NOTICE" "$root/NOTICE" > "$doc/copyright"
install -m644 "$root/AUTHORS" "$root/NOTICE" "$root/docs/origin.md" "$root/docs/origin.sha256" "$doc/"
install -m644 "$root/LICENSE" "$doc/LICENSE.engine"
install -m644 "$here/NOTICE" "$doc/NOTICE.board"
install -Dm644 "$here/kifu-chess.desktop" "$pkg/usr/share/applications/kifu-chess.desktop"
install -Dm644 "$here/kifu-chess.png" "$pkg/usr/share/icons/hicolor/128x128/apps/kifu-chess.png"
cat > "$pkg/usr/bin/kifu-chess" <<'LAUNCH'
#!/bin/sh
exec /usr/bin/python3 -B -E -s /usr/lib/kifu-chess/kifu.py "$@"
LAUNCH
chmod 755 "$pkg/usr/bin/kifu-chess"
cat > "$pkg/DEBIAN/control" <<CONTROL
Package: $name
Version: $version
Architecture: amd64
Section: games
Conflicts: kifu-chess
Replaces: kifu-chess
Priority: optional
Maintainer: Kifu Chess contributors <kifu-chess@localhost.invalid>
Depends: $deps, python3 (>= 3.11), python3-pyqt5, python3-pyqt5.qtsvg
Recommends: fonts-noto-cjk
Suggests: stockfish
Installed-Size: $(sh "$root/scripts/installed-size.sh" "$pkg/usr")
Description: Japanese desktop chessboard with Cerebrum $version
 Play and review games locally, choose a player or UCI engine for either
 side, reverse the board, undo or redo moves and import PGN and FEN.
CONTROL
(cd "$pkg" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum >DEBIAN/md5sums)
find "$pkg" -exec touch -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group -Zxz -z2 --build "$pkg" "$dest/${name}_${version}_amd64.deb"
