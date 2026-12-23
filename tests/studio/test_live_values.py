"""The overlay and the race dashboard show the same, correct values (ERR-22).

Both read the same snapshot. They used to disagree with each other and
with the game: the dashboard showed the raw OutGauge gear, the header
counted completed laps while the car's own row showed the lap in
progress, an unknown position was "P0", the session chip compared an
integer with ``True`` and never appeared, the tyre panel used thresholds
no tyre can reach, the radar's side bars followed the colour setting and
the G-meter dot could leave its dial.

Every case below uses rows of a real capture (see ``_live_fixtures``).
"""

from __future__ import annotations

import math
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import _format as fmt
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets import race_dashboard_dock as dash_mod
from lfs_telemetry.studio.widgets.live_data_source import (
    LiveDataSource,
    snapshot_car_count,
    snapshot_observed_lap,
)
from lfs_telemetry.studio.widgets.live_modules import diagnostics, radar, tyre_risk
from lfs_telemetry.studio.widgets.live_modules._base import level_color
from lfs_telemetry.studio.widgets.live_modules.session import build_session_view
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from lfs_telemetry.telemetry import tyre_state
from lfs_telemetry.telemetry.constants import GRAVITY
from tests.studio._live_fixtures import TYRE_ROWS, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def source(qapp):
    return LiveDataSource()


@pytest.fixture()
def dashboard(qapp):
    dock = show(RaceDashboardDock(CaptureRunner(), SignalBus()))
    try:
        yield dock
    finally:
        dock.shutdown()
        dispose(dock)


def _show(dock: RaceDashboardDock, snap: dict) -> None:
    dock._source.feed(snap)


def _tile(tile) -> str:
    return tile._value.text()


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "label"),
    [
        (0, "R"),  # OutGauge: 0 is reverse...
        (1, "N"),  # ...1 is neutral...
        (2, "1"),  # ...and 2 is first gear (the real snapshot, 27 km/h)
        (3, "2"),
        (7, "6"),
        (None, fmt.NO_VALUE),
        (-1, fmt.NO_VALUE),
    ],
)
def test_format_gear_reads_the_outgauge_byte(raw, label):
    assert fmt.format_gear(raw) == label


@pytest.mark.parametrize(
    ("position", "total", "text"),
    [
        (11, 11, "P11/11"),  # the real snapshot
        (1, 11, "P1/11"),
        (3, 0, "P3"),
        (3, None, "P3"),
        (0, 12, fmt.NO_VALUE),  # LFS: position not known yet
        (None, 12, fmt.NO_VALUE),
    ],
)
def test_format_position_never_shows_p0(position, total, text):
    assert fmt.format_position(position, total) == text


@pytest.mark.parametrize(
    ("lap", "text"),
    [(3, "3"), (12, "12"), (0, fmt.NO_VALUE), (None, fmt.NO_VALUE)],
)
def test_format_lap_number(lap, text):
    assert fmt.format_lap_number(lap) == text


@pytest.mark.parametrize(
    ("pct", "laps", "pct_level", "laps_level"),
    [
        (47.29, 38.3, fmt.LEVEL_OK, fmt.LEVEL_OK),  # the real snapshot
        (10.0, 1.5, fmt.LEVEL_LOW, fmt.LEVEL_LOW),
        (3.0, 0.4, fmt.LEVEL_CRITICAL, fmt.LEVEL_CRITICAL),
        (None, None, None, None),
    ],
)
def test_fuel_levels(pct, laps, pct_level, laps_level):
    assert fmt.fuel_pct_level(pct) == pct_level
    assert fmt.fuel_laps_level(laps) == laps_level


@pytest.mark.parametrize(
    ("laps", "margin", "level", "text"),
    [
        # A race of three laps with fuel for them: 1.5 laps left was a warning.
        (1.5, 0.5, fmt.LEVEL_OK, "+0.5"),
        (1.5, 0.2, fmt.LEVEL_LOW, "+0.2"),
        (1.5, -0.02, fmt.LEVEL_CRITICAL, "−0.02"),
        (1.5, 0.01, fmt.LEVEL_LOW, "+0.01"),
        (38.3, -1.7, fmt.LEVEL_CRITICAL, "\u22121.7"),  # a full tank that does not reach the flag
        (1.5, None, fmt.LEVEL_LOW, ""),  # no race distance: by the laps left, as before
        (None, 2.0, None, "+2.0"),
    ],
)
def test_the_fuel_warning_of_a_race_goes_by_the_margin_at_the_flag(laps, margin, level, text):
    assert fmt.fuel_laps_level(laps, margin) == level
    assert fmt.format_fuel_margin(margin) == text


