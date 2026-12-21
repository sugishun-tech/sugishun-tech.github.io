#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 022
base=$(mktemp -d)
trap 'rm -rf -- "$base"' EXIT
pkg="$base/pkg"
install -d "$pkg/DEBIAN" "$pkg/usr/sbin" "$pkg/usr/lib/sumiwatch/sumiwatch" \
  "$pkg/usr/lib/systemd/system" "$pkg/etc/sumiwatch" "$pkg/usr/share/doc/sumiwatch"
install -m 0644 packaging/control "$pkg/DEBIAN/"
install -m 0755 packaging/postinst packaging/prerm packaging/postrm "$pkg/DEBIAN/"
echo /etc/sumiwatch/config.json > "$pkg/DEBIAN/conffiles"
install -m 0600 packaging/config.json "$pkg/etc/sumiwatch/"
install -m 0755 packaging/sumiwatch "$pkg/usr/sbin/"
install -m 0644 sumiwatch/*.py "$pkg/usr/lib/sumiwatch/sumiwatch/"
install -m 0644 packaging/sumiwatch.service "$pkg/usr/lib/systemd/system/"
install -m 0644 README.md "$pkg/usr/share/doc/sumiwatch/"
install -m 0644 LICENSE "$pkg/usr/share/doc/sumiwatch/copyright"
dpkg-deb --root-owner-group --build "$pkg" ./sumiwatch_1.0.0_all.deb
