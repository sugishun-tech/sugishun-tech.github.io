#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
root="$work/root"
pkg=sumiwatch_1.0.0_all.deb
for file in build.sh install.sh uninstall.sh packaging/post* packaging/prerm; do
    /bin/sh -n "$file"
done
echo 'shell syntax OK'
dpkg-deb --info "$pkg"
dpkg-deb -R "$pkg" "$root"
for f in sumiwatch/*.py; do
    cmp "$f" "$root/usr/lib/sumiwatch/$f"
done
for f in prerm postrm postinst control; do
    cmp "packaging/$f" "$root/DEBIAN/$f"
done
cmp packaging/config.json "$root/etc/sumiwatch/config.json"
cmp packaging/sumiwatch.service "$root/usr/lib/systemd/system/sumiwatch.service"
cmp packaging/sumiwatch "$root/usr/sbin/sumiwatch"
test -x "$root/usr/sbin/sumiwatch"
test "$(stat -c %a "$root/etc/sumiwatch/config.json")" = 600
echo 'deb contents OK'
systemd-analyze --root="$root" --recursive-errors=no verify sumiwatch.service
echo 'staged unit verify OK'
sed "s|/usr/lib/sumiwatch|$root/usr/lib/sumiwatch|" "$root/usr/sbin/sumiwatch" > "$work/staged"
chmod 755 "$work/staged"
"$work/staged" --version
"$work/staged" --config "$root/etc/sumiwatch/config.json" check
"$work/staged" test >/dev/null
echo 'isolated staged CLI (import location substituted) OK'
