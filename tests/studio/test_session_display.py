"""The timing panel keeps the same anchors with or without the leaderboard."""

from __future__ import annotations

import sys
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BAD, OVERLAY_DRIVER, OVERLAY_GOOD
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import session
from lfs_telemetry.studio.widgets.live_modules.session import SessionInfoWindow, build_session_view
from tests.studio._live_fixtures import dispose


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


@pytest.mark.parametrize("cars", [1, 20, 40])
def test_compact_skips_hidden_rows_and_expands_to_the_latest_snapshot(qapp, monkeypatch, cars):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    rows = [
        {"pos": i, "name": f"Driver {i}", "view": i == cars, "lap": 5} for i in range(1, cars + 1)
    ]
    format_row = Mock(wraps=session._row_view)
    monkeypatch.setattr(session, "_row_view", format_row)
    try:
        win.set_compact_mode(True)
        win.show()
        source.feed({"standings": rows})
        qapp.processEvents()
        before = win.content_revision, win.paint_count
        latest = [*rows[:-1], dict(rows[-1], pit_stops=2)]
        source.feed({"standings": latest})
        qapp.processEvents()
        assert (win.content_revision, win.paint_count) == before
        format_row.assert_not_called()

        # No new snapshot arrives between the layout change and the first paint.
        win.set_compact_mode(False)
        qapp.processEvents()
        assert win.paint_count > before[1]
        assert len(win._shown_state[1].rows) == cars
        assert win._shown_state[1].rows[-1].pit == "2"
    finally:
        dispose(win)


def test_compact_header_follows_the_leader_and_observed_lap(qapp):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    try:
        win.set_compact_mode(True)
        win.show()
        source.feed({"standings": [None, {"name": "A"}, {"view": True, "lap": 3}]})
        view = win._build_view()
        assert (view.leader, view.lap, view.rows) == ("A", "3", ())
        revision = win.content_revision
        source.feed({"standings": [{"name": "B"}, {"view": True, "lap": 3}]})
        assert win.content_revision > revision and win._build_view().leader == "B"
        revision = win.content_revision
        source.feed({"standings": [{"name": "B"}, {"view": True, "lap": 4}]})
        assert win.content_revision > revision and win._build_view().lap == "4"
    finally:
        dispose(win)
