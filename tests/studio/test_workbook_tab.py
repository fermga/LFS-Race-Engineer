"""Smoke tests for the MoTeC-style :class:`WorkbookTab`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import _ES, channel_label, tr
from lfs_telemetry.studio.models import LapLoader
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets._format import format_lap_time_s
from lfs_telemetry.studio.widgets.workbook_tab import (
    WorkbookTab,
    _ComponentCard,
    _ComponentEditorDialog,
)
from lfs_telemetry.studio.workbooks import (
    Component,
    Workbook,
    Worksheet,
    builtin_template_names,
    builtin_view_title,
)
from tests.studio._workbook_fixtures import (
    FakeLoader,
    all_cards,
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
def tab(qapp, tmp_path, monkeypatch):
    # Sandbox the user-workbook directory so saves don't pollute
    # %APPDATA%.
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    bus = SignalBus()
    loader = LapLoader(bus)
    tab = WorkbookTab(loader, bus)
    yield tab
    dispose(tab)


@pytest.fixture
def studio_tab(qapp, tmp_path, monkeypatch):
    """A tab whose laps the test delivers by hand: ``(tab, bus, loader)``."""
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    bus = SignalBus()
    loader = FakeLoader()
    tab = WorkbookTab(loader, bus)
    yield tab, bus, loader
    dispose(tab)


def test_batch_keeps_channels_and_export_in_sync_through_failures(studio_tab):
    tab, bus, loader = studio_tab
    files = [make_lap(f"lap{n}.csv") for n in range(4)]
    paths = [lap.source_path for lap in files]
    bus.laps_selected.emit(paths)
    for path in paths:
        loader.lap_failed.emit(path, "cannot read file")
    assert tab._caption.text() == tr("{n} of {total} lap(s) loaded").format(n=0, total=4)
    assert not tab._ordered_loaded_laps()

    bus.laps_selected.emit(paths)
    for lap in files[1:]:
        loader.lap_loaded.emit(lap.source_path, lap)
    assert not tab._ordered_loaded_laps()
    loader.lap_failed.emit(paths[0], "still unreadable")
    assert tab._ordered_loaded_laps() == files[1:]
    bus.laps_selected.emit([])
    assert not tab._ordered_loaded_laps()


def test_workbook_tab_constructs_with_default(tab):
    # Default workbook has multiple worksheets and at least one
    # component each.
    assert tab._workbook.worksheets, "default workbook should be non-empty"
    assert tab._ws_tabs.count() == len(tab._workbook.worksheets)


def test_workbook_tab_lists_every_builtin_template(tab):
    labels = [tab._wb_combo.itemText(i) for i in range(tab._wb_combo.count())]
    for name in builtin_template_names():
        assert builtin_view_title(name) in labels, name


def test_add_worksheet_and_component_round_trip(tab):
    start = len(tab._workbook.worksheets)
    tab._workbook.worksheets.append(Worksheet(title="extra"))
    tab._rebuild_worksheet_tabs()
    assert tab._ws_tabs.count() == start + 1

    tab._ws_tabs.setCurrentIndex(start)  # the new "extra" sheet
    tab._add_component(kind="graph")
    bundle = tab._worksheet_widgets[start]
    _splitter, cards = bundle
    assert len(cards) == 1
    assert isinstance(cards[0], _ComponentCard)
    assert cards[0].component.type == "graph"


def test_channels_changed_routes_to_active_card(tab):
    # Force a known active card with a graph component.
    bundle = tab._worksheet_widgets[tab._ws_tabs.currentIndex()]
    _splitter, cards = bundle
    target = next((c for c in cards if c.component.type == "graph"), None)
    if target is None:
        pytest.skip("first worksheet has no graph card")
    tab._on_card_activated(target)
    new_channels = ["throttle", "brake"]
    tab._signals.channels_changed.emit(new_channels)
    assert target.component.channels == new_channels


def test_axis_kind_propagates_to_every_card(tab):
    tab._axis_combo.setCurrentIndex(1)  # "time"
    assert tab._axis_kind == "time"
    for _s, cards in tab._worksheet_widgets.values():
        for c in cards:
            chart = c.chart()
            if chart is not None:
                assert chart._axis_kind == "time"


def test_bar_component_renders_without_error(tab):
    # Add a bar component on a fresh worksheet so we control the cards.
    tab._workbook.worksheets.append(Worksheet(title="bars"))
    tab._rebuild_worksheet_tabs()
    idx = len(tab._workbook.worksheets) - 1
    tab._ws_tabs.setCurrentIndex(idx)
    ws = tab._workbook.worksheets[idx]
    ws.components.append(
        Component(
            type="bar",
            title="tyre temps",
            channels=[
                "wheel_FL_air_temp_c",
                "wheel_FR_air_temp_c",
                "wheel_RL_air_temp_c",
                "wheel_RR_air_temp_c",
            ],
        )
    )
    tab._rebuild_worksheet_tabs()
    tab._ws_tabs.setCurrentIndex(idx)
    _splitter, cards = tab._worksheet_widgets[idx]
    assert len(cards) == 1
    bar_card = cards[0]
    assert bar_card.component.type == "bar"
    assert bar_card.chart() is None  # bar cards have no MultiChannelChart
    assert getattr(bar_card, "_bar", None) is not None


def test_card_move_reorders_components(tab):
    # Build a fresh worksheet with two graph components so order
    # changes are unambiguous.
    tab._workbook.worksheets.append(Worksheet(title="move-test"))
    tab._rebuild_worksheet_tabs()
    idx = len(tab._workbook.worksheets) - 1
    tab._ws_tabs.setCurrentIndex(idx)
    ws = tab._workbook.worksheets[idx]
    ws.components.append(Component(type="graph", title="A", channels=[]))
    ws.components.append(Component(type="graph", title="B", channels=[]))
    tab._rebuild_worksheet_tabs()
    tab._ws_tabs.setCurrentIndex(idx)
    _splitter, cards = tab._worksheet_widgets[idx]
    assert [c.component.title for c in cards] == ["A", "B"]

    tab._on_card_move(cards[0], +1)  # move A down
    ws = tab._workbook.worksheets[idx]
    assert [c.title for c in ws.components] == ["B", "A"]


def test_splitter_sizes_persist_round_trip(tab):
    # Pick a worksheet that already has >=2 cards so sizes are
    # meaningful; default Driver Inputs sheet has two graphs.
    target_idx = None
    for i, ws in enumerate(tab._workbook.worksheets):
        if len(ws.components) >= 2:
            target_idx = i
            break
    if target_idx is None:
        pytest.skip("default workbook lacks a multi-card worksheet")
    tab._ws_tabs.setCurrentIndex(target_idx)
    _splitter, cards = tab._worksheet_widgets[target_idx]

    sizes = [120, 240] + [100] * (len(cards) - 2)
    tab._persist_splitter_sizes(target_idx, sizes)

    restored = tab._restore_splitter_sizes(target_idx, len(cards))
    assert restored == sizes

    # Mismatched card count falls back to defaults.
    fallback = tab._restore_splitter_sizes(target_idx, len(cards) + 1)
    assert fallback == [100] * (len(cards) + 1)

    # Reorder clears the persisted sizes for that sheet.
    if len(cards) >= 2:
        tab._on_card_move(cards[0], +1)
        # After clear, restore returns defaults again.
        wiped = tab._restore_splitter_sizes(target_idx, len(cards))
        assert wiped == [100] * len(cards)


def test_component_editor_dialog_round_trip(qapp):
    comp = Component(
        type="graph",
        title="Driver",
        channels=["throttle"],
        options={"overlay": True, "normalize": False},
    )
    dlg = _ComponentEditorDialog(comp, ["throttle", "brake", "speed_ms"])
    assert dlg.title == "Driver"
    assert dlg.type == "graph"
    assert dlg.channels == ["throttle"]
    # Toggle a second channel and confirm it shows up.
    for i in range(dlg._channels_list.count()):
        item = dlg._channels_list.item(i)
        if item.data(0x0100) == "brake":  # Qt.UserRole == 0x0100
            from PySide6.QtCore import Qt as _Qt

            item.setCheckState(_Qt.CheckState.Checked)
    assert "brake" in dlg.channels


def test_component_editor_keeps_off_schema_channels(qapp):
    comp = Component(
        type="graph",
        title="X",
        channels=["nonexistent_channel"],
        options={},
    )
    dlg = _ComponentEditorDialog(comp, ["throttle", "brake"])
    # The off-schema channel is listed and checked by default so the
    # user can keep it without surprise.
    assert "nonexistent_channel" in dlg.channels


def test_component_editor_caps_at_max(qapp):
    comp = Component(type="graph", title="X", channels=[], options={})
    cols = [f"col_{i}" for i in range(12)]
    dlg = _ComponentEditorDialog(comp, cols)
    from PySide6.QtCore import Qt as _Qt

    for i in range(9):  # tick 9 — over the cap of 8
        dlg._channels_list.item(i).setCheckState(_Qt.CheckState.Checked)
    # Direct accept must be blocked; _maybe_accept won't call accept().
    assert len(dlg.channels) == 9
    # Patch QMessageBox.warning so the modal popup doesn't hang the
    # offscreen test harness.
    from PySide6.QtWidgets import QMessageBox

    import lfs_telemetry.studio.widgets.workbook_tab as wt_mod

    original = wt_mod.QMessageBox.warning
    wt_mod.QMessageBox.warning = staticmethod(lambda *a, **kw: QMessageBox.StandardButton.Ok)
    try:
        dlg._maybe_accept()
    finally:
        wt_mod.QMessageBox.warning = original
    # Dialog still open (no result code set) — verify accept was not
    # actually triggered by checking it's not visible-accepted.
    assert dlg.result() != 1  # 1 == Accepted


def test_card_edit_updates_component_in_place(tab):
    # Pick a worksheet with at least one graph card.
    target_idx = None
    target_card = None
    for i, (_s, cards) in tab._worksheet_widgets.items():
        for c in cards:
            if c.component.type == "graph":
                target_idx = i
                target_card = c
                break
        if target_card is not None:
            break
    if target_card is None:
        pytest.skip("default workbook has no graph card to edit")

    tab._ws_tabs.setCurrentIndex(target_idx)
    # Monkey-patch the dialog so the test runs headless without modal
    # interaction. We construct a real dialog, mutate it, then short
    # circuit exec().
    from lfs_telemetry.studio.widgets import workbook_tab as wt_mod

    class _StubDlg:
        def __init__(self, comp, cols, parent=None):
            self._comp = comp

        def exec(self):
            from PySide6.QtWidgets import QDialog as _QD

            return _QD.DialogCode.Accepted

        @property
        def title(self):
            return "renamed"

        @property
        def type(self):
            return self._comp.type

        @property
        def channels(self):
            return ["throttle"]

        @property
        def options(self):
            return {"overlay": False, "normalize": True}

    monkey_target = wt_mod._ComponentEditorDialog
    wt_mod._ComponentEditorDialog = _StubDlg
    try:
        tab._on_card_edit(target_card)
    finally:
        wt_mod._ComponentEditorDialog = monkey_target

    assert target_card.component.title == "renamed"
    assert target_card.component.channels == ["throttle"]
    assert target_card.component.options["overlay"] is False
    assert target_card.component.options["normalize"] is True


# ---------------------------------------------------------------------------
# Phase 4a: dirty marker + auto-save on close
# ---------------------------------------------------------------------------


def test_dirty_marker_starts_clean(tab):
    assert tab._dirty is False
    # Save button shows base label (no bullet) on a freshly-loaded
    # default workbook.
    assert "•" not in tab._save_btn.text()


def test_dirty_marker_set_by_mutators(tab):
    # Add a worksheet → dirty.
    tab._workbook.worksheets.append(Worksheet(title="hot"))
    tab._rebuild_worksheet_tabs()
    tab._mark_dirty()  # explicit because _rebuild bypasses _add_worksheet
    assert tab._dirty is True
    assert tab._save_btn.text().endswith("•")


def test_add_component_marks_dirty(tab):
    tab._mark_clean()
    tab._ws_tabs.setCurrentIndex(0)
    tab._add_component(kind="graph")
    assert tab._dirty is True


def test_channels_changed_marks_dirty(tab):
    tab._mark_clean()
    # Pick an active graph card.
    for _s, cards in tab._worksheet_widgets.values():
        for c in cards:
            if c.component.type == "graph":
                tab._on_card_activated(c)
                break
        if tab._active_card is not None:
            break
    if tab._active_card is None:
        pytest.skip("no graph card to receive channel updates")
    new_channels = ["throttle", "brake", "speed_ms"]
    tab._signals.channels_changed.emit(new_channels)
    assert tab._dirty is True
    # Re-emitting the same list should be a no-op (no spurious dirty).
    tab._mark_clean()
    tab._signals.channels_changed.emit(new_channels)
    assert tab._dirty is False


def _open_user_workbook(tab, name: str) -> Path:
    """Save a small user workbook called ``name`` and open it in ``tab``."""
    from lfs_telemetry.studio import workbooks as wb_mod

    path = wb_mod.save_user_workbook(Workbook(name=name, worksheets=[Worksheet(title="before")]))
    tab._reload_workbook_combo()
    tab._wb_combo.setCurrentIndex(tab._wb_combo.findData(f"user:{path.name}"))
    assert tab._origin == f"user:{path.name}"
    return path


def test_save_workbook_clears_dirty(tab, monkeypatch):
    # A workbook that lives in a user file is written back to that
    # file, without asking for a name.
    from PySide6.QtWidgets import QInputDialog

    from lfs_telemetry.studio import workbooks as wb_mod

    path = _open_user_workbook(tab, "test_wb")
    monkeypatch.setattr(
        QInputDialog,
        "getText",
        staticmethod(lambda *a, **k: pytest.fail("Save must not ask for a name")),
    )
    tab._workbook.worksheets[0].title = "after"
    tab._mark_dirty()
    ok = tab._save_workbook(prompt_name=False)
    assert ok is True
    assert tab._dirty is False
    assert wb_mod.load_workbook(path).worksheets[0].title == "after"


def test_flush_on_close_cancel_aborts(tab):
    from PySide6.QtWidgets import QMessageBox

    from lfs_telemetry.studio.widgets import workbook_tab as wt_mod

    tab._mark_dirty()

    class _Evt:
        def __init__(self):
            self.ignored = False

        def ignore(self):
            self.ignored = True

    original = wt_mod.QMessageBox.question
    wt_mod.QMessageBox.question = staticmethod(lambda *a, **kw: QMessageBox.StandardButton.Cancel)
    try:
        evt = _Evt()
        proceed = tab.flush_on_close(evt)
    finally:
        wt_mod.QMessageBox.question = original

    assert proceed is False
    assert evt.ignored is True
    assert tab._dirty is True  # still dirty


def test_flush_on_close_discard_proceeds(tab):
    from PySide6.QtWidgets import QMessageBox

    from lfs_telemetry.studio.widgets import workbook_tab as wt_mod

    tab._mark_dirty()
    original = wt_mod.QMessageBox.question
    wt_mod.QMessageBox.question = staticmethod(lambda *a, **kw: QMessageBox.StandardButton.Discard)
    try:
        proceed = tab.flush_on_close(None)
    finally:
        wt_mod.QMessageBox.question = original

    assert proceed is True


def test_flush_on_close_clean_is_noop(tab):
    tab._mark_clean()
    # No QMessageBox patching needed — should never be invoked.
    assert tab.flush_on_close(None) is True


def test_confirm_discard_save_path(tab, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from lfs_telemetry.studio import workbooks as wb_mod
    from lfs_telemetry.studio.widgets import workbook_tab as wt_mod

    path = _open_user_workbook(tab, "confirm_wb")
    tab._workbook.worksheets[0].title = "after"
    tab._mark_dirty()

    original = wt_mod.QMessageBox.question
    wt_mod.QMessageBox.question = staticmethod(lambda *a, **kw: QMessageBox.StandardButton.Save)
    try:
        ok = tab._confirm_discard_if_dirty()
    finally:
        wt_mod.QMessageBox.question = original

    assert ok is True
    assert tab._dirty is False
    assert wb_mod.load_workbook(path).worksheets[0].title == "after"


# ---------------------------------------------------------------------------
# ERR-51 (a): dragging a worksheet tab
# ---------------------------------------------------------------------------


def _tab_titles(tab) -> list[str]:
    return [tab._ws_tabs.tabText(i) for i in range(tab._ws_tabs.count())]


def _model_titles(tab) -> list[str]:
    return [ws.title for ws in tab._workbook.worksheets]


def test_dragging_a_worksheet_tab_reorders_the_workbook(tab, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    before = _model_titles(tab)
    assert _tab_titles(tab) == before and len(before) >= 4

    tab._ws_tabs.tabBar().moveTab(0, 2)  # what a drag does

    moved = [before[1], before[2], before[0], *before[3:]]
    assert _tab_titles(tab) == moved
    assert _model_titles(tab) == moved, "the model must follow the tab bar"
    assert tab._dirty is True

    # "+ Graph" goes to the worksheet on screen ...
    tab._ws_tabs.setCurrentIndex(0)
    tab._add_component(kind="graph")
    shown = tab._workbook.worksheets[0]
    assert shown.title == moved[0]
    assert shown.components[-1].title == tr("New graph")
    assert tab._ws_tabs.currentIndex() == 0

    # ... and the close button removes the worksheet it sits on.
    asked: list[str] = []

    def question(_parent, _title, text, *_a, **_k):
        asked.append(text)
        return QMessageBox.StandardButton.Yes

    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))
    tab._on_close_worksheet(2)
    assert before[0] in asked[0], "the question names the worksheet being closed"
    assert _model_titles(tab) == [moved[0], moved[1], *moved[3:]]
    assert _tab_titles(tab) == _model_titles(tab)


def test_card_actions_still_work_after_a_tab_drag(tab):
    tab._ws_tabs.tabBar().moveTab(0, 1)
    tab._ws_tabs.setCurrentIndex(1)
    cards = tab._worksheet_widgets[1][1]
    first, second = cards[0].component, cards[1].component

    tab._on_card_move(cards[0], +1)

    assert tab._workbook.worksheets[1].components[:2] == [second, first]
    assert tab._ws_tabs.currentIndex() == 1


def test_splitter_heights_follow_a_dragged_worksheet(tab):
    n_first = len(tab._worksheet_widgets[0][1])
    sizes = [130, 250] + [100] * (n_first - 2)
    tab._persist_splitter_sizes(0, sizes)

    tab._ws_tabs.tabBar().moveTab(0, 2)

    assert tab._restore_splitter_sizes(2, n_first) == sizes
    n_now_first = len(tab._worksheet_widgets[0][1])
    assert tab._restore_splitter_sizes(0, n_now_first) == [100] * n_now_first


def test_closing_a_worksheet_shifts_the_stored_heights(tab, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    n_second = len(tab._worksheet_widgets[1][1])
    sizes = [90, 210] + [100] * (n_second - 2)
    tab._persist_splitter_sizes(1, sizes)
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    )

    tab._on_close_worksheet(0)

    assert tab._restore_splitter_sizes(0, n_second) == sizes


# ---------------------------------------------------------------------------
# ERR-51 (d): options changed on the card
# ---------------------------------------------------------------------------


def test_card_option_boxes_mark_the_workbook_dirty(tab):
    card = next(c for c in all_cards(tab) if c.component.type == "graph")
    assert tab._dirty is False

    card._chk_overlay.setChecked(not card._chk_overlay.isChecked())

    assert tab._dirty is True
    assert tab._save_btn.text().endswith("•")


def test_an_edit_in_the_dialog_reaches_the_card_header(tab, monkeypatch):
    from PySide6.QtWidgets import QDialog

    card = next(c for c in all_cards(tab) if c.component.type == "graph")
    assert card._chk_overlay.isChecked() is True
    assert card._chk_normalize.isChecked() is False

    def accept(dialog) -> QDialog.DialogCode:
        dialog._chk_overlay.setChecked(False)
        dialog._chk_normalize.setChecked(True)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(_ComponentEditorDialog, "exec", accept)
    tab._on_card_edit(card)

    assert card.component.options == {"overlay": False, "normalize": True}
    assert card._chk_overlay.isChecked() is False
    assert card._chk_normalize.isChecked() is True
    assert card.chart()._overlay is False
    assert card.chart()._normalize is True


# ---------------------------------------------------------------------------
# ERR-51 (e): component types, channel lists, one card failing
# ---------------------------------------------------------------------------


def test_editing_the_gg_card_keeps_it_an_xy_component(tab, monkeypatch):
    from PySide6.QtWidgets import QDialog

    card = next(c for c in all_cards(tab) if c.component.type == "xy")
    assert card.component.channels == ["accel_lat_mps2", "accel_long_mps2"]

    dlg = _ComponentEditorDialog(card.component, ["accel_long_mps2", "accel_lat_mps2", "speed_ms"])
    assert dlg.type == "xy"
    assert dlg.channels == ["accel_lat_mps2", "accel_long_mps2"]  # X first, as in the card

    # Pressing OK without touching anything must change nothing.
    monkeypatch.setattr(_ComponentEditorDialog, "exec", lambda _self: QDialog.DialogCode.Accepted)
    tab._on_card_edit(card)
    assert card.component.type == "xy"
    assert card.component.channels == ["accel_lat_mps2", "accel_long_mps2"]
    assert any(c is card for c in all_cards(tab)), "same type: the card is not rebuilt"


def test_the_editor_builds_an_xy_from_one_channel_per_axis(qapp):
    comp = Component(type="graph", title="g", channels=["throttle"], options={"overlay": True})
    dlg = _ComponentEditorDialog(comp, ["throttle", "brake", "speed_ms"])

    dlg._type_combo.setCurrentIndex(dlg._type_combo.findData("xy"))
    dlg._x_combo.setCurrentIndex(dlg._x_combo.findData("speed_ms"))
    dlg._y_combo.setCurrentIndex(dlg._y_combo.findData("brake"))

    assert dlg.type == "xy"
    assert dlg.channels == ["speed_ms", "brake"]
    assert dlg.options["x"] == "speed_ms" and dlg.options["y"] == "brake"


def test_the_editor_keeps_a_type_nothing_draws_yet(qapp):
    comp = Component(type="histogram", title="h", channels=["speed_ms"])
    dlg = _ComponentEditorDialog(comp, ["speed_ms", "rpm"])

    assert dlg.type == "histogram"
    assert dlg.channels == ["speed_ms"]


def test_text_columns_are_not_offered_as_channels(studio_tab):
    tab, bus, loader = studio_tab
    # No lap loaded: the registry, so a workbook can be laid out offline.
    assert "speed_ms" in tab._available_columns()

    lap = make_lap(columns=["throttle", "brake"], extra={"car": "XFG", "ctx_track": "BL1"})
    deliver_laps(bus, loader, [lap])

    offered = tab._available_columns()
    assert {"throttle", "brake", "speed_ms"} <= set(offered)
    assert "car" not in offered and "ctx_track" not in offered


def test_a_text_channel_on_a_card_does_not_stop_the_other_cards(studio_tab):
    tab, bus, loader = studio_tab
    cards = all_cards(tab)
    first = cards[0]
    first.set_channels(["car", "throttle"])  # e.g. saved by an older version
    # Long enough to go through every code path of the trace builder.
    lap = make_lap(n=7000, extra={"car": "XFG"})

    deliver_laps(bus, loader, [lap])

    for card in cards:
        assert card.error() is None
        if card.chart() is not None:
            assert card.chart()._laps == [lap], card.component.title


def test_one_failing_card_does_not_block_the_others(studio_tab, monkeypatch):
    tab, bus, loader = studio_tab
    cards = all_cards(tab)
    bad = cards[0]
    healthy = bad.set_laps

    def boom(_laps):
        raise RuntimeError("boom")

    monkeypatch.setattr(bad, "set_laps", boom)
    messages: list[str] = []
    bus.status_message.connect(lambda text, _ms: messages.append(text))
    lap = make_lap()

    deliver_laps(bus, loader, [lap])

    assert bad.error() == "boom"
    assert not bad._error_lbl.isHidden()
    assert "boom" in bad._error_lbl.toolTip()
    for card in cards[1:]:
        assert card.error() is None
        if card.chart() is not None:
            assert card.chart()._laps == [lap], card.component.title
    assert len(messages) == 1, "said once, not on every lap event"

    # Once the card works again the marker goes away.
    monkeypatch.setattr(bad, "set_laps", healthy)
    loader.lap_loaded.emit(lap.source_path, lap)
    assert bad.error() is None
    assert bad._error_lbl.isHidden()


def test_the_xy_card_draws_one_cloud_per_lap(studio_tab):
    tab, bus, loader = studio_tab
    card = next(c for c in all_cards(tab) if c.component.type == "xy")
    assert card.xy_panel() is not None, "the G-G card is a real plot, not a placeholder"

    deliver_laps(bus, loader, [make_lap("a.csv"), make_lap("b.csv", seed=1)])

    assert card.xy_panel().point_counts() == [600, 600]


def test_err51_strings_have_spanish_entries():
    for text in (
        "XY scatter",
        "X channel",
        "Y channel",
        "An XY scatter needs one channel for each axis.",
        "This version cannot display charts of type ‘{kind}’.",
        "Could not update this chart ({error}).",
        "Could not update chart ‘{title}’ ({error}).",
        "Save all tabs and charts in this view. The lap files stay separate.",
        "Save this view under another name.",
        ("Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view."),
        "{n} (copy)",
        "‘{n}’ is reserved for a built-in view. Choose another name.",
        "A view named ‘{n}’ already exists. Replace it?",
    ):
        assert text in _ES, text


# ---------------------------------------------------------------------------
# OPT-12: edits are local and the zoom is the user's
# ---------------------------------------------------------------------------


@pytest.fixture
def shown_tab(studio_tab):
    """A visible tab with two laps loaded: ``(tab, bus, loader, laps)``.

    The charts draw only while they are on screen, so the tab is shown
    (on Qt's off-screen platform).
    """
    tab, bus, loader = studio_tab
    tab.resize(1100, 800)
    tab.show()
    laps = [make_lap("a.csv"), make_lap("b.csv", seed=1)]
    deliver_laps(bus, loader, laps)
    yield tab, bus, loader, laps
    tab.hide()


def _snapshot(tab) -> dict:
    """What must survive an edit elsewhere: objects and x-range per card."""
    state = {}
    for card in all_cards(tab):
        chart = card.chart()
        rows = {} if chart is None else dict(chart._rows)
        state[id(card)] = {
            "card": card,
            "chart": chart,
            "x_range": None if chart is None else chart.x_range(),
            "rows": rows,
            "items": {key: dict(row.items) for key, row in rows.items()},
        }
    return state


def _assert_same_range(now, then, what: str) -> None:
    if then is None:  # a card with no chart, or a chart not drawn yet
        assert now is None, what
    else:
        assert now == pytest.approx(then), what


def _assert_untouched(tab, before: dict, *, skip=()) -> None:
    after = _snapshot(tab)
    for ident, old in before.items():
        if any(old["card"] is card for card in skip):
            continue
        assert ident in after, f"{old['card'].component.title} was rebuilt"
        new = after[ident]
        assert new["chart"] is old["chart"]
        _assert_same_range(new["x_range"], old["x_range"], old["card"].component.title)
        assert new["rows"].keys() == old["rows"].keys()
        for key, row in old["rows"].items():
            assert new["rows"][key] is row
            assert new["items"][key].keys() == old["items"][key].keys()
            for item_key, item in old["items"][key].items():
                assert new["items"][key][item_key] is item


def _zoom_visible_charts(tab) -> None:
    """Give every chart on screen its own zoom, as a user would."""
    visible = tab._worksheet_widgets[tab._ws_tabs.currentIndex()][1]
    for offset, card in enumerate(visible):
        if card.chart() is not None:
            card.chart().set_x_range(400.0 + 50.0 * offset, 900.0 + 50.0 * offset)


def test_toggling_a_channel_leaves_every_other_card_alone(shown_tab):
    tab, bus, _loader, _laps = shown_tab
    _zoom_visible_charts(tab)
    cards = all_cards(tab)
    active = tab._active_card
    assert active.component.channels == ["throttle", "brake"]
    before = _snapshot(tab)
    assert before[id(active)]["rows"], "the visible card is drawn"

    bus.channels_changed.emit(["throttle", "brake", "speed_ms"])  # a tick in the dock

    assert active.component.channels == ["throttle", "brake", "speed_ms"]
    now = all_cards(tab)
    assert len(now) == len(cards) and all(a is b for a, b in zip(now, cards, strict=True))
    _assert_untouched(tab, before, skip=[active])
    # The card that was edited keeps its chart, its zoom and the traces
    # it already had; it only gains the new channel.
    old = before[id(active)]
    chart = active.chart()
    assert chart is old["chart"]
    assert chart.x_range() == pytest.approx(old["x_range"])
    for key, row in old["rows"].items():
        assert chart._rows[key] is row
        for item_key, item in old["items"][key].items():
            assert row.items[item_key] is item
    assert len(chart._rows) == len(old["rows"]) + 1


def test_structural_edits_touch_one_card_only(shown_tab, monkeypatch):
    from PySide6.QtWidgets import QDialog

    tab, _bus, _loader, _laps = shown_tab
    _zoom_visible_charts(tab)
    first, second, third, fourth = tab._worksheet_widgets[0][1]
    before = _snapshot(tab)

    tab._add_component(kind="graph")
    added = tab._worksheet_widgets[0][1][-1]
    assert tab._worksheet_widgets[0][1][:4] == [first, second, third, fourth]
    assert tab._active_card is added, "the new card is ready for the channels dock"
    _assert_untouched(tab, before)

    tab._on_card_move(first, +1)
    assert tab._worksheet_widgets[0][1] == [second, first, third, fourth, added]
    assert [c.title for c in tab._workbook.worksheets[0].components][:2] == [
        second.component.title,
        first.component.title,
    ]
    assert tab._worksheet_widgets[0][0].indexOf(first) == 1, "moved in the splitter too"
    _assert_untouched(tab, before)

    tab._on_card_remove(third)
    assert tab._worksheet_widgets[0][1] == [second, first, fourth, added]
    assert third.component not in tab._workbook.worksheets[0].components
    _assert_untouched(tab, before, skip=[third])

    # Changing a card's type replaces that card, in place.
    def to_bar(dialog) -> QDialog.DialogCode:
        dialog._type_combo.setCurrentIndex(dialog._type_combo.findData("bar"))
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(_ComponentEditorDialog, "exec", to_bar)
    tab._on_card_edit(fourth)
    replaced = tab._worksheet_widgets[0][1][2]
    assert replaced is not fourth and replaced.component is fourth.component
    assert replaced.component.type == "bar" and replaced.chart() is None
    assert tab._worksheet_widgets[0][1] == [second, first, replaced, added]
    _assert_untouched(tab, before, skip=[third, fourth])


def test_adding_and_closing_a_worksheet_keeps_the_other_pages(shown_tab, monkeypatch):
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    tab, _bus, _loader, _laps = shown_tab
    _zoom_visible_charts(tab)
    pages = tab._pages()
    before = _snapshot(tab)

    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Extra", True)))
    tab._add_worksheet()
    assert tab._pages()[:-1] == pages
    assert tab._ws_tabs.currentIndex() == len(pages)
    assert tab._workbook.worksheets[-1].title == "Extra"
    assert tab._active_card is None  # an empty worksheet
    _assert_untouched(tab, before)

    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    )
    closed = pages[1]
    tab._on_close_worksheet(1)
    assert tab._pages() == [pages[0], *pages[2:], tab._pages()[-1]]
    assert closed.worksheet not in tab._workbook.worksheets
    _assert_untouched(tab, before, skip=closed.cards)


def test_a_worksheet_is_drawn_when_it_is_first_shown(shown_tab):
    tab, _bus, _loader, laps = shown_tab
    hidden = tab._worksheet_widgets[5][1][0]  # Drivetrain > RPM
    assert hidden.component.channels == ["rpm"]

    # Its state is up to date, but no plot was built for it ...
    assert hidden.chart()._laps == laps
    assert hidden.chart()._rows == {}

    tab._ws_tabs.setCurrentIndex(5)

    # ... until the user opens the worksheet.
    assert list(hidden.chart()._rows) == ["rpm"]
    assert len(hidden.chart()._rows["rpm"].items) == 2


def test_a_new_lap_keeps_the_zoom_and_the_traces(shown_tab):
    tab, bus, loader, laps = shown_tab
    _zoom_visible_charts(tab)
    before = _snapshot(tab)
    third = make_lap("c.csv", seed=2)

    deliver_laps(bus, loader, [*laps, third])

    after = _snapshot(tab)
    for ident, old in before.items():
        new = after[ident]
        assert new["chart"] is old["chart"]
        _assert_same_range(new["x_range"], old["x_range"], old["card"].component.title)
        for key, row in old["rows"].items():
            assert new["rows"][key] is row
            for item_key, item in old["items"][key].items():
                assert row.items[item_key] is item, "the traces of the first laps are reused"
    drawn = tab._active_card.chart()
    assert any(key[0] == 2 for row in drawn._rows.values() for key in row.items)


def test_the_cursor_is_mirrored_on_the_visible_worksheet_only(shown_tab):
    tab, bus, _loader, _laps = shown_tab
    tab._ws_tabs.setCurrentIndex(5)  # draw the Drivetrain worksheet once
    tab._ws_tabs.setCurrentIndex(0)
    engine_row = tab._worksheet_widgets[5][1][0].chart()._rows["rpm"]
    shown_chart = tab._worksheet_widgets[0][1][0].chart()

    bus.cursor_moved.emit(1234.0)

    assert all(row.cursor.value() == 1234.0 for row in shown_chart._rows.values())
    assert engine_row.cursor.value() != 1234.0


def test_going_from_one_chart_to_the_next_does_not_announce_cursor_left(shown_tab, monkeypatch):
    tab, bus, _loader, _laps = shown_tab
    first, second = (card.chart() for card in tab._worksheet_widgets[0][1][:2])
    left: list[int] = []
    bus.cursor_left.connect(lambda: left.append(1))

    monkeypatch.setattr(second, "underMouse", lambda: True)  # the pointer is on the next card
    first.cursor_left.emit()
    assert left == []

    monkeypatch.setattr(second, "underMouse", lambda: False)  # it left the charts altogether
    first.cursor_left.emit()
    assert left == [1]


# ---------------------------------------------------------------------------
# RED-02: the single-chart dock this tab replaced is gone
# ---------------------------------------------------------------------------


def test_the_unused_charts_dock_is_gone():
    import importlib

    from lfs_telemetry.studio import widgets
    from lfs_telemetry.studio.charts import MultiChannelChart

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("lfs_telemetry.studio.widgets.charts_dock")
    assert not hasattr(widgets, "ChartsDock")
    assert "ChartsDock" not in widgets.__all__
    # The widget that took its place is exported instead.
    assert widgets.WorkbookTab is WorkbookTab
    assert "WorkbookTab" in widgets.__all__
    # Its only caller is gone, so the row accessor it used is too.
    assert not hasattr(MultiChannelChart, "exportable_rows")


def test_settings_of_the_old_charts_dock_are_removed(qapp, tmp_path, monkeypatch):
    from lfs_telemetry import lfs_paths
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    settings = lfs_paths.settings()
    settings.setValue("chartsdock/overlay", True)
    settings.setValue("chartsdock/normalize", False)
    settings.setValue("workbooktab/axis_kind", "time")

    tab = WorkbookTab(FakeLoader(), SignalBus())
    try:
        after = lfs_paths.settings()
        assert not after.contains("chartsdock/overlay")
        assert not after.contains("chartsdock/normalize")
        assert after.value("workbooktab/axis_kind") == "time", "nothing else is touched"
    finally:
        dispose(tab)


def test_strings_only_the_deleted_dock_used_have_no_translation_left():
    for text in (
        "Export charts",
        "No telemetry charts available to export yet.",
        "Choose folder for PNG export",
        "Choose folder for CSV export",
        "Load laps and select channels before exporting CSV.",
        "Exported {n} PNG chart(s) to {path}.",
        "Exported {n} CSV chart(s) to {path}.",
    ):
        assert text not in _ES, text


# ---------------------------------------------------------------------------
# MEJ-12: export, lap legend, reset zoom, Link X, rename
# ---------------------------------------------------------------------------


def _user_zoom(chart, lo: float, hi: float) -> None:
    """What a wheel turn or a drag on one of the chart's rows does."""
    view = chart._all_rows()[-1].view()
    view.setXRange(lo, hi, padding=0)
    view.sigRangeChangedManually.emit([True, False])


def _answer_file_dialog(monkeypatch, path, *, during_dialog=None) -> list[str]:
    """Make the save dialog return ``path``; collect the suggested files."""
    from PySide6.QtWidgets import QFileDialog

    suggested: list[str] = []

    def choose(dialog):
        suggested.append(Path(dialog.selectedFiles()[0]).name)
        if during_dialog is not None:
            during_dialog()
        if path is None:
            return QFileDialog.DialogCode.Rejected
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.selectFile(str(path))
        return QFileDialog.DialogCode.Accepted

    monkeypatch.setattr(QFileDialog, "exec", choose)
    return suggested


def test_export_png_writes_an_image_of_the_active_card(shown_tab, tmp_path, qapp):
    from PySide6.QtGui import QImage

    tab, _bus, _loader, _laps = shown_tab
    qapp.processEvents()
    card = tab._active_card
    target = tmp_path / "card.png"

    assert tab.export_active_card_png(target) is True

    image = QImage(str(target))
    assert not image.isNull()
    # The plots of the card (not its buttons) under a heading.
    body = card._body
    assert image.width() >= body.width() and image.height() > body.height() + 60
    colours = {
        image.pixel(x, y)
        for x in range(0, image.width(), 7)
        for y in range(image.height() - body.height(), image.height() - 20, 5)
    }
    assert len(colours) > 3, "the plot is in the picture, not a blank rectangle"
    # What the heading says is also in the file, for a program that reads it.
    told = image.text("Description")
    assert card.component.title in told
    assert "a" in told.splitlines()[-3] and tr("reference lap") in told
    lap_time = format_lap_time_s(_laps[0].facts.lap_time_s)
    assert tr("lap time {time}").format(time=lap_time) in told
    assert tr("X axis: distance on the lap in metres, 0 at the finish line") in told


def test_export_png_of_the_whole_worksheet_has_the_delta_and_every_card(shown_tab, tmp_path, qapp):
    from PySide6.QtGui import QImage

    tab, _bus, _loader, _laps = shown_tab
    qapp.processEvents()
    one, whole = tmp_path / "card.png", tmp_path / "sheet.png"
    assert tab.export_active_card_png(one) and tab.export_worksheet_png(whole)

    cards = tab._worksheet_widgets[0][1]
    bodies = sum(card._body.height() for card in cards)
    image = QImage(str(whole))
    assert image.height() > bodies + tab._delta_chart.height(), "the delta strip and all cards"
    assert image.height() > QImage(str(one)).height()
    told = image.text("Description")
    assert tab._ws_tabs.tabText(0) in told.splitlines()[0]


def _read_export(path):
    """An exported CSV: ``(the lines of its heading, the table)``."""
    import pandas as pd

    text = Path(path).read_text(encoding="utf-8")
    heading = [line[2:] for line in text.splitlines() if line.startswith("#")]
    return heading, pd.read_csv(path, comment="#")


def test_export_csv_writes_every_visible_sample_of_a_graph(shown_tab, tmp_path):
    import numpy as np

    tab, _bus, _loader, laps = shown_tab
    card = tab._active_card
    assert card.component.channels == ["throttle", "brake"]
    card.chart().set_x_range(1000.0, 1500.0)
    target = tmp_path / "data.csv"

    rows = tab.export_active_card_csv(target)

    heading, frame = _read_export(target)
    assert rows == len(frame) > 100
    lap_col, x_col = tr("lap"), tr("Distance [m]")
    throttle, brake = (f"{channel_label(c)} [%]" for c in ("throttle", "brake"))
    assert list(frame.columns) == [lap_col, x_col, throttle, brake], "names and units, no ids"
    assert list(frame[lap_col].unique()) == ["a", "b"]
    for name, lap in zip(("a", "b"), laps, strict=True):
        distance = lap.raw["current_lap_dist_m"].to_numpy()
        inside = (distance >= 1000.0) & (distance <= 1500.0)
        part = frame[frame[lap_col] == name]
        assert len(part) == inside.sum()
        np.testing.assert_allclose(part[x_col], distance[inside], atol=5e-4)
        # Per cent, to a tenth: the capture stores a fraction of 1.
        stored = lap.enriched["brake"].to_numpy()[inside]
        np.testing.assert_allclose(part[brake], np.round(stored * 100.0, 1), atol=1e-9)

    # The heading says what the table is, lap by lap and column by column.
    assert heading[0].startswith("LFS Race Engineer")
    assert tr("Title: {title}").format(title=card.component.title) in heading
    told = "\n".join(heading)
    assert tr("from {lo} to {hi} {unit}").format(lo="1000", hi="1500", unit="m") in told
    assert f"  a · {tr('reference lap')}" in told and "  b · " in told
    column_lines = [line for line in heading if line.startswith(f"  {brake} = ")]
    assert len(column_lines) == 1
    assert (
        tr("(capture column: {column}, stored in {unit})").format(column="brake", unit="0..1")
        in column_lines[0]
    )
    assert "(0..1)" not in column_lines[0].split("(")[0], "no range in the stored unit"


def test_export_compact_csv_is_one_row_every_five_metres_with_the_delta(shown_tab, tmp_path):
    import numpy as np

    tab, _bus, _loader, laps = shown_tab
    card = tab._active_card
    assert card.component.channels == ["throttle", "brake"]
    target = tmp_path / "compact.csv"

    rows = tab.export_compact_csv(target, whole_worksheet=False)

    heading, frame = _read_export(target)
    lap_col, x_col = tr("lap"), tr("Distance [m]")
    assert rows == len(frame)
    assert list(frame.columns)[:4] == [lap_col, x_col, tr("Lap clock [s]"), tr("Δt vs ref [s]")]
    for name in ("a", "b"):
        part = frame[frame[lap_col] == name]
        np.testing.assert_allclose(np.diff(part[x_col]), 5.0)
        assert len(part) == 601, "3000 m in steps of 5 m"
    reference = frame[frame[lap_col] == "a"]
    assert (reference[tr("Δt vs ref [s]")] == 0.0).all()
    # The mean of the samples of the step, in per cent.
    throttle = f"{channel_label('throttle')} [%]"
    position = laps[0].raw["current_lap_dist_m"].to_numpy()
    step = (position >= 100.0) & (position < 105.0)
    wanted = round(float(laps[0].enriched["throttle"].to_numpy()[step].mean()) * 100.0, 1)
    got = float(reference[reference[x_col] == 100.0][throttle].iloc[0])
    assert got == pytest.approx(wanted)
    assert any(line.startswith(tr("Content: {content}").format(content="")) for line in heading)

    # The whole worksheet: the channels of every graph on it, once each.
    assert tab.export_compact_csv(tmp_path / "sheet.csv", whole_worksheet=True) == rows
    _heading, sheet = _read_export(tmp_path / "sheet.csv")
    wanted_columns = {
        channel_label(ch) for c in tab._worksheet_widgets[0][1] for ch in c.component.channels
    }
    assert {column.split(" [")[0] for column in sheet.columns[4:]} == wanted_columns


def test_export_csv_of_a_bar_and_of_an_xy_card(shown_tab, tmp_path):
    import numpy as np

    tab, _bus, _loader, laps = shown_tab
    bar = next(c for c in all_cards(tab) if c.component.type == "bar")
    xy = next(c for c in all_cards(tab) if c.component.type == "xy")

    tab._set_active_card(bar)
    assert tab.export_active_card_csv(tmp_path / "bar.csv") == 2
    heading, means = _read_export(tmp_path / "bar.csv")
    first = bar.component.channels[0]
    assert list(means.columns) == [
        tr("lap"),
        *[f"{channel_label(ch)} [°C]" for ch in bar.component.channels],
    ]
    assert list(means[tr("lap")]) == ["a", "b"]
    np.testing.assert_allclose(
        means[f"{channel_label(first)} [°C]"],
        [round(float(lap.enriched[first].mean()), 1) for lap in laps],
    )
    content = tr("the mean of each channel over the lap, one row per lap")
    assert tr("Content: {content}").format(content=content) in heading
    x_axis = tr("X axis: distance on the lap in metres, 0 at the finish line")
    assert not any(line.startswith(x_axis) for line in heading), "bars have no x-axis of the lap"

    tab._set_active_card(xy)
    assert tab.export_active_card_csv(tmp_path / "xy.csv") == 1200
    _heading, points = _read_export(tmp_path / "xy.csv")
    assert list(points.columns) == [
        tr("lap"),
        f"{channel_label('accel_lat_mps2')} [g]",
        f"{channel_label('accel_long_mps2')} [g]",
    ]


def test_export_actions_fit_a_narrow_workbook_and_expand_again(shown_tab, qapp):
    from PySide6.QtWidgets import QToolButton

    tab, _bus, _loader, _laps = shown_tab
    buttons = (tab._export_png_btn, tab._export_csv_btn)
    labels = [tr("Export PNG…"), tr("Export CSV…")]
    assert [btn.text() for btn in buttons] == labels
    minimum = tab.minimumSizeHint().width()
    tab.resize(minimum, tab.height())
    qapp.processEvents()
    assert tab.width() == minimum
    assert [btn.text() for btn in buttons] == ["PNG", "CSV"]
    assert [btn.accessibleName() for btn in buttons] == labels
    assert [len(btn.menu().actions()) for btn in buttons] == [2, 3]
    assert tab._reset_zoom_btn.geometry().right() < buttons[0].x()
    assert buttons[0].geometry().right() < buttons[1].x()
    for button in buttons:
        assert button.popupMode() == QToolButton.ToolButtonPopupMode.MenuButtonPopup
        assert button.isVisible() and button.width() >= button.sizeHint().width()
        assert button.parentWidget().rect().contains(button.geometry())

    tab.resize(1100, tab.height())
    qapp.processEvents()
    assert [btn.text() for btn in buttons] == labels


def test_the_export_buttons_ask_for_a_file_and_complete_its_name(shown_tab, tmp_path, monkeypatch):
    tab, bus, _loader, _laps = shown_tab
    messages: list[str] = []
    bus.status_message.connect(lambda text, _ms: messages.append(text))

    suggested = _answer_file_dialog(monkeypatch, tmp_path / "picture")
    tab._export_png_btn.click()
    assert (tmp_path / "picture.png").is_file()
    # Suggested next to the laps, named after the card.
    title = tr("Throttle + Brake")  # the first component of the Default template
    assert suggested == [str(Path(f"{title}.png"))]

    suggested = _answer_file_dialog(monkeypatch, tmp_path / "table.CSV")
    tab._export_csv_btn.click()
    assert (tmp_path / "table.CSV").is_file()
    assert suggested == [str(Path(f"{title}.csv"))]
    assert len(messages) == 2 and all(title in text for text in messages)

    # Cancelling the dialog writes nothing.
    _answer_file_dialog(monkeypatch, None)
    tab._export_png_btn.click()
    tab._export_csv_btn.click()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["picture.png", "table.CSV"]


@pytest.mark.parametrize("kind", ["samples", "compact", "compact_tab", "chart_png", "tab_png"])
def test_export_keeps_the_view_from_before_the_dialog(shown_tab, tmp_path, monkeypatch, kind):
    from PySide6.QtGui import QImage

    tab, bus, loader, _laps = shown_tab
    target = tmp_path / ("before.png" if kind.endswith("png") else "before.csv")
    messages = []
    bus.status_message.connect(lambda text, _ms: messages.append(text))

    def change_selection():
        if kind == "samples":
            bus.laps_selected.emit([])
        else:
            deliver_laps(bus, loader, [make_lap("replacement.csv", n=120)])

    _answer_file_dialog(monkeypatch, target, during_dialog=change_selection)
    if kind == "samples":
        tab._action_export_csv()
    elif kind.startswith("compact"):
        tab._action_export_compact(whole_worksheet=kind == "compact_tab")
    elif kind == "chart_png":
        tab._action_export_png()
    else:
        tab._action_export_worksheet_png()

    assert target.is_file() and str(target) in messages[-1]
    if target.suffix == ".csv":
        heading, frame = _read_export(target)
        assert frame[tr("lap")].unique().tolist() == ["a", "b"]
        description = "\n".join(heading)
    else:
        description = QImage(str(target)).text("Description")
    assert f"a · {tr('reference lap')}" in description and "b · " in description
    assert "replacement" not in description


def test_export_only_writes_the_path_confirmed_in_the_dialog(shown_tab, tmp_path, monkeypatch):
    tab, _bus, _loader, _laps = shown_tab
    existing = tmp_path / "session.12.csv"
    existing.write_text("original", encoding="utf-8")
    chosen = tmp_path / "session.12"
    _answer_file_dialog(monkeypatch, chosen)
    tab._action_export_csv()
    assert existing.read_text(encoding="utf-8") == "original"
    assert len(_read_export(chosen)[1]) == 1200


def test_export_never_reports_success_if_the_writer_returns_zero(shown_tab, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from lfs_telemetry.studio import export

    tab, bus, _loader, _laps = shown_tab
    target = tmp_path / "empty.csv"
    messages, warnings = [], []
    bus.status_message.connect(lambda text, _ms: messages.append(text))
    monkeypatch.setattr(
        QMessageBox, "warning", staticmethod(lambda _p, _t, msg: warnings.append(msg))
    )
    monkeypatch.setattr(export, "write_csv", lambda *_args, **_kw: 0)
    _answer_file_dialog(monkeypatch, target)
    tab._action_export_csv()
    assert not target.exists() and not messages
    assert warnings == [tr("Could not write {path}.").format(path=target)]


def test_export_csv_with_nothing_to_export_says_so(studio_tab, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    tab, _bus, _loader = studio_tab
    told: list[str] = []
    monkeypatch.setattr(
        QMessageBox,
        "information",
        staticmethod(lambda _p, _t, text, *a, **k: told.append(text)),
    )
    # No lap is loaded: the file dialog must not even open (it is guarded).
    tab._action_export_csv()

    nothing = tr("Load a lap and select channels before exporting.")
    assert told == [nothing]
    assert tab.export_active_card_csv(tmp_path / "none.csv") == 0
    assert not (tmp_path / "none.csv").exists()

    # Laps but no channels is nothing to export either (graph and bar).
    deliver_laps(_bus, _loader, [make_lap(columns=["throttle"])])
    for kind in ("graph", "bar"):
        tab._add_component(kind=kind)
        assert tab._active_card.component.channels == []
        tab._action_export_csv()
        assert tab.export_active_card_csv(tmp_path / "none.csv") == 0
    assert told == [nothing] * 3
    assert not (tmp_path / "none.csv").exists()


def test_the_legend_names_the_laps_and_marks_the_reference(shown_tab):
    tab, bus, loader, laps = shown_tab

    assert tab._legend.lap_names() == ["a", "b"]
    assert tab._legend.reference_name() == "a"
    assert tr(" (ref)") in tab._legend.text()

    deliver_laps(bus, loader, [laps[1]])  # one lap: nothing to refer to
    assert tab._legend.lap_names() == ["b"]
    assert tab._legend.reference_name() is None

    bus.laps_selected.emit([])
    assert tab._legend.lap_names() == []


def test_reset_zoom_shows_the_whole_lap_on_the_worksheet(shown_tab):
    tab, _bus, _loader, _laps = shown_tab
    charts = [c.chart() for c in tab._worksheet_widgets[0][1]]
    _zoom_visible_charts(tab)
    assert not any(chart.x_is_auto() for chart in charts)

    tab._reset_zoom_btn.click()

    for chart in charts:
        assert chart.x_is_auto() is True
        assert chart.x_range() == pytest.approx((0.0, 3000.0))


def test_link_x_keeps_the_graphs_of_a_worksheet_together(shown_tab):
    tab, _bus, _loader, _laps = shown_tab
    assert tab._link_chk.isChecked(), "linked unless the user says otherwise"
    first, second, third, fourth = (c.chart() for c in tab._worksheet_widgets[0][1])
    elsewhere = tab._worksheet_widgets[1][1][0].chart()

    _user_zoom(second, 500.0, 900.0)

    for chart in (first, second, third, fourth):
        assert chart.x_range() == pytest.approx((500.0, 900.0))
        assert chart.x_is_auto() is False
    assert elsewhere.x_is_auto() is True, "another worksheet keeps its own zoom"

    # A double click on one graph takes the worksheet back to the whole lap.
    third.reset_zoom()
    third.zoom_reset.emit()
    for chart in (first, second, third, fourth):
        assert chart.x_is_auto() is True

    # A component added to the worksheet joins its zoom.
    _user_zoom(first, 100.0, 300.0)
    tab._add_component(kind="graph")
    assert tab._active_card.chart().x_range() == pytest.approx((100.0, 300.0))


def test_link_x_can_be_turned_off_and_is_remembered(shown_tab, tmp_path):
    from lfs_telemetry import lfs_paths

    tab, _bus, _loader, _laps = shown_tab
    first, second = (c.chart() for c in tab._worksheet_widgets[0][1][:2])

    tab._link_chk.setChecked(False)
    _user_zoom(first, 500.0, 900.0)

    assert second.x_is_auto() is True
    assert str(lfs_paths.settings().value("workbooktab/link_x")).lower() == "false"
    again = WorkbookTab(FakeLoader(), SignalBus())
    try:
        assert again._link_chk.isChecked() is False
    finally:
        dispose(again)

    # Turning it on again lines the worksheet up with the active card.
    tab._set_active_card(tab._worksheet_widgets[0][1][0])
    tab._link_chk.setChecked(True)
    assert second.x_range() == pytest.approx((500.0, 900.0))


def test_a_click_on_a_graph_makes_its_card_the_active_one(shown_tab):
    tab, _bus, _loader, _laps = shown_tab
    first, second = tab._worksheet_widgets[0][1][:2]
    assert tab._active_card is first

    second.chart().clicked.emit()

    assert tab._active_card is second
    assert second.is_active() and not first.is_active()


def test_a_worksheet_is_renamed_from_its_tab(tab, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    prompts: list[str] = []

    def ask(_parent, _title, _label, *_a, text="", **_k):
        prompts.append(text)
        return ("  Qualifying  ", True)

    monkeypatch.setattr(QInputDialog, "getText", staticmethod(ask))
    before = tab._workbook.worksheets[1].title

    tab._ws_tabs.tabBarDoubleClicked.emit(1)  # a double click on the second tab

    assert prompts == [before], "the current name is offered for editing"
    assert tab._ws_tabs.tabText(1) == "Qualifying"
    assert tab._workbook.worksheets[1].title == "Qualifying"
    assert tab._dirty is True

    # The empty part of the tab bar is not a worksheet; an empty or
    # unchanged name changes nothing.
    tab._mark_clean()
    tab._ws_tabs.tabBarDoubleClicked.emit(-1)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("", True)))
    tab._rename_worksheet(1)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Qualifying", True)))
    tab._rename_worksheet(1)
    assert tab._ws_tabs.tabText(1) == "Qualifying"
    assert tab._dirty is False


def test_the_tab_context_menu_renames_and_closes_a_worksheet(shown_tab, monkeypatch):
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    tab, _bus, _loader, _laps = shown_tab
    bar = tab._ws_tabs.tabBar()
    offered: list[list[str]] = []

    def pick(position: int):
        # Stands in for the user choosing the entry at ``position``.
        def popup(menu, _global_pos):
            offered.append([action.text() for action in menu.actions()])
            return menu.actions()[position]

        return popup

    monkeypatch.setattr(tab, "_popup", pick(0))
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("Race", True)))
    tab._on_tab_bar_menu(bar.tabRect(2).center())
    assert offered[-1] == [tr("Rename tab…"), tr("Close tab")]
    assert tab._ws_tabs.tabText(2) == "Race"
    assert tab._workbook.worksheets[2].title == "Race"

    monkeypatch.setattr(tab, "_popup", pick(1))
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    )
    tab._on_tab_bar_menu(bar.tabRect(2).center())
    assert "Race" not in [ws.title for ws in tab._workbook.worksheets]

    # Away from the tabs there is no worksheet to act on: no menu.
    monkeypatch.setattr(tab, "_popup", lambda *_a: pytest.fail("no menu off the tabs"))
    tab._on_tab_bar_menu(QPoint(-5, -5))


