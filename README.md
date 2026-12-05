# Quarter Watch

Tell me the moment a payout goes missing, and again when it lands. One pipeline file, alerts with receipts, nothing running in the cloud.

Quarter Watch puts monitors on the outputs of a [Quarter Flows](https://github.com/quarterso/flows) pipeline and runs them from your own machine. When a check fails, a monitor fires and sends an alert; when the next run is clean, it clears. Every alert is written to a hash-chained log beside the pipeline, so you can prove what fired and when.

## Run it in 60 seconds

No download needed to check a pipeline file. From the repository root, run the standalone entrypoint on the example pipeline and its monitors:

```sh
PYTHONPATH=python python3 -m quarter.watch check examples/watch/pipeline.toml
```

You should see exactly:

```
watch-example: 1 monitor, 1 alert channel, every 1d
```

That validates the file and its `[[monitor]]`/`[[alert]]` tables without running anything. To run the monitor end to end (two runs at a fixed clock, the alert chain, the open alerts and a dashboard), see `examples/watch/run.sh`; that reads the example exports through the Quarter Ingest reader, so it needs the `quarter-ingest` binary (below).

## Your own files

Quarter Watch does not read bank or payment exports itself. It watches a Quarter Flows pipeline, which reads your exports through [Quarter Ingest](https://github.com/quarterso/ingest). So you need:

1. A pipeline file with `[[source]]`, `[[step]]`, `[[check]]` and `[[output]]` tables (see [Quarter Flows](https://github.com/quarterso/flows)), plus `[[monitor]]` and `[[alert]]` tables for Watch.
2. The `quarter-ingest` binary, found by `QUARTER_INGEST_BIN`, beside the command, or on `PATH`.

Then, from the folder with your pipeline (the standalone entrypoint is `python -m quarter.watch`, or `python/bin/quarter-watch`; with the full Quarter bundle the same commands are `quarter watch ...`):

```sh
python -m quarter.watch check pipeline.toml           # validate the file and its monitors
python -m quarter.watch run pipeline.toml             # run on the [schedule] in the foreground, one line a run
python -m quarter.watch run pipeline.toml --at TIME   # run once at a fixed UTC instant (scripted, reproducible)
python -m quarter.watch alerts .                      # list the alerts beside the runs
python -m quarter.watch alerts . --open               # only monitors still firing
python -m quarter.watch alerts verify .               # re-check the hash chain
python -m quarter.watch mute . MONITOR --for 7d --why "known Stripe delay"
python -m quarter.watch unmute . MONITOR
python -m quarter.watch dashboard .                   # one static HTML page of what ran and what fired
```

Alerts go to `file` always (`alerts.jsonl`, hash-chained). Email and Slack channels need their secret from the environment: `QUARTER_SMTP_URL` for email login, and the Slack webhook from its environment variable. Email alerts carry no amount or counterparty unless the `[[alert]]` sets `send_amounts = true`.

## What it answers and what it refuses

A monitor on a run is in one of these states (see `fixtures/watch/` for a pinned case of each):

- **clean:** the condition did not hold this run. If the monitor was firing, it sends one recovery notice and clears.
- **firing** / **still firing:** the condition holds; an alert is appended and, if a channel is set, delivered.
- **not evaluated:** the pipeline did not produce the output the monitor needs this run; nothing fires on missing data.
- **muted:** silenced by `python -m quarter.watch mute` with a reason, for at most 30 days. Evaluation never stops; the alert is recorded and held, not delivered.

Exit codes: **0** the command did its job (a monitor firing is the monitor working, not a failure), **1** the alert chain is broken, **2** the pipeline file or the folder was refused.

A refusal names the line and what to do. A secret written into the pipeline file (a Slack URL, an SMTP password, an SMTP URL with a password) is refused at its line: move it to the environment. Email without TLS, or a Slack webhook over plain http to a host that is not on this machine, is refused.

## Limits

- Quarter Watch runs in the foreground. It does not install a scheduler; a cron entry or launchd job to drive `python -m quarter.watch run` unattended is yours to add.
- It watches pipeline outputs only. It does not read exports, reach a bank or an API, or move money.
- The alert chain detects tampering by someone without write access to the folder; it is not protection against someone who can rewrite the whole folder.
- What masking does and does not catch, and what an alert does not show, is in `docs/threat-model.md`. The scenario tests in `python/tests/test_watch_scenarios.py` pin the delivery, secret-refusal, mute, paging and chain behaviour.

## Use it with the rest

- **The `quarter` command:** `quarter watch ...` is the same tool, bundled with the other Quarter tools.
- **Quarter Flows, Proofs and Ingest:** Watch monitors a Flows pipeline's outputs, which read your exports through Quarter Ingest. It imports the pipeline engine (Quarter Flows), the match and money helpers (Quarter Proofs) and the Ingest client as vendored copies pinned by tag in [`vendor.lock`](vendor.lock) and verified in CI (`python3 scripts/vendor.py --check`); see [`python/quarter/VENDORED.md`](python/quarter/VENDORED.md).
- **The Claude plugin:** the Quarter money skills install from the Quarter marketplace. Add it in Claude Code with:

  ```
  /plugin marketplace add quarterso/quarter
  /plugin install quarter@quarter
  ```

  (This moves to `quarterso/skills` once that repository is public.) For Claude Desktop, use the `.mcpb` bundle from a Quarter release. The MCP server is also listed free on the MCP Registry, Smithery, Glama, PulseMCP and awesome-mcp-servers. No paid Claude plan is needed.

## Verify a download

Each release ships `SHA256SUMS` and build attestations. After downloading an archive:

```sh
sha256sum -c SHA256SUMS
gh attestation verify <archive> --repo quarterso/watch
```

## Not done yet

This repository was split out of the `quarter` monorepo as a pure extraction (no behaviour change). The following are honest gaps:

- **The end-to-end example and 14 scenario tests need the Quarter Ingest binary.** `examples/watch/run.sh` and the reader-backed scenarios skip unless `QUARTER_INGEST_BIN` is set (point it at a [quarter-ingest release](https://github.com/quarterso/ingest/releases)).
- **No `--json` flag on the subcommands.** `alerts.jsonl` and `runs.jsonl` are machine-readable JSON lines, but `alerts`, `check` and `dashboard` print for a person; a `--json` option (usefulness-bar item) is not added yet.
- **Layout.** Code lives under `python/quarter/` (the monorepo layout), not `src/<package>/`.
- **Release pipeline unverified.** `.github/workflows/release.yml` builds a Python zipapp and attestations but has not been run from this repository.
- **No crate or PyPI publishing.** Distribution is GitHub releases only.

## The Quarter family

Quarter Watch is one of the [Quarter](https://github.com/quarterso/quarter) open tools for checking money code and money data. See the [quarter repository](https://github.com/quarterso/quarter) for the family page and the other tools.
