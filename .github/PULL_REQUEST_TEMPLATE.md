**What this changes and why.** One or two sentences. Link the issue or Discussion if there is one.

**How you tested it.**
- [ ] A test that fails without this change and passes with it
- [ ] `python3 -I -W error::ResourceWarning -m unittest discover -s python/tests`
- [ ] `ruff check python/` and `ruff format --check python/`
- [ ] `python3 -I scripts/release-check.py`

**Anything a reviewer should look at closely** (the alert hash chain, secret handling, alert delivery, a changed output).

Commits are signed off (`git commit -s`), as CONTRIBUTING.md explains.