def test_the_tab_follows_an_axis_kind_set_elsewhere(studio_tab):
    from lfs_telemetry import lfs_paths

    tab, bus, _loader = studio_tab
    seen: list[str] = []
    bus.x_axis_changed.connect(seen.append)
    assert tab.axis_kind() == "distance"

    bus.x_axis_changed.emit("time")  # e.g. another widget switching the axis

    assert tab.axis_kind() == "time"
    assert tab._axis_combo.currentData() == "time"
    assert all(c.chart()._axis_kind == "time" for c in all_cards(tab) if c.chart() is not None)
    assert seen == ["time"], "followed without announcing it again"
    assert lfs_paths.settings().value("workbooktab/axis_kind") is None, "not the user's choice"

    # The user's own choice is still announced once and remembered.
    tab._axis_combo.setCurrentIndex(0)
    assert seen == ["time", "distance"]
    assert lfs_paths.settings().value("workbooktab/axis_kind") == "distance"


def test_mej12_strings_have_spanish_entries():
    for text in (
        "Delete this saved view. Built-in views cannot be deleted.",
        "Delete view",
        "Delete the saved view ‘{n}’? This cannot be undone.",
        "Could not delete the view ({err}).",
        "Deleted view ‘{n}’.",
        "Rename tab",
        "Rename tab…",
        "Double-click a tab to rename it. Drag to reorder.",
        "Link X",
        "Zoom and pan all graphs on this tab together.",
        "Reset zoom",
        ("Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom."),
        "Export PNG\u2026",
        "Export CSV\u2026",
        "Save an image of the active chart with the car, track, laps and lap times.",
        (
            "Save the active chart as a table with lap names, units and column details. "
            "Line graphs include each visible sample."
        ),
        "Export",
        "Select a chart to export first.",
        "Load a lap and select channels before exporting.",
        "Export chart as PNG",
        "PNG image (*.png)",
        "Export chart data as CSV",
        "CSV file (*.csv)",
        "Exported \u2018{title}\u2019 to {path}.",
        "Could not write {path}.",
        " (ref)",
        "Lap colours apply to lanes with a single channel. Lanes shared by "
        "several channels use one colour per channel and the line style "
        "shown here for each lap.",
    ):
        assert text in _ES, text


