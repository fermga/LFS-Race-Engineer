"""The multi-channel chart: resolution, incremental updates, zoom (OPT-12).

The chart draws only while it is on screen, so every test shows it (the
test session runs on Qt's off-screen platform).
"""

from __future__ import annotations

import sys

import numpy as np
import pyqtgraph as pg
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QGraphicsRectItem, QGraphicsSimpleTextItem

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import MultiChannelChart
from lfs_telemetry.studio.i18n import channel_label
from tests.studio._tab_fixtures import analysis_lap
from tests.studio._workbook_fixtures import (
    dispose,
    make_lap,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def chart(qapp):
    chart = MultiChannelChart()
    chart.resize(900, 500)
    chart.show()
    yield chart
    dispose(chart)


def _settle(qapp) -> None:
    """Let Qt lay the rows out (resize events are posted, not immediate)."""
    for _ in range(3):
        qapp.processEvents()


def _item(chart: MultiChannelChart, column: str, lap_idx: int = 0, row: str | None = None):
    return chart._rows[row or column].items[(lap_idx, column)]


def _infinite_lines(row) -> int:
    return sum(isinstance(i, pg.InfiniteLine) for i in row.plot.getPlotItem().items)


def _two_minute_lap(**kwargs):
    """Two minutes at 100 Hz: 12 000 samples, one every 10 ms."""
    return make_lap(n=12_001, duration_s=120.0, length_m=5000.0, **kwargs)


# ---------------------------------------------------------------------------
# Resolution: every sample goes in, pyqtgraph thins what it paints
# ---------------------------------------------------------------------------


def test_zooming_into_three_seconds_shows_every_sample(chart):
    lap = _two_minute_lap(columns=["throttle"])
    chart.set_axis_kind("time")
    chart.set_channels(["throttle"])
    chart.set_laps([lap])
    item = _item(chart, "throttle")
    t, _y = item.getOriginalDataset()
    assert t.size == 12_001, "the trace holds the whole lap, not a decimated copy"

    chart.set_x_range(60.0, 63.0)  # a braking zone

    shown_x, _shown_y = item.getData()  # what pyqtgraph paints
    in_window = t[(t >= 60.0) & (t <= 63.0)]
    assert in_window.size == 301
    assert np.isin(in_window, shown_x).all(), "every sample of the window is drawn"
    painted = shown_x[(shown_x >= 60.0) & (shown_x <= 63.0)]
    assert painted.size == in_window.size, "one point per sample, no averaging"
    assert shown_x.size < 400, "and nothing far outside the window is sent to the painter"


def test_the_distance_axis_zooms_to_the_real_samples_too(chart):
    lap = _two_minute_lap(columns=["brake"])
    chart.set_channels(["brake"])
    chart.set_laps([lap])
    item = _item(chart, "brake")
    d, _y = item.getOriginalDataset()

    chart.set_x_range(2000.0, 2125.0)

    shown_x, _ = item.getData()
    in_window = d[(d >= 2000.0) & (d <= 2125.0)]
    assert in_window.size >= 300
    assert np.isin(in_window, shown_x).all()


def test_a_long_lap_is_thinned_to_the_screen_not_to_a_fixed_count(chart, qapp):
    lap = make_lap(n=60_001, duration_s=600.0, columns=["speed_ms"])
    chart.set_axis_kind("time")
    chart.set_channels(["speed_ms"])
    chart.set_laps([lap])
    _settle(qapp)  # the plot gets its real width
    item = _item(chart, "speed_ms")

    full_view, _ = item.getData()
    assert 1_000 < full_view.size < 20_000, "whole lap in view: a few points per pixel"

    chart.set_x_range(300.0, 303.0)
    zoomed, _ = item.getData()
    t, _ = item.getOriginalDataset()
    assert np.isin(t[(t >= 300.0) & (t <= 303.0)], zoomed).all()


def test_no_cliff_between_a_lap_just_under_and_just_over_a_minute(chart, qapp):
    # The old pipeline drew 5 990 points for the first and 1 500 for the second.
    counts = []
    for n in (5_990, 6_010):
        lap = make_lap(n=n, duration_s=n / 100.0, columns=["speed_ms"])
        chart.set_axis_kind("time")
        chart.set_channels(["speed_ms"])
        chart.set_laps([lap])
        _settle(qapp)  # the plot gets its real width
        counts.append(_item(chart, "speed_ms").getData()[0].size)
    assert abs(counts[0] - counts[1]) <= 100, counts


def test_nan_gaps_stay_gaps(chart):
    # A derived channel that only exists while braking: NaN elsewhere.
    y = np.linspace(0.0, 1.0, 600)
    y[100:400] = np.nan
    lap = make_lap(columns=["throttle"], extra={"brake_bias_front_real": y})
    chart.set_channels(["brake_bias_front_real"])
    chart.set_laps([lap])
    item = _item(chart, "brake_bias_front_real")

    assert item.opts["skipFiniteCheck"] is False
    _x, original = item.getOriginalDataset()
    assert np.isnan(original).sum() == 300, "the gaps reach pyqtgraph as NaN"
    assert item.curve.opts["connect"] == "finite", "and are not bridged by a line"


def test_a_text_channel_draws_no_trace_and_spares_the_others(chart):
    lap = make_lap(columns=["throttle"], extra={"car": "XFG"})
    chart.set_channels(["car", "throttle"])

    chart.set_laps([lap])

    assert chart._rows["car"].items == {}
    assert (0, "throttle") in chart._rows["throttle"].items


# ---------------------------------------------------------------------------
# Incremental updates
# ---------------------------------------------------------------------------


def test_adding_a_channel_keeps_the_existing_rows_items_and_zoom(chart, qapp):
    lap = make_lap(columns=["throttle", "brake", "speed_ms"])
    chart.set_channels(["throttle", "brake"])
    chart.set_laps([lap])
    chart.set_x_range(500.0, 900.0)
    _settle(qapp)
    rows = {key: chart._rows[key] for key in ("throttle", "brake")}
    items = {key: _item(chart, key) for key in ("throttle", "brake")}

    chart.set_channels(["throttle", "brake", "speed_ms"])
    _settle(qapp)

    assert set(chart._rows) == {"throttle", "brake", "speed_ms"}
    for key in ("throttle", "brake"):
        assert chart._rows[key] is rows[key], "the row is the same object"
        assert chart._rows[key].plot is rows[key].plot
        assert _item(chart, key) is items[key], "and so is its trace"
    assert chart.x_range() == pytest.approx((500.0, 900.0))
    # Every row shows exactly that range: their plot areas line up.
    for key in ("throttle", "brake", "speed_ms"):
        assert chart._rows[key].view().viewRange()[0] == pytest.approx([500.0, 900.0])


def test_removing_the_first_channel_keeps_the_zoom(chart):
    # The first row owns the x-range; taking it away must not lose it.
    lap = make_lap(columns=["throttle", "brake"])
    chart.set_channels(["throttle", "brake"])
    chart.set_laps([lap])
    chart.set_x_range(500.0, 900.0)
    brake_item = _item(chart, "brake")

    chart.set_channels(["brake"])

    assert list(chart._rows) == ["brake"]
    assert _item(chart, "brake") is brake_item
    assert chart.x_range() == pytest.approx((500.0, 900.0))


def test_a_new_lap_reuses_the_traces_and_keeps_the_zoom(chart):
    first = make_lap("a.csv", columns=["throttle"])
    second = make_lap("b.csv", columns=["throttle"], seed=1, length_m=3100.0)
    chart.set_channels(["throttle"])
    chart.set_laps([first])
    chart.set_x_range(500.0, 900.0)
    item = _item(chart, "throttle", 0)

    chart.set_laps([first, second])

    assert _item(chart, "throttle", 0) is item
    assert (1, "throttle") in chart._rows["throttle"].items
    assert chart.x_range() == pytest.approx((500.0, 900.0)), "the user's zoom survives a lap"
    assert chart.x_is_auto() is False


def test_without_a_zoom_the_view_follows_the_data(chart):
    short = make_lap("a.csv", columns=["throttle"], length_m=3000.0)
    longer = make_lap("b.csv", columns=["throttle"], length_m=3400.0)
    chart.set_channels(["throttle"])

    chart.set_laps([short])
    assert chart.x_range() == pytest.approx((0.0, 3000.0))
    chart.set_laps([short, longer])
    assert chart.x_range() == pytest.approx((0.0, 3400.0))

    chart.set_x_range(100.0, 200.0)
    chart.reset_zoom()
    assert chart.x_is_auto() is True
    assert chart.x_range() == pytest.approx((0.0, 3400.0))


def test_changing_the_axis_kind_starts_from_the_whole_lap(chart):
    lap = make_lap(columns=["throttle"], duration_s=60.0, length_m=3000.0)
    chart.set_channels(["throttle"])
    chart.set_laps([lap])
    chart.set_x_range(500.0, 900.0)

    chart.set_axis_kind("time")  # 500..900 m means nothing in seconds

    assert chart.x_range() == pytest.approx((0.0, 60.0))


def test_the_same_laps_again_change_nothing(chart, monkeypatch):
    lap = make_lap(columns=["throttle"])
    chart.set_channels(["throttle"])
    chart.set_laps([lap])
    item = _item(chart, "throttle")
    calls: list[int] = []
    monkeypatch.setattr(item, "setData", lambda *a, **k: calls.append(1))

    chart.set_laps([lap])  # every lap event of the session ends up here
    chart.set_channels(["throttle"])

    assert calls == []


def test_overlay_rows_keep_their_plot_when_a_channel_joins(chart):
    lap = make_lap(columns=["throttle", "brake", "clutch"])
    chart.set_overlay_mode(True)
    chart.set_channels(["throttle", "brake"])  # same unit: one shared row
    chart.set_laps([lap])
    (key,) = chart._rows
    row = chart._rows[key]
    throttle = _item(chart, "throttle", row=key)

    chart.set_channels(["throttle", "brake", "clutch"])

    assert chart._rows[key] is row
    assert _item(chart, "throttle", row=key) is throttle
    assert len(row.items) == 3
    assert row.legend_names() == [channel_label(c) for c in ("throttle", "brake", "clutch")]


def test_normalised_traces_span_zero_to_one(chart):
    lap = make_lap(columns=["throttle"])
    chart.set_channels(["throttle"])
    chart.set_laps([lap])
    item = _item(chart, "throttle")

    chart.set_normalize(True)

    assert _item(chart, "throttle") is item
    _x, y = item.getOriginalDataset()
    assert y.min() == pytest.approx(0.0) and y.max() == pytest.approx(1.0)
    assert chart._rows["throttle"].view().viewRange()[1] == pytest.approx([-0.02, 1.02])


def test_normalised_channels_share_one_row_whatever_their_units(chart):
    # "Yaw rate vs Steer" of the Default workbook: rad/s against rad. With
    # "Norm." on the two were still drawn in two rows, one per unit.
    lap = make_lap(columns=["yaw_rate_rads", "input_steer", "throttle"])
    chart.set_overlay_mode(True)
    chart.set_channels(["yaw_rate_rads", "input_steer", "throttle"])
    chart.set_laps([lap])
    assert len(chart._rows) == 3, "three units, three rows"

    chart.set_normalize(True)

    (key,) = chart._rows
    row = chart._rows[key]
    assert row.channels == ["yaw_rate_rads", "input_steer", "throttle"]
    assert sorted(row.items) == [(0, "input_steer"), (0, "throttle"), (0, "yaw_rate_rads")]
    for item in row.items.values():
        _x, y = item.getOriginalDataset()
        assert y.min() == pytest.approx(0.0) and y.max() == pytest.approx(1.0)
    assert row.view().viewRange()[1] == pytest.approx([-0.02, 1.02])
    assert row.legend_names() == [
        channel_label(c) for c in ("yaw_rate_rads", "input_steer", "throttle")
    ]
    assert chart._splitter.count() == 1

    chart.set_normalize(False)
    assert len(chart._rows) == 3, "back to one row per unit"


def test_normalising_a_stacked_chart_keeps_one_row_per_channel(chart):
    lap = make_lap(columns=["yaw_rate_rads", "input_steer"])
    chart.set_channels(["yaw_rate_rads", "input_steer"])  # overlay off
    chart.set_laps([lap])

    chart.set_normalize(True)

    assert list(chart._rows) == ["yaw_rate_rads", "input_steer"]


# ---------------------------------------------------------------------------
# The delta lane
# ---------------------------------------------------------------------------


def test_the_delta_lane_stays_on_top_with_a_single_zero_line(chart):
    columns = ["throttle", "brake", "speed_ms"]
    a, b, c = (make_lap(f"{name}.csv", columns=columns, seed=i) for i, name in enumerate("abc"))
    chart.set_channels(["throttle"])
    chart.set_laps([a, b])
    delta = chart._delta_row
    assert delta is not None
    assert chart._splitter.indexOf(delta.plot) == 0
    lines = _infinite_lines(delta)  # the cursor and the zero baseline
    assert lines == 2

    steps = (
        (["throttle", "brake"], [a, b, c]),
        (["brake"], [a, b]),
        (["speed_ms", "throttle", "brake"], [a, c]),
        (["speed_ms"], [a, b, c]),
    )
    for channels, laps in steps:
        chart.set_channels(channels)
        chart.set_laps(laps)
        assert chart._delta_row is delta, "the lane is kept, not rebuilt"
        assert chart._splitter.indexOf(delta.plot) == 0, "and it stays first"
        assert _infinite_lines(delta) == lines, "no zero line piles up"
        assert [chart._splitter.indexOf(chart._rows[ch].plot) for ch in channels] == list(
            range(1, len(channels) + 1)
        )
        assert sorted(delta.items) == [(i, "__delta__") for i in range(1, len(laps))]


def test_the_delta_lane_comes_and_goes_with_the_second_lap(chart):
    first = make_lap("a.csv", columns=["throttle"])
    second = make_lap("b.csv", columns=["throttle"], seed=1)
    chart.set_channels(["throttle"])
    chart.set_laps([first])
    assert chart._delta_row is None
    chart.set_x_range(500.0, 900.0)

    chart.set_laps([first, second])
    assert chart._delta_row is not None
    assert chart.x_range() == pytest.approx((500.0, 900.0)), "the new lane takes over the zoom"

    chart.set_axis_kind("time")  # no delta against time
    assert chart._delta_row is None
    assert chart._splitter.count() == 1


def test_cursor_reuses_painted_data_and_tracks_zoom(chart, qapp):
    class PaintCounter(QGraphicsRectItem):
        paints = 0

        def paint(self, painter, option, widget=None):
            self.paints += 1
            super().paint(painter, option, widget)

    chart.resize(640, 280)
    chart.set_channels(["brake"])
    chart.set_laps([make_lap(columns=[], extra={"brake": np.linspace(0, 1, 600)})])
    _settle(qapp)
    row = chart._rows["brake"]
    box = row.view()
    probe = PaintCounter(1000, 10, 100, 30)
    box.addItem(probe, ignoreBounds=True)
    chart.set_cursor_x(1020)
    _settle(qapp)
    assert probe.paints > 0
    paints = probe.paints
    for x in (1030, 1040, 1050):
        chart.set_cursor_x(x)
        _settle(qapp)
        assert row.cursor.value() == x
    assert probe.paints == paints

    probe.setRect(1010, 10, 100, 30)
    _settle(qapp)
    assert probe.paints > paints, "a change to the plot invalidates the pixmap"
    chart.set_x_range(800, 1400)
    _settle(qapp)
    assert row.cursor.scenePos().x() == pytest.approx(box.mapViewToScene(row.cursor.pos()).x())
    assert box.childGroup.graphicsEffect() is not None
    chart.hide_cursor()
    assert box.childGroup.graphicsEffect() is None
    chart.set_cursor_x(1020)
    chart.hide()
    assert box.childGroup.graphicsEffect() is None


def test_the_pointer_on_the_delta_lane_keeps_the_cursor(chart, monkeypatch):
    laps = [make_lap("a.csv", columns=["throttle"]), make_lap("b.csv", columns=["throttle"])]
    chart.set_channels(["throttle"])
    chart.set_laps(laps)
    left: list[int] = []
    chart.cursor_left.connect(lambda: left.append(1))
    chart.set_cursor_x(100.0)
    monkeypatch.setattr(chart._delta_row.plot, "underMouse", lambda: True)

    chart._maybe_hide_cursor()

    assert left == []
    assert chart._delta_row.cursor.isVisible()


def test_the_theoretical_best_line_is_drawn_on_the_delta_lane(chart):
    # ERR-21: the line was never drawn, because the length of the reference
    # lap was read from a column no lap has.
    a = analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0))  # the reference
    b = analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5))
    c = analysis_lap("c.csv", sector_times_s=(20.0, 19.5, 20.0))
    chart.set_channels(["throttle"])

    chart.set_laps([a, b, c])

    assert chart._ref_total_distance() == pytest.approx(3000.0)
    item = chart._delta_row.theo_best_item
    assert item is not None
    x, y = item.getOriginalDataset()
    # Best sectors 19.0, 19.5 and 20.0 against the reference's 20.0 each:
    # the gap is known at the end of every sector and held until the next.
    np.testing.assert_allclose(x, [0.0, 1000.0, 2000.0, 3000.0])
    np.testing.assert_allclose(y, [0.0, -1.0, -1.5, -1.5])
    assert item.opts["stepMode"] == "left"

    chart.set_laps([a, b])  # without the lap that had the best second sector

    replaced = chart._delta_row.theo_best_item
    assert replaced is not None and replaced is not item
    np.testing.assert_allclose(replaced.getOriginalDataset()[1], [0.0, -1.0, -1.0, -1.0])
    lines = [i for i in chart._delta_row.plot.listDataItems() if i.name() == "theoretical_best"]
    assert lines == [replaced], "the old line is gone, not piled up"


