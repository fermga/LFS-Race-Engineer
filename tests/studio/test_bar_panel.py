"""A bar card draws what its ``at_cursor`` option says (TABS-31).

The "snapshot" cards of the templates carry ``at_cursor: true`` and were
described as the values at the cursor, but the panel always drew lap
means and ignored the option and the declared unit.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import _ES, tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.workbook_tab import WorkbookTab, _BarPanel
from tests.studio._workbook_fixtures import (
    FakeLoader,
    all_cards,
    deliver_laps,
    dispose,
    forbid_modal_dialogs,
    make_lap,
)

WHEELS = ("FL", "FR", "RL", "RR")
TEMPS = [f"wheel_{corner}_air_temp_c" for corner in WHEELS]


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


def _lap(name: str, start: float, end: float, *, length_m: float = 3000.0):
    """601 samples over 60 s; every tyre warms linearly from ``start`` to ``end``.

    The wheels are 1 °C apart so that the four bars differ. A sample
    every 5 m and every 0.1 s: 750 m and 15 s are both sample 150.
    """
    ramp = np.linspace(start, end, 601)
    extra = {column: ramp + offset for offset, column in enumerate(TEMPS)}
    return make_lap(name, n=601, duration_s=60.0, length_m=length_m, columns=[], extra=extra)


@pytest.fixture
def studio(qapp, tmp_path, monkeypatch):
    """A visible workbook tab (Default template): ``(tab, bus, loader)``."""
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    bus = SignalBus()
    loader = FakeLoader()
    tab = WorkbookTab(loader, bus)
    tab.resize(1100, 800)
    tab.show()
    yield tab, bus, loader
    dispose(tab)


def _snapshot_card(tab):
    """The "Tyre temp snapshot" card of the Default template, on screen."""
    card = next(c for c in all_cards(tab) if c.component.type == "bar")
    assert card.component.options.get("at_cursor") is True
    assert card.component.channels == TEMPS
    page = next(i for i, (_s, cards) in tab._worksheet_widgets.items() if card in cards)
    tab._ws_tabs.setCurrentIndex(page)
    return card


def _heights(panel: _BarPanel) -> list[list[float]]:
    """The value each bar reaches, one list per lap."""
    return panel.bar_values()


def _assert_heights(panel: _BarPanel, expected: list[list[float]]) -> None:
    heights = _heights(panel)
    assert len(heights) == len(expected)
    for lap_heights, lap_expected in zip(heights, expected, strict=True):
        assert lap_heights == pytest.approx(lap_expected)


def _left_label(panel: _BarPanel) -> str:
    return panel._plot.getPlotItem().getAxis("left").labelText


# ---------------------------------------------------------------------------
# at_cursor: the value where the cursor is
# ---------------------------------------------------------------------------


def test_a_snapshot_card_follows_the_cursor(studio):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0), _lap("b.csv", 50.0, 90.0)])
    assert panel.follows_cursor()

    # No cursor yet: lap means, and the axis says so.
    assert panel.bar_cursor() is None
    _assert_heights(panel, [[55.0, 56.0, 57.0, 58.0], [70.0, 71.0, 72.0, 73.0]])
    assert _left_label(panel) == panel.axis_label() == tr("lap mean") + " [°C]"

    bus.cursor_moved.emit(750.0)  # a quarter of the lap

    assert panel.bar_cursor() == (750.0, "distance")
    _assert_heights(panel, [[47.5, 48.5, 49.5, 50.5], [60.0, 61.0, 62.0, 63.0]])
    assert _left_label(panel) == tr("value at {where}").format(where="750 m") + " [°C]"

    bus.cursor_moved.emit(2250.0)
    assert _heights(panel)[0] == pytest.approx([62.5, 63.5, 64.5, 65.5])

    # The cursor leaving the graphs does not empty the snapshot.
    bus.cursor_left.emit()
    assert panel.bar_cursor() == (2250.0, "distance")
    assert _heights(panel)[0] == pytest.approx([62.5, 63.5, 64.5, 65.5])


def test_snapshot_tracks_the_new_channels_and_drops_stale_positions(studio, qapp):
    tab, bus, loader = studio
    card = _snapshot_card(tab)
    panel = card._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0)])
    bus.cursor_moved.emit(150.0)
    assert panel.bar_cursor() == (150.0, "distance")
    card.set_channels(["speed_ms"])
    assert card.component.options["units"] == "km/h"
    assert _left_label(panel).endswith("[km/h]")
    bus.x_axis_changed.emit("time")
    bus.x_axis_changed.emit("distance")
    qapp.processEvents()
    assert panel.bar_cursor() is None
    bus.cursor_moved.emit(50.0)
    deliver_laps(bus, loader, [_lap("b.csv", 50.0, 90.0)])
    assert panel.bar_cursor() is None
    assert _left_label(panel) == tr("lap mean") + " [km/h]"
    card.set_channels(["speed_ms", TEMPS[0]])
    assert _left_label(panel) == tr("lap mean")


def test_the_scale_does_not_jump_with_the_cursor(studio, qapp):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0), _lap("b.csv", 50.0, 90.0)])
    qapp.processEvents()
    view = panel._plot.getViewBox()
    before = view.viewRange()
    # The scale of the channels over the whole laps (40 to 93 °C), not
    # of the four values under the cursor. A temperature has no zero to
    # start from: the bars rise from the bottom of the axis.
    assert before[1][0] <= 40.0 and before[1][1] >= 93.0
    assert before[1][0] > 0.0
    assert {float(bars.opts["y0"]) for bars in panel._bars} == {30.0}

    for x in (100.0, 1500.0, 2900.0):
        bus.cursor_moved.emit(x)
        qapp.processEvents()

    assert view.viewRange() == before


def test_the_bars_are_grouped_by_channel_and_coloured_by_lap(studio):
    from lfs_telemetry.studio.theme import trace_color

    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0), _lap("b.csv", 50.0, 90.0)])

    first, second = panel._bars
    # Group i sits around x = i; lap A to the left of lap B inside it.
    np.testing.assert_allclose(first.opts["x"], np.arange(4) - 0.2)
    np.testing.assert_allclose(second.opts["x"], np.arange(4) + 0.2)
    assert first.opts["brush"].color().name() == trace_color(0)
    assert second.opts["brush"].color().name() == trace_color(1)


def test_a_cursor_in_metres_is_dropped_when_the_axis_turns_to_seconds(studio, qapp):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0)])
    bus.cursor_moved.emit(750.0)
    _assert_heights(panel, [[47.5, 48.5, 49.5, 50.5]])

    tab._axis_combo.setCurrentIndex(tab._axis_combo.findData("time"))
    qapp.processEvents()

    assert panel.bar_cursor() is None, "750 m is not 750 s"
    _assert_heights(panel, [[55.0, 56.0, 57.0, 58.0]])
    assert _left_label(panel) == tr("lap mean") + " [°C]"

    bus.cursor_moved.emit(15.0)  # seconds now

    assert panel.bar_cursor() == (15.0, "time")
    _assert_heights(panel, [[47.5, 48.5, 49.5, 50.5]])
    assert _left_label(panel) == tr("value at {where}").format(where="15.00 s") + " [°C]"


def test_a_lap_without_data_at_the_cursor_gets_no_bar(studio):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    short = _lap("short.csv", 50.0, 90.0, length_m=2000.0)
    gappy = _lap("gappy.csv", 40.0, 70.0)
    gappy.enriched.loc[400:, TEMPS[0]] = np.nan  # the front left stops reporting
    deliver_laps(bus, loader, [gappy, short])

    bus.cursor_moved.emit(2500.0)

    first, second = panel._bars
    assert len(second.opts["height"]) == 0, "the short lap ends at 2000 m"
    # Three bars for the lap with a gap: no zero in place of the missing one.
    assert _heights(panel)[0] == pytest.approx([66.0, 67.0, 68.0])
    np.testing.assert_allclose(first.opts["x"], np.array([1, 2, 3]) - 0.2)


def test_a_snapshot_on_a_hidden_worksheet_catches_up_when_shown(studio):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0)])
    tab._ws_tabs.setCurrentIndex(0)  # another worksheet on screen
    assert not panel.isVisible()

    bus.cursor_moved.emit(750.0)
    _assert_heights(panel, [[55.0, 56.0, 57.0, 58.0]])

    _snapshot_card(tab)  # back to its worksheet

    _assert_heights(panel, [[47.5, 48.5, 49.5, 50.5]])


def test_the_export_gives_the_values_drawn_and_where(studio):
    tab, bus, loader = studio
    panel = _snapshot_card(tab)._bar
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0), _lap("b.csv", 50.0, 90.0)])

    means = panel.frame()
    assert list(means.columns) == ["lap", *TEMPS]
    assert means[TEMPS[0]].tolist() == pytest.approx([55.0, 70.0])

    bus.cursor_moved.emit(750.0)
    at_cursor = panel.frame()

    assert list(at_cursor.columns) == ["lap", "distance_m", *TEMPS]
    assert at_cursor["lap"].tolist() == ["a", "b"]
    assert at_cursor["distance_m"].tolist() == [750.0, 750.0]
    assert at_cursor[TEMPS[0]].tolist() == pytest.approx([47.5, 60.0])


# ---------------------------------------------------------------------------
# No at_cursor: the lap mean
# ---------------------------------------------------------------------------


def test_a_plain_bar_card_shows_lap_means_and_ignores_the_cursor(studio):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [_lap("a.csv", 40.0, 70.0), _lap("b.csv", 50.0, 90.0)])
    tab._add_component(kind="bar")  # what "+ Bar" does; it becomes the active card
    card = tab._active_card
    assert "at_cursor" not in card.component.options
    bus.channels_changed.emit(TEMPS[:2])  # ticked in the channels dock
    panel = card._bar
    assert not panel.follows_cursor()

    bus.cursor_moved.emit(750.0)

    assert panel.bar_cursor() is None
    _assert_heights(panel, [[55.0, 56.0], [70.0, 71.0]])
    # The unit comes from the channels when the component declares none.
    assert _left_label(panel) == tr("lap mean") + " [°C]"
    assert list(panel.frame().columns) == ["lap", *TEMPS[:2]]


def test_channels_of_different_units_get_no_unit(qapp):
    panel = _BarPanel()
    try:
        panel.set_channels(["wheel_FL_air_temp_c", "speed_ms"])
        panel.set_laps([_lap("a.csv", 40.0, 70.0)])
        assert panel.axis_label() == tr("lap mean")
    finally:
        dispose(panel)


def test_the_panel_works_on_its_own(qapp):
    """Outside a workbook tab the mode and the cursor are given by hand."""
    panel = _BarPanel()
    panel.resize(400, 300)
    panel.show()
    try:
        panel.set_channels(TEMPS[:1])
        panel.set_laps([_lap("a.csv", 40.0, 70.0)])
        assert not panel.follows_cursor()
        panel.set_cursor_x(750.0)
        _assert_heights(panel, [[55.0]])

        panel.set_at_cursor(True)

        _assert_heights(panel, [[47.5]])
        assert panel.axis_label() == tr("value at {where}").format(where="750 m") + " [°C]"
    finally:
        dispose(panel)


def test_the_new_texts_are_translated():
    for text in (
        "lap mean",
        "value at {where}",
        "The bars follow the cursor of the graphs: move it over a graph.",
    ):
        assert text in _ES, text


def test_the_bars_are_in_the_unit_a_driver_reads(studio, qapp):
    from lfs_telemetry.studio.workbooks import Component

    tab, bus, loader = studio
    loads = [f"wheel_{corner}_vertical_load_n" for corner in WHEELS]
    extra = {column: np.full(601, 1000.0 * (index + 2)) for index, column in enumerate(loads)}
    lap = make_lap("a.csv", n=601, duration_s=60.0, length_m=3000.0, columns=[], extra=extra)
    page = tab._current_page()
    card = tab._make_card(Component(type="bar", title="Loads", channels=loads))
    page.add_card(card)
    deliver_laps(bus, loader, [lap])
    qapp.processEvents()
    panel = card._bar

    assert panel.bar_values() == [pytest.approx([2.0, 3.0, 4.0, 5.0])], "kN, not newtons"
    assert _left_label(panel) == tr("lap mean") + " [kN]"
    assert {float(bars.opts["y0"]) for bars in panel._bars} == {0.0}, "a load starts at zero"
    # The table of the export keeps the stored unit: the columns say newtons.
    assert panel.frame()[loads].iloc[0].tolist() == pytest.approx([2000.0, 3000.0, 4000.0, 5000.0])
    # Four wheels of one quantity: the ticks are the wheels.
    ticks = panel._plot.getPlotItem().getAxis("bottom")._tickLevels[0]
    assert [text for _x, text in ticks] == list(WHEELS)
