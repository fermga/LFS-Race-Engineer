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
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QSlider

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.vr.placement import default_placement, load_placement, pose_for
from lfs_telemetry.studio.vr.vr_mirror import _DEFAULT_POSES
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_tab import _DESCRIPTIONS, _GROUPS, _MODULES, LiveTab
from lfs_telemetry.telemetry.protocol.packets import DL_ABS, DL_PITSPEED
from tests.studio import _fake_openvr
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


def _pit_entry(*, limiter: bool = False) -> dict:
    snap = real_snapshot(view_pit_limiter=limiter, view_speed_kmh=84.2, insim_connected=True)
    next(row for row in snap["standings"] if row["view"])["in_pit"] = True
    return snap


def test_pit_layer_stays_visible_until_unchecked_even_as_the_only_layer(make_tab):
    tab = make_tab()
    box = tab._checkboxes["pit_limiter"]
    source = tab._source
    box.setChecked(True)
    win = tab._widgets["pit_limiter"]
    assert source.has_viewers and win.isVisible() and win.is_stale
    track = real_snapshot(view_speed_kmh=182.6, view_pit_limiter=False)
    track["standings"][0]["in_pit"] = True  # a rival in the pits
    source.feed(track)
    assert win.isVisible() and win._build_view() == (False, 0, "80", "", NO_VALUE, None)
    source.feed(_pit_entry())
    assert win.isVisible() and win._build_view()[4] == "+4.2"
    win.move(80, 120)
    saved = win.geometry()
    source.feed(track)
    assert win.isVisible() and box.isChecked() and source.has_viewers
    assert win._build_view()[4:] == (NO_VALUE, None)
    source.feed(_pit_entry(limiter=True))
    assert win.isVisible() and win.geometry() == saved and win._build_view()[0]
    source._lose_data()
    assert win.isVisible() and win.is_stale
    source.feed(_pit_entry())
    assert win.isVisible()
    for loss in ({"insim_connected": False}, {"capture_ended": True}, {"standings": []}):
        source.feed({**_pit_entry(), **loss})
        assert win.isVisible() and win.geometry() == saved
        source.feed(_pit_entry())
        assert win.isVisible()
    box.setChecked(False)
    assert not win.isVisible() and not source.has_viewers
    source.feed(_pit_entry())
    assert not win.isVisible()


def test_pit_layer_warns_before_entry_only_for_the_observed_cars_confirmed_limiter(make_tab):
    tab = make_tab()
    tab._checkboxes["pit_limiter"].setChecked(True)
    win = tab._widgets["pit_limiter"]
    source = tab._source
    active = real_snapshot(
        insim_connected=True,
        view_pit_limiter=True,
        view_show_lights=DL_ABS | DL_PITSPEED,
        view_speed_kmh=84.2,
    )
    source.feed(active)
    assert win.isVisible() and win._build_view()[0] and win._build_view()[4] == "+4.2"
    for lights in (DL_ABS, None, -1, "8"):
        source.feed(dict(active, view_show_lights=lights))
        assert win.isVisible()
        assert win._build_view() == (False, 0, "80", "", NO_VALUE, None)

    source.feed(dict(_pit_entry(), view_show_lights=0))
    assert win.isVisible() and not win._build_view()[0]
    source.feed(real_snapshot(view_show_lights=0))
    assert win.isVisible() and win._build_view()[4:] == (NO_VALUE, None)


def test_pit_layer_survives_window_flag_changes_and_restart_and_stops_on_shutdown(make_tab):
    tab = make_tab()
    tab._checkboxes["pit_limiter"].setChecked(True)
    tab._fullscreen_compat.toggle()
    win = tab._widgets["pit_limiter"]
    assert win.isVisible()
    tab._source.feed(_pit_entry())
    assert win.isVisible()
    tab.shutdown()
    assert not tab._source.has_viewers
    tab._source.feed(_pit_entry())
    assert not win.isVisible()
    again = make_tab()
    assert again._checkboxes["pit_limiter"].isChecked()
    assert again._widgets["pit_limiter"].isVisible() and again._placement is None
    again._source.feed(_pit_entry())
    assert again._widgets["pit_limiter"].isVisible()


