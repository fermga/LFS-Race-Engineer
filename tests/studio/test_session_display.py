"""The timing panel keeps the same anchors with or without the leaderboard."""

from __future__ import annotations

import sys
from itertools import pairwise
from unittest.mock import Mock

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import (
    OVERLAY_BAD,
    OVERLAY_DRIVER,
    OVERLAY_GOOD,
    OVERLAY_PAST,
    SESSION_NOTICE_COLORS,
)
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import session
from lfs_telemetry.studio.widgets.live_modules.session import SessionInfoWindow, build_session_view
from lfs_telemetry.telemetry.protocol.packets import (
    DL_BATTERY,
    DL_ENGINE,
    DL_FUELWARN,
    DL_OILWARN,
    DLF_ENGINE_SEVERE,
)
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


@pytest.mark.parametrize("compact", [False, True])
def test_penalty_header_follows_observed_driver_and_rows_follow_their_own_car(compact):
    rows = [{"name": "Leader", "penalty": 1}, {"name": "Driver", "penalty": 3, "view": True}]

    def view(**flags):
        return build_session_view({"standings": rows, **flags}, compact=compact)

    active = view()
    assert active.penalty == "SG"
    assert [row.penalty for row in active.rows] == ([] if compact else ["DT", "SG"])
    for offline in (view(insim_connected=False), view(capture_ended=True)):
        assert not offline.penalty and not any(row.penalty for row in offline.rows)
    rows[0]["penalty"] = 5
    assert view().penalty == "SG"
    assert (view() == active) == compact
    rows[1]["view"] = False
    assert not view().penalty
    rows[0]["view"] = True
    assert view().penalty == "+30 s"
    rows[0]["penalty"] = 0
    assert not view().penalty


@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("scale", [0.6, 1, 2])
def test_penalties_fit_between_intervals_and_inside_driver_cells(qapp, compact, scale):
    source = LiveDataSource()
    win = SessionInfoWindow(source)

    def render(code, other=0):
        source.feed(
            {
                "session_mode": "race",
                "standings": [
                    {"name": "Long leader name", "penalty": other, "lap": 12, "in_pit": True},
                    {"name": "Long driver name", "view": True, "penalty": code, "lap": 12},
                ],
                "traffic": {"ahead_gap_s": 12.34, "behind_gap_s": 56.78},
            }
        )
        return win.render_to_image()

    def pixels(image):
        return np.frombuffer(image.constBits(), dtype=np.uint32).reshape(
            image.height(), image.width()
        )

    try:
        win.set_compact_mode(compact)
        render(0)  # fit to the classification before scaling
        win.resize(round(win.width() * scale), round(win.height() * scale))
        before = render(0)
        other = render(0, 1)
        active = render(6, 1)
        assert win._build_view().penalty == "+45 s"
        unit = win._unit() * active.devicePixelRatio()
        top = round(win._HEADER_HINT_PX * unit)
        assert OVERLAY_PAST.rgb() in pixels(active)[:top]
        assert (other == before) == compact
        assert np.array_equal(pixels(other)[:top], pixels(before)[:top])
        y, x = np.where(pixels(active)[:top] != pixels(before)[:top])
        assert np.max(np.abs(x - active.width() / 2)) < 29 * unit
        assert min(y) >= 68 * unit and max(y) < 88 * unit
        if not compact:
            split = top + round(win._ROW_HINT_PX * unit)
            assert OVERLAY_PAST.rgb() in pixels(other)[top:split]
            assert np.array_equal(pixels(other)[split:], pixels(before)[split:])
            assert np.array_equal(pixels(other)[top:split], pixels(active)[top:split])
            assert OVERLAY_PAST.rgb() in pixels(active)[split:]
            # Only the name column changes, including when both names are elided.
            _, x = np.where(pixels(active)[top:] != pixels(before)[top:])
            assert min(x) >= 30 * unit and max(x) < 130 * unit
        assert render(0) == before
    finally:
        dispose(win)


@pytest.mark.parametrize("mode", ["practice", "qualifying", "race"])
def test_notices_follow_each_driver_and_compact_tracks_only_the_observed_car(mode):
    rows = [
        {"name": "Leader", "events": {"repair": "repaired", "zones": ["rear"]}},
        {"name": "Driver", "view": True, "penalty": 1},
        {"name": "Retired", "retired": True},
        {
            "name": "Pitting",
            "in_pit": True,
            "events": {"repair": "repairing", "zones": ["rear"]},
        },
    ]
    snap = {"session_mode": mode, "standings": rows, "view_show_lights": DL_OILWARN}
    detailed = build_session_view(snap)
    assert [row.notices for row in detailed.rows] == [
        ("repaired",),
        ("critical",),
        ("retired",),
        ("repairing",),
    ]
    compact = build_session_view(snap, compact=True)
    assert compact.notices == detailed.rows[1].notices
    assert compact.penalty == "DT" and not compact.rows
    rows[0]["events"] = {}
    assert build_session_view(snap, compact=True) == compact
    rows[1]["view"], rows[3]["view"] = False, True
    rows[3]["events"]["repair"] = "repaired"
    assert build_session_view(snap, compact=True).notices == ("critical", "repaired")
    assert not build_session_view(snap).rows[1].notices
    rows[3]["view"], rows[2]["view"] = False, True
    assert build_session_view(snap, compact=True).notices == ("critical", "retired")
    for offline in (dict(snap, capture_ended=True), dict(snap, insim_connected=False)):
        assert not build_session_view(offline, compact=True).notices
        assert not any(row.notices for row in build_session_view(offline).rows)


