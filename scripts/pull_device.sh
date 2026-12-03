#!/bin/sh
# Pull the daily analytics files straight off the device (optional path).
#
#   scripts/pull_device.sh          # fetch anything newer than the archive
#   scripts/pull_device.sh --list   # only show what the device still holds
#
# Needs the ish-idevice CLI (https://github.com/Savues/ish-idevice), a pairing
# file, and LocalDevVPN up. Nothing here is required to use the repo: the same
# files can be dropped in by hand and imported with scripts/update.sh.
#
# The device keeps roughly a week of analytics in /Retired under the
# crash-report namespace, so an older gap cannot be filled this way.
set -eu
cd "$(dirname "$0")/.."

ARCHIVE="devices/iphone-01/analytics"
RETIRED="/Retired"
LIST_ONLY=0
[ "${1:-}" = "--list" ] && LIST_ONLY=1

command -v ish-idevice >/dev/null 2>&1 || {
    echo "ish-idevice not on PATH; see https://github.com/Savues/ish-idevice" >&2
    exit 1
}

TMP="${TMPDIR:-/tmp}/adm-pull.$$"
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

# One line per Analytics file the device still holds.
ish-idevice crash ls "$RETIRED" 2>/dev/null \
    | grep -o '/Retired/Analytics-[0-9-]*[^/]*\.ips\(\.ca\.synced\)\?$' \
    | sort > "$TMP/device.txt" || true

if [ ! -s "$TMP/device.txt" ]; then
    echo "device returned no analytics files (pairing file? LocalDevVPN?)" >&2
    exit 1
fi

# Newest file per date, so a date with several re-reports is pulled once.
sed 's#.*/Analytics-\([0-9-]*\)-.*#\1 &#' "$TMP/device.txt" \
    | sort -k1,1 -k2,2 | awk '{last[$1]=$2} END {for (d in last) print d, last[d]}' \
    | sort > "$TMP/newest.txt"

echo "device holds $(wc -l < "$TMP/newest.txt") dates:" \
     "$(cut -d' ' -f1 "$TMP/newest.txt" | tr '\n' ' ')"
[ "$LIST_ONLY" -eq 1 ] && exit 0

: > "$TMP/missing.txt"
while read -r date path; do
    [ -f "$ARCHIVE/$date.json" ] || echo "$date $path" >> "$TMP/missing.txt"
done < "$TMP/newest.txt"

if [ ! -s "$TMP/missing.txt" ]; then
    echo "archive is up to date — nothing to pull"
    exit 0
fi

echo "pulling $(wc -l < "$TMP/missing.txt") new date(s):"
cut -d' ' -f1 "$TMP/missing.txt" | tr '\n' ' '; echo

set --
while read -r date path; do
    ish-idevice crash pull "$path" "$TMP" >/dev/null || {
        echo "pull failed for $date" >&2
        exit 1
    }
    set -- "$@" "$TMP/$(basename "$path")"
done < "$TMP/missing.txt"

sh scripts/update.sh "$@"