# ---------------------------------------------------------------------------
# The delta to the reference lap is shown once
# ---------------------------------------------------------------------------


def test_the_delta_is_one_strip_above_the_worksheets_not_a_row_of_every_card(shown_tab, qapp):
    tab, bus, loader, laps = shown_tab
    qapp.processEvents()

    strip = tab._delta_chart
    assert tab._delta_strip.isVisible()
    assert strip._delta_row is not None and sorted(strip._delta_row.items) == [(1, "__delta__")]
    charts = [card.chart() for card in all_cards(tab) if card.chart() is not None]
    assert charts and all(chart._delta_row is None for chart in charts)

    # One lap: nothing to compare, no strip.
    deliver_laps(bus, loader, laps[:1])
    assert not tab._delta_strip.isVisible()

    # Two laps by time: no delta against time either.
    deliver_laps(bus, loader, laps)
    assert tab._delta_strip.isVisible()
    tab._axis_combo.setCurrentIndex(tab._axis_combo.findData("time"))
    assert not tab._delta_strip.isVisible()


def test_the_delta_strip_follows_the_zoom_and_the_cursor_of_the_worksheet(shown_tab, qapp):
    tab, bus, _loader, _laps = shown_tab
    qapp.processEvents()
    strip = tab._delta_chart
    first, second = (c.chart() for c in tab._worksheet_widgets[0][1][:2])

    _user_zoom(second, 500.0, 900.0)
    assert strip.x_range() == pytest.approx((500.0, 900.0))

    # And the other way round: zooming the strip moves the worksheet.
    _user_zoom(strip, 1000.0, 1400.0)
    assert first.x_range() == pytest.approx((1000.0, 1400.0))
    assert second.x_range() == pytest.approx((1000.0, 1400.0))

    tab._reset_zoom_btn.click()
    assert strip.x_is_auto() and first.x_is_auto()

    bus.cursor_moved.emit(1234.0)
    assert strip._delta_row.cursor.isVisible()
    assert strip._delta_row.cursor.value() == pytest.approx(1234.0)
    bus.cursor_left.emit()
    assert not strip._delta_row.cursor.isVisible()