def test_the_fuel_window_and_the_dashboard_show_the_margin(source, dashboard):
    laps = show(lm.FuelLapsRemainingWindow(source))
    try:
        snap = real_snapshot(fuel_laps_remaining=2.9, fuel_margin_laps=-0.4)
        source.feed(snap)
        _show(dashboard, snap)
        text, rgba, note = laps._build_view()
        assert (text, note) == ("2.9", "\u22120.4")
        assert rgba == level_color(fmt.LEVEL_CRITICAL).rgba()
        assert _tile(dashboard._w_fuel_laps) == "2.9 (\u22120.4)"

        for condition in ({"laps_down": 1}, {"finished": True}, {"in_pit": True}):
            stale = real_snapshot(fuel_laps_remaining=2.9, fuel_margin_laps=-0.4)
            next(r for r in stale["standings"] if r["view"]).update(condition)
            source.feed(stale)
            _show(dashboard, stale)
            assert laps._build_view()[2] == ""
            assert _tile(dashboard._w_fuel_laps) == "2.9"

        source.feed(real_snapshot())  # no race distance: no note
        assert laps._build_view()[2] == ""
    finally:
        dispose(laps)


# ---------------------------------------------------------------------------
# One function per quantity: the digits a driver reads
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ms", "text", "gain"),
    [
        (-350, "\u22120.350", True),
        (-1, "\u22120.001", True),
        (1200, "+1.200", False),
        (2749, "+2.749", False),
        (12_400, "+12.400", False),
        (0, "+0.000", None),
        (-40, "\u22120.040", True),
        (24, "+0.024", False),
        (None, fmt.NO_VALUE, None),
    ],
)
def test_delta_preserves_milliseconds_and_always_has_a_sign(ms, text, gain):
    assert fmt.format_delta_ms(ms) == text
    assert fmt.delta_gain(ms) is gain


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(0.4, "0.4"), (6.46, "6.5"), (9.94, "9.9"), (9.96, "10"), (62.3, "62"), (None, fmt.NO_VALUE)],
)
def test_gap_has_one_decimal_under_ten_seconds(seconds, text):
    assert fmt.format_gap_seconds(seconds) == text


@pytest.mark.parametrize(
    ("metres", "text"),
    [(11.2, "11 m"), (49.24, "49 m"), (328.0, "328 m"), (999.6, "1.0 km"), (2900.0, "2.9 km")],
)
def test_gap_in_metres_has_no_decimals(metres, text):
    assert fmt.format_gap_meters(metres) == text
    assert fmt.format_gap_meters(None) == fmt.NO_VALUE


@pytest.mark.parametrize(
    ("pct", "text"),
    [(47.29, "47"), (31.4, "31"), (100.0, "100"), (9.96, "10"), (9.94, "9.9"), (3.6, "3.6")],
)
def test_fuel_percentage_gains_a_decimal_below_ten(pct, text):
    assert fmt.format_fuel_pct(pct) == text


def test_the_other_live_quantities():
    assert fmt.format_speed_kmh(182.6) == "183"
    assert fmt.format_speed_kmh(0.0) == "0"
    assert fmt.format_speed_delta_kmh(3.2) == "+3"
    assert fmt.format_speed_delta_kmh(-6.5) in ("\u22126", "\u22127")
    assert fmt.format_speed_delta_kmh(-0.3) == "+0"
    assert fmt.format_speed_delta_kmh(6.34, 1) == "+6.3"  # the pit limiter
    assert fmt.format_rpm(6931.0) == "6900"
    assert fmt.format_rpm(4129.0) == "4100"
    assert fmt.format_g(0.88) == "0.9"
    assert fmt.format_fuel_laps(1.44) == "1.4"
    assert fmt.format_fuel_margin(4.0) == "+4.0"
    for missing in (None, "x", float("nan"), True):
        assert fmt.format_rpm(missing) == fmt.format_g(missing) == fmt.NO_VALUE
        assert fmt.format_speed_delta_kmh(missing) == fmt.NO_VALUE


def test_units_are_written_one_way():
    assert fmt.with_unit("183", "km/h") == "183 km/h"
    assert fmt.with_unit("0.4", "s") == "0.4 s"
    assert fmt.with_unit("47", "%") == "47%"
    assert fmt.with_unit(fmt.NO_VALUE, "km/h") == fmt.NO_VALUE, "dashes have no unit"


# ---------------------------------------------------------------------------
# Gear, lap and position: the overlay and the dashboard agree
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("raw", [0, 1, 2, 5, None])
def test_gear_is_the_same_in_the_overlay_and_in_the_dashboard(source, dashboard, raw):
    snap = real_snapshot(view_gear=raw)
    win = show(lm.GearWindow(source))
    try:
        source.feed(snap)
        _show(dashboard, snap)
        assert _tile(dashboard._w_gear) == fmt.format_gear(raw)
        if raw is not None:
            assert win._build_view() == fmt.format_gear(raw)
    finally:
        dispose(win)