def test_no_theoretical_best_line_without_splits_or_without_a_second_lap(chart):
    plain = [
        analysis_lap("a.csv", with_splits=False),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5), with_splits=False),
    ]
    chart.set_channels(["throttle"])

    chart.set_laps(plain)
    assert chart._delta_row is not None
    assert chart._delta_row.theo_best_item is None

    chart.set_laps([analysis_lap("only.csv")])
    assert chart._delta_row is None


# ---------------------------------------------------------------------------
# Nothing is drawn off screen
# ---------------------------------------------------------------------------


def test_a_hidden_chart_draws_only_when_shown(qapp):
    chart = MultiChannelChart()
    chart.resize(900, 400)
    lap = make_lap(columns=["throttle", "brake"])
    try:
        chart.set_channels(["throttle", "brake"])
        chart.set_laps([lap])
        assert chart._rows == {}, "no plot is built for a chart nobody sees"

        chart.show()

        assert list(chart._rows) == ["throttle", "brake"]
        assert _item(chart, "throttle").getOriginalDataset()[0].size == 600
    finally:
        dispose(chart)


# ---------------------------------------------------------------------------
# MEJ-12: what the chart tells its owner, and the data it shows
# ---------------------------------------------------------------------------


def _user_zoom(chart: MultiChannelChart, lo: float, hi: float) -> None:
    """What a wheel turn or a drag on a row does.

    The view of that row moves, then pyqtgraph reports that the range was
    changed by hand.
    """
    view = chart._all_rows()[-1].view()  # any row: they are linked
    view.setXRange(lo, hi, padding=0)
    view.sigRangeChangedManually.emit([True, False])


