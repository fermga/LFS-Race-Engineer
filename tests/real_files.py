"""Real files that some tests read when they are there.

Nothing of Live for Speed, and no capture of a real drive, is part of the
repository, so a test that needs one is skipped without it. Each of them
has one place, named here and nowhere else: a variable of the environment
or, without it, a path under ``assets`` in the checkout that git ignores.

=============================  =====================  ==========================================
Variable                       Without it             What it holds
=============================  =====================  ==========================================
``LFS_RE_REAL_CAPTURE_DIR``    ``assets/capture``     a capture of an XFG at Blackwood GP: its
                                                      session file, lap files and ``live.json``
``LFS_RE_REAL_RAF``            ``assets/BL1_LX4.raf`` a RAF lap of an LX4 at Blackwood GP
``LFS_RE_SMX_PACK_DIR``        ``assets/smx``         the official SMX meshes (a download apart
                                                      from the game)
``LFS_RE_PTH_DIR``             ``assets/pth``         the ``.pth`` and ``.pin`` files of LFS
                                                      (its ``data/smx`` folder)
``LFS_RE_KNW_DIR``             ``assets/knw``         the ``.knw`` files of LFS (``data/knw``)
=============================  =====================  ==========================================

The tests only read these files. The track files used to be looked for in
the ``smx`` and ``knw`` folders of the user data folder, which the test
profile replaces with an empty one (``conftest.py``): those tests were
skipped on every machine.
"""

from __future__ import annotations

import os
from pathlib import Path

_ASSETS = Path(__file__).resolve().parents[1] / "assets"


def _place(variable: str, name: str) -> Path:
    named = os.environ.get(variable, "").strip()
    return Path(named) if named else _ASSETS / name


REAL_CAPTURE_DIR = _place("LFS_RE_REAL_CAPTURE_DIR", "capture")
REAL_RAF = _place("LFS_RE_REAL_RAF", "BL1_LX4.raf")
SMX_PACK_DIR = _place("LFS_RE_SMX_PACK_DIR", "smx")
LFS_PTH_DIR = _place("LFS_RE_PTH_DIR", "pth")
LFS_KNW_DIR = _place("LFS_RE_KNW_DIR", "knw")
