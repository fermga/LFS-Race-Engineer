"""The channels dock and the workbook cards must not overwrite each other (ERR-50).

Showing a card in the dock is one direction, a change made by the user in
the dock is the other. Before the fix the dock answered every "show this"
with "the user chose this", in its own order and limited to the channels
of the loaded lap, and the tab wrote that back into the card.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import _ES, tr
from lfs_telemetry.studio.models import ChannelTreeModel
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.channels_dock import (
    DEFAULT_CHANNELS,
    FRICTION_CIRCLE_CHANNELS,
    LOAD_TRANSFER_CHANNELS,
    MAX_SELECTED_CHANNELS,
    ChannelsDock,
)
from lfs_telemetry.studio.widgets.workbook_tab import WorkbookTab
from lfs_telemetry.studio.workbooks import builtin_template
from lfs_telemetry.telemetry.channels import CHANNELS
from tests.studio._workbook_fixtures import (
    FakeLoader,
    all_cards,
    channels_snapshot,
    deliver_laps,
    dispose,
    forbid_modal_dialogs,
    make_lap,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture
def bus(qapp):
    return SignalBus()


@pytest.fixture
def emitted(bus):
    """Every ``channels_changed`` payload sent on the bus, in order."""
    seen: list[list[str]] = []
    bus.channels_changed.connect(lambda cols: seen.append(list(cols)))
    return seen


@pytest.fixture
def dock(bus):
    dock = ChannelsDock(bus)
    yield dock
    dispose(dock)


@pytest.fixture
def studio(bus, dock, tmp_path, monkeypatch):
    """A real dock and a real workbook tab (Default template) on one bus."""
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    loader = FakeLoader()
    tab = WorkbookTab(loader, bus)
    yield tab, dock, bus, loader
    dispose(tab)


def _item(dock: ChannelsDock, column: str):
    """The tree row (name item) of ``column``."""
    model = dock._model
    for group_row in range(model.rowCount()):
        group = model.item(group_row, 0)
        for row in range(group.rowCount()):
            item = group.child(row, 0)
            if item.data(ChannelTreeModel.ColumnRole) == column:
                return item
    raise KeyError(column)


def _tick(dock: ChannelsDock, column: str, on: bool = True) -> None:
    """What a click on the row's check box does."""
    state = Qt.CheckState.Checked if on else Qt.CheckState.Unchecked
    _item(dock, column).setCheckState(state)


# ---------------------------------------------------------------------------
# The dock on its own
# ---------------------------------------------------------------------------


def test_showing_a_selection_emits_nothing_and_keeps_its_order(bus, dock, emitted):
    # "Throttle" sorts after "Brake" in the tree; the card order must win.
    bus.channels_requested.emit(["throttle", "brake"])

    assert emitted == []
    assert dock.selection() == ["throttle", "brake"]
    assert dock.checked_columns() == ["throttle", "brake"]


def test_a_selection_is_shown_even_with_no_lap_loaded(bus, dock, emitted):
    bus.channels_requested.emit(["throttle", "brake"])

    # No lap: the rows are disabled, but they are ticked all the same.
    for column in ("throttle", "brake"):
        item = _item(dock, column)
        assert item.checkState() == Qt.CheckState.Checked
        assert not (item.flags() & Qt.ItemFlag.ItemIsEnabled)
    assert _item(dock, "speed_ms").checkState() == Qt.CheckState.Unchecked
    assert emitted == []


def test_loading_a_lap_ticks_nothing_and_emits_nothing(bus, dock, emitted):
    bus.available_columns_changed.emit(list(CHANNELS))

    assert emitted == [], "the first lap must not apply the default channels"
    assert dock.selection() == []
    assert dock._model.checked_columns() == []
    assert _item(dock, "throttle").flags() & Qt.ItemFlag.ItemIsEnabled