def test_dashboard_shows_reverse_and_neutral(dashboard):
    """It used to show "N" in reverse and "1" in neutral."""
    _show(dashboard, real_snapshot(view_gear=0))
    assert _tile(dashboard._w_gear) == "R"
    _show(dashboard, real_snapshot(view_gear=1))
    assert _tile(dashboard._w_gear) == "N"


def test_header_lap_is_the_lap_of_the_cars_own_row(dashboard):
    """Real snapshot: two laps completed (``view_lap`` 2), third in progress."""
    snap = real_snapshot()
    own = next(r for r in snap["standings"] if r["view"])
    assert (snap["view_lap"], own["lap"]) == (2, 3)

    view = build_session_view(snap)
    own_row = next(r for r in view.rows if r.is_view)
    assert view.lap == "3"
    assert own_row.lap == "3"

    _show(dashboard, snap)
    assert _tile(dashboard._w_lap) == "3"
    assert snapshot_observed_lap(snap) == 3


def test_lap_of_a_capture_started_mid_race(dashboard):
    """``view_lap`` restarts at 0 when InSim connects; the row keeps the race lap."""
    snap = real_snapshot(view_lap=0)
    for row in snap["standings"]:
        row["lap"] = 12
    assert build_session_view(snap).lap == "12"
    _show(dashboard, snap)
    assert _tile(dashboard._w_lap) == "12"


def test_lap_is_a_dash_without_a_classification(dashboard):
    snap = real_snapshot(standings=[], view_lap=2)
    assert build_session_view(snap).lap == fmt.NO_VALUE
    _show(dashboard, snap)
    assert _tile(dashboard._w_lap) == fmt.NO_VALUE


@pytest.mark.parametrize(
    ("position", "text"),
    [(11, "P11/11"), (1, "P1/11"), (0, fmt.NO_VALUE), (None, fmt.NO_VALUE)],
)
def test_position_is_the_same_in_the_overlay_and_in_the_dashboard(dashboard, position, text):
    snap = real_snapshot(view_position=position)
    assert snapshot_car_count(snap) == 11
    assert build_session_view(snap).position == text
    _show(dashboard, snap)
    assert _tile(dashboard._w_position) == text
    assert "P0" not in _tile(dashboard._w_position)


def test_unknown_position_in_a_leaderboard_row_is_a_dash():
    snap = real_snapshot()
    snap["standings"][3]["pos"] = 0
    view = build_session_view(snap)
    assert view.rows[3].pos == fmt.NO_VALUE
    assert view.rows[0].pos == "1"
    assert (view.rows[-1].pos, view.rows[-1].is_view) == ("11", True)


def test_times_and_fuel_read_the_same_in_both(source, dashboard):
    snap = real_snapshot()
    view = build_session_view(snap)
    _show(dashboard, snap)
    assert _tile(dashboard._w_current) == view.current == "0:23.298"
    assert _tile(dashboard._w_last) == view.last == "1:46.582"
    assert _tile(dashboard._w_best) == view.best == "1:46.582"
    assert _tile(dashboard._w_delta) == view.delta == "+2.749"

    fuel = show(lm.FuelPctWindow(source))
    laps = show(lm.FuelLapsRemainingWindow(source))
    speed = show(lm.SpeedWindow(source))
    gap = show(lm.GapAheadWindow(source))
    behind = show(lm.GapBehindWindow(source))
    try:
        source.feed(snap)
        gap_behind_text = behind._build_view()[1]  # nobody behind the last car
        assert _tile(dashboard._w_fuel_pct) == f"{fuel._value_text()}%" == "47%"
        assert _tile(dashboard._w_fuel_laps) == laps._value_text() == "38.3"
        assert _tile(dashboard._w_speed) == f"{speed._value_text()} km/h" == "27 km/h"
        header, seconds, metres, has_car = gap._build_view()
        assert (header, seconds, metres, has_car) == (f"{tr('AHEAD')}  P10", "6.5", "49 m", True)
        assert _tile(dashboard._w_gap_ahead) == f"{seconds} s \u00b7 {metres}"
        assert view.ahead == f"{seconds} s"
        assert _tile(dashboard._w_gap_behind) == view.behind == gap_behind_text == fmt.NO_VALUE
    finally:
        dispose(fuel, laps, speed, gap, behind)


