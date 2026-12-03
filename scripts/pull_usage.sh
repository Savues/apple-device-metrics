#!/bin/sh
# Pull the device's per-application usage reports (optional path).
#
#   scripts/pull_usage.sh          # fetch every date the archive is missing
#   scripts/pull_usage.sh --list   # only show what the device still holds
#
# Needs the ish-idevice CLI (https://github.com/Savues/ish-idevice), a pairing
# file, and LocalDevVPN up. Nothing here is required to use the repo: the same
# reports can be dropped into devices/iphone-01/usage/raw/ by hand.
#
# Three report families land here, all of them from /Retired:
#   xp_amp_app_usage_dnu-*.ips    App Store telemetry: installs and launches,
#                                 the launches carry foregroundDuration
#   <app>.cpu_resource-*.ips      microstackshot, bug_type 202
#   <app>.diskwrites_resource-*   microstackshot, bug_type 145
# The device keeps about a week of them, so anything older is gone for good.
#
# The reports themselves stay in a local cache (ADM_USAGE_RAW, default
# /var/minis/shared/usage-cache), never in the repository: they carry incident
# ids, beta identifiers and app container paths. Only the derived digest and
# catalog are committed.
set -eu
cd "$(dirname "$0")/.."

USAGE="devices/iphone-01/usage"
RAW="${ADM_USAGE_RAW:-/var/minis/shared/usage-cache}"
RETIRED="/Retired"
PATTERN='xp_amp_app_usage_dnu\|cpu_resource\|diskwrites_resource'
LIST_ONLY=0
[ "${1:-}" = "--list" ] && LIST_ONLY=1

command -v ish-idevice >/dev/null 2>&1 || {
    echo "ish-idevice not on PATH; see https://github.com/Savues/ish-idevice" >&2
    exit 1
}

TMP="${TMPDIR:-/tmp}/adm-usage.$$"
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

ish-idevice crash ls "$RETIRED" 2>/dev/null \
    | grep -o "$RETIRED/[^/]*\.ips$" \
    | grep -e "$PATTERN" \
    | sort > "$TMP/files.txt" || true

if [ ! -s "$TMP/files.txt" ]; then
    echo "device returned no usage reports (pairing file? LocalDevVPN?)" >&2
    exit 1
fi

# Every report name carries its date as YYYY-MM-DD; a few carry a .000 suffix.
: > "$TMP/dated.txt"
while read -r path; do
    name=${path##*/}
    date=$(printf '%s' "$name" | grep -o '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' | head -1)
    [ -n "$date" ] && echo "$date $name" >> "$TMP/dated.txt"
done < "$TMP/files.txt"
sort -u "$TMP/dated.txt" -o "$TMP/dated.txt"

echo "device holds $(cut -d' ' -f1 "$TMP/dated.txt" | sort -u | wc -l) date(s) of usage reports:" \
     "$(cut -d' ' -f1 "$TMP/dated.txt" | sort -u | tr '\n' ' ')"
[ "$LIST_ONLY" -eq 1 ] && exit 0

# A date is complete once its digest exists; the reports stay in the cache as
# gzip, one directory per date, and only feed the digest.
mkdir -p "$RAW"
: > "$TMP/missing.txt"
while read -r date name; do
    [ -f "$USAGE/$date.json" ] || echo "$date $name" >> "$TMP/missing.txt"
done < "$TMP/dated.txt"

if [ ! -s "$TMP/missing.txt" ]; then
    echo "usage archive is up to date — nothing to pull"
    exit 0
fi

echo "pulling $(cut -d' ' -f1 "$TMP/missing.txt" | sort -u | wc -l) new date(s):" \
     "$(cut -d' ' -f1 "$TMP/missing.txt" | sort -u | tr '\n' ' ')"
while read -r date name; do
    ish-idevice crash pull "$RETIRED/$name" "$TMP" >/dev/null || {
        echo "pull failed for $name" >&2
        exit 1
    }
    mkdir -p "$RAW/$date"
    gzip -c "$TMP/$name" > "$RAW/$date/$name.gz"
done < "$TMP/missing.txt"

python3 scripts/usage_digest.py "$RAW" "$USAGE"