def test_the_delta_strip_takes_the_zoom_of_the_worksheet_that_comes_on_screen(shown_tab, qapp):
    tab, _bus, _loader, _laps = shown_tab
    qapp.processEvents()
    strip = tab._delta_chart
    _user_zoom(tab._worksheet_widgets[0][1][0].chart(), 500.0, 900.0)
    assert strip.x_range() == pytest.approx((500.0, 900.0))

    tab._ws_tabs.setCurrentIndex(1)  # a worksheet nobody has zoomed

    assert strip.x_is_auto()

    tab._ws_tabs.setCurrentIndex(0)
    assert strip.x_range() == pytest.approx((500.0, 900.0))


def test_the_plot_of_the_delta_strip_is_as_wide_as_those_of_the_cards(shown_tab, qapp):
    from PySide6.QtCore import QPoint

    tab, _bus, _loader, _laps = shown_tab
    for _ in range(4):
        qapp.processEvents()
    strip = tab._delta_chart
    card_chart = tab._worksheet_widgets[0][1][0].chart()

    def span(chart) -> tuple[int, int]:
        left = chart.mapTo(tab, QPoint(0, 0)).x()
        return left, left + chart.width()

    assert span(strip) == span(card_chart), "one crosshair is one straight line"


def test_a_card_header_names_its_channels_as_the_channel_list_does(shown_tab):
    tab, _bus, _loader, _laps = shown_tab
    card = next(c for c in all_cards(tab) if c.component.channels == ["throttle", "brake"])

    assert card._channels_lbl.text() == f"{channel_label('throttle')}, {channel_label('brake')}"
    assert card._channels_lbl.toolTip() == "throttle, brake", "the column names, on demand"


