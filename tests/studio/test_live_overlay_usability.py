"""Overlay usability (MEJ-11).

The overlay windows could not be locked: they always took the clicks
that were meant for the game, a stray right click reset the size of the
module under the pointer, and without the compatibility mode a click on
a module took the keyboard focus from LFS. Which modules were ticked and
most of their settings were forgotten when Studio closed, and the
session window pushed its height back up with every snapshot.

The click-through itself is the window system's doing (on Windows
``WS_EX_TRANSPARENT``, set by Qt for ``WindowTransparentForInput``):
the tests check the flags, not the behaviour of the operating system.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QGroupBox, QLabel, QScrollArea

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_tab import _DESCRIPTIONS, _GROUPS, _MODULES, LiveTab
from tests.studio._live_fixtures import dispose, real_snapshot, show

_NO_FOCUS = Qt.WindowType.WindowDoesNotAcceptFocus
_CLICK_THROUGH = Qt.WindowType.WindowTransparentForInput


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def make_tab(qapp):
    """Build Live tabs on the same settings: each one is "the next start"."""
    tabs: list[LiveTab] = []

    def build() -> LiveTab:
        tab = LiveTab(CaptureRunner(), SignalBus())
        tabs.append(tab)
        return tab

    try:
        yield build
    finally:
        for tab in tabs:
            tab.shutdown()
        dispose(*tabs)


def _mouse(
    kind: QEvent.Type,
    win,
    pos: QPoint,
    button: Qt.MouseButton = Qt.MouseButton.LeftButton,
) -> QMouseEvent:
    held = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else button
    return QMouseEvent(
        kind,
        QPointF(pos),
        QPointF(win.mapToGlobal(pos)),
        button,
        held,
        Qt.KeyboardModifier.NoModifier,
    )


def _drag_corner(win, to: QPoint) -> None:
    """What the user does to resize a module: drag its bottom-right corner."""
    corner = QPoint(win.width() - 4, win.height() - 4)
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, corner))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, to))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, to))


def _grid(n: int) -> dict:
    """The real snapshot with *n* classified cars."""
    snap = real_snapshot()
    rows = snap["standings"]
    while len(rows) < n:
        rows.append(dict(rows[1], pos=len(rows) + 1, plid=100 + len(rows), view=False))
    snap["standings"] = rows[:n]
    return snap


# ---------------------------------------------------------------------------
# Focus and click-through
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("compat", [True, False])
def test_overlay_windows_never_take_the_focus(qapp, compat):
    """Without the compatibility mode the flag was missing: a click stole the focus."""
    settings().setValue("overlay/fullscreen_compat", compat)
    for _mid, _label, factory in _MODULES:
        win = factory(LiveDataSource(), 0.85)
        try:
            assert win.windowFlags() & _NO_FOCUS
            assert win.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            assert not win.windowFlags() & _CLICK_THROUGH
            assert win.hasMouseTracking(), "needed for the resize cursor over the corner"
        finally:
            win.deleteLater()


def test_locking_makes_every_module_transparent_for_input(make_tab):
    tab = make_tab()
    tab._checkboxes["gear"].setChecked(True)
    tab._checkboxes["radar"].setChecked(True)
    gear, radar = tab._widgets["gear"], tab._widgets["radar"]
    place = gear.geometry()

    tab._lock.setChecked(True)

    for win in (gear, radar):
        assert win.windowFlags() & _CLICK_THROUGH
        assert win.windowFlags() & _NO_FOCUS
        assert win.isVisible(), "changing the flags must not take the module off screen"
        assert win.is_locked
    assert gear.geometry() == place

    # A module opened while locked is locked as well.
    tab._checkboxes["speed"].setChecked(True)
    assert tab._widgets["speed"].windowFlags() & _CLICK_THROUGH

    tab._lock.setChecked(False)
    for win in (gear, radar, tab._widgets["speed"]):
        assert not win.windowFlags() & _CLICK_THROUGH
        assert win.isVisible()


def test_locking_keeps_the_data_on_screen(qapp):
    """Re-creating the window for the new flags must not look like hiding it."""
    source = LiveDataSource()
    win = show(lm.SpeedWindow(source))
    try:
        source.feed(real_snapshot())
        win.set_locked(True)
        assert source.is_running and not source.is_stale
        assert win._value_text() == "27"
        win.set_locked(False)
        assert win._value_text() == "27"
    finally:
        dispose(win)


def test_lock_is_remembered(make_tab):
    tab = make_tab()
    tab._checkboxes["gear"].setChecked(True)
    tab._lock.setChecked(True)
    tab.shutdown()

    again = make_tab()
    assert again._lock.isChecked()
    assert again._widgets["gear"].windowFlags() & _CLICK_THROUGH


# ---------------------------------------------------------------------------
# Mouse
# ---------------------------------------------------------------------------


def test_right_click_no_longer_resets_the_size(qapp):
    win = show(lm.RadarWindow(LiveDataSource()))
    try:
        _drag_corner(win, QPoint(300, 280))
        assert (win.width(), win.height()) == (300, 280)

        centre = QPoint(150, 140)
        right = Qt.MouseButton.RightButton
        win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, centre, right))
        win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, centre, right))

        assert (win.width(), win.height()) == (300, 280)
    finally:
        dispose(win)


def test_reset_button_gives_a_module_its_original_size(make_tab):
    tab = make_tab()
    tab._checkboxes["radar"].setChecked(True)
    radar = tab._widgets["radar"]
    original = (radar.width(), radar.height())
    _drag_corner(radar, QPoint(320, 300))
    assert (radar.width(), radar.height()) == (320, 300)

    tab._reset_buttons["radar"].click()
    assert (radar.width(), radar.height()) == original

    # Also for a module that is not on screen: it opens at its own size.
    tab._checkboxes["radar"].setChecked(False)
    _drag_corner(radar, QPoint(90, 90))
    tab._reset_buttons["radar"].click()
    tab._checkboxes["radar"].setChecked(True)
    assert (radar.width(), radar.height()) == original


def test_size_given_by_the_user_is_remembered(qapp):
    win = show(lm.RadarWindow(LiveDataSource()))
    _drag_corner(win, QPoint(310, 290))
    dispose(win)

    again = lm.RadarWindow(LiveDataSource())
    try:
        assert (again.width(), again.height()) == (310, 290)
    finally:
        again.deleteLater()


# ---------------------------------------------------------------------------
# Modules and settings come back
# ---------------------------------------------------------------------------


def test_ticked_modules_and_their_settings_come_back(make_tab):
    tab = make_tab()
    assert not any(cb.isChecked() for cb in tab._checkboxes.values()), "nothing on a first start"
    for mid in ("radar", "gear", "rpm", "delta", "gmeter"):
        tab._checkboxes[mid].setChecked(True)
    tab._radar_scale.setValue(45.0)
    tab._red_m.setValue(3.0)
    tab._yellow_m.setValue(8.0)
    tab._white_m.setValue(20.0)
    tab._delta_scale.setValue(1500)
    tab._rpm_redline.setValue(9500)
    tab._g_full_scale.setValue(1.5)
    tab._opacity_spins["gear"].setValue(60)
    tab.shutdown()  # Studio closes: the modules close, nothing is unticked

    again = make_tab()
    ticked = {mid for mid, cb in again._checkboxes.items() if cb.isChecked()}
    assert ticked == {"radar", "gear", "rpm", "delta", "gmeter"}
    for mid in ticked:
        assert again._widgets[mid].isVisible()
    assert again._widgets["speed"] is None

    assert again._radar_scale.value() == 45.0
    assert (again._red_m.value(), again._yellow_m.value(), again._white_m.value()) == (
        3.0,
        8.0,
        20.0,
    )
    assert again._delta_scale.value() == 1500
    assert again._rpm_redline.value() == 9500
    assert again._g_full_scale.value() == 1.5
    assert again._opacity_spins["gear"].value() == 60

    # ...and the modules use them, not only the spin boxes.
    radar = again._widgets["radar"]
    assert radar._radar_scale_m == 45.0
    assert (radar._red_m, radar._yellow_m, radar._white_m) == (3.0, 8.0, 20.0)
    assert again._widgets["delta"]._full_scale == 1500
    assert again._widgets["rpm"]._redline == 9500
    assert again._widgets["gmeter"]._full_scale_g == 1.5
    assert again._widgets["gear"].current_opacity_pct() == 60


def test_unticked_modules_stay_off(make_tab):
    tab = make_tab()
    tab._checkboxes["gear"].setChecked(True)
    tab._checkboxes["speed"].setChecked(True)
    tab._checkboxes["speed"].setChecked(False)
    tab.shutdown()

    again = make_tab()
    assert again._checkboxes["gear"].isChecked()
    assert not again._checkboxes["speed"].isChecked()

    again._deselect_all_btn.click()
    again.shutdown()
    assert not any(cb.isChecked() for cb in make_tab()._checkboxes.values())


def test_module_comes_back_where_it_was(make_tab):
    tab = make_tab()
    tab._checkboxes["gear"].setChecked(True)
    gear = tab._widgets["gear"]
    gear.move(420, 310)
    _drag_corner(gear, QPoint(150, 170))
    tab.shutdown()

    again = make_tab()._widgets["gear"]
    assert (again.x(), again.y(), again.width(), again.height()) == (420, 310, 150, 170)


# ---------------------------------------------------------------------------
# Session window
# ---------------------------------------------------------------------------


@pytest.fixture()
def session(qapp):
    source = LiveDataSource()
    win = show(lm.SessionInfoWindow(source))
    try:
        yield source, win
    finally:
        dispose(win)


def test_session_window_fits_the_grid_and_then_stays_put(session):
    source, win = session
    source.feed(_grid(11))
    fitted = win.height()
    assert fitted > 200, "eleven rows need more than the default height"

    for n in range(50):  # five seconds of snapshots: the size does not move
        source.feed(dict(_grid(11), ts=float(n)))
        assert win.height() == fitted

    source.feed(_grid(20))
    grown = win.height()
    assert grown > fitted
    source.feed(_grid(11))
    assert win.height() == fitted, "it can also shrink when cars leave"


def test_session_window_keeps_the_size_the_user_gave_it(session):
    """It used to grow back to "needed" ten times a second, against the drag."""
    source, win = session
    source.feed(_grid(20))
    assert win.height() > 300

    _drag_corner(win, QPoint(330, 160))
    assert (win.width(), win.height()) == (330, 160)

    for n in range(30):
        source.feed(dict(_grid(20), ts=float(n)))
    source.feed(_grid(11))
    source.feed(_grid(24))
    assert (win.width(), win.height()) == (330, 160)
    # The fonts shrink to fit instead: the rows are all in the view.
    assert len(win._build_view().rows) == 24


def test_session_window_does_not_shrink_while_there_is_no_data(session):
    source, win = session
    source.feed(_grid(20))
    grown = win.height()
    source.feed(real_snapshot(standings=[]))
    assert win.height() == grown


def test_resetting_the_size_hands_the_height_back_to_the_window(session):
    source, win = session
    source.feed(_grid(11))
    fitted = win.height()
    _drag_corner(win, QPoint(330, 160))

    win.reset_size()

    assert (win.width(), win.height()) == (360, fitted)
    source.feed(_grid(20))
    assert win.height() > fitted, "it follows the grid again"


def test_user_size_of_the_session_window_is_remembered(qapp):
    source = LiveDataSource()
    win = show(lm.SessionInfoWindow(source))
    source.feed(_grid(20))
    _drag_corner(win, QPoint(330, 160))
    dispose(win)

    again = show(lm.SessionInfoWindow(source))
    try:
        source.feed(_grid(20))
        assert (again.width(), again.height()) == (330, 160)
    finally:
        dispose(again)


def test_compact_height_chosen_by_the_user_is_restored(make_tab):
    """Creating the window forced the compact height every time."""
    tab = make_tab()
    tab._session_compact.setChecked(True)
    tab._checkboxes["session_info"].setChecked(True)
    win = tab._widgets["session_info"]
    assert win.compact_mode() and win.height() == lm.SessionInfoWindow._COMPACT_H
    _drag_corner(win, QPoint(360, 260))
    tab.shutdown()

    again = make_tab()
    restored = again._widgets["session_info"]
    assert restored.compact_mode()
    assert restored.height() == 260


def test_double_click_on_the_session_window_updates_the_tab(make_tab):
    """The checkbox kept the old layout and overwrote the mode at the next re-creation."""
    tab = make_tab()
    tab._checkboxes["session_info"].setChecked(True)
    win = tab._widgets["session_info"]
    assert not win.compact_mode() and not tab._session_compact.isChecked()

    centre = QPoint(100, 60)
    win.mouseDoubleClickEvent(_mouse(QEvent.Type.MouseButtonDblClick, win, centre))

    assert win.compact_mode()
    assert tab._session_compact.isChecked()

    # Re-creating the modules (the compatibility switch does) keeps the layout.
    tab._fullscreen_compat.setChecked(not tab._fullscreen_compat.isChecked())
    assert tab._widgets["session_info"].compact_mode()
    assert tab._widgets["session_info"].isVisible()

    tab.shutdown()
    again = make_tab()
    assert again._session_compact.isChecked()
    assert again._widgets["session_info"].compact_mode()


def test_live_tab_explains_the_lock(make_tab):
    tab = make_tab()
    assert tab._lock.text() == tr("Lock overlays (clicks go through to the game)")
    assert tab._lock.toolTip()
    assert set(tab._reset_buttons) == set(tab._checkboxes)


def test_click_on_the_corner_without_dragging_is_not_a_resize(session):
    source, win = session
    source.feed(_grid(11))
    fitted = win.height()
    corner = QPoint(win.width() - 4, win.height() - 4)
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, corner))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, corner))

    source.feed(_grid(20))
    assert win.height() > fitted, "the window still follows the grid"


def test_layout_changed_while_the_session_window_did_not_exist(make_tab):
    """The size that is restored belongs to the layout it was saved in."""
    tab = make_tab()
    tab._checkboxes["session_info"].setChecked(True)
    tab._source.feed(_grid(20))
    tall = tab._widgets["session_info"].height()
    assert tall > 300
    tab._checkboxes["session_info"].setChecked(False)
    tab.shutdown()

    # Next start: the layout is changed first, the module ticked afterwards.
    again = make_tab()
    again._session_compact.setChecked(True)
    again._checkboxes["session_info"].setChecked(True)
    compact = again._widgets["session_info"]
    assert compact.compact_mode()
    assert compact.height() == lm.SessionInfoWindow._COMPACT_H, "not the height of the leaderboard"
    _drag_corner(compact, QPoint(360, 150))
    again._checkboxes["session_info"].setChecked(False)
    again.shutdown()

    # And back: the detailed layout is not squeezed into the compact size.
    third = make_tab()
    third._session_compact.setChecked(False)
    third._checkboxes["session_info"].setChecked(True)
    third._source.feed(_grid(20))
    assert third._widgets["session_info"].height() == tall


# ---------------------------------------------------------------------------
# The page: three groups of compact rows
# ---------------------------------------------------------------------------


def test_modules_are_listed_in_three_groups():
    listed = [mid for _title, members in _GROUPS for mid in members]
    assert listed == [mid for mid, _label, _factory in _MODULES], "every module, once, in order"
    assert [title for title, _members in _GROUPS] == ["Timing", "Car", "Race"]
    assert set(_DESCRIPTIONS) == set(listed), "a line on what each module shows"


def test_every_row_has_its_box_its_description_and_its_controls(make_tab):
    tab = make_tab()
    assert list(tab._checkboxes) == [mid for mid, _label, _factory in _MODULES]
    assert set(tab._opacity_spins) == set(tab._reset_buttons) == set(tab._checkboxes)
    shown = {label.text(): label for label in tab.findChildren(QLabel)}
    for title, _members in _GROUPS:
        assert tr(title) in shown, "the heading of the group"
    for mid, (_mid, label, _factory) in zip(tab._checkboxes, _MODULES, strict=True):
        assert tab._checkboxes[mid].text() == tr(label)
        about = shown[tr(_DESCRIPTIONS[mid])]
        assert about.toolTip() == about.text(), "cut to the room there is: whole in the tool tip"


def test_the_page_never_needs_a_horizontal_scroll_bar(make_tab, qapp):
    """The list was a box with a scroll bar under it, and its first line ran off the page."""
    tab = make_tab()
    narrowest = tab.minimumSizeHint().width()
    for width in (narrowest, 520, 1030):
        tab.resize(width, 900)
        tab.show()
        qapp.processEvents()
        scroll = tab.findChild(QScrollArea)
        assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        assert scroll.widget().width() <= scroll.viewport().width(), width
        for mid, reset in tab._reset_buttons.items():
            right = reset.mapTo(tab, QPoint(reset.width(), 0)).x()
            assert right <= tab.width(), f"the row of {mid} is cut at {width} px"
        assert tab._instructions.wordWrap()
        assert tab._instructions.width() <= tab.width()
    # The list is not what decides how narrow the page can be: the
    # groups of settings under it need more (with any font).
    widest_group = max(box.minimumSizeHint().width() for box in tab.findChildren(QGroupBox))
    assert tab.findChild(QScrollArea).minimumWidth() <= widest_group


def test_the_page_points_at_the_capture_bar(make_tab):
    """It told the user to start a capture in a tab that no longer exists."""
    tab = make_tab()
    assert tab._status.text() == tr(
        "Press Capture in the bar above, then enable the modules you want."
    )
    texts = [label.text() for label in tab.findChildren(QLabel)]
    assert not any("Capture tab" in text or "pesta\u00f1a Captura" in text for text in texts)