@pytest.mark.parametrize(
    ("pct", "level"),
    [(47.29, fmt.LEVEL_OK), (10.0, fmt.LEVEL_LOW), (3.0, fmt.LEVEL_CRITICAL)],
)
def test_fuel_warning_starts_at_the_same_value_in_both(source, dashboard, pct, level):
    """The overlay warned below 15 % and 5 %, the dashboard below 20 % and 8 %."""
    snap = real_snapshot(view_fuel_pct=pct)
    win = show(lm.FuelPctWindow(source))
    try:
        source.feed(snap)
        _show(dashboard, snap)
        assert win._value_color() == level_color(level)
        assert dash_mod._level_colour(level) in dashboard._w_fuel_pct._value.styleSheet()
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# Session chip
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("race_in_progress", "mode", "colour"),
    [
        (1, "race", dash_mod._GOOD),
        (2, "qualifying", dash_mod._WARN),
        (0, "practice", None),
    ],
)
def test_session_chip_follows_the_session(dashboard, race_in_progress, mode, colour):
    """``race_in_progress`` is 0, 1 or 2: ``is True`` never matched, no chip."""
    _show(dashboard, real_snapshot(race_in_progress=race_in_progress, session_mode=mode))
    text = dashboard._context.text()
    assert tr(mode) in text
    if colour is None:
        assert "<span" not in text
    else:
        assert f"<span style='color:{colour}'>{tr(mode)}</span>" in text


# ---------------------------------------------------------------------------
# Tyre grip: the state of each tyre, from real rows
# ---------------------------------------------------------------------------

_AIRBORNE, _GOOD, _MARGINAL, _PAST, _SLIDING = (
    tyre_risk._BAND_AIRBORNE,
    tyre_risk._BAND_GOOD,
    tyre_risk._BAND_MARGINAL,
    tyre_risk._BAND_PAST,
    tyre_risk._BAND_SLIDING,
)
# Speed of the car when each row of TYRE_ROWS was taken, km/h.
_SPEED_KMH = {
    "straight": 126.0,
    "coasting": 129.0,
    "threshold_braking": 139.0,
    "locked": 111.0,
    "understeer": 82.0,
    "wheelspin": 11.0,
    "at_the_limit": 75.0,
    "rear_cornering": 75.0,
    "airborne": 111.0,
}


def _state(name: str) -> tyre_state.TyreState:
    return tyre_state.state_of(TYRE_ROWS[name], _SPEED_KMH[name] / 3.6)


@pytest.mark.parametrize(
    ("state", "band", "lights"),
    [
        ("coasting", _GOOD, ""),
        ("straight", _GOOD, ""),
        ("rear_cornering", _GOOD, ""),
        # Braking at 98 % of the grip and a corner exit at the peak: near
        # the limit, where a fast lap is driven. Yellow, and no light.
        ("threshold_braking", _MARGINAL, ""),
        ("at_the_limit", _MARGINAL, ""),
        ("locked", _SLIDING, "lock"),
        # Full throttle with the front washing out: both at once.
        ("understeer", _SLIDING, "spin slide"),
        ("wheelspin", _SLIDING, "spin"),
        ("airborne", _AIRBORNE, ""),
    ],
)
def test_state_and_band_of_real_tyre_rows(state, band, lights):
    tyre = _state(state)
    lit = " ".join(
        name
        for name, on in zip(tyre_risk.LIGHTS, (tyre.lock, tyre.spin, tyre.slide), strict=True)
        if on
    )
    assert lit == lights
    assert tyre_risk.band_of(tyre) == band


@pytest.mark.parametrize(
    ("what", "changes", "band", "lights"),
    [
        # Past the limit, not far past it: orange. A driver who eases off
        # from the red sees this before the yellow.
        ("a slide at 15 degrees", {"slip_ratio": 0.0, "tan_slip": 0.268}, _PAST, "slide"),
        ("12 % of wheelspin", {"slip_ratio": 0.12, "tan_slip": 0.0}, _PAST, "spin"),
        ("braking at 15 % of slip", {"slip_ratio": -0.15, "tan_slip": 0.0}, _PAST, "lock"),
        # Far past it: red.
        ("a slide at 25 degrees", {"slip_ratio": 0.0, "tan_slip": 0.466}, _SLIDING, "slide"),
        ("25 % of wheelspin", {"slip_ratio": 0.25, "tan_slip": 0.0}, _SLIDING, "spin"),
    ],
)
def test_past_the_limit_is_orange_and_far_past_it_red(what, changes, band, lights):
    row = dict(TYRE_ROWS["at_the_limit"], **changes)  # the whole patch slides
    tyre = tyre_state.state_of(row, 75.0 / 3.6)
    lit = " ".join(
        name
        for name, on in zip(tyre_risk.LIGHTS, (tyre.lock, tyre.spin, tyre.slide), strict=True)
        if on
    )
    assert (tyre_risk.band_of(tyre), lit) == (band, lights), what


def test_grip_in_hand_orders_the_real_rows():
    reserve = {name: _state(name).reserve for name in TYRE_ROWS}
    assert reserve["airborne"] == 1.0
    assert (
        reserve["coasting"]
        > reserve["straight"]
        > reserve["rear_cornering"]
        > reserve["threshold_braking"]
        > reserve["locked"]
    )
    assert reserve["locked"] == reserve["understeer"] == reserve["at_the_limit"] == 0.0