class _Click:
    """The part of pyqtgraph's mouse-click event the chart looks at."""

    def __init__(self, *, double: bool, button=None) -> None:
        from PySide6.QtCore import Qt

        self._double = double
        self._button = button or Qt.MouseButton.LeftButton

    def double(self) -> bool:
        return self._double

    def button(self):
        return self._button


def test_only_a_zoom_by_the_user_is_announced(chart):
    first = make_lap("a.csv", columns=["throttle", "brake"])
    second = make_lap("b.csv", columns=["throttle", "brake"], seed=1)
    chart.set_channels(["throttle", "brake"])
    chart.set_laps([first])
    seen: list[tuple[float, float]] = []
    chart.x_range_changed.connect(lambda lo, hi: seen.append((lo, hi)))

    chart.set_x_range(100.0, 200.0)  # an owner aligning charts
    chart.reset_zoom()
    chart.set_laps([first, second])  # the data changing
    assert seen == []

    _user_zoom(chart, 500.0, 900.0)

    assert seen == [pytest.approx((500.0, 900.0))]
    assert chart.x_is_auto() is False
    assert chart.x_range() == pytest.approx((500.0, 900.0))


def test_a_double_click_goes_back_to_the_whole_lap(chart):
    from PySide6.QtCore import Qt

    chart.set_channels(["throttle"])
    chart.set_laps([make_lap(columns=["throttle"])])
    chart.set_x_range(500.0, 900.0)
    resets: list[int] = []
    clicks: list[int] = []
    chart.zoom_reset.connect(lambda: resets.append(1))
    chart.clicked.connect(lambda: clicks.append(1))

    chart._on_scene_clicked(_Click(double=False, button=Qt.MouseButton.RightButton))
    assert (resets, clicks) == ([], []), "only the left button counts"
    chart._on_scene_clicked(_Click(double=False))
    assert (resets, clicks) == ([], [1])
    assert chart.x_range() == pytest.approx((500.0, 900.0)), "a plain click keeps the zoom"

    chart._on_scene_clicked(_Click(double=True))

    assert resets == [1]
    assert chart.x_is_auto() is True
    assert chart.x_range() == pytest.approx((0.0, 3000.0))