def test_vr_placement_can_be_edited_offline_and_reset_one_layer_at_a_time(
    make_tab, qapp, monkeypatch
):
    fake = _fake_openvr.install(monkeypatch)
    tab = make_tab()
    tab.resize(930, 640)
    tab.show()
    tab._buttons["radar"].click()
    tab._vr_position_btn.click()
    qapp.processEvents()
    panel = tab._vr_placement
    assert panel.isVisible() and panel.layer.currentData() == "radar"
    assert not panel.anchor.isEnabled()
    assert panel.layer.count() == len(_MODULES)
    panel.fields["distance_m"].setValue(95)
    panel._sliders["width_m"].setValue(27)
    assert load_placement("radar").distance_m == 0.95
    assert panel.fields["width_m"].value() == 27
    assert load_placement("radar").horizontal_deg == default_placement("radar").horizontal_deg
    QTest.mouseClick(panel.pad, Qt.MouseButton.LeftButton, pos=QPoint(2, 2))
    expected = load_placement("radar")
    assert expected.horizontal_deg == -75 and expected.vertical_deg == 60
    assert expected.distance_m == 0.95 and expected.width_m == 0.27
    assert pose_for("delta") == _DEFAULT_POSES["delta"]
    panel.select_layer("delta")
    panel.fields["vertical_deg"].setValue(10)
    assert tab._vr_mirror is None and not fake.inits and not any(tab._widgets.values())
    reopened = make_tab()._vr_placement
    reopened.select_layer("radar")
    assert reopened.pad.value == expected
    reopened.reset.click()
    assert pose_for("radar") == _DEFAULT_POSES["radar"]
    assert reopened.pad.value == default_placement("radar")
    assert load_placement("delta").vertical_deg == 10


def test_vr_distance_applies_on_first_frame_and_changes_without_moving_desktop(
    make_tab, monkeypatch
):
    fake = _fake_openvr.install(monkeypatch)
    tab = make_tab()
    panel = tab._vr_placement
    panel.select_layer("speed")
    panel.fields["distance_m"].setValue(120)
    tab._checkboxes["speed"].setChecked(True)
    window = tab._widgets["speed"]
    before = window.geometry()
    tab._vr_enable.setChecked(True)
    mirror = tab._vr_mirror
    mirror._tick()
    assert fake.overlay.transforms[-1][1:] == (
        fake.TrackingUniverseSeated,
        pose_for("speed").to_matrix34(),
    )
    panel.fields["distance_m"].setValue(80)
    panel.fields["width_m"].setValue(22)
    mirror._tick()
    assert fake.overlay.transforms[-1][2] == pose_for("speed").to_matrix34()
    assert fake.overlay.widths[-1][1] == 0.22
    panel.reset.click()
    mirror._tick()
    assert fake.overlay.transforms[-1][2] == _DEFAULT_POSES["speed"].to_matrix34()
    assert window.geometry() == before


def test_vr_manual_anchor_samples_once_after_countdown_and_cancels_on_stop(make_tab, monkeypatch):
    fake = _fake_openvr.install(monkeypatch)
    tab = make_tab()
    panel = tab._vr_placement
    tab._vr_enable.setChecked(True)
    assert "fake-hmd" in tab._vr_status.text()
    panel.anchor.click()
    panel._tick()
    panel.anchor.click()
    assert not panel._timer.isActive() and not fake.system.pose_queries
    panel.anchor.click()
    panel._tick()
    panel._tick()
    assert not fake.system.pose_queries
    panel._tick()
    assert len(fake.system.pose_queries) == 1 and not panel._timer.isActive()
    assert panel.status.text() == tr("Seat fixed until mirroring is turned off.")
    fake.system.hmd.bPoseIsValid = False
    panel.anchor.click()
    for _ in range(3):
        panel._tick()
    assert panel.status.text() == tr("Headset tracking unavailable. Previous position kept.")
    for stop in ("unchecked", "quit", "shutdown"):
        tab._vr_enable.setChecked(True)
        panel.anchor.click()
        assert panel._timer.isActive()
        if stop == "unchecked":
            tab._vr_enable.setChecked(False)
        elif stop == "quit":
            fake.system.events.append(_fake_openvr.VREVENT_QUIT)
            tab._vr_mirror._tick()
        else:
            tab.shutdown()
        assert not panel._timer.isActive() and not panel.anchor.isEnabled()
        assert len(fake.system.pose_queries) == 2


