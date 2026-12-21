# Debian packaging and release

## Build offline

The [workflow](../.github/workflows/debian.yml) runs on amd64 in
`debian:stable-slim`. APT validates signed package indexes. The job checks that
the image codename is still stable. For 0.9.1, Debian 13 (trixie) supplies
GCC 14 and glibc 2.41. The engine package depends on the C and C++ runtimes.
The board adds Python, PyQt5 and Qt SVG. Noto CJK is recommended for Japanese.
No network file, book, external engine, tablebase or font is bundled.

Install tools once in Debian stable. The build and checks below can then run
offline from a clean source tree, including an unpacked source archive.

```sh
sudo apt update
sudo apt install --no-install-recommends build-essential python3 python3-pyqt5 python3-pyqt5.qtsvg fonts-dejavu-core file
bash scripts/debs.sh 0.9.1
(cd dist && sha256sum -c SHA256SUMS)
QT_QPA_PLATFORM=offscreen make test test-gui
```

The [packager](../scripts/debs.sh) cleans build products, builds the portable
x86-64 target with the system compiler and runs the provenance audit.
The [board builder](../gui/build-deb.sh) compares its input with a fresh
portable build and checks the [pinned board assets](../scripts/board-inputs.sha256)
before testing the version and UCI handshake. To build only
the board, run `make` and `gui/build-deb.sh ./cerebrum dist 0.9.1`. A locally
optimized or modified binary will fail this comparison. Use the full builder
to regenerate both packages and the checksum list together.

Inside a **disposable root container only**, run
`bash tests/packages.sh --disposable` after building. It installs, switches,
removes and purges both packages and checks file ownership, dependency fields,
installed size, licenses, engine behavior, the Qt launcher and test profile
preservation. Pass an absolute directory containing the previous packages
and their SHA256SUMS as a second argument to add upgrade coverage. To prepare
that directory in a full Git clone, use the following commands.

```sh
previous=$(mktemp -d)
bash scripts/previous.sh "$previous"
bash tests/packages.sh --disposable "$previous"
```

The [upgrade fixture](../scripts/previous.sh) needs Git history. For the
0.9.1 upgrade, fetch both **published 0.9.0** packages once using curl and
CA certificates. The script checks the precise ancestor commit, pins the
SHA-256 of the published checksum file and verifies both packages. Save
that directory for offline reuse. For later independent ancestors the
fallback builds the previous source tag. An incomplete history is an error.

The [package test](../tests/packages.sh) checks all payload file names
against an allowlist, compares both installed executables with the audited
build and searches from an empty environment outside the source directory.
It also checks the board icon, launcher, desktop entry and source files.
The upgrade test runs both orders. It verifies the old sibling's version,
file ownership, engine hash and installed checksums after the first switch.
Neither package needs a network connection for play. The optional external
Stockfish opponent remains a board suggestion only.

## Local test environment

The test system used an offline amd64 chroot built from Debian stable 13.8,
trixie. The stable InRelease dated 2026-11-21 verified against the Debian
archive keyring. Its SHA-256 was
`bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870`.
The 254 bootstrap packages matched the signed suite index. The unprivileged
namespace mapped a single UID and GID. Bootstrap used root ownership for
system files that normally need other groups. APT read local files as the
namespace root because the namespace cannot switch to the _apt user.
The Cerebrum packages used ordinary dpkg ownership and were tested with
the network namespace disconnected.

| Package | Debian version |
|---|---|
| g++-14, libstdc++6, libgcc-s1 | 14.2.0-19 |
| libc6 | 2.41-12+deb13u5 |
| binutils | 2.44-3 |
| make | 4.4.1-2 |
| dpkg | 1.22.22 |
| python3 | 3.13.5-1 |
| python3-pyqt5, python3-pyqt5.qtsvg | 5.15.11+dfsg-2 |
| libqt5core5t64 | 5.15.15+dfsg-6+deb13u1 |

The pinned action revisions matched the upstream Git tags. The workflow
passed local actionlint 1.7.12. The package tests disable Python bytecode
writes so their imports leave the installed directories clean. See the
[results index](README.md) for the build and test record. Hosted Actions
and publication remain untested.

## Install or upgrade

Download both packages and SHA256SUMS from the same
[release](https://github.com/sugishun-tech/cerebrum/releases).
Verify the two digests and install either package. The install commands
also upgrade an existing installation.

```sh
sha256sum -c SHA256SUMS
sudo apt install ./cerebrum-engine_0.9.1_amd64.deb
printf 'uci\nisready\nquit\n' | /usr/bin/cerebrum
```

```sh
sudo apt install ./cerebrum-board_0.9.1_amd64.deb
kifu-chess
```

Both packages can coexist. The board owns its private copy under
`/usr/lib/kifu-chess` and replaces the older `kifu-chess` package.
To switch in one transaction, run either command below.

```sh
sudo apt install ./cerebrum-board_0.9.1_amd64.deb cerebrum-engine-
sudo apt install ./cerebrum-engine_0.9.1_amd64.deb cerebrum-board-
```

Purging preserves home-directory files. Users of 0.9.0 can upgrade in place.
For earlier versions, review the [migration guide](guide.md) before reusing
UCI profiles. Keep the matching source and packages for rollbacks.

## Publish a release

Keep [VERSION](../VERSION), the [changelog](../CHANGELOG.md), runtime,
origin ledger, notices and examples in sync. Use a bare X.Y.Z tag containing
three decimal integers, with no leading zeroes or suffixes. Debian orders
`0.9.0-99 < 0.9.1 < 0.9.1-1`. Package and tag must match VERSION exactly.

Push the reviewed commit to main and wait for passing checks. Run the
following from that clean commit, stopping on any error. Only the owner
creates and pushes the tag.

```sh
set -eu
git push origin main
git fetch --tags origin
test -z "$(git status --porcelain)"
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
bash scripts/version.sh 0.9.1
test -z "$(git tag --list 0.9.1)"
git tag 0.9.1
git push origin refs/tags/0.9.1
```

The build job trusts only the runner's checkout path before querying Git.
It resolves the commit, validates the tag, builds the binaries, tests
upgrades and rebuilds the source archive before uploading artifacts.
The release job alone has write access. It verifies the commit and checksums
again and creates a new release for the existing tag. A retry cannot replace
assets silently. Investigate any existing release and use a new version for
changed source.

## Corresponding source and credits

Download `cerebrum-0.9.1-corresponding-source.tar.gz` together with
`build-info.txt` and `SOURCE.SHA256SUMS`. The build log records the source
commit, Debian release, compiler, installed package versions and digests
for the build and the upgrade fixtures.
Rebuild with the recorded toolchain to compare executable and package hashes.

```sh
sha256sum -c SOURCE.SHA256SUMS
tar -xzf cerebrum-0.9.1-corresponding-source.tar.gz
cd cerebrum-0.9.1
sha256sum -c docs/origin.sha256
bash scripts/debs.sh 0.9.1
```

When redistributing binaries, preserve the [GPLv3 license](../LICENSE),
[notices](../NOTICE), [origin ledger](origin.md) and corresponding source,
including local modifications, build inputs and scripts. Keep access to the
source alongside the binaries. [Board credits](../gui/NOTICE) cover Kifu
Chess, python-chess and the Cburnett pieces including the modified knight icon.
The board also carries its [GUI license](../gui/LICENSE). Historical contributor
credits remain in [AUTHORS](../AUTHORS).