@pytest.fixture
def linked_channels(studio_tab, qapp):
    from lfs_telemetry.studio.widgets.channels_dock import ChannelsDock

    tab, bus, loader = studio_tab
    dock = ChannelsDock(bus)
    tab.attach_channels(dock)
    tab.resize(580, 650)
    dock.resize(300, 610)
    tab.show()
    dock.show()
    qapp.processEvents()
    yield tab, bus, loader, dock
    dispose(dock)


def test_blank_view_accepts_a_channel_from_the_first_click(linked_channels, qapp):
    from PySide6.QtCore import Qt

    tab, bus, loader, dock = linked_channels
    deliver_laps(bus, loader, [make_lap()])
    tab._wb_combo.setCurrentIndex(tab._wb_combo.findData("builtin:Blank"))
    qapp.processEvents()
    card = tab._active_card
    assert card._empty_hint.isVisible()
    assert not tab._dirty
    dock._model._items["rpm"][0].setCheckState(Qt.CheckState.Checked)
    qapp.processEvents()
    assert not card._empty_hint.isVisible() and card.chart().isVisible()
    assert card.component.channels == ["rpm"]
    assert tab._dirty


def test_cursor_reads_active_channels_and_only_changes_the_compared_column(linked_channels, qapp):
    from lfs_telemetry.studio.widgets._format import EMDASH

    tab, bus, loader, dock = linked_channels
    laps = [
        make_lap(f"{i}.csv", columns=["throttle"], extra={"throttle": x})
        for i, x in enumerate((0.125, 0.235, 0.875))
    ]
    deliver_laps(bus, loader, laps)
    qapp.processEvents()
    read = tab._readout
    assert read.isVisible() and read._pick.isVisible()
    assert dock._model._items["speed_ms"][1].text() == "km/h"
    before = tab._active_card
    bus.cursor_moved.emit(225.0)
    assert read._table.headerItem().text(0) == "225.0 m"
    assert read._rows[0].text(1) == "12.5 %"
    assert read._rows[0].text(2) == "23.5 %"
    assert read._rows[1].text(1) == EMDASH, "an absent channel has no value"
    bus.cursor_left.emit()
    read._pick.setCurrentIndex(1)
    assert read._rows[0].text(2) == "87.5 %"
    assert read._rows[0].text(1) == "12.5 %"
    assert tab._active_card is before and not tab._dirty
    assert tab._ordered_loaded_laps() == laps
    bus.x_axis_changed.emit("time")
    assert read._rows[0].text(2) == EMDASH
    bus.cursor_moved.emit(15.125)
    assert read._table.headerItem().text(0) == "15.125 s"
    assert read._rows[0].text(2) == "87.5 %"
    bus.cursor_moved.emit(62.0)
    assert read._rows[0].text(2) == EMDASH
    bus.laps_selected.emit([laps[2].source_path])
    assert read._table.isColumnHidden(2) and read._pick.isHidden()
    assert read._rows[0].text(1) == EMDASH
    bus.cursor_moved.emit(2.0)
    assert read._rows[0].text(1) == "87.5 %"
    bus.laps_selected.emit([])
    assert read.isHidden() and not dock._model.available_columns()


