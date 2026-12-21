#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ "$(id -u)" -eq 0 ] || { echo 'Run with sudo.' >&2; exit 1; }
dpkg -i ./sumiwatch_1.0.0_all.deb
/usr/sbin/sumiwatch check
systemctl enable --now sumiwatch.service
systemctl --no-pager status sumiwatch.service
