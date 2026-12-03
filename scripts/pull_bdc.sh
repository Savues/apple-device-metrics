#!/bin/sh
# Refresh the BatteryBDC tables (optional path).
#
#   scripts/pull_bdc.sh                     # capture, extract, rebuild tables
#   scripts/pull_bdc.sh --archive FILE      # reuse a sysdiagnose tar.gz
#
# Needs the ish-idevice CLI and an unlocked device on the pairing connection.
# The capture asks for collectFullLogs=false: about 320 MB and 3 minutes instead
# of 1.4 GB and 14 minutes, with BatteryBDC and the powerlog databases intact.
#
# The device keeps BDC data for the life of the install (a flash resets it), so
# this does not have to run on a schedule to avoid losing history. Powerlog
# rolls at roughly 30 days, which is what makes a weekly capture worthwhile.
set -eu
cd "$(dirname "$0")/.."

CACHE="${ADM_BDC_CACHE:-/var/minis/shared/battery-cache}"
TIMEOUT="${ADM_BDC_TIMEOUT:-900}"
ARCHIVE=""

while [ $# -gt 0 ]; do
    case "$1" in
        --archive) ARCHIVE="$2"; shift 2 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

command -v ish-idevice >/dev/null 2>&1 || {
    echo "ish-idevice not on PATH; see https://github.com/Savues/ish-idevice" >&2
    exit 1
}

mkdir -p "$CACHE"

if [ -n "$ARCHIVE" ]; then
    [ -f "$ARCHIVE" ] || { echo "no such archive: $ARCHIVE" >&2; exit 1; }
    ish-idevice battery-archive --archive "$ARCHIVE" "$CACHE"
else
    ish-idevice battery-archive --no-full-logs --timeout "$TIMEOUT" "$CACHE"
fi

python3 scripts/bdc_digest.py "$CACHE" devices/iphone-01/bdc