def test_vr_mirror_keeps_the_pit_layer_visible_until_unchecked(make_tab, monkeypatch):
    openvr = _fake_openvr.install(monkeypatch)
    tab = make_tab()
    tab._checkboxes["pit_limiter"].setChecked(True)
    tab._vr_enable.setChecked(True)
    mirror = tab._vr_mirror
    mirror._tick()
    handle, _width, _height = openvr.overlay.uploads[-1]
    for snap in (
        real_snapshot(view_pit_limiter=True, view_show_lights=DL_PITSPEED),
        _pit_entry(),
        real_snapshot(),
    ):
        tab._source.feed(snap)
        mirror._tick()
        assert openvr.overlay.uploads[-1][0] == handle
    tab._source._lose_data()
    mirror._tick()
    assert openvr.overlay.shown == [handle] and not openvr.overlay.hidden
    tab._checkboxes["pit_limiter"].setChecked(False)
    mirror._tick()
    assert openvr.overlay.hidden == [handle]


def _flags(*, blue: bool = False, yellow: bool = False) -> dict:
    return real_snapshot(insim_connected=True, traffic={"blue_flag": blue, "yellow_flag": yellow})


def test_flags_wait_for_a_live_warning_and_stop_when_unchecked(make_tab):
    tab = make_tab()
    box = tab._checkboxes["flags"]
    box.setChecked(True)
    win, source = tab._widgets["flags"], tab._source
    assert not win.isVisible() and source.has_viewers
    both = _flags(blue=True, yellow=True)
    source.feed(both)
    assert win.isVisible() and win._build_view() == (True, True)
    for clear in (_flags(), dict(both, insim_connected=False), dict(both, capture_ended=True)):
        source.feed(clear)
        assert not win.isVisible() and box.isChecked() and source.has_viewers
        source.feed(both)
        assert win.isVisible()
    box.setChecked(False)
    assert not win.isVisible() and not source.has_viewers
    source.feed(both)
    assert not win.isVisible()


@pytest.mark.parametrize("disabled", ["flags", "pit_limiter"])
def test_flag_and_pit_layers_keep_listening_independently(make_tab, disabled):
    tab = make_tab()
    layers = ("flags", "pit_limiter")
    for mid in layers:
        tab._checkboxes[mid].setChecked(True)
    both = _pit_entry()
    both["traffic"]["yellow_flag"] = True
    tab._source.feed(both)
    assert all(tab._widgets[mid].isVisible() for mid in layers)
    tab._source.feed(_flags())
    assert not tab._widgets["flags"].isVisible() and tab._widgets["pit_limiter"].isVisible()
    tab._checkboxes[disabled].setChecked(False)
    assert tab._source.has_viewers
    tab._source.feed(both)
    assert all(tab._widgets[mid].isVisible() == (mid != disabled) for mid in layers)


def test_vr_mirror_shows_flags_only_while_active_and_enabled(make_tab, monkeypatch):
    overlay = _fake_openvr.install(monkeypatch).overlay
    tab = make_tab()
    box = tab._checkboxes["flags"]
    box.setChecked(True)
    tab._vr_enable.setChecked(True)
    mirror = tab._vr_mirror
    mirror._tick()
    assert not overlay.uploads
    tab._source.feed(_flags(blue=True))
    mirror._tick()
    handle, _width, _height = overlay.uploads[-1]
    tab._source.feed(_flags())
    mirror._tick()
    assert overlay.hidden == [handle]
    tab._source.feed(_flags(yellow=True))
    mirror._tick()
    assert overlay.shown[-1] == handle and len(overlay.uploads) == 2
    box.setChecked(False)
    mirror._tick()
    assert overlay.hidden == [handle, handle]


