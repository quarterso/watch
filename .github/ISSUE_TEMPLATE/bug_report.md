---
name: Bug report
about: A monitor fired wrong, an alert went astray, or the chain will not verify
labels: bug
---

**What you ran.** The exact `quarter watch ...` command, and the commit or version.

**What happened, and what you expected.** Paste the output. For a refusal, the line it named.

**A pipeline file that shows it.** Synthetic only: never attach a real bank file, account number, customer name,
webhook URL or SMTP password. If you cannot make a synthetic file, describe the `[[monitor]]` and `[[alert]]`
tables and which `[[check]]` output they watch.

**Your system.** OS and `python3 --version`.