def test_add_menu_uses_existing_card_types_and_restricts_xy_to_two_axes(linked_channels, qapp):
    tab, bus, loader, dock = linked_channels
    deliver_laps(bus, loader, [make_lap()])
    add = tab._add_btn.menu().actions()
    assert [a.text() for a in add if not a.isSeparator()] == [
        tr("Graph"),
        tr("Bar"),
        tr("XY scatter"),
        tr("Tab"),
    ]
    add[2].trigger()
    card = tab._active_card
    assert card.component.type == "xy" and dock._channel_limit == 2
    dock.apply_friction_circle()
    assert len(card.component.channels) == 2
    assert card.xy_panel().channels() == tab._readout._columns == card.component.channels
    assert [card.component.options[key] for key in ("x", "y")] == card.component.channels
    add[0].trigger()
    assert tab._active_card.component.type == "graph" and dock._channel_limit == 8
    assert tab._readout.isHidden()
    dock.apply_defaults()
    qapp.processEvents()
    assert tab._readout.isVisible() and len(tab._readout._rows) > 2
    assert tab._readout._table.verticalScrollBar().maximum() == 0
    assert dock._view.height() > 100


def test_delta_visibility_and_toolbar_at_small_width(shown_tab, qapp):
    tab, bus, _loader, _laps = shown_tab
    tab.resize(510, 640)
    qapp.processEvents()
    for control in (tab._add_btn, tab._save_btn, tab._axis_combo, tab._delta_btn):
        assert control.isVisible()
        assert control.parentWidget().rect().contains(control.geometry())
    assert tab._delta_strip.isVisible()
    tab._delta_btn.click()
    bus.x_axis_changed.emit("time")
    assert tab._delta_btn.isHidden()
    bus.x_axis_changed.emit("distance")
    assert tab._delta_btn.isVisible() and tab._delta_strip.isHidden()
    tab._delta_btn.click()
    assert tab._delta_strip.isVisible()
    assert not tab._dirty, "the delta is only a display option"


