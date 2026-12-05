---
name: My pipeline file is refused
about: Quarter Watch refused a pipeline file and you think it should be accepted
labels: refused
---

**The command and the message.** The exact `quarter watch ...` command and the full refusal, including the line it named.

**The table that was refused,** redacted. The `[[source]]`, `[[monitor]]` or `[[alert]]` table, with any secret
removed: never paste a real Slack webhook URL, an SMTP password, or an SMTP URL with a password. Replace a secret
with `REDACTED`. Secrets belong in the environment (`QUARTER_SMTP_URL` and the Slack webhook variable), not the file.

**Why you think it should be accepted.** What you expected to happen instead.
