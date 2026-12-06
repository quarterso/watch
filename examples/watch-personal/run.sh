#!/bin/sh
# Quarter Watch over a folder of personal bank and card statements. The vendored quarter.nickel.recurring
# analysis finds what recurs; three monitors raise alerts: a new subscription, a price rise, and a
# duplicate charge. The cases that must never alarm (a refund, a variable utility bill, and a coffee shop
# whose only moving part is a store number) are classified apart by the proofs engine, so they do not fire.
# Standalone: the standalone entrypoint (python3 -m quarter.watch) and the quarter-ingest binary only.
# Point QUARTER_INGEST_BIN at a quarter-ingest release for your system
# (https://github.com/quarterso/ingest/releases) before running. Run from the repository root.
#
# The statements here are made up (the four simulated people in the Watch test suite); any names are invented.
set -eu
if [ -z "${QUARTER_INGEST_BIN:-}" ]; then
  echo "set QUARTER_INGEST_BIN to a quarter-ingest binary (https://github.com/quarterso/ingest/releases)" >&2
  exit 2
fi
root=$(cd "$(dirname "$0")/../.." && pwd)
export PYTHONPATH="$root/python"
# QUARTER_WATCH runs the examples against a built quarter-watch.pyz instead (the release check does).
watch="${QUARTER_WATCH:-python3 -m quarter.watch}"
here=$(mktemp -d)
cp -R "$root/examples/watch-personal/." "$here/"
cd "$here"

$watch check pipeline.toml | grep -q "^watch-personal: 3 monitors, 1 alert channel, statements in statements/, every 1d$"

# One run over the statements folder. Each monitor fires on the right payee.
$watch run pipeline.toml --at 2026-12-01T06:00:00Z | grep -q "new-subscriptions=firing"
$watch run pipeline.toml --at 2026-12-01T06:00:00Z >/dev/null || true

# The three monitors fired on exactly the expected payees.
grep -q '"monitor": "new-subscriptions".*"entity": "AURORA CLOUD VPN"' alerts.jsonl \
  || grep -q '"entity": "AURORA CLOUD VPN".*"monitor": "new-subscriptions"' alerts.jsonl
$watch alerts . | grep -q "price-rises TUNEWAVE MUSIC"
$watch alerts . | grep -q "duplicate-charges LAKESIDE PHARMACY"

# And never on the three decoys: the CLOUDBOX refund, the CITY POWER AND LIGHT variable bill,
# and the BEAN THERE COFFEE store-number churn.
# A command negated with ! is exempt from set -e, so each check is an if that exits.
for decoy in "CLOUDBOX" "CITY POWER" "BEAN THERE"; do
  if grep -q "$decoy" alerts.jsonl; then
    echo "an alert fired on the decoy $decoy" >&2
    exit 1
  fi
done

# No amount leaks into the alert log (amounts ride an email/Slack message only when send_amounts = true).
if grep -Eq "23\.50|\\\$" alerts.jsonl; then
  echo "an amount reached the alert log" >&2
  exit 1
fi

# The hash chain verifies and the dashboard builds.
$watch alerts verify . | grep -q "chain intact"
$watch dashboard . | grep -q "wrote"

echo "watch-personal: ok (new subscription, price rise and duplicate fired; refund, variable and store-number churn did not)"
