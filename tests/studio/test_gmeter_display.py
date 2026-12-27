"""Readability and direction of the G-meter at different overlay sizes."""

from __future__ import annotations

import math
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_CAUTION, OVERLAY_GOOD, OVERLAY_PAST
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.diagnostics import GMeterWindow
from lfs_telemetry.telemetry.constants import GRAVITY
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(params=[118, 196, 392])
def meter(qapp, request):
    source = LiveDataSource()
    win = GMeterWindow(source)
    win.resize(request.param, request.param)
    try:
        yield win, source
    finally:
        dispose(win)


def test_gmeter_dot_tracks_both_axes_and_keeps_magnitude_beyond_rim(meter):
    win, source = meter
    for gx, gy, x, y, colour, value in (
        (0, 0, 0, 0, OVERLAY_GOOD, "0.0"),
        (-0.5, 0, -0.25, 0, OVERLAY_CAUTION, "0.5"),
        (0, 1, 0, -0.5, OVERLAY_PAST, "1.0"),
        (3, -4, 0.6, 0.8, OVERLAY_PAST, "5.0"),
    ):
        source.feed({"view_accel_lat_ms2": gx * GRAVITY, "view_accel_lon_ms2": gy * GRAVITY})
        image = win.render_to_image()
        centre = image.width() / 2
        radius = image.width() * 86 / 196
        assert image.pixelColor(round(centre + x * radius), round(centre + y * radius)) == colour
        assert win._build_view()[2] == value


@pytest.mark.parametrize(
    ("limit", "labels"),
    [
        (0.5, ["0.5 g"]),
        (1.25, ["1 g", "1.25 g"]),
        (3.01, ["1 g", "2 g", "3 g", "3.01 g"]),
        (4, ["1 g", "2 g", "3 g", "4 g"]),
    ],
)
def test_gmeter_scale_labels_never_overlap_even_without_acceleration(
    meter, monkeypatch, limit, labels
):
    win, source = meter
    win.set_full_scale_g(limit)
    source.feed({"view_accel_lon_ms2": 1})
    boxes = {}
    draw = win._draw_text

    def record(p, rect, flags, text, font, colour):
        boxes[text] = rect
        draw(p, rect, flags, text, font, colour)

    monkeypatch.setattr(win, "_draw_text", record)
    win.render_to_image()
    # The figure says g beside it: there is no caption.
    assert set(boxes) == {NO_VALUE, *labels}
    assert boxes[NO_VALUE].bottom() < win.height() / 2 - win._px(50)
    boxes[NO_VALUE] = win._figure_rect()
    for i, label in enumerate(labels):
        assert win.rect().contains(boxes[label].toAlignedRect())
        assert not any(boxes[label].intersects(boxes[other]) for other in [NO_VALUE, *labels[:i]])


@pytest.mark.parametrize(
    ("limit", "rings"), [(1.0, [0.5]), (2.0, [0.5, 1.0, 1.5]), (3.0, [0.5, 1.0, 1.5, 2.0, 2.5])]
)
def test_the_rings_are_half_a_g_apart(qapp, limit, rings):
    assert _rings(limit) == rings


@pytest.mark.parametrize(("limit", "rings"), [(3.25, [1.0, 2.0, 3.0]), (4.0, [1.0, 2.0, 3.0])])
def test_a_long_scale_only_has_the_whole_ones(qapp, limit, rings):
    assert _rings(limit) == rings


def _rings(limit: float) -> list[float]:
    """The loads, in quarters of a g, with a ring between the axes of the dial."""
    source = LiveDataSource()
    win = GMeterWindow(source, full_scale_g=limit)
    try:
        win.resize(784, 784)
        # The dot is at the right end, out of the way.
        source.feed({"view_accel_lat_ms2": limit * GRAVITY, "view_accel_lon_ms2": 0})
        image = win.render_to_image()
        ground = image.pixelColor(392 + 100, 392 + 90)

        def drawn(g: float) -> bool:
            # Somewhere in the lower left quarter: the half ones are dashed.
            reach = 4 * 86 * g / limit
            return any(
                image.pixelColor(
                    round(392 - reach * math.cos(turn / 90)),
                    round(392 + reach * math.sin(turn / 90)),
                )
                != ground
                for turn in range(20, 121)
            )

        return [n / 4 for n in range(1, math.ceil(4 * limit)) if drawn(n / 4)]
    finally:
        dispose(win)