def test_bar_header_can_switch_between_lap_mean_and_cursor(shown_tab):
    from PySide6.QtWidgets import QCheckBox

    tab, bus, _loader, _laps = shown_tab
    tab._add_component("bar")
    bar = tab._active_card
    bus.channels_changed.emit(["speed_ms"])
    bus.cursor_moved.emit(12.0)
    assert bar._bar.bar_cursor() is None
    checkbox = bar._header.findChild(QCheckBox)
    checkbox.click()
    assert bar.component.options["at_cursor"] is True
    assert bar._bar.bar_cursor() == (12.0, "distance")
    checkbox.click()
    assert bar._bar.bar_cursor() is None


def test_solo_chart_is_temporary_and_keeps_the_worksheet_export(shown_tab, qapp, tmp_path):
    tab, _bus, _loader, _laps = shown_tab
    page = tab._current_page()
    card = page.cards[1]
    tab._set_active_card(card)
    card.chart().set_x_range(125, 580)
    # Let the flag strip and the chart axes finish negotiating their sizes.
    for _ in range(4):
        qapp.processEvents()
    before = page.splitter.sizes()
    tab._solo_btn.click()
    qapp.processEvents()
    assert [item for item in page.cards if item.isVisible()] == [card]
    assert card.height() > before[1]
    assert tab.export_worksheet_png(tmp_path / "whole.png")
    assert [item for item in page.cards if item.isVisible()] == [card]
    tab._solo_btn.click()
    for _ in range(4):
        qapp.processEvents()
    assert all(item.isVisible() for item in page.cards)
    assert page.splitter.sizes() == pytest.approx(before, abs=2)
    assert card.chart().x_range() == pytest.approx((125, 580))
    tab._solo_btn.click()
    tab._ws_tabs.setCurrentIndex(1)
    assert not tab._solo_btn.isChecked()
    tab._ws_tabs.setCurrentIndex(0)
    assert all(item.isVisible() for item in page.cards)
    assert not tab._dirty
