"""Module entrypoint so ``python -m lfs_telemetry.cli ...`` works too."""

from __future__ import annotations

import sys

from . import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