def test_a_real_double_click_on_a_row_resets_the_zoom(chart, qapp):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    chart.set_channels(["throttle"])
    chart.set_laps([make_lap(columns=["throttle"])])
    chart.set_x_range(500.0, 900.0)
    _settle(qapp)
    viewport = chart._rows["throttle"].plot.viewport()
    centre = viewport.rect().center()
    resets: list[int] = []
    chart.zoom_reset.connect(lambda: resets.append(1))

    def send(kind: QEvent.Type, buttons: Qt.MouseButton) -> None:
        event = QMouseEvent(
            kind,
            QPointF(centre),
            QPointF(viewport.mapToGlobal(centre)),
            Qt.MouseButton.LeftButton,
            buttons,
            Qt.KeyboardModifier.NoModifier,
        )
        qapp.sendEvent(viewport, event)

    # What the window system delivers for a double click: a click, then
    # a second press flagged as a double click, then its release.
    send(QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton)
    send(QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)
    send(QEvent.Type.MouseButtonDblClick, Qt.MouseButton.LeftButton)
    send(QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)

    assert resets == [1]
    assert chart.x_is_auto() is True
    assert chart.x_range() == pytest.approx((0.0, 3000.0))


def test_visible_frame_is_every_sample_of_the_window(chart):
    first = make_lap("a.csv", columns=["throttle", "brake"])
    second = make_lap("b.csv", columns=["throttle"], seed=1)  # no brake channel
    chart.set_channels(["throttle", "brake"])
    chart.set_normalize(True)  # the export is the data, not the 0-1 view
    chart.set_laps([first, second])

    whole = chart.visible_frame()
    assert list(whole.columns) == ["lap", "distance_m", "throttle", "brake"]
    assert len(whole) == 1200
    assert list(whole["lap"].unique()) == ["a", "b"]

    chart.set_x_range(1000.0, 1500.0)
    frame = chart.visible_frame()

    distance = first.raw["current_lap_dist_m"].to_numpy()
    inside = (distance >= 1000.0) & (distance <= 1500.0)
    part = frame[frame["lap"] == "a"]
    assert len(part) == inside.sum() > 50
    np.testing.assert_allclose(part["distance_m"], distance[inside])
    np.testing.assert_allclose(part["throttle"], first.enriched["throttle"].to_numpy()[inside])
    np.testing.assert_allclose(part["brake"], first.enriched["brake"].to_numpy()[inside])
    other = frame[frame["lap"] == "b"]
    assert len(other) == inside.sum()
    assert other["brake"].isna().all(), "a channel the lap lacks is empty, not dropped"


