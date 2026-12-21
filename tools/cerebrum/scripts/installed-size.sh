#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Count whole KiB per installed file and one KiB per directory. Ignore
# filesystem block allocation, compression and directory entry sizes.
set -eu
test -d "$1"
find "$1" -printf '%y %s\n' | awk '
    { total += ($1 == "f" || $1 == "l") ? int(($2 + 1023) / 1024) : 1 }
    END { print total }
'