def test_a_lap_that_lacks_a_shown_channel_keeps_it_ticked(bus, dock, emitted):
    bus.channels_requested.emit(["throttle", "wheel_FL_air_temp_c"])
    bus.available_columns_changed.emit(["throttle", "brake"])

    item = _item(dock, "wheel_FL_air_temp_c")
    assert item.checkState() == Qt.CheckState.Checked
    assert not (item.flags() & Qt.ItemFlag.ItemIsEnabled)
    assert dock.selection() == ["throttle", "wheel_FL_air_temp_c"]
    assert emitted == []


def test_a_tick_is_appended_and_an_untick_removed(bus, dock, emitted):
    bus.available_columns_changed.emit(list(CHANNELS))
    bus.channels_requested.emit(["throttle", "brake"])

    _tick(dock, "speed_ms")
    _tick(dock, "throttle", on=False)

    assert emitted == [["throttle", "brake", "speed_ms"], ["brake", "speed_ms"]]


def test_channels_the_tree_cannot_show_survive_an_edit(bus, dock, emitted):
    # One channel missing from the lap, one unknown to the registry.
    assert "custom_column" not in CHANNELS
    bus.available_columns_changed.emit(["throttle", "brake", "custom_column"])
    bus.channels_requested.emit(["wheel_FL_air_temp_c", "custom_column", "throttle"])

    _tick(dock, "brake")

    assert emitted == [["wheel_FL_air_temp_c", "custom_column", "throttle", "brake"]]
    # The status line counts the channel the tree has no row for.
    assert dock._status.text() == tr(
        "{n} / {max} channels selected ({hidden} not in this list)."
    ).format(n=4, max=MAX_SELECTED_CHANNELS, hidden=1)


def test_the_cap_counts_the_whole_selection(bus, dock, emitted):
    shown = [f"unregistered_{i}" for i in range(MAX_SELECTED_CHANNELS)]
    bus.available_columns_changed.emit(list(CHANNELS))
    bus.channels_requested.emit(shown)

    _tick(dock, "throttle")

    assert emitted == []
    assert dock.selection() == shown
    assert _item(dock, "throttle").checkState() == Qt.CheckState.Unchecked


def test_a_preset_with_no_lap_takes_the_whole_preset(dock, emitted):
    dock.apply_defaults()

    assert emitted == [list(DEFAULT_CHANNELS)]


def test_a_preset_skips_what_the_loaded_lap_lacks(bus, dock, emitted):
    bus.available_columns_changed.emit(["speed_ms", "brake", "rpm"])

    dock.apply_defaults()

    assert emitted == [["speed_ms", "brake", "rpm"]]


def test_clear_all_is_a_user_edit(bus, dock, emitted):
    bus.channels_requested.emit(["throttle"])

    dock.clear_all()

    assert emitted == [[]]
    assert dock._model.checked_columns() == []


def _shown(dock, column):
    index = _item(dock, column).index()
    return not dock._view.isIndexHidden(index) and not dock._view.isIndexHidden(index.parent())


def test_search_uses_local_and_source_names_ids_and_units(dock, emitted):
    name = _item(dock, "speed_ms").text()
    for query in (name, "SpEEd", "SPEEd_MS", "m/s", "véhicle SPEEd"):
        dock._search.setText(query)
        assert _shown(dock, "speed_ms")
        assert not _shown(dock, "throttle")
    dock._search.setText("m/s2 accel_lat")
    assert _shown(dock, "accel_lat_mps2")
    dock._search.setText("tyre air temp fl")
    assert _shown(dock, "wheel_FL_air_temp_c")
    assert not _shown(dock, "wheel_FR_air_temp_c")
    assert emitted == []


def test_search_reopens_groups_then_restores_the_original_expansion(dock):
    group = _item(dock, "speed_ms").index().parent()
    dock._view.collapse(group)
    dock._search.setText("SPEED_MS")
    assert dock._view.isExpanded(group)
    dock._search.setText("this_id_is_absent")
    assert not dock._empty.isHidden()
    assert dock._view.isHidden()
    dock._search.clear()
    assert dock._empty.isHidden()
    assert not dock._view.isHidden()
    assert not dock._view.isExpanded(group)


