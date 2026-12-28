"""The notices of the installer name every library that travels in it.

``scripts/third_party_notices.py`` leaves out the tools that only build the
bundle. A library that a bundled library requires is not one of them: the
application imports it, so PyInstaller puts it in the executable and its
licence has to go with it.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LOCK_FILE = REPO / "requirements" / "build-win.txt"
#: The builder: what only it requires stays out of the bundle.
BUILDER = "pyinstaller"


def _notices():
    path = REPO / "scripts" / "third_party_notices.py"
    spec = importlib.util.spec_from_file_location("third_party_notices_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _required_by() -> dict[str, set[str]]:
    """Who requires each pinned distribution, as the ``# via`` lines of the lock file say."""
    askers: dict[str, set[str]] = {}
    name = None
    for line in LOCK_FILE.read_text(encoding="utf-8").splitlines():
        pinned = re.match(r"^([A-Za-z0-9_.-]+)==", line)
        if pinned:
            name = pinned.group(1).lower()
            askers[name] = set()
            continue
        via = re.match(r"^\s+#\s+(?:via\s+)?(\S+)", line)
        if name and via and via.group(1) != "via":
            askers[name].add(via.group(1).lower())
    return askers


def test_the_lock_file_says_who_requires_each_library():
    askers = _required_by()

    assert askers["altgraph"] == {BUILDER}
    assert "pandas" in askers["numpy"]
    assert all(askers.values()), sorted(name for name, who in askers.items() if not who)


def test_a_library_that_a_bundled_library_requires_is_not_filed_as_a_build_tool():
    build_only = set(_notices().BUILD_ONLY)
    askers = _required_by()

    assert build_only <= set(askers), sorted(build_only - set(askers))
    carried = {
        name: sorted(askers[name] - build_only - {BUILDER})
        for name in sorted(build_only)
        if askers[name] - build_only - {BUILDER}
    }
    assert carried == {}
