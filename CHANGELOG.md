# Changelog

All notable changes to Quarter Watch are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project follows semantic versioning. While the version is below 1.0.0, a minor version may change the command surface.

## Unreleased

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
