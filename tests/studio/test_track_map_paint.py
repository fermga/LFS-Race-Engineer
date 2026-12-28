"""The line of the map painted by a datum: **Colour by**, **Lap** and the legend.

Synthetic laps on a ring track, with pedals and tyres written by hand so
that what must be painted where is known. No LFS, no capture.
"""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

PySide6 = pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402

from lfs_telemetry.studio.app import create_app  # noqa: E402
from lfs_telemetry.studio.i18n import tr  # noqa: E402
from lfs_telemetry.studio.signals import SignalBus  # noqa: E402
from lfs_telemetry.studio.theme import (  # noqa: E402
    MAP_GAIN_COLOR,
    MAP_LEVEL_COLOR,
    MAP_LOSS_COLOR,
    MAP_NEUTRAL_LAP_COLOR,
    TYRE_BAND_COLORS,
    map_trace_color,
)
from lfs_telemetry.studio.widgets.live_modules import tyre_risk  # noqa: E402
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock  # noqa: E402
from lfs_telemetry.telemetry import tyre_state  # noqa: E402
from lfs_telemetry.telemetry.lap import LapTelemetry  # noqa: E402
from lfs_telemetry.telemetry.track_map import (  # noqa: E402
    PAINT_DELTA,
    PAINT_KINDS,
    PAINT_LAP,
    PAINT_PEDALS,
    PAINT_SPEED,
    PAINT_TYRES,
    TYRE_FAR,
    TYRE_GOOD,
    TYRE_NEAR,
    TYRE_PAST,
    worst_tyre_band,
)
from tests.studio._dock_fixtures import (  # noqa: E402
    StubLoader,
    deliver,
    make_lap,
    make_track,
)
from tests.studio._workbook_fixtures import dispose  # noqa: E402