def test_blue_flag_resizes_from_the_visible_left_corner(make_tab):
    tab = make_tab()
    tab._checkboxes["flags"].setChecked(True)
    tab._source.feed(_flags(blue=True))
    win = tab._widgets["flags"]
    assert win.isVisible() and (win.width(), win.height()) == (180, 84)
    corner = QPoint(win.width() // 2 - 4, win.height() - 4)
    to = QPoint(120, 110)
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, corner))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, to))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, to))
    assert (win.width(), win.height()) == (240, 110)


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


def test_offline_pit_layer_moves_directly_and_restores_without_a_sample(make_tab, qapp):
    tab = make_tab()
    tab.show()
    qapp.processEvents()
    tab._checkboxes["pit_limiter"].click()
    qapp.processEvents()
    win = tab._widgets["pit_limiter"]
    assert tab._placement is None and not tab._position_btn.isVisible()
    assert win.isVisible() and win.is_stale and not win.is_locked
    tab._pit_limit_kmh.setValue(60)
    tab._opacity_spins["pit_limiter"].setValue(55)
    win.move(80, 100)
    start = QPoint(12, 12)
    dest = start + QPoint(34, 26)
    before = win.pos()
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, start))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, dest))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, start))
    assert win.pos() == before + (dest - start)
    _drag_corner(win, QPoint(300, 124))
    expected = win.geometry()
    assert (expected.width(), expected.height()) == (300, 124)
    tab.shutdown()

    again = make_tab()
    restored = again._widgets["pit_limiter"]
    assert restored.isVisible() and restored.geometry() == expected
    assert restored.current_opacity_pct() == 55 and again._placement is None
    again._source.feed(real_snapshot(view_speed_kmh=92.0))
    assert restored._build_view()[2:] == ("60", "", NO_VALUE, None)


def test_offline_click_places_flags_and_restores_only_the_real_window(make_tab, qapp):
    mid = "flags"
    tab = make_tab()
    tab.show()
    qapp.processEvents()
    tab._checkboxes[mid].click()
    qapp.processEvents()
    sample, live = tab._placement, tab._widgets[mid]
    assert sample.isVisible() and not live.isVisible()
    assert sample.geometry() == live.geometry()
    assert not sample.is_stale and not sample._source.is_running
    assert tab._source.is_stale and tab._source.snapshot == {}
    assert sample._build_view() == (True, True)
    tab._opacity_spins[mid].setValue(55)
    assert sample.current_opacity_pct() == live.current_opacity_pct() == 55
    sample.move(80, 100)
    _drag_corner(sample, QPoint(300, 124))
    expected = sample.geometry()
    assert (expected.width(), expected.height()) == (300, 124)
    tab._position_btn.click()
    assert tab._placement is None and not sample.isVisible()
    assert not live.isVisible() and live.geometry() == expected
    tab.shutdown()

    again = make_tab()
    again.show()
    assert again._checkboxes[mid].isChecked() and again._placement is None
    restored = again._widgets[mid]
    assert not restored.isVisible()
    again._source.feed(_flags(yellow=True))
    assert restored.isVisible() and restored.geometry() == expected
    assert restored.current_opacity_pct() == 55


def test_positioning_flags_is_independent_of_enabling_and_never_sent_to_vr(make_tab, monkeypatch):
    mid = "flags"
    overlay = _fake_openvr.install(monkeypatch).overlay
    tab = make_tab()
    tab.show()
    tab._buttons[mid].click()
    assert tab._position_btn.isVisible() and tab._placement is None
    tab._position_btn.click()
    sample = tab._placement
    assert sample.isVisible() and not tab._checkboxes[mid].isChecked()
    assert not tab._source.has_viewers and not tab._source.is_running
    assert not sample._source.has_viewers
    tab._vr_enable.setChecked(True)
    tab._vr_mirror._tick()
    assert not overlay.uploads
    original = sample.size()
    _drag_corner(sample, QPoint(330, 165))
    tab._reset_buttons[mid].click()
    assert sample.size() == original
    tab._deselect_all_btn.click()
    assert tab._placement is None and not sample.isVisible()
    assert not tab._checkboxes[mid].isChecked()


