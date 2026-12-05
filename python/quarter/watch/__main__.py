# SPDX-License-Identifier: Apache-2.0
"""`python3 -m quarter.watch ...` runs Quarter Watch standalone (check, run, alerts, mute, unmute, dashboard)."""

import sys

from quarter.watch.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