RADIUS = 100.0
LAP = 2.0 * math.pi * RADIUS
WHEELS = ("FL", "FR", "RL", "RR")


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def scene(qapp, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    track = make_track(tmp_path, "XX1", radius=RADIUS, n_nodes=120, finish_node=30)
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    dock.resize(700, 700)
    dock.show()
    yield track, dock, bus, loader
    dispose(dock)


def _with_car_data(lap: LapTelemetry) -> LapTelemetry:
    """Give a lap pedals and tyres: quiet, but for three places the tests know.

    * the second quarter of the lap is driven on the brake, the rest at full throttle;
    * around 100 m the front left is near its limit;
    * around 300 m it locks a little, around 500 m it is locked solid.
    """
    raw = lap.raw
    n = len(raw)
    where = raw["indexed_distance_m"].to_numpy()
    braking = (where > LAP / 4) & (where < LAP / 2)
    raw["throttle"] = np.where(braking, 0.0, 1.0)
    raw["brake"] = np.where(braking, 0.6, 0.0)
    for wheel in WHEELS:
        raw[f"wheel_{wheel}_slip_fraction"] = np.full(n, 0.3)
        raw[f"wheel_{wheel}_slip_ratio"] = np.full(n, 0.01)
        raw[f"wheel_{wheel}_tan_slip_angle"] = np.full(n, 0.02)
        raw[f"wheel_{wheel}_vertical_load_n"] = np.full(n, 3000.0)
        raw[f"wheel_{wheel}_touching"] = np.ones(n)
    near = np.abs(where - 100.0) < 10.0
    past = np.abs(where - 300.0) < 10.0
    far = np.abs(where - 500.0) < 10.0
    raw.loc[near, "wheel_FL_slip_fraction"] = 0.8
    raw.loc[past | far, "wheel_FL_slip_fraction"] = 1.0
    raw.loc[past, "wheel_FL_slip_ratio"] = -0.12
    raw.loc[far, "wheel_FL_slip_ratio"] = -0.9
    return lap


def _shown_paths(dock: TrackMapDock) -> list:
    return [item for item in dock._paint_items if item.isVisible()]


def _colour_at(dock: TrackMapDock, track, position_m: float) -> str | None:
    """Colour of the painted line at a lap position (``None`` where it is not painted)."""
    here = track.at(position_m)[0]
    for item in _shown_paths(dock):
        x, y = item.getData()
        if np.nanmin(np.hypot(x - here[0], y - here[1])) < 1.5:
            return item.opts["pen"].color().name()
    return None


def _entry(dock: TrackMapDock, kind: str):
    """``(text, enabled, tooltip)`` of an entry of **Colour by**."""
    row = PAINT_KINDS.index(kind)
    combo = dock._colour_combo
    return (
        combo.itemText(row),
        combo.model().item(row).isEnabled(),
        combo.itemData(row, Qt.ItemDataRole.ToolTipRole),
    )


def _choose(dock: TrackMapDock, kind: str) -> None:
    dock._on_colour_chosen(PAINT_KINDS.index(kind))


# ---------------------------------------------------------------------------
# What is painted by default, and what can be chosen
# ---------------------------------------------------------------------------


def test_one_lap_is_drawn_in_its_colour_and_the_time_gained_says_it_needs_two(scene):
    track, dock, bus, loader = scene
    lap = make_lap(track)
    deliver(bus, loader, [lap])
    assert dock._mode == PAINT_LAP and dock._colour_combo.currentData() == PAINT_LAP
    assert _shown_paths(dock) == [] and not dock._legend.isVisible()
    pen = dock._lines[lap.source_path].opts["pen"]
    assert pen.color().name() == map_trace_color(0)
    text, enabled, why = _entry(dock, PAINT_DELTA)
    assert not enabled
    assert text == f"{tr('Time gained / lost')} ({tr('select two laps')})"
    assert why == tr(
        "Select two laps: the first is the reference, and the map shows where "
        "the other gains or loses time against it."
    )
    # The speed is in every capture; pedals and tyres are not in this one.
    assert _entry(dock, PAINT_SPEED) == (tr("Speed"), True, "")
    for kind, name in ((PAINT_PEDALS, tr("Throttle / brake")), (PAINT_TYRES, tr("Tyre state"))):
        text, enabled, why = _entry(dock, kind)
        assert not enabled and text == f"{name} ({tr('not in this capture')})"
        assert why == tr("This capture does not hold that data.")
    # One lap: nothing to choose between.
    assert dock._lap_combo.isHidden() and dock._lap_label.isHidden()


def test_two_laps_are_painted_by_the_time_the_second_gains_or_loses(scene):
    """The default once there is a lap to compare: three lines in three colours said nothing."""
    track, dock, bus, loader = scene
    reference = make_lap(track, "fast.csv", speed_ms=40.0)
    slower = make_lap(track, "slow.csv", speed_ms=36.0)
    deliver(bus, loader, [reference, slower])
    assert dock._mode == PAINT_DELTA
    assert dock._colour_combo.currentData() == PAINT_DELTA and _entry(dock, PAINT_DELTA)[1]
    assert dock._painted_path == slower.source_path
    # It loses 1/36 - 1/40 s every metre, all the way round: 0.28 s per 100 m.
    paint = dock._paint
    assert paint is not None and paint.unit == "s/100 m"
    assert np.nanmedian(paint.value) == pytest.approx(100.0 * (1 / 36 - 1 / 40), rel=0.02)
    assert (paint.low, paint.high) == pytest.approx((-0.3, 0.3))
    # One colour all round, and it is the colour of losing time.
    assert _colour_at(dock, track, 200.0) == MAP_LOSS_COLOR
    assert len(_shown_paths(dock)) == 1
    assert dock._casing.isVisible()
    # Both laps are thin neutral lines under the painted one.
    for lap in (reference, slower):
        pen = dock._lines[lap.source_path].opts["pen"]
        assert pen.color() == MAP_NEUTRAL_LAP_COLOR and pen.widthF() == 1.0
    assert dock._paint_items[0].opts["pen"].widthF() == 4.0
    # The legend: a colour bar, its unit and three numbers.
    legend = dock._legend
    assert legend.isVisible()
    assert legend.title() == f"{tr('Time gained (−) / lost (+)')} · s/100 m"
    assert legend.marks() == ("−0.3", "0", "+0.3")
    assert dock.stats["paint"] == 1


def test_the_faster_lap_is_painted_in_the_colour_of_gaining_time(scene):
    track, dock, bus, loader = scene
    reference = make_lap(track, "slow.csv", speed_ms=36.0)
    faster = make_lap(track, "fast.csv", speed_ms=40.0)
    deliver(bus, loader, [reference, faster])
    assert _colour_at(dock, track, 200.0) == MAP_GAIN_COLOR
    # Two laps that match: neither, in the grey of the middle.
    twin = make_lap(track, "twin.csv", speed_ms=36.0)
    deliver(bus, loader, [reference, twin])
    assert _colour_at(dock, track, 200.0) == MAP_LEVEL_COLOR


def test_lap_list_says_which_lap_is_painted_and_lets_another_be_chosen(scene):
    track, dock, bus, loader = scene
    laps = [
        make_lap(track, "a.csv", speed_ms=40.0),
        make_lap(track, "b.csv", speed_ms=36.0),
        make_lap(track, "c.csv", speed_ms=44.0),
    ]
    deliver(bus, loader, laps)
    combo = dock._lap_combo
    assert not combo.isHidden() and combo.count() == 3
    assert [combo.itemData(row) for row in range(3)] == [lap.source_path for lap in laps]
    assert "(" in combo.itemText(0) and "(" not in combo.itemText(1), "the first is the reference"
    assert combo.currentData() == laps[1].source_path
    # The reference lap cannot be compared with itself.
    assert not combo.model().item(0).isEnabled() and combo.model().item(2).isEnabled()
    assert _colour_at(dock, track, 200.0) == MAP_LOSS_COLOR
    dock._on_painted_lap_chosen(2)
    assert dock._painted_path == laps[2].source_path
    gaining = QColor(_colour_at(dock, track, 200.0))
    assert gaining.green() > gaining.red() + 40, "the third lap is the fastest: green"
    assert dock.stats["paint"] == 2
    # Painted by speed, any lap can be the one: the first until the user says otherwise.
    dock._painted_choice = None
    _choose(dock, PAINT_SPEED)
    assert dock._painted_path == laps[0].source_path
    assert combo.model().item(0).isEnabled()
    # A lap that leaves the selection takes the choice with it.
    dock._on_painted_lap_chosen(2)
    deliver(bus, loader, laps[:2])
    assert dock._painted_choice is None and dock._painted_path == laps[0].source_path


def test_choice_of_datum_is_kept_and_falls_back_while_it_cannot_be_drawn(scene):
    track, dock, bus, loader = scene
    one = make_lap(track, "one.csv", speed_ms=40.0)
    two = make_lap(track, "two.csv", speed_ms=36.0)
    deliver(bus, loader, [one, two])
    _choose(dock, PAINT_DELTA)
    assert dock._colour_choice == PAINT_DELTA
    # One lap left: the time gained cannot be painted, so the lap is drawn in its colour ...
    deliver(bus, loader, [one])
    assert dock._mode == PAINT_LAP and _shown_paths(dock) == []
    assert dock._lines[one.source_path].opts["pen"].color().name() == map_trace_color(0)
    # ... and it is back as soon as there are two again.
    deliver(bus, loader, [one, two])
    assert dock._mode == PAINT_DELTA and len(_shown_paths(dock)) == 1
    # "Lap" asked for by name: every lap in its colour, however many there are.
    _choose(dock, PAINT_LAP)
    assert dock._mode == PAINT_LAP and _shown_paths(dock) == [] and not dock._legend.isVisible()
    assert [dock._lines[lap.source_path].opts["pen"].color().name() for lap in (one, two)] == [
        map_trace_color(0),
        map_trace_color(1),
    ]
    assert dock._lap_combo.isVisible()
    dock._on_painted_lap_chosen(1)
    assert dock._lines[two.source_path].zValue() > dock._lines[one.source_path].zValue()
    assert (
        dock._lines[one.source_path].opts["pen"].widthF()
        > dock._lines[two.source_path].opts["pen"].widthF()
    )


# ---------------------------------------------------------------------------
# Speed, pedals, tyres
# ---------------------------------------------------------------------------


def test_speed_is_painted_on_a_scale_from_slow_to_fast(scene):
    track, dock, bus, loader = scene
    lap = make_lap(track)
    lap.raw["speed_ms"] = np.linspace(20.0, 50.0, len(lap.raw))  # 72 to 180 km/h round the lap
    deliver(bus, loader, [lap])
    _choose(dock, PAINT_SPEED)
    paint = dock._paint
    assert paint is not None and paint.unit == "km/h"
    assert (paint.low, paint.high) == (60.0, 180.0)
    assert dock._legend.title() == f"{tr('Speed')} · km/h"
    assert dock._legend.marks() == ("60", "120", "180")
    # A few dozen colours, one path each: not one item per sample.
    paths = _shown_paths(dock)
    assert 15 <= len(paths) <= 24
    lightness = [item.opts["pen"].color().lightnessF() for item in paths]
    assert lightness == sorted(lightness), "darker where slow, lighter where fast"
    slow, fast = _colour_at(dock, track, 30.0), _colour_at(dock, track, LAP - 30.0)
    assert slow != fast
    assert dock.stats["items_created"] <= 1 + 24 + 4  # the lap, the colours, a few marks


def test_pedals_are_green_on_the_throttle_and_red_on_the_brake(scene):
    track, dock, bus, loader = scene
    deliver(bus, loader, [_with_car_data(make_lap(track))])
    _choose(dock, PAINT_PEDALS)
    assert dock._legend.title() == f"{tr('Brake (−) / throttle (+)')} · %"
    assert dock._legend.marks() == ("−100", "0", "+100")
    assert _colour_at(dock, track, 50.0) == MAP_GAIN_COLOR  # full throttle
    # 60 % of brake: red, but not the red of a pedal on the floor.
    braking = _colour_at(dock, track, 0.375 * LAP)
    assert braking not in (MAP_GAIN_COLOR, MAP_LEVEL_COLOR, MAP_LOSS_COLOR, None)
    assert QColor(braking).red() > QColor(braking).green()


def test_tyres_are_painted_in_the_four_bands_of_the_grip_panel(scene):
    track, dock, bus, loader = scene
    deliver(bus, loader, [_with_car_data(make_lap(track))])
    _choose(dock, PAINT_TYRES)
    bands = [colour.name() for colour in TYRE_BAND_COLORS]
    assert _colour_at(dock, track, 200.0) == bands[0]
    assert _colour_at(dock, track, 100.0) == bands[1]
    assert _colour_at(dock, track, 300.0) == bands[2]
    assert _colour_at(dock, track, 500.0) == bands[3]
    legend = dock._legend
    assert legend.title() == tr("Tyres: the worst wheel")
    assert legend.names() == [
        tr("grip in hand"),
        tr("near the limit"),
        tr("past the limit"),
        tr("far past the limit"),
    ]
    assert legend.marks() == ("", "", "")
    # The same four colours as the live panel.
    panel = [
        tyre_risk._BAND_COLORS[band].name()
        for band in (
            tyre_risk._BAND_GOOD,
            tyre_risk._BAND_MARGINAL,
            tyre_risk._BAND_PAST,
            tyre_risk._BAND_SLIDING,
        )
    ]
    assert bands == panel


def _band(row: dict, speed_ms: float) -> float:
    """The band of one wheel by what it does, as the live capture tells it."""
    grip = tyre_state.grip_in_hand(row)
    if grip is None:
        return math.nan
    if any(tyre_state.events_of(row, speed_ms)):
        peaks = tyre_state.slip_in_peaks(row["slip_ratio"], row["tan_slip"])
        return TYRE_FAR if peaks >= tyre_state.FAR_PAST_PEAK else TYRE_PAST
    near = grip <= 1.0 - tyre_state.NEAR_LIMIT_SLIP_FRACTION
    return TYRE_NEAR if near else TYRE_GOOD


def test_the_bands_of_the_map_follow_what_each_wheel_does():
    """One wheel, a thousand states: the map says of each what the live capture would."""
    rng = np.random.default_rng(11)
    n = 1000
    import pandas as pd

    rows = {
        "slip_fraction": rng.uniform(0.0, 1.0, n).round(2),
        "slip_ratio": rng.normal(0.0, 0.15, n),
        "tan_slip_angle": rng.normal(0.0, 0.2, n),
        "vertical_load_n": rng.uniform(0.0, 4000.0, n),
        "touching": (rng.uniform(size=n) > 0.1).astype(float),
    }
    speed = rng.uniform(0.0, 40.0, n)
    frame = pd.DataFrame({f"wheel_FL_{name}": values for name, values in rows.items()})
    frame["speed_ms"] = speed
    frame["time_ms"] = 10.0 * np.arange(n)
    from lfs_telemetry.telemetry.car_calibration import CarSpec

    band = worst_tyre_band(LapTelemetry(raw=frame, car=CarSpec()).enriched)
    assert band is not None
    seen = set()
    for i in range(n):
        row = {
            "slip_frac": rows["slip_fraction"][i],
            "slip_ratio": rows["slip_ratio"][i],
            "tan_slip": rows["tan_slip_angle"][i],
            "load_n": rows["vertical_load_n"][i],
            "touching": bool(rows["touching"][i]),
        }
        expected = _band(row, float(speed[i]))
        seen.add(expected)
        assert band[i] == expected or (math.isnan(band[i]) and math.isnan(expected)), (i, row)
    assert {TYRE_GOOD, TYRE_NEAR, TYRE_PAST, TYRE_FAR} <= seen


# ---------------------------------------------------------------------------
# Cost, and where the legend goes
# ---------------------------------------------------------------------------


def test_painted_line_is_rebuilt_only_when_what_it_shows_changes(scene, qapp):
    track, dock, bus, loader = scene
    one = make_lap(track, "one.csv", speed_ms=40.0)
    two = make_lap(track, "two.csv", speed_ms=36.0)
    deliver(bus, loader, [one, two])
    assert dock.stats["paint"] == 1
    created = dock.stats["items_created"]
    for position in np.linspace(0.0, LAP, 200):
        bus.cursor_moved.emit(float(position))
    for lap in (one, two):
        loader.lap_loaded.emit(lap.source_path, lap)  # every tab asks for the laps
    dock.layer_action("corners").setChecked(False)
    dock._plot.getViewBox().setRange(xRange=(0.0, 50.0), yRange=(0.0, 50.0), padding=0)
    qapp.processEvents()
    assert dock.stats["paint"] == 1 and dock.stats["items_created"] == created
    _choose(dock, PAINT_SPEED)
    _choose(dock, PAINT_DELTA)
    assert dock.stats["paint"] == 3
    assert dock.stats["items_created"] == created, "the paths of the colours are reused"


def test_legend_and_scale_bar_are_put_where_no_line_runs(scene, qapp):
    track, dock, bus, loader = scene
    # Wide enough for a corner to be free whatever font the legend is written in.
    dock.resize(1800, 700)
    one = _with_car_data(make_lap(track, "one.csv", speed_ms=40.0))
    two = _with_car_data(make_lap(track, "two.csv", speed_ms=36.0))
    deliver(bus, loader, [one, two])
    qapp.processEvents()
    view_box = dock._plot.getViewBox()

    def crossed(panel) -> int:
        spot = QRectF(panel.pos(), panel.panel_size())
        x, y = dock._lines[one.source_path].getData()
        points = [view_box.mapFromView(QPointF(px, py)) for px, py in zip(x, y, strict=True)]
        return sum(spot.contains(point) for point in points)

    panel = dock._scale_bar
    assert panel.isVisible() and crossed(panel) == 0
    inside = QRectF(0.0, 0.0, view_box.width(), view_box.height())
    assert inside.contains(QRectF(panel.pos(), panel.panel_size()))
    assert dock._legend.isVisible()
    assert dock._legend.geometry().top() > dock._plot.geometry().bottom()
    wide = 200.0 * view_box.width() / view_box.height()
    view_box.setRange(xRange=(-75.0, -75.0 + wide), yRange=(-120.0, 80.0), padding=0)
    qapp.processEvents()
    assert dock._legend.geometry().top() > dock._plot.geometry().bottom()
    for mode in (PAINT_SPEED, PAINT_TYRES, PAINT_DELTA):
        dock.resize(325, 360)
        _choose(dock, mode)
        qapp.processEvents()
        assert dock._legend.isVisible()
        assert dock._legend.geometry().top() > dock._plot.geometry().bottom()