def test_visible_frame_names_the_time_axis_and_copes_with_no_laps(chart):
    chart.set_axis_kind("time")
    chart.set_channels(["throttle"])

    empty = chart.visible_frame()
    assert list(empty.columns) == ["lap", "time_s", "throttle"] and empty.empty

    chart.set_laps([make_lap(columns=["throttle"], duration_s=60.0)])
    frame = chart.visible_frame()
    assert frame["time_s"].iloc[[0, -1]].tolist() == pytest.approx([0.0, 60.0])


# ---------------------------------------------------------------------------
# What a row looks like: the rules of ``telemetry.display``
# ---------------------------------------------------------------------------


def _y_range(chart: MultiChannelChart, key: str) -> tuple[float, float]:
    low, high = chart._rows[key].view().viewRange()[1]
    return float(low), float(high)


def _left_label(chart: MultiChannelChart, key: str) -> str:
    return chart._rows[key].plot.getAxis("left").labelText


def test_a_trace_is_drawn_in_the_unit_a_driver_reads(chart):
    lap = make_lap(columns=[])  # speed_ms runs between 20 and 40 m/s
    chart.set_channels(["speed_ms"])
    chart.set_laps([lap])

    stored = lap.enriched["speed_ms"].to_numpy()
    _x, drawn = _item(chart, "speed_ms").getOriginalDataset()
    assert drawn == pytest.approx(stored * 3.6)
    assert _left_label(chart, "speed_ms") == f"{channel_label('speed_ms')} [km/h]"
    # The table of the export keeps the stored unit: the column says m/s.
    assert chart.visible_frame()["speed_ms"].to_numpy() == pytest.approx(stored)


