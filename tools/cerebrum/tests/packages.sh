#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Installs and removes packages. Run only inside a fresh disposable container.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1:-} != --disposable || $EUID != 0 || $# -gt 2 ]]; then
    echo 'Run as root in a disposable system: bash tests/packages.sh --disposable [previous-dist]' >&2
    exit 2
fi
version=$(bash scripts/version.sh)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen XDG_CONFIG_HOME="$tmp/config" HOME="$tmp"
unset PYTHONPATH
mkdir -p "$XDG_CONFIG_HOME/kifu-chess"
printf '{"threads":1}\n' > "$XDG_CONFIG_HOME/kifu-chess/settings.json"
printf '1. e4 *\n' > "$HOME/game.pgn"
sha256sum "$XDG_CONFIG_HOME/kifu-chess/settings.json" "$HOME/game.pgn" > "$tmp/user-files"
engine="./dist/cerebrum-engine_${version}_amd64.deb"
board="./dist/cerebrum-board_${version}_amd64.deb"
app=/usr/lib/kifu-chess
(cd dist && sha256sum -c SHA256SUMS)

# Refuse any undeclared data, even if a file has an innocuous extension
# and the generated package checksums happen to include it.
expected_payload() {
    local kind=$1 doc="./usr/share/doc/cerebrum-$1"
    printf '%s\n' "$doc"/{AUTHORS,LICENSE,NOTICE,changelog.gz,copyright,origin.md,origin.sha256}
    if [[ $kind == engine ]]; then
        echo ./usr/bin/cerebrum
    else
        printf '%s\n' "$doc"/{LICENSE.engine,NOTICE.board,README.md,board-inputs.sha256}
        printf '%s\n' ./usr/bin/kifu-chess ./usr/lib/kifu-chess/{cerebrum,board.py,engine.py,game.py,kifu.py}
        awk '$2 ~ /^gui\/chess\// {sub(/^gui\//, "./usr/lib/kifu-chess/", $2); print $2}' scripts/board-inputs.sha256
        echo ./usr/share/applications/kifu-chess.desktop
        echo ./usr/share/icons/hicolor/128x128/apps/kifu-chess.png
    fi
}

for kind in engine board; do
    name=cerebrum-$kind
    deb=./dist/${name}_${version}_amd64.deb
    dpkg-deb --info "$deb"
    dpkg-deb --contents "$deb" > "$tmp/$kind.contents"
    [[ $(dpkg-deb -f "$deb" Package) == "$name" ]]
    [[ $(dpkg-deb -f "$deb" Version) == "$version" ]]
    [[ $(dpkg-deb -f "$deb" Architecture) == amd64 ]]
    size=$(awk '$6 != "./" { sum += /^d/ ? 1 : int(($3 + 1023)/1024) } END { print sum }' "$tmp/$kind.contents")
    [[ $(dpkg-deb -f "$deb" Installed-Size) == "$size" ]]
    awk '$2 != "root/root" || $1 !~ /^(drwxr-xr-x|-rwxr-xr-x|-rw-r--r--)$/ {exit 1}' "$tmp/$kind.contents"
    expected_payload "$kind" | sort > "$tmp/$kind.expected"
    dpkg-deb --fsys-tarfile "$deb" | tar -tf - | grep -v '/$' | sort > "$tmp/$kind.actual"
    diff -u "$tmp/$kind.expected" "$tmp/$kind.actual"
    if dpkg-query -W "$name" 2>/dev/null; then exit 1; fi
