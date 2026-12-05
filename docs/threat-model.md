# Threat notes: Quarter Watch

These notes cover Quarter Watch only: what a monitor and its alerts show, what they do not, and where it can go wrong. Quarter Watch reads pipeline outputs and your pipeline file; it moves no money and makes no network call except to deliver an alert you configured.

## 1. What an alert shows

A `[[monitor]]` fires on a condition in a pipeline's outputs (for example a failed `payout_missing` check). Each evaluation appends a line to `runs.jsonl`, and each alert a line to `alerts.jsonl`, both beside the pipeline. A line carries the monitor id, the severity, the condition, a receipt, and the hash of the line before it.

## 2. What an alert does not show

- **No amounts or counterparties by default.** An email or Slack alert names the monitor and what fired. It carries an amount or a counterparty only when that `[[alert]]` sets `send_amounts = true`. The files `alerts.jsonl` and `runs.jsonl` beside the pipeline are the full local record; the delivered alert is the redacted summary.
- A receipt covers the alert's bytes, not any report you build from them afterwards.

## 3. The alert chain

`alerts.jsonl` and `runs.jsonl` are hash-chained: each line names the one before it, so an insertion, a deletion or a reorder is detectable. `quarter watch alerts verify FOLDER` re-walks the chain and exits 1 if it is broken.

- The chain detects tampering by someone **without** the key; it does not stop someone who can rewrite the whole folder and its key.
- A rerun from an empty folder at the same clock writes byte-identical lines (the example asserts this). A difference means an input, the clock or the code changed.

## 4. Secrets in the pipeline file

A Slack webhook URL, an SMTP password, or an SMTP URL with a password written into the pipeline file is **refused at its line**. Secrets come from the environment instead: `QUARTER_SMTP_URL` for email login, and the Slack webhook from its configured environment variable. A refused file names the line and what to do. See `fixtures/watch/07-secrets/` for the cases this pins.

## 5. Delivery

- **Email** goes over TLS: `smtps://`, or `smtp://` upgraded with STARTTLS. A plain, un-upgraded connection is refused unless the server is on this machine.
- **Slack** must be an `https://` webhook. Plain `http://` is refused unless the host is on this machine.

## 6. Masking

Amounts and text that do reach an alert (when `send_amounts = true`) or the dashboard pass through the shared masking step: runs of six or more digits and card numbers become `****` and their last four, and email addresses in displayed text become their first character, `***` and the domain. Masking is not a detector of personal data; names are never masked. Do not deliver alerts, or share a dashboard, built from a folder whose files hold names you cannot send to that destination. The full masking rules and their limits live with the schema in [quarterso/ingest](https://github.com/quarterso/ingest).

## 7. Not covered at all

- Availability. A hostile pipeline file can make Watch refuse; it does not loop without limit.
- The machine it runs on. Watch trusts the folder beside the pipeline and the environment it reads secrets from.
- Windows is not tested.
