"""Readability and direction of the G-meter at different overlay sizes."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_CAUTION, OVERLAY_GOOD, OVERLAY_PAST
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.diagnostics import GMeterWindow
from lfs_telemetry.telemetry.constants import GRAVITY
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(params=[108, 180, 360])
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
        radius = image.width() * 78 / 180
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
    assert set(boxes) == {"G", *labels}
    for i, label in enumerate(labels):
        assert win.rect().contains(boxes[label].toAlignedRect())
        assert not any(boxes[label].intersects(boxes[other]) for other in labels[:i])
