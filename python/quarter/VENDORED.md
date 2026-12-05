# Vendored modules in this package

Some files here are not Quarter Watch code. They are vendored copies of the other Quarter tools that Quarter Watch
imports, kept at their original import paths so the watch code imports unchanged. They are never edited in place
here: change them in their own repository, cut a release, and re-pin (below).

| Path | From | Why Watch needs it |
|---|---|---|
| `pipeline/` | Quarter Flows ([quarterso/flows](https://github.com/quarterso/flows), v0.3.2) | `quarter.pipeline`, the engine that runs the pipeline whose outputs Watch monitors. |
| `money.py` | Quarter Proofs ([quarterso/proofs](https://github.com/quarterso/proofs), v0.3.3) | `quarter.money`, minor-unit money used in alert evaluation. |
| `bizdays.py` | Quarter Proofs ([quarterso/proofs](https://github.com/quarterso/proofs), v0.3.3) | business-day arithmetic that `nickel.payouts` uses. |
| `nickel/` | Quarter Proofs ([quarterso/proofs](https://github.com/quarterso/proofs), v0.3.3) | the payouts/bank match, gross-to-net and the CSV answer table (`nickel/table.py`) the pipeline writes, plus `nickel/recurring.py` and its `nickel/fees.toml` (the recurring/subscription analysis the personal statement monitors watch). |
| `files.py` | Quarter Ingest ([quarterso/ingest](https://github.com/quarterso/ingest), v0.3.2) | `quarter.files`, the client that reads every input file through the `quarter-ingest` binary. |

Everything else under `quarter/` is Quarter Watch, including `watch/` and its standalone entrypoints
`watch/__main__.py` (`python -m quarter.watch`) and `../bin/quarter-watch`.

Each vendored file is pinned by source repo, tag and SHA-256 in [`../../vendor.lock`](../../vendor.lock).

- Refresh the copies and re-pin: `python3 scripts/vendor.py`
- Verify the copies match their pins (CI does this): `python3 scripts/vendor.py --check`
