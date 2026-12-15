"""Where LFS Race Engineer keeps per-user state.

One switch moves *all* of it. When the environment variable
``LFS_RACE_ENGINEER_HOME`` is set, the settings, the lap cache, the user
workbooks, the car calibration store and the track-overlay calibration
live under that folder instead of the platform defaults (registry,
``%LOCALAPPDATA%``, the home directory).

The test-suite points it at a temporary directory so a test run can never
touch the real profile; it also works as a portable mode for people who
want everything next to the application.

This module is deliberately Qt-free so the telemetry core can use it.
"""

from __future__ import annotations

import os
from pathlib import Path

#: Environment variable that relocates every piece of per-user state.
ENV_HOME = "LFS_RACE_ENGINEER_HOME"


def home_override() -> Path | None:
    """Return the folder named by :data:`ENV_HOME`, or ``None`` if unset.

    The variable is read on every call, so changing it (as the tests do,
    once per test) takes effect immediately.
    """
    raw = os.environ.get(ENV_HOME, "").strip()
    if not raw:
        return None
    return Path(raw).expanduser()