def test_filters_follow_card_and_availability_without_changing_either(bus, dock, emitted):
    bus.available_columns_changed.emit(["throttle", "speed_ms"])
    bus.channels_requested.emit(["throttle", "brake", "unknown"])
    dock._selected_only.click()
    assert _shown(dock, "throttle") and _shown(dock, "brake")
    assert not _shown(dock, "speed_ms")
    dock._available_only.click()
    assert not _shown(dock, "brake")
    bus.available_columns_changed.emit(["brake", "throttle", "speed_ms"])
    assert _shown(dock, "brake")
    bus.channels_requested.emit(["speed_ms", "throttle"])
    assert not _shown(dock, "brake")
    assert _shown(dock, "speed_ms")
    assert emitted == []
    dock._selected_only.click()
    dock._search.setText("brake")
    _tick(dock, "brake")
    assert emitted == [["speed_ms", "throttle", "brake"]]


def test_two_channel_limit_keeps_xy_order_and_applies_to_presets(bus, dock, emitted):
    bus.channels_requested.emit(["speed_ms", "throttle", "brake"])
    dock.set_channel_limit(2)
    assert dock.selection() == ["speed_ms", "throttle", "brake"]
    assert emitted == []
    bus.channels_requested.emit([])
    bus.available_columns_changed.emit(list(CHANNELS))
    _tick(dock, "throttle")
    _tick(dock, "brake")
    assert "2 / 2" in dock._status.text()
    _tick(dock, "speed_ms")
    assert dock.selection() == ["throttle", "brake"]
    assert len(emitted) == 2
    presets = (DEFAULT_CHANNELS, FRICTION_CIRCLE_CHANNELS, LOAD_TRANSFER_CHANNELS)
    for i, columns in enumerate(presets, 1):
        dock._preset_combo.setCurrentIndex(i)
        dock._preset_combo.activated.emit(i)
        assert emitted[-1] == list(columns[:2])
        assert not dock._preset_delete.isEnabled()
    dock.set_channel_limit(MAX_SELECTED_CHANNELS)
    dock.apply_defaults()
    assert emitted[-1] == list(DEFAULT_CHANNELS)


def test_named_presets_and_actions_fit_a_narrow_dock(qapp, dock, emitted, monkeypatch):
    name = "Long name " * 12
    monkeypatch.setattr(dock, "_load_presets", lambda: {name: ["rpm", "brake"]})
    dock._reload_presets()
    index = dock._preset_combo.findData(name)
    assert index > 0
    dock._preset_combo.setCurrentIndex(index)
    dock._preset_combo.activated.emit(index)
    assert dock._preset_delete.isEnabled()
    assert emitted == [["rpm", "brake"]]
    dock.resize(300, 450)
    dock.show()
    qapp.processEvents()
    assert dock.width() == 300
    for widget in (dock._actions, dock._available_only, dock._selected_only, dock._search):
        assert widget.isVisible() and widget.width() >= widget.minimumSizeHint().width()
    actions = {a.text(): a for a in dock._actions.menu().actions()}
    actions[tr("Clear all")].trigger()
    assert emitted[-1] == []


def test_tree_ticks_do_not_depend_on_availability(qapp):
    model = ChannelTreeModel()
    model.set_checked_columns(["throttle", "brake"])
    assert sorted(model.checked_columns()) == ["brake", "throttle"]

    # Availability changes which rows are enabled, never which are ticked.
    model.set_available_columns(["throttle"])
    assert sorted(model.checked_columns()) == ["brake", "throttle"]

    model.set_checked_columns(["speed_ms"])
    assert model.checked_columns() == ["speed_ms"]


# ---------------------------------------------------------------------------
# Dock + workbook tab on one bus
# ---------------------------------------------------------------------------