def test_a_pedal_axis_is_zero_to_a_hundred_whatever_the_lap(chart):
    feathered = make_lap(columns=[], extra={"throttle": np.linspace(0.2, 0.4, 600)})
    chart.set_channels(["throttle"])
    chart.set_laps([feathered])

    low, high = _y_range(chart, "throttle")
    assert low == pytest.approx(-3.0) and high == pytest.approx(103.0)  # 0..100 and a margin


def test_one_spike_does_not_set_the_axis(chart):
    # A wheel that spins for an instant reads a slip ratio of 5.7.
    slip = np.full(600, 0.02)
    slip[300] = 5.7
    lap = make_lap(columns=[], extra={"wheel_FL_slip_ratio": slip})
    chart.set_channels(["wheel_FL_slip_ratio"])
    chart.set_laps([lap])

    low, high = _y_range(chart, "wheel_FL_slip_ratio")
    assert -40.0 < low < 0.0 < high < 40.0, "per cent, around the peak of the tyre"


def test_the_y_axis_stays_put_when_the_user_zooms(chart):
    lap = make_lap(columns=[])
    chart.set_channels(["speed_ms"])
    chart.set_laps([lap])
    before = _y_range(chart, "speed_ms")

    chart.set_x_range(100.0, 200.0)

    assert _y_range(chart, "speed_ms") == pytest.approx(before)


def test_the_four_wheels_share_one_scale_in_separate_rows(chart):
    loads = {
        "wheel_FL_vertical_load_n": np.linspace(2000.0, 6000.0, 600),
        "wheel_FR_vertical_load_n": np.linspace(2500.0, 5500.0, 600),
        "wheel_RL_vertical_load_n": np.linspace(1000.0, 2000.0, 600),
        "wheel_RR_vertical_load_n": np.linspace(1000.0, 9000.0, 600),
    }
    lap = make_lap(columns=[], extra=loads)
    # Two of the four, each in its own row: the scale is that of the four.
    chart.set_channels(["wheel_FL_vertical_load_n", "wheel_RL_vertical_load_n"])
    chart.set_laps([lap])

    front = _y_range(chart, "wheel_FL_vertical_load_n")
    rear = _y_range(chart, "wheel_RL_vertical_load_n")
    assert front == pytest.approx(rear)
    assert front[1] >= 9.0, "kN, with room for the wheel that is not drawn"
    assert front[0] <= 0.0, "a load starts at zero"