def test_a_slow_wheel_that_stops_with_the_car_is_no_lock_up():
    """The last metre of every stop would light the lock-up light."""
    row = dict(TYRE_ROWS["locked"])
    assert tyre_state.state_of(row, 111.0 / 3.6).lock
    assert not tyre_state.state_of(row, 15.0 / 3.6).lock


def _tyres(state: str, **changes) -> list[dict]:
    return [dict(TYRE_ROWS[state], corner=c, **changes) for c in ("RL", "RR", "FL", "FR")]


def test_grip_panel_shows_the_measured_grip_from_the_first_frame(source):
    win = show(lm.TyreRiskWindow(source))
    try:
        source.feed(real_snapshot())
        wheels = win._build_view()
        assert [w[1] for w in wheels] == [90, 90, 99, 97], "rolling at 27 km/h: grip in hand"
        assert {w[2] for w in wheels} == {_GOOD}

        # The fronts wash out: grip falls while the tyres are loaded.
        for _ in range(4):
            source.feed(real_snapshot(tyres=_tyres("understeer"), view_speed_kmh=82.0))
        wheels = win._build_view()
        assert all(w[1] < 10 for w in wheels), "the whole patch slides: almost no grip in hand"
        assert {w[2] for w in wheels} == {_PAST}, "the smoothed number is still above zero"
        assert {w[3] for w in wheels} == {(False, True, True)}, "spinning and sliding, not locked"
    finally:
        dispose(win)


def test_a_light_stays_on_long_enough_to_be_read_while_the_colour_follows_the_number(source):
    win = show(lm.TyreRiskWindow(source))
    try:
        source.feed(real_snapshot(tyres=_tyres("locked"), view_speed_kmh=111.0))
        wheels = win._build_view()
        assert {w[3] for w in wheels} == {(True, False, False)}
        assert {w[2] for w in wheels} == {_SLIDING}

        # The wheels turn again. The reserve rises while the light stays on.
        for tick in range(1, tyre_risk.LIGHT_HOLD_TICKS):
            source.feed(real_snapshot(tyres=_tyres("coasting"), view_speed_kmh=111.0))
            wheels = win._build_view()
            assert {w[3] for w in wheels} == {(True, False, False)}, tick
            assert {w[2] for w in wheels} <= {_MARGINAL, _GOOD}, tick
        source.feed(real_snapshot(tyres=_tyres("coasting"), view_speed_kmh=111.0))
        wheels = win._build_view()
        assert {w[3] for w in wheels} == {(False, False, False)}
        assert {w[2] for w in wheels} == {_GOOD}
    finally:
        dispose(win)


def test_what_happened_between_two_snapshots_reaches_the_panel(source):
    """A lock-up of 30 ms falls between two snapshots: the capture reports it."""
    win = show(lm.TyreRiskWindow(source))
    try:
        rolling_now = _tyres("coasting", lock=True, slip_frac_peak=1.0, slip_excess=12.9)
        source.feed(real_snapshot(tyres=rolling_now, view_speed_kmh=129.0))
        wheels = win._build_view()
        assert {w[3] for w in wheels} == {(True, False, False)}
        assert {w[2] for w in wheels} == {_SLIDING}
        assert all(w[1] <= 50 for w in wheels), "the number shows the worst of the interval"

        # A milder event lights a different lamp. Zero stays red in either case.
        mild = _tyres("coasting", spin=True, slip_frac_peak=1.0, slip_excess=1.8)
        source.feed(real_snapshot(tyres=mild, view_speed_kmh=129.0))
        wheels = win._build_view()
        assert {w[1:3] for w in wheels} == {(0, _SLIDING)}
        assert {w[3] for w in wheels} == {(True, True, False)}, "the first light is still on"
    finally:
        dispose(win)


def test_grip_colour_follows_the_rounded_number_even_without_an_event(source):
    win = show(lm.TyreRiskWindow(source))
    try:
        for raw, expected, band in (
            (100.0, 100, _GOOD),
            (30.6, 31, _GOOD),
            (30.4, 30, _MARGINAL),
            (29.8, 30, _MARGINAL),
            (15.6, 16, _MARGINAL),
            (15.4, 15, _PAST),
            (0.6, 1, _PAST),
            (0.4, 0, _SLIDING),
            (0.0, 0, _SLIDING),
        ):
            source.feed(real_snapshot(tyres=[]))
            slip = 1 - raw / 100
            rows = _tyres("coasting", slip_frac=slip, slip_frac_peak=slip)
            source.feed(real_snapshot(tyres=rows))
            assert {w[1:] for w in win._build_view()} == {
                (expected, band, (False, False, False))
            }, raw
    finally:
        dispose(win)


