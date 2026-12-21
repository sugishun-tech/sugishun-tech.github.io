#!/bin/sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo 'Run with sudo.' >&2; exit 1; }
case "${1-}" in
  '') dpkg --remove sumiwatch ;;
  --purge) dpkg --purge sumiwatch ;;
  *) echo 'usage: uninstall.sh [--purge]' >&2; exit 2 ;;
esac