def test_live_flag_replaces_sample_and_clears_without_bringing_it_back(make_tab):
    mid = "flags"
    tab = make_tab()
    tab.show()
    tab._checkboxes["gear"].setChecked(True)
    tab._source.feed(_flags())
    tab._checkboxes[mid].click()
    assert tab._placement is None  # no automatic sample on a live feed
    tab._position_btn.click()
    sample = tab._placement
    sample.move(50, 72)
    tab._source.feed(_flags())
    assert sample.isVisible()
    tab._source.feed(_flags(blue=True))
    live = tab._widgets[mid]
    assert not tab._position_btn.isEnabled() and not sample.isVisible()
    assert live.isVisible() and live.geometry() == sample.geometry()
    assert live._build_view() == (True, False)
    tab._source.feed(_flags())
    assert not live.isVisible() and tab._placement is None
    assert tab._position_btn.isEnabled() and tab._checkboxes[mid].isChecked()


def test_placement_ends_on_lock_tab_or_focus_change_and_shutdown(make_tab):
    tab = make_tab()
    tab.show()
    tab._lock.setChecked(True)
    tab._checkboxes["flags"].click()
    assert tab._placement is None and not tab._position_btn.isEnabled()
    tab._lock.setChecked(False)
    for stop in (
        lambda: tab._lock.setChecked(True),
        lambda: tab._buttons["radar"].click(),
        lambda: tab._application_state_changed(Qt.ApplicationState.ApplicationInactive),
        tab.hide,
        tab._fullscreen_compat.toggle,
        tab._checkboxes["flags"].click,
        tab.shutdown,
    ):
        tab.show()
        tab._lock.setChecked(False)
        tab._buttons["flags"].click()
        tab._position_btn.click()
        sample = tab._placement
        assert sample.isVisible()
        stop()
        assert tab._placement is None and not sample.isVisible()
    assert not tab._source.has_viewers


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


@pytest.mark.parametrize("select_all", [True, False])
def test_bulk_layer_change_preserves_one_selection_across_restarts(make_tab, select_all):
    tab = make_tab()
    assert not tab._restore_selection_btn.isEnabled()
    original = {"gear", "flags", "pit_limiter"}
    for mid in original:
        tab._checkboxes[mid].setChecked(True)
    tab._buttons["radar"].click()
    tab._widgets["gear"].move(410, 340)
    tab._opacity_spins["gear"].setValue(0)
    first, second = tab._select_all_btn, tab._deselect_all_btn
    if not select_all:
        first, second = second, first
    first.click()
    assert not first.isEnabled() and second.isEnabled()
    assert tab._checked_layers() == (set(tab._checkboxes) if select_all else set())
    assert not tab.spectator_camera.isChecked() and not tab._vr_enable.isChecked()
    assert tab._selected == "radar" and tab._placement is None
    assert not tab._widgets["flags"].isVisible()
    assert tab._widgets["pit_limiter"].isVisible() == select_all
    second.click()
    assert not second.isEnabled() and first.isEnabled()
    tab.shutdown()

    again = make_tab()
    assert again._restore_selection_btn.isEnabled()
    again._restore_selection_btn.click()
    assert again._checked_layers() == original
    assert not again._restore_selection_btn.isEnabled()
    gear = again._widgets["gear"]
    assert gear.isVisible() and (gear.x(), gear.y()) == (410, 340)
    assert gear.current_opacity_pct() == 0
    assert again._widgets["pit_limiter"].isVisible()
    assert not again._widgets["flags"].isVisible()


