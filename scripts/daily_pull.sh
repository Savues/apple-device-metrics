#!/bin/sh
# Daily one-shot: refresh the working copy, pull any new analytics off the
# device, import them, verify, push. Started from a shell (or an agent with
# one) — Shortcuts on iOS cannot reach this emulated Linux.
#
#   sh scripts/daily_pull.sh
#
# Safe to run when nothing is new (prints "no new data" and exits 0), and safe
# to run twice. Needs: git, the GITHUB_TOKEN environment variable, and a working
# ish-idevice setup (pairing file + LocalDevVPN) for the device step.
#
# The clone lives outside the repository, at $ADM_WORK (default
# /var/minis/shared/apple-device-metrics), so this script can be fetched with
# curl and run from anywhere.
set -eu

REPO="Savues/apple-device-metrics"
WORK="${ADM_WORK:-/var/minis/shared/apple-device-metrics}"
PUBLIC="https://github.com/${REPO}.git"
TOKEN="${GITHUB_TOKEN:-}"
NAME="Savues"
MAIL="Savues@users.noreply.github.com"
GIT="git -c user.name=${NAME} -c user.email=${MAIL}"

[ -n "$TOKEN" ] || { echo "GITHUB_TOKEN is not set"; exit 1; }

if [ -d "$WORK/.git" ]; then
    git -C "$WORK" pull -q --rebase "$PUBLIC" main
else
    mkdir -p "$(dirname "$WORK")"
    git clone -q "$PUBLIC" "$WORK"
fi
cd "$WORK"

before=$(git rev-parse HEAD)

if ! out=$(sh scripts/pull_device.sh 2>&1); then
    echo "device pull failed:"
    printf '%s\n' "$out" | tail -6
    exit 1
fi
printf '%s\n' "$out" | tail -3

# The usage reports expire on the device after about a week, so they are pulled
# on the same pass; a failure here must not lose the analytics import.
if ! uout=$(sh scripts/pull_usage.sh 2>&1); then
    echo "usage pull failed (analytics kept):"
    printf '%s\n' "$uout" | tail -4
fi

# BDC history never expires before a flash, so it is refreshed weekly: the only
# thing that rolls is Powerlog's 30-day window, which rides along in the same
# sysdiagnose. A ~3 minute capture, skipped when it ran in the last 7 days.
if python3 - <<'EOF'
import csv, datetime, sys
try:
    with open("devices/iphone-17/bdc/bdc-daily.csv", newline="", encoding="utf-8") as f:
        last = max(row["TimeStamp"][:10] for row in csv.DictReader(f) if row.get("TimeStamp"))
except (OSError, ValueError):
    print("no bdc table yet"); sys.exit(0)
age = (datetime.date.today() - datetime.date.fromisoformat(last)).days
print(f"bdc last row {last}, {age} days old")
sys.exit(0 if age >= 7 else 1)
EOF
then
    if ! bout=$(sh scripts/pull_bdc.sh 2>&1); then
        echo "bdc pull failed (analytics kept):"
        printf '%s\n' "$bout" | tail -4
    else
        printf '%s\n' "$bout" | tail -2
    fi
fi

if [ -z "$(git status --porcelain)" ]; then
    echo "no new data"
    exit 0
fi

$GIT add -A
$GIT commit -q -m "Import analytics through $(date +%Y-%m-%d) [automated]"
git push -q "https://x-access-token:${TOKEN}@github.com/${REPO}.git" main
echo "pushed: $(git log --oneline -1)"