def test_grip_lights_can_change_without_recolouring_a_percentage(source):
    win = show(lm.TyreRiskWindow(source))
    try:
        source.feed(real_snapshot(tyres=_tyres("coasting", slip_frac=0.4, slip_frac_peak=0.4)))
        for pct, band in ((30, _MARGINAL), (15, _PAST)):
            source.feed(real_snapshot(tyres=_tyres("locked"), view_speed_kmh=111.0))
            assert {w[1:] for w in win._build_view()} == {(pct, band, (True, False, False))}
        for tick in range(1, tyre_risk.LIGHT_HOLD_TICKS + 1):
            source.feed(
                real_snapshot(tyres=_tyres("coasting", slip_frac=0.85, slip_frac_peak=0.85))
            )
            held = tick < tyre_risk.LIGHT_HOLD_TICKS
            assert {w[1:] for w in win._build_view()} == {(15, _PAST, (held, False, False))}
    finally:
        dispose(win)


def test_grip_paints_the_legend_colours_and_a_grey_dash_for_missing_data(source, monkeypatch):
    from lfs_telemetry.studio import theme

    scale = [
        ("31–100 %", theme.OVERLAY_GOOD),
        ("16–30 %", theme.OVERLAY_CAUTION),
        ("1–15 %", theme.OVERLAY_PAST),
        ("0 %", theme.OVERLAY_BAD),
        (fmt.NO_VALUE, theme.OVERLAY_ABSENT),
    ]
    assert tyre_risk.grip_scale() == scale
    win = show(lm.TyreRiskWindow(source))
    drawn = {}
    draw = win._draw_text

    def observe(p, rect, flags, text, font, colour):
        drawn[text] = colour
        draw(p, rect, flags, text, font, colour)

    monkeypatch.setattr(win, "_draw_text", observe)
    try:
        rows = [
            dict(TYRE_ROWS["coasting"], corner=c, slip_frac=f, slip_frac_peak=f)
            for c, f in (("FL", 0.69), ("FR", 0.70), ("RL", 0.85), ("RR", 1.0))
        ]
        source.feed(real_snapshot(tyres=rows))
        win.render_to_image()
        for text, (_, color) in zip(("31%", "30%", "15%", "0%"), scale[:4], strict=True):
            assert drawn[text] == color
        source.feed(real_snapshot(tyres=rows[:-1]))
        win.render_to_image()
        assert drawn[fmt.NO_VALUE] == theme.OVERLAY_ABSENT
    finally:
        dispose(win)


@pytest.mark.parametrize(
    "missing",
    [None, {"touching": False}, {"load_n": 5}, {"slip_frac": None}, {"slip_frac": math.nan}],
)
def test_only_the_unloaded_or_missing_wheel_restarts_its_grip_average(source, missing):
    win = show(lm.TyreRiskWindow(source))
    try:
        source.feed(real_snapshot(tyres=_tyres("coasting", slip_frac=0.2, slip_frac_peak=0.2)))
        rows = _tyres("coasting", slip_frac=0.4, slip_frac_peak=0.4)
        if missing is None:
            rows = [row for row in rows if row["corner"] != "FL"]
        else:
            next(row for row in rows if row["corner"] == "FL").update(missing)
        source.feed(real_snapshot(tyres=rows))
        front_left, *others = win._build_view()
        assert front_left[:3] == ("FL", None, _AIRBORNE)
        assert {w[1] for w in others} == {70}

        source.feed(real_snapshot(tyres=_tyres("coasting", slip_frac=0.8, slip_frac_peak=0.8)))
        front_left, *others = win._build_view()
        assert front_left[:3] == ("FL", 20, _MARGINAL)
        assert {w[1] for w in others} == {45}
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# Radar: side warnings
# ---------------------------------------------------------------------------


def _car(x: float, y: float, **extra) -> dict:
    return {"plid": 9, "x": x, "y": y, "d": math.hypot(x, y), "view": False, **extra}


@pytest.mark.parametrize(
    ("cars", "expected"),
    [
        ([_car(2.0, 0.5)], (False, True)),  # door to door on the right
        ([_car(-2.2, -3.0)], (True, False)),  # overlapping, half a length back, on the left
        ([_car(-2.0, 1.0), _car(2.5, -2.0)], (True, True)),  # three wide
        ([_car(0.4, 4.8)], (False, False)),  # nose to tail: the car in front
        ([_car(0.4, 3.0)], (False, False)),  # same line, touching distance
        ([_car(3.0, 9.0)], (False, False)),  # a car length clear ahead
        ([_car(10.0, 0.0)], (False, False)),  # two lanes away
        ([_car(40.58, 46.18)], (False, False)),  # nearest car of the real snapshot
        ([dict(_car(0.0, 0.0), view=True)], (False, False)),  # the observed car itself
    ],
)
def test_side_warnings(cars, expected):
    assert radar.side_warnings(cars) == expected


