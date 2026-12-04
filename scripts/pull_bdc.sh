#!/bin/sh
# Refresh the BatteryBDC tables (optional path).
#
#   scripts/pull_bdc.sh                          # iphone-17, rebuilt from a new capture
#   scripts/pull_bdc.sh --archive FILE           # reuse a sysdiagnose tar.gz
#   scripts/pull_bdc.sh --out devices/ipad-mini-a17pro/bdc \
#       --pairing pairing/ipad.plist --host 192.168.31.149 --port 49152
#                                                # any other device, over the LAN
#
# Needs the ish-idevice CLI and an unlocked device on the pairing connection.
# The capture asks for collectFullLogs=false and streams: the archive is
# ~324 MB but every battery directory sits inside the first ~53 MB, so it stops
# reading there. Measured on the iPhone 17: 114 s and 56 MB, against 198 s and
# 324 MB for a straight download, with identical output.
#
# The device keeps BDC data for the life of the install (a flash resets it), so
# this does not have to run on a schedule to avoid losing history. Powerlog
# rolls at roughly 30 days, which is what makes a weekly capture worthwhile.
set -eu
cd "$(dirname "$0")/.."

CACHE="${ADM_BDC_CACHE:-/var/minis/shared/battery-cache}"
CACHE_SET=0
TIMEOUT="${ADM_BDC_TIMEOUT:-900}"
OUT="devices/iphone-17/bdc"
ARCHIVE=""
PAIRING=""
HOST=""
PORT=""

while [ $# -gt 0 ]; do
    case "$1" in
        --archive) ARCHIVE="$2"; shift 2 ;;
        --out) OUT="$2"; shift 2 ;;
        --cache) CACHE="$2"; CACHE_SET=1; shift 2 ;;
        --pairing) PAIRING="$2"; shift 2 ;;
        --host) HOST="$2"; shift 2 ;;
        --port) PORT="$2"; shift 2 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

# The default cache holds the iPhone 17's raw files. Pointing --out at another
# device without a cache of its own would merge the two on the next digest.
if [ "$OUT" != "devices/iphone-17/bdc" ] && [ "$CACHE_SET" -eq 0 ]; then
    echo "--out <dir> also needs --cache <dir>; the default cache belongs to the iPhone 17" >&2
    exit 2
fi

set --
if [ -n "$PAIRING" ]; then set -- "$@" --pairing "$PAIRING"; fi
if [ -n "$HOST" ]; then set -- "$@" --host "$HOST"; fi
if [ -n "$PORT" ]; then set -- "$@" --port "$PORT"; fi

command -v ish-idevice >/dev/null 2>&1 || {
    echo "ish-idevice not on PATH; see https://github.com/Savues/ish-idevice" >&2
    exit 1
}

mkdir -p "$CACHE"

if [ -n "$ARCHIVE" ]; then
    [ -f "$ARCHIVE" ] || { echo "no such archive: $ARCHIVE" >&2; exit 1; }
    ish-idevice "$@" battery-archive --archive "$ARCHIVE" "$CACHE"
else
    ish-idevice "$@" battery-archive --stream --timeout "$TIMEOUT" "$CACHE"
fi

python3 scripts/bdc_digest.py "$CACHE" "$OUT"
