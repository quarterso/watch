# Changelog

All notable changes to Quarter Watch are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows semantic versioning. While the version is below 1.0.0, a minor version may change the command surface.

## Unreleased

## 0.3.5 (2026-12-06)

- **The personal example's four privacy checks can now fail.** They were written `! grep ...`, and a command negated
  with `!` is exempt from `set -e`, so none could stop the script: the three decoy payees and the check that no amount
  reaches `alerts.jsonl`. Each is now an `if` that exits. The alerts were right; the checks were not checking. The
  release check now refuses any `set -e` script with a negated command on its own line.

## 0.3.4 (2026-12-05)

- **The released `quarter-watch.pyz` runs the recurring monitors.** In the 0.3.3 draft, the zipapp crashed on a
  `[statements]` watch file (NotADirectoryError): the vendored recurring check opened `fees.toml` beside its module, which
  cannot be done inside a zip. Fixed upstream in Quarter Proofs 0.3.6 (read through `pkgutil.get_data`; a missing file is
  an error, never zero fee rules). The 0.3.3 draft was never published.
- **Vendored Quarter Proofs bumped to v0.3.6** (`nickel/recurring.py` changes: the zipapp fix, and the overlap dedupe
  shared since 0.3.5). Flows and Ingest stay at v0.3.2; `scripts/vendor.py --check` passes.
- **Both examples run through the built zipapp**, in CI on every pull request and in the release build before anything is
  signed: `QUARTER_WATCH="python3 -I quarter-watch.pyz" sh examples/<name>/run.sh`. The examples take `QUARTER_WATCH` to
  pick the command; by default they still run `python3 -m quarter.watch`.

## 0.3.3 (2026-12-04)

- **Recurring monitors over a folder of statements.** A watch file with a `[statements]` table (instead of a pipeline's `[[source]]`/`[[step]]`) watches a folder of bank and card statements: every file is read once through the one Rust reader and handed to the vendored `quarter.nickel.recurring` analysis, and three monitor kinds raise alerts. `new_subscription` fires on a newly-seen recurring payee first seen in the last cycle; `price_rise` on a recurring payee whose amount only ever rose; `duplicate_charge` on the same payee and amount within three days. The classification is the proofs engine's, so a refund, a variable utility bill, and a payee whose only moving part is a store number are named apart and never alarm. Alerts go to `alerts.jsonl`/`runs.jsonl` and through the same channels as a pipeline watch, with the same masking: no amount is written to the log or sent on an email/Slack message unless an `[[alert]]` sets `send_amounts = true`, and a secret in the file is refused at its line. Example in `examples/watch-personal/`.
- **Vendored Quarter Proofs bumped to v0.3.4** to pick up `nickel/recurring.py` and its `nickel/fees.toml` (the recurring analysis), including 0.3.4's fix that keeps two real same-day charges in one statement, so `duplicate_charge` sees a genuine double charge. The Flows (`pipeline/`) and Ingest (`files.py`) vendors stay at v0.3.2; `scripts/vendor.py --check` passes against the v0.3.4 tag.

- **Quarter Watch v1**: monitors on a pipeline's outputs, run from your own machine. Watch a pipeline with `[[monitor]]` and `[[alert]]` tables in its file, then `quarter watch run PIPELINE` on its `[schedule]` in the foreground: each run evaluates the monitors and appends alerts to `alerts.jsonl` (hash-chained, like the run receipts). `quarter watch alerts FOLDER [--open]` lists them, `quarter watch alerts verify FOLDER` re-checks the chain, `quarter watch mute`/`unmute` silence a monitor with a reason (at most 30 days, evaluation never stops), and `quarter watch dashboard FOLDER` writes one static HTML page of what ran and what fired. It reads only and moves no money; email and Slack alerts carry no amount or counterparty unless an `[[alert]]` sets `send_amounts = true`, and a secret in the file is refused at its line. Example in `examples/watch/`. Email goes over TLS (smtps://, or smtp:// upgraded with STARTTLS) with the login from QUARTER_SMTP_URL, and a Slack webhook must be https; only a server on this machine may be plain.

### Repository

- **Split out of [`quarterso/quarter`](https://github.com/quarterso/quarter)** into its own repository, with git history preserved. This is a pure extraction: no behaviour changed.
- **Standalone entrypoint.** Quarter Watch runs on its own with `python -m quarter.watch` (or `python/bin/quarter-watch`), the same arguments and output as `quarter watch`. Nothing imports the shared `quarter` CLI any more.
- **Vendored tools pinned to real releases.** The imported pieces of Quarter Flows (`pipeline/`), Quarter Proofs (`money.py`, `bizdays.py`, `nickel/`) and Quarter Ingest (`files.py`) are vendored at their original import paths and pinned by tag and SHA-256 in `vendor.lock` (all at v0.3.2), verified in CI with `python3 scripts/vendor.py --check`. See `python/quarter/VENDORED.md`.
- **Contract test against the published Quarter Ingest.** CI downloads the ingest release pinned in `ingest.lock` (v0.3.2), checks it against SHA256SUMS, the lock's own SHA-256 and its build attestation, checks the record contract and schema hash, then runs every test and the example with it.
- **The release command builds from the standalone entrypoint.** `quarter-watch.pyz` starts at `quarter.watch` (`python3 quarter-watch.pyz check PIPELINE.toml`).

### Release follow-ups

- **SHA256SUMS is attested too.** The release workflow attests both `quarter-watch.pyz` and `SHA256SUMS`, as the other Quarter tools do.
- **`scripts/verify-release.py` checks a Watch release.** It was the monorepo's script. It now checks the pyz against SHA256SUMS, the attestation of every asset, and `quarter-watch.pyz check` on the example.
- **The help names the standalone command.** Usage reads `quarter-watch ...`; the bundle still calls it `quarter watch ...`.

## Before the split

Quarter Watch was developed inside the `quarter` monorepo. For changes before this repository existed, see the [quarter CHANGELOG](https://github.com/quarterso/quarter/blob/main/CHANGELOG.md).