done
deps=$(bash scripts/engine-deps.sh cerebrum)
[[ $(dpkg-deb -f "$engine" Depends) == "$deps" ]]
[[ $(dpkg-deb -f "$board" Depends) == "$deps, python3 (>= 3.11), python3-pyqt5, python3-pyqt5.qtsvg" ]]
if grep -Ei '(\.nnue|\.onnx|\.bin|/stockfish|network\.sha256|/config\.toml)$' "$tmp"/*.contents; then
    echo 'Unexpected model, executable or obsolete configuration.' >&2
    exit 1
fi
[[ $(awk '$1 == "-rwxr-xr-x" {print $6}' "$tmp/engine.contents") == ./usr/bin/cerebrum ]]
[[ $(awk '$1 == "-rwxr-xr-x" {print $6}' "$tmp/board.contents") == $'./usr/bin/kifu-chess\n./usr/lib/kifu-chess/cerebrum' ]]
[[ $(dpkg-deb -f "$board" Conflicts) == kifu-chess ]]
[[ $(dpkg-deb -f "$board" Replaces) == kifu-chess ]]

install_deb() {
    # Debian slim filters /usr/share/doc by default. Exercise a full install.
    apt-get -o 'Dpkg::Options::=--path-include=/usr/share/doc/cerebrum-*' \
        install -y --no-install-recommends "$@"
}

check_installed() {
    local kind=$1 binary=$2 name=cerebrum-$1 doc=/usr/share/doc/cerebrum-$1
    [[ $(dpkg-query -W -f='${Status} ${Version}' "$name") == "install ok installed $version" ]]
    [[ $(dpkg-query -S "$binary") == "$name: $binary" ]]
    [[ $(stat -c '%a %u %g' "$binary") == '755 0 0' ]]
    cmp cerebrum "$binary"
    for file in AUTHORS NOTICE; do cmp "$file" "$doc/$file"; done
    cmp docs/origin.md "$doc/origin.md"
    cmp docs/origin.sha256 "$doc/origin.sha256"
    [[ ! -e $doc/network.sha256 ]]
    gzip -dc "$doc/changelog.gz" | cmp - CHANGELOG.md
    test -s "$doc/copyright"
    (cd / && md5sum -c "/var/lib/dpkg/info/$name.md5sums" >/dev/null)
    printf 'uci\nisready\nquit\n' | timeout 30 "$binary" > "$tmp/$kind.uci"
    grep -Fxi "id name cerebrum $version" "$tmp/$kind.uci"
    grep -Fx readyok "$tmp/$kind.uci"
    timeout 30 "$binary" go perft 3 > "$tmp/$kind.perft"
    grep -Fx 'Nodes searched: 8902' "$tmp/$kind.perft"
    # Start a real search away from the source, without a PATH or GUI.
    (cd "$tmp" && timeout 30 env -i PATH= HOME="$tmp" "$binary" go depth 3) > "$tmp/$kind.play"
    grep -Ex 'bestmove (([a-h])2\2[34]|b1[ac]3|g1[fh]3)' "$tmp/$kind.play"
    if [[ $kind == engine ]]; then
        cmp LICENSE "$doc/LICENSE"
        cmp NOTICE "$doc/copyright"
    else
        cmp gui/README.md "$doc/README.md"
        cmp gui/LICENSE "$doc/LICENSE"
        cmp scripts/board-inputs.sha256 "$doc/board-inputs.sha256"
        cmp LICENSE "$doc/LICENSE.engine"
        cmp gui/NOTICE "$doc/NOTICE.board"
        cmp gui/kifu-chess.desktop /usr/share/applications/kifu-chess.desktop
        cmp gui/kifu-chess.png /usr/share/icons/hicolor/128x128/apps/kifu-chess.png
        cat gui/NOTICE NOTICE | cmp - "$doc/copyright"
        [[ $(dpkg-query -S /usr/bin/kifu-chess) == 'cerebrum-board: /usr/bin/kifu-chess' ]]
        for file in gui/{board,engine,game,kifu}.py gui/chess/*.py gui/chess/py.typed; do
            cmp "$file" "$app/${file#gui/}"
        done
        (cd "$app" && python3 -B -c 'import kifu; assert kifu.discover("Cerebrum") == "/usr/lib/kifu-chess/cerebrum"')
    fi
}

# Fresh engine, board with the engine removed, then the reverse transition.
install_deb "$engine"
check_installed engine /usr/bin/cerebrum
test ! -e "$app"
install_deb "$board" cerebrum-engine-
test ! -e /usr/bin/cerebrum
check_installed board "$app/cerebrum"
# The launcher must enter its event loop. Functional tests below exercise the window.
status=0
timeout 2 kifu-chess || status=$?
[[ $status == 124 ]]
# -P keeps the source tests' directory off sys.path. Exercise only the
# installed modules, without writing bytecode into the package directories.
(
    export PYTHONPATH="$app"
    python3 -BP gui/test_engine.py "$app/cerebrum"
    python3 -BP gui/test_gui.py "$app/cerebrum"
    python3 -BP gui/test_history.py
    python3 -BP gui/test_pgn.py > "$tmp/pgn.csv"
)
install_deb "$engine" cerebrum-board-
test ! -e "$app"
test ! -e /usr/bin/kifu-chess
check_installed engine /usr/bin/cerebrum
apt-get purge -y cerebrum-engine

# Start from the previous tag when present. Both package variants can coexist.
if [[ -n ${2:-} ]]; then
    (cd "$2" && sha256sum -c SHA256SUMS)
    old=("$2"/cerebrum-{board,engine}_*_amd64.deb)
    [[ ${#old[@]} == 2 ]]
    for deb in "${old[@]}"; do
        previous=$(dpkg-deb -f "$deb" Version)
        dpkg --compare-versions "$previous" lt "$version"
        dpkg --compare-versions "$previous-99" lt "$version"
        [[ $(dpkg-deb -f "$deb" Architecture) == amd64 ]]
        [[ $(basename "$deb") == "$(dpkg-deb -f "$deb" Package)_${previous}_amd64.deb" ]]
    done
    # Upgrade either package first. The other package must keep its own
    # executable and data until the owner chooses to upgrade that too.
    for first in engine board; do
        install_deb "${old[@]}"
        for deb in "${old[@]}"; do
            [[ $(dpkg-query -W -f='${Version}' "$(dpkg-deb -f "$deb" Package)") == "$(dpkg-deb -f "$deb" Version)" ]]
        done
        if [[ $first == engine ]]; then
            untouched=cerebrum-board
            keep="$app/cerebrum"
            updated=/usr/bin/cerebrum
        else
            untouched=cerebrum-engine
            keep=/usr/bin/cerebrum
            updated="$app/cerebrum"
        fi
        before=$(dpkg-query -W -f='${Version}' "$untouched")
        sha256sum "$keep" > "$tmp/other"
        install_deb "${!first}"
        check_installed "$first" "$updated"
        [[ $(dpkg-query -W -f='${Version}' "$untouched") == "$before" ]]
        [[ $(dpkg-query -S "$keep") == "$untouched: $keep" ]]
        sha256sum -c "$tmp/other"
        (cd / && md5sum -c "/var/lib/dpkg/info/$untouched.md5sums" >/dev/null)
        echo "PASS upgraded $first first, preserved $untouched $before"
        if [[ $first == engine ]]; then
            apt-get purge -y cerebrum-board cerebrum-engine
        fi
    done
fi
install_deb "$board" "$engine"
check_installed engine /usr/bin/cerebrum
check_installed board "$app/cerebrum"
apt-get purge -y cerebrum-board cerebrum-engine
for path in /usr/bin/{kifu-chess,cerebrum} "$app" /usr/share/doc/cerebrum-{board,engine} \
            /usr/share/applications/kifu-chess.desktop /usr/share/icons/hicolor/128x128/apps/kifu-chess.png; do
    test ! -e "$path"
done
sha256sum -c "$tmp/user-files"
echo "PASS fresh install, both switches, coexistence and purge"
