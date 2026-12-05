# Contributing

Thanks for helping. Questions, ideas and "how do I" belong in [Discussions](https://github.com/quarterso/watch/discussions).
Bugs and concrete feature requests are issues. Issues labelled **good first issue** are small, well scoped and a
good way in. Everyone here follows the [code of conduct](CODE_OF_CONDUCT.md).

Never attach a real bank file, account number or customer name to an issue or pull request. Use the synthetic files
in `fixtures/`, or make your own.

## Build and test

Quarter Watch is a Python tool, standard library only. It needs Python 3.11 or later (for `tomllib`).

Run all of these before you send a change. CI runs the same ones.

```sh
python3 -I -W error::ResourceWarning -m unittest discover -s python/tests
python3 -I scripts/release-check.py
ruff check python/
ruff format --check python/
```

The scenario tests that read synthetic exports through the real reader are skipped unless `QUARTER_INGEST_BIN`
points at a built `quarter-ingest` binary from [quarterso/ingest](https://github.com/quarterso/ingest). The rest of
the suite runs without it. See `docs/` and "Not done yet" in the README for the cross-repo contract test.

Install ruff exactly as CI does, pinned by version and hash:

```sh
python -m pip install --require-hashes --only-binary :all: --no-deps -r python/requirements-lint.txt
```

## Code rules

- Smallest correct change, in the style of the file you are in.
- Tests with every change. A fix comes with a test that fails without it.
- Comments are one line and say why, not what. Name things so that most code needs none.
- No dead code, no commented-out code, no unused parameters, no code for a need nobody has yet.
- Python, standard library only. No new dependency without a reason in the pull request.
- Each tool has a runnable example in `examples/` that checks its own output. A changed command updates its example.
- A user-visible change adds a line to CHANGELOG.md, written so someone could share it.
- Plain, short sentences in docs and error messages. An error says what was wrong and what to send instead.

## The alert chain

`alerts.jsonl` and `runs.jsonl` are hash-chained: each line names the one before it. A change that alters an
alert's bytes or the chain must keep `quarter watch alerts verify` able to re-check it, and must add a changelog
entry. The example in `examples/watch/` asserts the chain is byte-identical on a rerun; keep it so.

## Sign-off

This project uses the Developer Certificate of Origin (https://developercertificate.org) and has no contributor license agreement. Sign off every commit:

```sh
git commit -s
```

That adds a `Signed-off-by` line with your name and email address. By adding it you state that you wrote the change or have the right to submit it under the Apache License 2.0.

## Security problems

Do not open a public issue. See `SECURITY.md`.
