"""Lap colours and current-split indicators in both Session info layouts."""

from __future__ import annotations

import sys
from collections import defaultdict

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QColor

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import OVERLAY_BAD, OVERLAY_DRIVER, OVERLAY_GOOD, OVERLAY_TEXT
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.session import SessionInfoWindow, build_session_view
from lfs_telemetry.telemetry.timing_marks import TimingMarks
from tests.studio._live_fixtures import dispose

_PURPLE = QColor("#d3a6ff")


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _snapshot():
    return {
        "session_mode": "race",
        "num_sectors": 3,
        "traffic": {"num_cars": 2, "ahead_gap_s": 1.24, "behind_gap_s": 2.45},
        "view_position": 2,
        "best_lap_ms": 80_234,
        "last_lap_ms": 83_567,
        "current_lap_ms": 56_012,
        "standings": [
            {
                "pos": 1,
                "lap": 7,
                "name": "Leader",
                "last_lap_ms": 81_456,
                "best_lap_ms": 81_456,
                "best_lap_sectors_ms": [30_000, 31_000, 20_456],
                "current_sectors_ms": [31_000],
            },
            {
                "pos": 2,
                "lap": 7,
                "view": True,
                "name": "Team Driver",
                "name_runs": [[1, "Team"], [8, " Driver"]],
                "gap_to_leader_ms": 2_500,
                "interval_ms": 1_850,
                "last_lap_ms": 83_567,
                "best_lap_ms": 80_234,
                "best_lap_sectors_ms": [27_000, 29_000, 24_234],
                "current_sectors_ms": [28_000, 27_000],
            },
        ],
    }


@pytest.mark.parametrize(("mode", "label"), [("practice", "Session best"), ("qualifying", "Pole")])
def test_timed_sessions_use_best_lap_order_even_when_mci_positions_disagree(mode, label):
    snap = _snapshot()
    snap["session_mode"] = mode
    leader, observed = snap["standings"]
    # The published list is already classified by best lap. Raw MCI
    # positions and view_position still describe the race order.
    snap["standings"] = [observed, leader]
    observed.update(gap_to_leader_ms=None, interval_ms=None)
    leader.update(pos=0, best_lap_ms=80_245, gap_to_leader_ms=11, interval_ms=11)
    compact = build_session_view(snap, compact=True)
    full = build_session_view(snap)
    assert compact.position == full.position == "P1/2"
    assert compact.leader == observed["name"]
    assert compact.record_label == tr(label)
    assert compact.record == "P1 · 1:20.234"
    assert [row.pos for row in full.rows] == ["1", "2"]
    assert full.rows[0].is_view and full.rows[0].timing.best == "fastest"
    assert full.rows[1].gap == full.rows[1].interval == "+0.011"
    assert observed["pos"] == snap["view_position"] == 2 and leader["pos"] == 0


def test_record_outlasts_a_slower_lap_and_changes_hands_without_changing_the_leader():
    snap = _snapshot()
    compact = build_session_view(snap, compact=True)
    full = build_session_view(snap)
    assert compact.rows == ()
    assert compact.leader == "Leader"
    assert compact.record_label == tr("Fastest lap")
    assert compact.record == "P2 · 1:20.234"
    assert full.rows[1].name_runs == ((1, "Team"), (8, " Driver"))
    assert full.rows[0].timing == TimingMarks("", "pb", "bad")
    assert (
        full.rows[1].timing == compact.timing == full.timing == TimingMarks("fastest", "bad", "pb")
    )
    assert full.rows[1].time == full.last
    assert (full.rows[1].gap, full.rows[1].interval) == ("+2.500", "+1.850")
    snap["standings"][0].update(best_lap_ms=79_010, last_lap_ms=79_010)
    assert build_session_view(snap, compact=True).record == "P1 · 1:19.010"
    first, second = build_session_view(snap).rows
    assert first.timing == TimingMarks("fastest", "fastest", "")
    assert second.timing == TimingMarks("", "bad", "pb")


@pytest.mark.parametrize("compact", [False, True])
def test_unverified_progress_and_stale_classification_do_not_light_indicators(compact):
    snap = _snapshot()
    snap["standings"].insert(1, None)
    snap["num_sectors"] = 4
    view = build_session_view(snap, compact=compact)
    assert view.timing == TimingMarks("fastest", "bad", "")
    for flag in ({"insim_connected": False}, {"capture_ended": True}):
        stale = build_session_view({**snap, **flag}, compact=compact)
        assert not stale.record and not stale.record_label
        assert stale.timing == TimingMarks()
        assert all(row.timing == TimingMarks() for row in stale.rows)


@pytest.mark.parametrize("scale", [0.6, 1, 2])
@pytest.mark.parametrize("compact", [False, True])
@pytest.mark.parametrize("mode", ["race", "practice", "qualifying"])
def test_clocks_positions_and_split_marks_have_separate_slots(
    qapp, monkeypatch, compact, scale, mode
):
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    texts = defaultdict(list)
    progress = []
    draw = win._draw_text
    paint = win._paint_progress

    def observe(p, rect, flags, text, font, colour):
        texts[text].append((rect, colour))
        draw(p, rect, flags, text, font, colour)

    def indicator(p, x, y, mark):
        if mark:
            progress.append((x, y, mark))
        paint(p, x, y, mark)

    try:
        win.set_compact_mode(compact)
        snap = _snapshot()
        snap["session_mode"] = mode
        source.feed(snap)
        win.render_to_image()
        win.resize(round(win.width() * scale), round(win.height() * scale))
        monkeypatch.setattr(win, "_draw_text", observe)
        monkeypatch.setattr(win, "_paint_progress", indicator)
        image = win.render_to_image()
        view = win._build_view()
        assert not image.isNull()
        assert texts[view.position][0][1] == OVERLAY_DRIVER
        assert all(colour == _PURPLE for _, colour in texts[view.best])
        assert texts[view.current][0][1] == OVERLAY_TEXT
        assert all(colour == OVERLAY_BAD for _, colour in texts[view.last])
        assert all(texts[value][0][1] == OVERLAY_TEXT for value in (view.ahead, view.behind))
        assert progress[0][0] < texts[view.current][0][0].left()
        if compact:
            assert [mark for _, _, mark in progress] == ["pb"]
            assert texts[view.record][0][1] == _PURPLE
            assert texts["Leader"][0][0].right() < texts[view.record][0][0].left()
        else:
            assert [mark for _, _, mark in progress] == ["pb", "bad", "pb"]
            first, second = view.rows
            assert texts[first.time][0][1] == (OVERLAY_GOOD if view.is_race else OVERLAY_TEXT)
            assert len(texts[second.time]) == 2
            assert texts[second.pos][0][1] == _PURPLE
            assert texts[second.gap][0][1] == texts[second.interval][0][1] == OVERLAY_TEXT
            assert texts[first.pos][0][0].right() < progress[1][0] < texts[first.name][0][0].left()
    finally:
        dispose(win)