def test_wheels_in_one_row_are_named_by_their_letters_and_keep_their_colours(chart):
    from lfs_telemetry.studio.theme import WHEEL_COLORS

    columns = [f"wheel_{wheel}_slip_ratio" for wheel in ("FL", "FR", "RL", "RR")]
    lap = make_lap(columns=columns)
    chart.set_overlay_mode(True)
    chart.set_channels(columns)
    chart.set_laps([lap])

    (key,) = chart._rows
    row = chart._rows[key]
    assert row.legend == [(wheel, WHEEL_COLORS[wheel]) for wheel in ("FL", "FR", "RL", "RR")]
    for column, wheel in zip(columns, ("FL", "FR", "RL", "RR"), strict=True):
        assert row.items[(0, column)].opts["pen"].color().name() == WHEEL_COLORS[wheel]
    label = _left_label(chart, key)
    assert label.endswith("[%]") and "FL" not in label, "the quantity once, without a wheel"


def test_channels_of_one_unit_and_different_rules_do_not_share_a_row(chart):
    # A pedal and a slip ratio are both per cent: 0..100 against -30..30.
    lap = make_lap(columns=["throttle", "brake", "wheel_FL_slip_ratio"])
    chart.set_overlay_mode(True)
    chart.set_channels(["throttle", "wheel_FL_slip_ratio", "brake"])
    chart.set_laps([lap])

    assert [row.channels for row in chart._all_rows()] == [
        ["throttle", "brake"],
        ["wheel_FL_slip_ratio"],
    ]


def test_the_legend_is_not_an_item_of_the_plot(chart):
    lap = make_lap(columns=["throttle", "brake"])
    chart.set_overlay_mode(True)
    chart.set_channels(["throttle", "brake"])
    chart.set_laps([lap])

    (row,) = chart._all_rows()
    assert row.legend_names() == [channel_label("throttle"), channel_label("brake")]
    assert row.plot.getPlotItem().legend is None, "nothing is drawn over the samples"
    assert row.plot.getPlotItem().titleLabel.isVisible()

    chart.set_channels(["throttle"])  # one channel: its name is on the axis
    assert row.legend == []


# ---------------------------------------------------------------------------
# Flags are strips
# ---------------------------------------------------------------------------


def _flag_lap(name: str, on: slice) -> object:
    flag = np.zeros(600)
    flag[on] = 1.0
    return make_lap(name, columns=["throttle"], extra={"wheel_FL_lockup": flag})


def test_a_flag_is_a_strip_with_a_lane_per_lap(chart, qapp):
    from lfs_telemetry.telemetry.display import FLAG

    a, b = _flag_lap("a.csv", slice(100, 150)), _flag_lap("b.csv", slice(300, 320))
    chart.set_channels(["throttle", "wheel_FL_lockup"])
    chart.set_laps([a, b])
    _settle(qapp)

    strip = chart._rows["wheel_FL_lockup"]
    assert strip.kind == FLAG
    assert strip.legend_names() == [channel_label("wheel_FL_lockup")]
    # Two lanes: the first lap on top. Each is filled from its floor.
    top, bottom = strip.items[(0, "wheel_FL_lockup")], strip.items[(1, "wheel_FL_lockup")]
    assert (top.opts["fillLevel"], bottom.opts["fillLevel"]) == (1.0, 0.0)
    _x, y = top.getOriginalDataset()
    assert y.min() == pytest.approx(1.0) and 1.0 < y.max() < 2.0
    _x, y = bottom.getOriginalDataset()
    assert y.min() == pytest.approx(0.0) and 0.0 < y.max() < 1.0
    # A strip is as high as its lanes need and does not grow with the chart.
    assert strip.plot.maximumHeight() == strip.plot.minimumHeight() < 110
    assert chart._rows["throttle"].plot.height() > strip.plot.height()


def test_a_strip_gets_a_lane_more_when_a_lap_joins(chart):
    a, b = _flag_lap("a.csv", slice(100, 150)), _flag_lap("b.csv", slice(300, 320))
    chart.set_channels(["wheel_FL_lockup"])
    chart.set_laps([a])
    strip = chart._rows["wheel_FL_lockup"]
    one_lane = strip.plot.minimumHeight()

    chart.set_laps([a, b])

    assert chart._rows["wheel_FL_lockup"] is strip
    assert strip.plot.minimumHeight() > one_lane
    assert strip.items[(0, "wheel_FL_lockup")].opts["fillLevel"] == 1.0, "moved up a lane"


# ---------------------------------------------------------------------------
# The delta row can be left to the owner
# ---------------------------------------------------------------------------


