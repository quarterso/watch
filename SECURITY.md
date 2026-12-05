# Security policy

No independent security review of this code has been done.

## Reporting a problem

Send an email to hello@quarterfi.com with the word Security in the subject. Please do not open a public issue for a problem that could put someone at risk.

Say what you found, the commit you tested, and the smallest input or steps that show it. A failing test is the most useful report.

There is no bug bounty. We do not promise a response time.

## In scope

Quarter Watch reads only and moves no money. The surfaces that matter:

- **The alert chain:** an edit, removal or reorder of `alerts.jsonl` or `runs.jsonl` by someone without the key that `quarter watch alerts verify` does not catch.
- **Secret handling:** a Slack webhook URL, an SMTP password or an SMTP URL with a password written into a pipeline file that is **not** refused at its line, or any secret that reaches `alerts.jsonl`, `runs.jsonl`, the dashboard, a log line or an alert body.
- **Alert redaction:** an amount or a counterparty that reaches an email or Slack alert when the `[[alert]]` did not set `send_amounts = true`.
- **Delivery:** an email alert sent without TLS (neither smtps:// nor smtp:// upgraded with STARTTLS), or a Slack webhook accepted over plain http to a host that is not on this machine.
- **Masking:** text in an alert or on the dashboard where masking leaves a run of six or more digits, a card number, or an email that the stated rules say it hides.

## Out of scope

- The limits already listed in `docs/threat-model.md`, such as what masking does not catch and what an alert does not show.
- Problems that need the attacker to hold the signing key or write access to the alert folder.
- Problems in dependencies. This tool uses the Python standard library only; report standard-library issues upstream.

## Supported versions

Only the latest commit on the main branch. There is no released version yet.