def _lap_variants():
    registered = list(CHANNELS)
    without_temps = [c for c in registered if "air_temp" not in c and c != "input_steer"]
    return {
        "no lap": None,
        "lap with every channel": registered,
        "lap lacking channels": without_temps,
    }


@pytest.mark.parametrize("variant", list(_lap_variants()))
def test_activating_every_default_card_changes_nothing(studio, emitted, variant):
    tab, dock, bus, loader = studio
    columns = _lap_variants()[variant]
    if columns is not None:
        deliver_laps(bus, loader, [make_lap(columns=columns)])
    pristine = [
        [list(c.channels) for c in ws.components] for ws in builtin_template("Default").worksheets
    ]
    assert channels_snapshot(tab) == pristine

    activated = 0
    for index in range(tab._ws_tabs.count()):
        tab._ws_tabs.setCurrentIndex(index)
        for card in tab._worksheet_widgets[index][1]:
            card._header_clicked(None)  # a click on the card's header
            activated += 1
            assert tab._active_card is card
            assert dock.checked_columns() == card.component.channels
            assert channels_snapshot(tab) == pristine
    assert activated == sum(len(ws) for ws in pristine)

    assert emitted == []
    assert tab._dirty is False
    assert "•" not in tab._save_btn.text()


def test_the_first_lap_leaves_every_card_alone(studio, emitted):
    tab, dock, bus, loader = studio
    before = channels_snapshot(tab)

    deliver_laps(bus, loader, [make_lap()])

    assert channels_snapshot(tab) == before
    assert emitted == []
    assert tab._dirty is False
    # ... and the dock still shows the active card, now with live rows.
    assert dock.checked_columns() == tab._active_card.component.channels


def test_the_active_card_is_on_the_visible_worksheet(studio):
    tab, dock, _bus, _loader = studio

    def check():
        visible = tab._worksheet_widgets[tab._ws_tabs.currentIndex()][1]
        assert tab._active_card is visible[0]
        assert [c for c in all_cards(tab) if c.is_active()] == [tab._active_card]
        assert dock.checked_columns() == tab._active_card.component.channels

    check()  # straight after construction
    tab._rebuild_worksheet_tabs()
    check()
    tab._ws_tabs.setCurrentIndex(3)
    check()
    # A new component becomes the active card, on the same worksheet.
    tab._add_component(kind="graph")
    assert tab._ws_tabs.currentIndex() == 3
    visible = tab._worksheet_widgets[3][1]
    assert tab._active_card is visible[-1]
    assert [c for c in all_cards(tab) if c.is_active()] == [tab._active_card]
    assert dock.checked_columns() == []


def test_a_tick_in_the_dock_edits_only_the_active_card(studio):
    tab, dock, bus, loader = studio
    deliver_laps(bus, loader, [make_lap()])
    before = channels_snapshot(tab)
    card = tab._active_card
    assert card.component.channels == ["throttle", "brake"]

    _tick(dock, "speed_ms")

    assert card.component.channels == ["throttle", "brake", "speed_ms"]
    after = channels_snapshot(tab)
    assert after[0][0] == ["throttle", "brake", "speed_ms"]
    after[0][0] = before[0][0]
    assert after == before, "no other card may change"
    assert tab._dirty is True


def test_an_empty_worksheet_shows_an_empty_selection(studio, emitted):
    tab, dock, _bus, _loader = studio
    from lfs_telemetry.studio.workbooks import Worksheet

    tab._workbook.worksheets.append(Worksheet(title="empty"))
    tab._rebuild_worksheet_tabs()
    tab._ws_tabs.setCurrentIndex(tab._ws_tabs.count() - 1)

    assert tab._active_card is None
    assert dock.checked_columns() == []
    assert emitted == []


def test_the_new_status_text_is_translated():
    assert "{n} / {max} channels selected ({hidden} not in this list)." in _ES