def test_real_snapshot_has_nobody_alongside():
    assert radar.side_warnings(real_snapshot()["cars"]) == (False, False)


@pytest.mark.parametrize("yellow_m", [1.0, 5.0, 10.0, 60.0])
def test_side_warning_does_not_follow_the_colour_threshold(source, yellow_m):
    """With "Yellow" at 10 m a car 10 m to the side used to light the bar."""
    win = show(lm.RadarWindow(source, yellow_m=yellow_m))
    try:
        source.feed(real_snapshot(cars=[_car(10.0, 0.0)]))
        assert win._build_view()[1:3] == (False, False)
        source.feed(real_snapshot(cars=[_car(2.0, 0.5)]))
        assert win._build_view()[1:3] == (False, True)
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# G-meter: the dot stays on the dial
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("x", "y"),
    [(1.0, 0.8), (-3.0, 0.1), (0.0, -2.5), (0.7, 0.7), (0.2, -0.3), (0.0, 0.0)],
)
def test_clip_to_circle_keeps_the_direction(x, y):
    cx, cy = diagnostics.clip_to_circle(x, y, 1.0)
    assert math.hypot(cx, cy) <= 1.0 + 1e-12
    assert math.isclose(math.atan2(cy, cx), math.atan2(y, x), abs_tol=1e-12)
    if math.hypot(x, y) <= 1.0:
        assert (cx, cy) == (x, y)


def test_g_dot_cannot_leave_the_dial(source):
    """1 g lateral with 0.8 g longitudinal on a 1 g dial sat on the square's corner."""
    win = show(lm.GMeterWindow(source, full_scale_g=1.0))
    try:
        source.feed(
            real_snapshot(view_accel_lat_ms2=1.0 * GRAVITY, view_accel_lon_ms2=0.8 * GRAVITY)
        )
        # The dot is given in hundredths of the dial radius.
        x, y, readout, _level = win._build_view()
        assert math.hypot(x, y) <= 1.0 + 5e-3
        assert math.isclose(y / x, 0.8, rel_tol=1e-2), "still along the direction of the load"
        assert readout == "1.3"

        # Inside the dial nothing is moved: the real snapshot, 0.08 g.
        source.feed(real_snapshot())
        x, y, readout, _level = win._build_view()
        assert math.isclose(x, -0.196 / GRAVITY, abs_tol=5e-3)
        assert math.isclose(y, 0.799 / GRAVITY, abs_tol=5e-3)
        assert readout == "0.1"
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# Radar: cars at the size of a car, a dial that closes in, bars with two levels
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("cars", "expected"),
    [
        ([_car(2.0, 0.5)], ((radar.SIDE_CLEAR, 0.0), (radar.SIDE_ALONGSIDE, 0.5))),
        ([_car(-2.2, -3.0)], ((radar.SIDE_ALONGSIDE, -3.0), (radar.SIDE_CLEAR, 0.0))),
        # In the lane beside ours, a length and a half back: about to be alongside.
        ([_car(-2.2, -7.0)], ((radar.SIDE_CLOSING, -7.0), (radar.SIDE_CLEAR, 0.0))),
        # Two on one side: the one alongside decides, not the nearer-to-closing one.
        (
            [_car(2.0, 8.0), _car(2.5, -4.0)],
            ((radar.SIDE_CLEAR, 0.0), (radar.SIDE_ALONGSIDE, -4.0)),
        ),
        ([_car(2.0, 12.0)], ((radar.SIDE_CLEAR, 0.0), (radar.SIDE_CLEAR, 0.0))),  # too far yet
        ([_car(0.4, 3.0)], ((radar.SIDE_CLEAR, 0.0), (radar.SIDE_CLEAR, 0.0))),  # in our line
    ],
)
def test_side_states_tell_alongside_from_about_to_be(cars, expected):
    assert radar.side_states(cars) == expected
    # What was a warning before is still exactly the cars alongside.
    assert radar.side_warnings(cars) == tuple(s[0] == radar.SIDE_ALONGSIDE for s in expected)


def test_the_radar_draws_each_car_where_it_is_and_turned_as_it_points(source):
    win = show(lm.RadarWindow(source, radar_scale_m=24.0))
    try:
        source.feed(real_snapshot(cars=[_car(2.0, 14.0, h=-31.0), _car(-3.0, -20.0)]))
        cars, _left, _right, _ahead, _behind, _sides = win._build_view()
        assert [(round(x), round(y)) for x, y, *_rest in cars] == [(2, 14), (-3, -20)]
        assert [heading for *_rest, heading in cars] == [-30.0, 0.0], "to the nearest 3 degrees"
        # To scale: 4.2 m of car on a dial whose radius is the range.
        scale_px = (win.width() / 2.0 - win._px(10.0) - win._px(8.0)) / win.range_m()
        width, length = win._car_size(scale_px)
        assert length == pytest.approx(radar.CAR_LENGTH_M * scale_px)
        assert length > 2.0 * width, "a car, not a dot"
    finally:
        dispose(win)


