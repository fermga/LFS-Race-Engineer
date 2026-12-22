"""The timing panel keeps the same anchors with or without the leaderboard."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BAD, OVERLAY_DRIVER, OVERLAY_GOOD
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.session import SessionInfoWindow, build_session_view


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.mark.parametrize("scale", [0.6, 1, 2])
def test_session_anchors_and_observed_driver(qapp, scale, monkeypatch):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    drawn = {}
    draw = win._draw_text

    def observe(p, rect, flags, text, font, colour):
        drawn.setdefault(text, (rect, colour))
        draw(p, rect, flags, text, font, colour)

    snap = {
        "session_mode": "race",
        "race_laps_total": 20,
        "view_position": 2,
        "traffic": {"num_cars": 11},
        "standings": [
            {"pos": 1, "name": "Leader"},
            {"pos": 2, "name": "Driver", "view": True, "lap": 7},
        ],
        "delta_vs_best_ms": -300,
        "current_lap_ms": 79001,
    }

    try:
        source.feed(snap)
        win.render_to_image()  # fit the window to the classification
        monkeypatch.setattr(win, "_draw_text", observe)
        win.resize(round(win.width() * scale), round(win.height() * scale))
        assert not win.render_to_image().isNull()
        view = win._build_view()
        assert view.lap == "7/20"
        assert drawn["Driver"][1] == drawn[view.position][1] == OVERLAY_DRIVER
        assert drawn[view.delta][1] == OVERLAY_GOOD
        anchors = [drawn[text][0] for text in (view.lap, view.delta, view.current)]

        drawn.clear()
        win.set_compact_mode(True)
        win.resize(win.width(), round(win.height() * scale))
        source.feed(dict(snap, delta_vs_best_ms=11600, current_lap_ms=690001))
        assert not win.render_to_image().isNull()
        view = win._build_view()
        assert "Leader" in drawn and "Driver" not in drawn
        assert drawn[view.delta][1] == OVERLAY_BAD
        assert [drawn[text][0] for text in (view.lap, view.delta, view.current)] == anchors
    finally:
        win.deleteLater()


@pytest.mark.parametrize(
    "mode, total, header, row",
    [("race", 6, "6/6", "6"), ("race", None, "7", "7"), ("qualifying", 6, "7", "")],
)
def test_only_fixed_lap_races_show_a_total_and_stop_counting_at_the_flag(mode, total, header, row):
    view = build_session_view(
        {
            "session_mode": mode,
            "race_laps_total": total,
            "standings": [{"view": True, "lap": 7}],
        }
    )
    assert (view.lap, view.rows[0].lap) == (header, row)