def test_restore_empty_selection_and_replace_it_after_manual_changes(make_tab):
    tab = make_tab()
    tab._select_all_btn.click()
    tab.shutdown()
    again = make_tab()
    again._restore_selection_btn.click()
    assert not again._checked_layers() and not again._source.has_viewers
    again._checkboxes["speed"].click()
    again._select_all_btn.click()
    again._checkboxes["rpm"].click()
    again._restore_selection_btn.click()
    assert again._checked_layers() == {"speed"}
    again._checkboxes["radar"].click()
    again._deselect_all_btn.click()
    again._restore_selection_btn.click()
    assert again._checked_layers() == {"speed", "radar"}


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


def test_standings_grow_only_to_the_screen_edge_and_refit_after_a_drag(session):
    source, win = session
    screen = win.screen().availableGeometry()
    win.move(screen.left() + 8, screen.bottom() - 249)
    source.feed(_grid(40))
    assert win.height() == 250
    assert screen.contains(win.geometry())
    start = QPoint(12, 12)
    end = QPoint(12, -88)
    win.mousePressEvent(_mouse(QEvent.Type.MouseButtonPress, win, start))
    win.mouseMoveEvent(_mouse(QEvent.Type.MouseMove, win, end))
    win.mouseReleaseEvent(_mouse(QEvent.Type.MouseButtonRelease, win, end))
    assert win.height() == 350
    assert screen.contains(win.geometry())
    _drag_corner(win, QPoint(315, 160))
    source.feed(_grid(38))
    assert win.height() == 160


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


def test_preview_is_separate_from_visibility_and_capture(make_tab, qapp):
    tab = make_tab()
    tab.show()
    qapp.processEvents()
    assert list(tab._checkboxes) == [mid for mid, _label, _factory in _MODULES]
    assert set(tab._opacity_spins) == set(tab._reset_buttons) == set(tab._checkboxes)
    shown = {label.text() for label in tab.findChildren(QLabel)}
    for title, _members in _GROUPS:
        assert tr(title) in shown
    s = settings()
    s.setValue("overlay/session_info/geometry_layout", "compact")
    s.setValue("overlay/session_info/user_sized", True)
    before = {key: s.value(key) for key in s.allKeys()}
    for mid, label, _factory in _MODULES:
        tab._buttons[mid].click()
        qapp.processEvents()
        assert tab._title.text() == tr(label)
        assert tab._about.text() == tr(_DESCRIPTIONS[mid])
        assert tab._checkboxes[mid].accessibleName() == tr("Show {layer}").format(layer=tr(label))
        assert not tab._preview._image.isNull()
        assert tab._legend.isVisible() == (mid == "grip")
        for key, box in tab._specific.items():
            assert box.isVisible() == (mid == key)
        for key, reset in tab._reset_buttons.items():
            assert reset.isVisible() == (mid == key)
    tab._display_btn.click()
    assert not tab._preview.isVisible()
    assert tab._fullscreen_compat.isVisible() and tab._vr_enable.isVisible()
    assert tab._vr_mirror is None
    assert not any(tab._widgets.values())
    assert not tab._source.has_viewers and not tab._source.is_running
    assert {key: s.value(key) for key in s.allKeys()} == before


def test_preview_tracks_settings_without_turning_on_a_layer(make_tab, qapp):
    tab = make_tab()
    tab.show()
    tab._buttons["rpm"].click()
    before = tab._preview._image
    tab._rpm_redline.setValue(11000)
    assert before != tab._preview._image
    before = tab._preview._image
    slider = tab._common["rpm"].findChild(QSlider)
    slider.setValue(45)
    assert tab._opacity_spins["rpm"].value() == 45
    assert tab._preview._image != before
    assert not any(tab._widgets.values())
    tab._checkboxes["rpm"].click()
    assert tab._widgets["rpm"].current_opacity_pct() == 45
    tab._buttons["radar"].click()
    assert tab._widgets["rpm"].isVisible()
    assert tab._widgets["radar"] is None
    tab._deselect_all_btn.click()
    assert tab._selected == "radar" and not tab._source.has_viewers


