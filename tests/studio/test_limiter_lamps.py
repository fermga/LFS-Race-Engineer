"""The pilot lamp of the pit limiter: lit while it is on, and a flash above the limit.

It took the place of a coloured band with a lamp at each end. The texts
and figures beside it are as they were, and never blink.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QImage

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import LAMP_ORANGE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import PitLimiterWindow
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    next_picture,
    real_snapshot,
    show,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def clock():
    return ManualClock()


@pytest.fixture()
def source(qapp, clock):
    return LiveDataSource(clock=clock)


@pytest.fixture()
def win(source):
    window = PitLimiterWindow(source)
    yield window
    dispose(window)


def _snap(*, on: bool, in_pits: bool, kmh: float | None) -> dict:
    snap = real_snapshot(view_pit_limiter=on, view_speed_kmh=kmh)
    next(row for row in snap["standings"] if row["view"])["in_pit"] = in_pits
    return snap


def _split(window) -> tuple[np.ndarray, np.ndarray]:
    """The lamp and what is written beside it, as (row, column, RGBA)."""
    image = window.render_to_image().convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = np.frombuffer(image.constBits(), dtype=np.uint8).reshape(
        image.height(), image.width(), 4
    )
    edge = round(86 * window.width() / 240)  # the light of the lamp ends here
    return pixels[:, :edge].copy(), pixels[:, edge:].copy()


def _is_lit(lamp: np.ndarray) -> bool:
    return bool(np.all(lamp == LAMP_ORANGE.getRgb(), axis=2).mean() > 0.05)


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize(
    ("on", "in_pits", "kmh", "beat"),
    [
        (False, False, 182.6, ".."),
        (False, True, 79.0, ".."),
        (False, True, 86.3, ".."),  # the red figure warns: the limiter is off
        (True, True, 79.7, "##"),
        (True, True, 81.0, "##"),  # on the limit, give or take 1 km/h
        (True, True, 81.1, "#."),
        (True, False, 164.0, "#."),  # switched on before the pit lane
        (True, True, None, "##"),
    ],
)
def test_the_lamp_says_that_the_limiter_is_on_and_flashes_above_the_limit(
    source, clock, win, scale, on, in_pits, kmh, beat
):
    win.resize(round(240 * scale), round(96 * scale))
    source.feed(_snap(on=on, in_pits=in_pits, kmh=kmh))
    first, texts = _split(win)
    clock.now += 0.13
    second, same_texts = _split(win)
    assert "".join("#" if _is_lit(lamp) else "." for lamp in (first, second)) == beat
    assert np.array_equal(texts, same_texts), "only the lamp flashes"
    assert win._build_view()[0] == on


def test_the_lamp_stops_flashing_once_down_to_the_limit(source, clock, win):
    def lamp(**snap) -> tuple[bool, bool]:
        if snap:
            source.feed(_snap(on=True, in_pits=True, **snap))
        else:
            next_picture(source, clock, 0.13)
        return win._shown_state[1][:2]

    show(win)
    assert [lamp(kmh=96.0), lamp(), lamp()] == [(True, True), (True, False), (True, True)]
    # Dark between two snapshots, it is lit with the first one at the limit.
    assert lamp() == (True, False)
    assert [lamp(kmh=80.2), lamp()] == [(True, True)] * 2
    assert not source._beat.is_running, "nothing to flash"

    win.set_limit_kmh(60.0)  # the limit of another session
    assert [lamp(kmh=80.2), lamp()] == [(True, True), (True, False)]
    win.hide()
    assert not source._beat.is_running
