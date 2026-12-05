#!/bin/sh
# Quarter Watch: a monitor on a pipeline output fires when a payout is missing from the bank, then
# clears once it lands. Two runs at a fixed clock, then the chain, the open alerts and the dashboard.
# Standalone: no "quarter" launcher, only the standalone entrypoint (python3 -m quarter.watch) and the
# quarter-ingest binary. Point QUARTER_INGEST_BIN at a quarter-ingest release for your system
# (https://github.com/quarterso/ingest/releases) before running. Run from the repository root.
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
cp -R "$root/examples/watch/." "$here/"
cd "$here"
mkdir -p out

$watch check pipeline.toml | grep -q "^watch-example: 1 monitor, 1 alert channel, every 1d$"

# Run 1: po_1WatchMissing is not in the bank file, so the payout_missing check fails and the monitor fires.
cp bank-missing.csv exports/bank.csv
$watch run pipeline.toml --at 2026-11-09T06:00:00Z | grep -q "payouts-missing=firing"

# Run 2: the missing payout has now landed, the check passes, and the monitor sends one recovery notice.
cp bank-all.csv exports/bank.csv
$watch run pipeline.toml --at 2026-11-10T06:00:00Z | grep -q "payouts-missing=clean"

# The hash chain verifies, nothing is still open, and both lines carry a receipt.
$watch alerts verify . | grep -q "chain intact"
$watch alerts . --open | grep -q "no open alerts"
test "$($watch alerts . | grep -c "payouts-missing")" -eq 2

# One static HTML page, built from runs.jsonl and alerts.jsonl, no server and no script.
$watch dashboard . | grep -q "wrote"
grep -q ">fired<" dashboard.html
grep -q ">resolved<" dashboard.html

# A rerun from an empty folder at the same clock is byte-identical.
again=$(mktemp -d)
cp -R "$root/examples/watch/." "$again/"
cd "$again"
mkdir -p out
cp bank-missing.csv exports/bank.csv
$watch run pipeline.toml --at 2026-11-09T06:00:00Z > /dev/null
cp bank-all.csv exports/bank.csv
$watch run pipeline.toml --at 2026-11-10T06:00:00Z > /dev/null
cmp -s "$here/alerts.jsonl" alerts.jsonl

echo "watch: ok (fired on a missing payout, resolved when it landed; chain ok; dashboard in $here)"