def test_the_delta_row_can_be_turned_off(chart):
    a = make_lap("a.csv", columns=["throttle"])
    b = make_lap("b.csv", columns=["throttle"], seed=1)
    chart.set_channels(["throttle"])
    chart.set_laps([a, b])
    assert chart.has_delta() and chart._delta_row is not None

    chart.set_delta_visible(False)

    assert not chart.has_delta() and chart._delta_row is None
    assert chart._splitter.count() == 1

    chart.set_delta_visible(True)
    assert chart._delta_row is not None
    assert sorted(chart._delta_row.items) == [(1, "__delta__")], "filled again"


def test_the_delta_row_names_its_lines(chart):
    a = make_lap("a.csv", columns=["throttle"])
    b = make_lap("b.csv", columns=["throttle"], seed=1)
    chart.set_channels(["throttle"])
    chart.set_laps([a, b])

    assert chart._delta_row.legend_names() == ["b"]


def test_the_x_axis_title_can_be_left_out(chart):
    lap = make_lap(columns=["throttle"])
    chart.set_channels(["throttle"])
    chart.set_laps([lap])
    axis = chart._rows["throttle"].plot.getAxis("bottom")
    assert axis.label.isVisible()

    chart.set_x_title_visible(False)

    assert not axis.label.isVisible()
    assert axis.style["showValues"], "the tick values stay"


def test_a_strip_of_the_four_wheels_names_each_wheel_beside_its_lanes(chart):
    from lfs_telemetry.studio.charts.names import family_label

    wheels = ("FL", "FR", "RL", "RR")
    columns = [f"wheel_{wheel}_lockup" for wheel in wheels]
    flags = {column: (np.arange(600) % 100 < 10).astype(float) for column in columns}
    a = make_lap("a.csv", columns=[], extra=flags)
    b = make_lap("b.csv", columns=[], extra=flags)
    chart.set_overlay_mode(True)
    chart.set_channels(columns)
    chart.set_laps([a, b])

    (strip,) = chart._all_rows()[1:]  # after the delta row
    assert strip.legend_names() == [family_label(columns)], "the quantity, once"
    ticks = strip.plot.getAxis("left")._tickLevels[0]
    assert [text for _y, text in ticks] == list(wheels)
    heights = [y for y, _text in ticks]
    assert heights == sorted(heights, reverse=True), "front left on top"
    # The two laps of a wheel are next to each other; the next wheel is
    # further away than a lane.
    floors = {key: item.opts["fillLevel"] for key, item in strip.items.items()}
    assert floors[(0, columns[0])] - floors[(1, columns[0])] == pytest.approx(1.0)
    assert floors[(1, columns[0])] - floors[(0, columns[1])] > 1.0


# ---------------------------------------------------------------------------
# Bands: the corners of the track behind the traces
# ---------------------------------------------------------------------------


def test_bands_are_shaded_on_every_row_and_named_on_the_first(chart, qapp):
    lap = make_lap(columns=["throttle", "brake"])
    chart.set_channels(["throttle", "brake"])  # two rows
    chart.set_laps([lap])

    chart.set_bands([(400.0, 500.0, "1"), (1600.0, 1700.0, "2")])

    first, second = chart._all_rows()
    regions = [i for i in first.band_items if isinstance(i, QGraphicsRectItem)]
    labels = [i for i in first.band_items if isinstance(i, QGraphicsSimpleTextItem)]
    assert [(r.rect().left(), r.rect().right()) for r in regions] == [(400, 500), (1600, 1700)]
    assert [i.text() for i in labels] == ["1", "2"]
    assert len(first.band_items) == 4, "two bands and their two numbers"
    assert len(second.band_items) == 2, "the numbers are written once"
    assert not any(r.flags() & r.GraphicsItemFlag.ItemIsMovable for r in regions)
    assert chart.bands() == [(400.0, 500.0, "1"), (1600.0, 1700.0, "2")]

    _settle(qapp)
    size = labels[0].sceneBoundingRect().size()
    chart.set_x_range(300.0, 550.0)
    chart.resize(740, 410)
    _settle(qapp)
    assert labels[0].sceneBoundingRect().width() == pytest.approx(size.width())
    assert labels[0].sceneBoundingRect().height() == pytest.approx(size.height())
    for region in regions:
        assert region.rect().top() == pytest.approx(first.view().viewRect().top())
        assert region.rect().bottom() == pytest.approx(first.view().viewRect().bottom())

    chart.set_axis_kind("time")  # metres of lap mean nothing against seconds
    assert all(row.band_items == [] for row in chart._all_rows())

    chart.set_axis_kind("distance")
    chart.set_bands([])
    assert all(row.band_items == [] for row in chart._all_rows())