def test_the_dial_closes_in_on_the_nearest_car_and_does_not_flip_at_the_edge(source):
    win = show(lm.RadarWindow(source, radar_scale_m=30.0))
    try:

        def range_with(distance: float | None) -> float:
            cars = [] if distance is None else [_car(0.5, distance)]
            source.feed(real_snapshot(cars=cars))
            return win.range_m()

        assert range_with(None) == 30.0
        assert range_with(25.0) == 30.0
        assert range_with(11.0) == 15.0, "a car within 12 m: half the range"
        assert range_with(7.0) == 10.0, "within 8 m: a third"
        assert range_with(9.4) == 10.0, "still inside the tight dial: it stays"
        assert range_with(9.8) == 15.0, "about to leave it: one step out"
        assert range_with(13.0) == 15.0, "between the two thresholds: no flipping"
        assert range_with(14.5) == 30.0
        assert range_with(None) == 30.0
        # A car beyond the tight dial is not drawn on it.
        source.feed(real_snapshot(cars=[_car(0.5, 6.0), _car(0.0, -13.0)]))
        assert win.range_m() == 10.0 and len(win._build_view()[0]) == 1
        # A small range is not divided into nothing.
        win.set_radar_scale(12.0)
        assert range_with(2.0) == 8.0
        win.set_radar_scale(5.0)
        assert range_with(2.0) == 5.0
    finally:
        dispose(win)


def test_a_raced_car_beyond_the_rim_is_an_arrow_with_its_distance(source):
    win = show(lm.RadarWindow(source, radar_scale_m=30.0))
    try:
        snap = real_snapshot(cars=[_car(0.5, 6.0, plid=77)])
        snap["traffic"].update(ahead_plid=5, ahead_gap_m=48.6, behind_plid=77, behind_gap_m=6.0)
        source.feed(snap)
        cars, _l, _r, rim_ahead, rim_behind, _sides = win._build_view()
        assert rim_ahead == 49.0, "the car ahead is out of range, whoever else is near"
        assert rim_behind is None, "the car behind is on the dial: no arrow for it"
        assert cars[0][3] != 0, "and it has the outline of a raced car"
    finally:
        dispose(win)


@pytest.mark.parametrize("scale", [0.65, 1.0, 2.0])
def test_grip_warning_lamps_are_independent_and_distinct(source, scale):
    win = show(lm.TyreRiskWindow(source))
    try:
        win.resize(round(280 * scale), round(180 * scale))
        rows = [
            dict(TYRE_ROWS["locked"], corner="FL"),
            dict(TYRE_ROWS["wheelspin"], corner="FR"),
            dict(TYRE_ROWS["at_the_limit"], corner="RL", slip_ratio=0.0, tan_slip=0.268),
            dict(TYRE_ROWS["understeer"], corner="RR"),
        ]
        source.feed(real_snapshot(tyres=rows, view_speed_kmh=111.0))
        view = win._build_view()
        assert [w[3] for w in view] == [
            (True, False, False),
            (False, True, False),
            (False, False, True),
            (False, True, True),
        ]
        image = win.render_to_image()
        colors = {color.rgb() for color in tyre_risk.LIGHT_COLORS}
        assert len(colors) == 3
        for index, (_, _, _, active) in enumerate(view):
            y, x = divmod(index, 2)
            cell = image.copy(
                x * image.width() // 2,
                y * image.height() // 2,
                image.width() // 2,
                image.height() // 2,
            )
            pixels = {cell.pixel(i, j) for i in range(cell.width()) for j in range(cell.height())}
            assert pixels & colors == {
                color.rgb() for color, on in zip(tyre_risk.LIGHT_COLORS, active, strict=True) if on
            }
            # Events belong on the outside, leaving both readouts in the middle.
            inner = cell.copy((1 - x) * cell.width() // 2, 0, cell.width() // 2, cell.height())
            assert not any(
                inner.pixel(i, j) in colors
                for i in range(inner.width())
                for j in range(inner.height())
            )
        source.feed(real_snapshot(tyres=[]))
        source.feed(real_snapshot(tyres=_tyres("coasting")))
        assert not any(any(w[3]) for w in win._build_view())
    finally:
        dispose(win)


def test_temperature_does_not_change_the_grip_display(source):
    win = show(lm.TyreRiskWindow(source))
    try:
        source.feed(real_snapshot(tyres=_tyres("coasting", temp_c=48)))
        before = win.render_to_image()
        source.feed(real_snapshot(tyres=_tyres("coasting", temp_c=106)))
        assert win.render_to_image() == before
    finally:
        dispose(win)