@pytest.mark.parametrize(
    "bits, expected",
    [
        (DL_ENGINE, ("warning",)),
        (DL_FUELWARN, ()),
        (DL_ENGINE | DLF_ENGINE_SEVERE, ("critical",)),
        (DL_BATTERY | DL_FUELWARN, ("critical",)),
        (DLF_ENGINE_SEVERE, ()),
        (None, ()),
    ],
)
def test_dashboard_icon_requires_a_single_observed_car(bits, expected):
    rows = [{"view": True}, {"name": "Rival"}]
    snap = {"standings": rows, "view_show_lights": bits}
    assert [r.notices for r in build_session_view(snap).rows] == [expected, ()]
    assert build_session_view(snap, compact=True).notices == expected
    rows[1]["view"] = True
    assert not build_session_view(snap, compact=True).notices
    assert not any(r.notices for r in build_session_view(snap).rows)


def test_session_notices_and_penalties_have_distinct_colours():
    colours = [colour.rgb() for colour in SESSION_NOTICE_COLORS.values()]
    assert len(set(colours)) == len(colours)
    assert OVERLAY_PAST.rgb() not in colours


@pytest.mark.parametrize("compact", [False, True])
def test_colour_changes_affect_the_leader_without_moving_penalties_or_times(qapp, compact):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    row = {"name": "Team Driver", "view": True, "penalty": 1, "events": {"repair": "repaired"}}
    try:
        win.set_compact_mode(compact)
        source.feed({"standings": [row]})
        win.render_to_image()
        plain = win.render_to_image()
        source.feed({"standings": [dict(row, name_runs=[[1, "Team"], [8, " Driver"]])]})
        active = win.render_to_image()
        view = win._build_view()
        assert view.leader_runs == ((1, "Team"), (8, " Driver"))
        assert compact or view.rows[0].name_runs == view.leader_runs
        assert view.penalty == "DT" and active.size() == plain.size() and active != plain
        source.feed({"standings": [dict(row, name_runs=[[2, "Another driver"]])]})
        assert win.render_to_image() == plain
    finally:
        dispose(win)


@pytest.mark.parametrize("compact", [False, True])
def test_incidents_off_path_and_fuel_reserve_never_change_session_display(qapp, compact):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    rows = [{"name": "Leader"}, {"name": "Driver", "view": True, "penalty": 1}]
    try:
        win.set_compact_mode(compact)
        source.feed({"standings": rows})
        win.render_to_image()
        before = win.render_to_image()
        baseline = win._build_view()
        for incident in ("contact", "wall", "object"):
            events = {"incident": incident, "closing_kmh": 27.0}
            source.feed(
                {
                    "standings": [dict(row, events=events, off_path=True) for row in rows],
                    "view_show_lights": DL_FUELWARN,
                }
            )
            assert win.render_to_image() == before
            assert win._build_view() == baseline
    finally:
        dispose(win)


@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_notice_icons_fit_with_a_time_penalty_and_clear(qapp, monkeypatch, compact, scale):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    row = {"name": "Willem Anderson", "lap": 109, "view": True, "penalty": 6}
    snap = {
        "session_mode": "race",
        "standings": [row],
        "traffic": {"ahead_gap_s": 812.1, "behind_gap_s": 423.6},
    }
    icons, labels = {}, {}
    paint_icon, draw = session._paint_notice, win._draw_text

    def observe_icon(p, box, icon):
        icons[icon] = box
        paint_icon(p, box, icon)

    def observe_text(p, rect, flags, text, font, colour):
        labels[text] = rect
        draw(p, rect, flags, text, font, colour)

    try:
        win.set_compact_mode(compact)
        source.feed(snap)
        win.render_to_image()
        win.resize(round(win.width() * scale), round(win.height() * scale))
        before = win.render_to_image()
        monkeypatch.setattr(session, "_paint_notice", observe_icon)
        monkeypatch.setattr(win, "_draw_text", observe_text)
        events = {
            "incident": "object",
            "closing_kmh": 27.0,
            "repair": "repaired",
            "zones": ["front"],
        }
        source.feed(
            dict(
                snap,
                standings=[dict(row, events=events, off_path=True, retired=True)],
                view_show_lights=DL_OILWARN,
            )
        )
        active = win.render_to_image()
        assert set(icons) == {"critical", "retired", "repaired"}
        pixels = np.frombuffer(active.constBits(), dtype=np.uint32)
        assert OVERLAY_PAST.rgb() in pixels and OVERLAY_GOOD.rgb() in pixels
        if scale >= 1:
            assert all(
                SESSION_NOTICE_COLORS[icon].rgb() in pixels
                for icon in ("critical", "retired", "repaired")
            )
        assert any(text.startswith("W") for text in labels)
        boxes = sorted(icons.values(), key=lambda box: box.left())
        assert all(left.right() < right.left() for left, right in pairwise(boxes))
        for box in boxes:
            assert not any(box.intersects(rect) for rect in labels.values())
        source.feed(snap)
        assert win.render_to_image() == before
    finally:
        dispose(win)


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