def test_the_theoretical_line_of_the_map_is_a_choice_of_its_layer(make_tab, qapp):
    tab = make_tab()
    tab.show()
    tab._buttons["track_map"].click()
    qapp.processEvents()
    box = tab._specific["track_map"]
    assert box.isVisible() and box.title() == tr("Track map")
    assert tab._map_line.text() == tr("Theoretical line") and not tab._map_line.isChecked()
    assert tab._map_line.toolTip()
    before = tab._preview._image
    tab._map_line.click()
    # The sample shows it at once, with no layer on the screen.
    assert tab._preview._image != before and not any(tab._widgets.values())
    assert settings().value("overlay/track_map/theoretical_line") in (True, "true")

    tab._checkboxes["track_map"].click()
    live = tab._widgets["track_map"]
    assert live._guide
    # The layer on the screen follows the box, and so does its sample.
    with_line = tab._preview._image
    tab._map_line.click()
    assert not live._guide and tab._preview._image != with_line
    tab._map_line.click()
    assert live._guide and tab._preview._image == with_line
    again = make_tab()
    assert again._map_line.isChecked()
    tab._buttons["radar"].click()
    assert not box.isVisible()


@pytest.mark.parametrize("enabled", [False, True])
def test_zero_background_survives_restart_in_preview_and_on_screen(make_tab, qapp, enabled):
    tab = make_tab()
    tab.show()
    tab._buttons["gear"].click()
    tab._checkboxes["gear"].setChecked(enabled)
    slider = tab._common["gear"].findChild(QSlider)
    spin = tab._opacity_spins["gear"]
    assert slider.minimum() == spin.minimum() == 0
    before = tab._preview._image
    card_x = before.width() // 2
    assert before.pixelColor(card_x, 3).alpha() > 0
    slider.setValue(0)
    assert spin.value() == 0
    clear = tab._preview._image
    assert clear.pixelColor(card_x, 3).alpha() == 0
    assert any(
        clear.pixelColor(x, y).alpha() == 255
        for y in range(clear.height() // 3, 2 * clear.height() // 3)
        for x in range(clear.width() // 4, 3 * clear.width() // 4)
    ), "the gear number remains visible"
    if enabled:
        assert tab._widgets["gear"].current_opacity_pct() == 0
    else:
        assert tab._widgets["gear"] is None
    tab.shutdown()

    again = make_tab()
    again.show()
    again._buttons["gear"].click()
    qapp.processEvents()
    assert again._checkboxes["gear"].isChecked() == enabled
    assert again._opacity_spins["gear"].value() == 0
    assert again._common["gear"].findChild(QSlider).value() == 0
    assert again._preview._image == clear
    again._checkboxes["gear"].setChecked(True)
    assert again._widgets["gear"].current_opacity_pct() == 0
    assert again._opacity_spins["gear"].value() == 0
    again._opacity_spins["gear"].setValue(85)
    assert again._preview._image == before
    assert again._widgets["gear"].current_opacity_pct() == 85


def test_the_page_never_needs_a_horizontal_scroll_bar(make_tab, qapp):
    tab = make_tab()
    tab.show()
    for width in (tab.minimumSizeHint().width(), 520, 1030):
        tab.resize(width, 510)
        for mid in ("delta", "radar", "grip", "session_info", "flags", "pit_limiter", ""):
            tab._select_layer(mid)
            qapp.processEvents()
            for scroll in (tab._list_scroll, tab._details_scroll):
                assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
                assert scroll.widget().width() <= scroll.viewport().width(), (width, mid)
            assert tab._instructions.wordWrap()
            assert tab._instructions.width() <= tab.width()
            assert tab._lock.isVisible() and tab._display_btn.isVisible()


def test_the_page_points_at_the_capture_bar(make_tab):
    """It told the user to start a capture in a tab that no longer exists."""
    tab = make_tab()
    assert tab._status.text() == tr("Set up layers at any time. Press Capture above for live data.")
    texts = [label.text() for label in tab.findChildren(QLabel)]
    assert not any("Capture tab" in text or "pesta\u00f1a Captura" in text for text in texts)
