#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify a Quarter Watch release, draft or published, before anyone is told to download it. Standard library and
`gh` only. Run from the repository root.

    python3 -I scripts/verify-release.py v0.3.2 [--repo quarterso/watch]

It downloads every asset into a new temporary folder and fails (exit 1) unless:
  - quarter-watch.pyz and SHA256SUMS are both there, and every asset but SHA256SUMS is listed in it with a matching
    SHA-256;
  - every asset, SHA256SUMS included, has a build attestation from this repository's release workflow
    (gh attestation verify --signer-workflow);
  - `quarter-watch.pyz check examples/watch/pipeline.toml` exits 0 and names the example's monitor.
Nothing it downloads is installed or kept; the folder is removed at the end.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

PYZ = "quarter-watch.pyz"
EXAMPLE = Path("examples/watch/pipeline.toml")


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False, **kw)


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    tag = argv[0]
    repo = argv[argv.index("--repo") + 1] if "--repo" in argv else "quarterso/watch"
    if not EXAMPLE.is_file():
        print(f"run from the repository root: {EXAMPLE} not found")
        return 2
    fails: list[str] = []
    meta = run(["gh", "release", "view", tag, "-R", repo, "--json", "isDraft,assets"])
    if meta.returncode:
        print(meta.stderr.strip())
        return 1
    info = json.loads(meta.stdout)
    names = [a["name"] for a in info["assets"]]
    print(f"{tag}: {'draft' if info['isDraft'] else 'published'}, {len(names)} assets")
    for need in (PYZ, "SHA256SUMS"):
        if need not in names:
            fails.append(f"{need}: not attached to the release")
    with tempfile.TemporaryDirectory(prefix="verify-release-") as tmp:
        d = Path(tmp)
        got = run(["gh", "release", "download", tag, "-R", repo, "-D", str(d)])
        if got.returncode:
            print(got.stderr.strip())
            return 1
        sums = {}
        if (d / "SHA256SUMS").is_file():
            for line in (d / "SHA256SUMS").read_text().splitlines():
                digest, name = line.split(maxsplit=1)
                sums[name.lstrip("*")] = digest
        for n in names:
            if n != "SHA256SUMS":
                have = hashlib.sha256((d / n).read_bytes()).hexdigest()
                if sums.get(n) != have:
                    fails.append(f"{n}: SHA-256 {'missing from SHA256SUMS' if n not in sums else 'does not match'}")
            att = run(
                [
                    "gh",
                    "attestation",
                    "verify",
                    str(d / n),
                    "-R",
                    repo,
                    "--signer-workflow",
                    f"{repo}/.github/workflows/release.yml",
                ]
            )
            if att.returncode:
                fails.append(f"{n}: no build attestation from {repo}'s release workflow")
        print(f"checksums and attestations: {len(names)} files checked")
        if (d / PYZ).is_file():
            smoke = run([sys.executable, "-I", str(d / PYZ), "check", str(EXAMPLE)])
            if smoke.returncode != 0 or "monitor" not in smoke.stdout:
                fails.append(f"{PYZ} check exit {smoke.returncode}: {(smoke.stdout + smoke.stderr).strip()[:300]}")
            print(f"smoke: {PYZ} check {EXAMPLE}: exit {smoke.returncode}: {smoke.stdout.strip()[:120]}")
    for f in fails:
        print(f"FAIL {f}")
    print("release verified" if not fails else f"release NOT verified: {len(fails)} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
