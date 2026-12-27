"""T1 — Broad smoke tests for live overlay window classes.

Instantiates every public overlay window in
``lfs_telemetry.studio.widgets.live_modules`` against a
``LiveDataSource`` holding the snapshot of a real capture (and against
an empty one), calls ``render_to_image()`` once, and verifies no
exception escapes and the resulting image is non-null.

The deeper paint-path test for the three core windows
(Speed/Gear/Rpm) lives in ``test_live_modules_offscreen.py``; this
file complements it with breadth across all overlays so any class
that fails to construct or paint is caught early.
"""

from __future__ import annotations

import os
import sys

import pytest

PySide6 = pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage  # noqa: E402

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.widgets import live_modules as lm  # noqa: E402
from lfs_telemetry.studio.widgets.live_data_source import (  # noqa: E402
    LiveDataSource,
)
from tests.studio._live_fixtures import real_snapshot  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def source(qapp):
    """A source that has just read the snapshot of a real capture."""
    src = LiveDataSource()
    src.feed(real_snapshot())
    return src


# Every public overlay window class shipped in the live_modules package.
WINDOW_CLASSES = [
    lm.FuelPctWindow,
    lm.FuelLapsRemainingWindow,
    lm.SpeedWindow,
    lm.GearWindow,
    lm.RpmWindow,
    lm.RpmDialWindow,
    lm.ControlsWindow,
    lm.SpeedDialWindow,
    lm.GapAheadWindow,
    lm.GapBehindWindow,
    lm.TyreRiskWindow,
    lm.SessionInfoWindow,
    lm.FlagsWindow,
    lm.PitLimiterWindow,
    lm.GMeterWindow,
    lm.RadarWindow,
    lm.TrackTrafficWindow,
    lm.TrackMapWindow,
    lm.TheoreticalLineWindow,
    lm.DeltaLightsWindow,
    lm.DeltaDialWindow,
    lm.SpeedDeltaLightsWindow,
    lm.SpeedDeltaDialWindow,
    lm.PaceWindow,
    lm.GripTrendWindow,
    lm.RaceCircleWindow,
]


@pytest.mark.parametrize("cls", WINDOW_CLASSES, ids=lambda c: c.__name__)
def test_window_constructs_and_renders(source, cls):
    win = cls(source)
    try:
        img = win.render_to_image()
        assert isinstance(img, QImage)
        assert not img.isNull()
        assert img.width() > 0
        assert img.height() > 0
    finally:
        win.deleteLater()


@pytest.mark.parametrize("cls", WINDOW_CLASSES, ids=lambda c: c.__name__)
def test_window_renders_without_data(qapp, cls):
    """No capture yet: every module paints its placeholders."""
    win = cls(LiveDataSource())
    try:
        assert not win.render_to_image().isNull()
    finally:
        win.deleteLater()


def test_all_public_window_classes_listed():
    """Guard: every public *Window symbol re-exported is covered above."""
    exported = {name for name in lm.__all__ if name.endswith("Window") and not name.startswith("_")}
    covered = {cls.__name__ for cls in WINDOW_CLASSES}
    missing = exported - covered
    assert not missing, f"uncovered window classes: {sorted(missing)}"
