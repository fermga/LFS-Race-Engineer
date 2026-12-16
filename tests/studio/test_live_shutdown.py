"""Closing Studio stops the live timers and releases the VR session (ERR-52).

The Live tab and the race dashboard are child widgets: Qt sends the
close event to the window being closed and never to its children, so the
``closeEvent`` bodies that stopped their timers and shut the VR mirror
down never ran. The same file covers what the VR mirror does when
SteamVR stops accepting its overlays, with a fake ``openvr`` module
(the real one needs SteamVR and a headset).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QWidget

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.vr import vr_mirror as vm
from lfs_telemetry.studio.vr.lfs_vr_mode import LfsVrModeReader
from lfs_telemetry.studio.vr.openvr_overlay import OpenVROverlaySink
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import GearWindow, SpeedWindow
from lfs_telemetry.studio.widgets.live_tab import LiveTab
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from tests.studio import _fake_openvr
from tests.studio._live_fixtures import ManualClock, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def openvr(monkeypatch):
    return _fake_openvr.install(monkeypatch)


@pytest.fixture()
def live_tab(qapp):
    tab = LiveTab(CaptureRunner(), SignalBus())
    # No LFS folder: the status text must not depend on the machine.
    tab._vr_mode_reader = LfsVrModeReader(locate=lambda: None)
    try:
        yield tab
    finally:
        tab.shutdown()
        tab.deleteLater()


@pytest.fixture()
def mirror_setup(qapp, openvr):
    """A mirror over two shown modules (gear and speed), their source, and
    a clock the test advances."""
    source = LiveDataSource()
    windows: dict[str, QWidget] = {
        "gear": show(GearWindow(source)),
        "speed": show(SpeedWindow(source)),
    }
    source.feed(real_snapshot())
    clock = ManualClock()
    mirror = vm.VrMirror(provider=lambda: dict(windows), clock=clock)
    states: list[str] = []
    mirror.state_changed.connect(states.append)
    try:
        yield mirror, clock, source, states
    finally:
        mirror.shutdown()
        dispose(*windows.values())


# ---------------------------------------------------------------------------
# Closing the window
# ---------------------------------------------------------------------------


def _live_timers(win: MainWindow) -> dict[str, bool]:
    live = win._center.live
    dash = win._dash
    assert live._source is dash._source
    return {
        "live status poll": live._timer.isActive(),
        "live VR status": live._vr_status_timer.isActive(),
        "dashboard average rotation": dash._avg_timer.isActive(),
        "reader of live.json": live._source._timer.isActive(),
    }


def test_closing_the_window_stops_the_timers_and_the_vr_session(qapp, tmp_path: Path, openvr):
    ws = tmp_path / "captures"
    ws.mkdir()
    win = MainWindow(ws)
    win.show()
    live = win._center.live
    # Everything that can run is running: the Overlay page and the
    # dashboard are in front, a module is on screen, the mirror is on.
    win._center.setCurrentWidget(live)
    win._dash_dock.raise_()
    qapp.processEvents()
    live._checkboxes["gear"].setChecked(True)
    live._vr_enable.setChecked(True)
    assert all(_live_timers(win).values()), _live_timers(win)
    mirror = live._vr_mirror
    assert mirror is not None and mirror.is_enabled
    mirror._tick()
    assert openvr.session_open
    assert len(openvr.overlay.created) == 1
    assert mirror._timer.isActive()
    module_window = live._widgets["gear"]
    assert module_window.isVisible()

    assert win.close() is True

    still_running = [name for name, active in _live_timers(win).items() if active]
    assert still_running == []
    assert not mirror._timer.isActive()
    assert openvr.shutdowns == 1, "the OpenVR session is released exactly once"
    assert not openvr.session_open
    assert openvr.overlay.created == {}, "no overlay is left behind in SteamVR"
    assert not module_window.isVisible()


def test_shutdown_can_be_called_twice(qapp, openvr):
    tab = LiveTab(CaptureRunner(), SignalBus())
    dock = RaceDashboardDock(CaptureRunner(), SignalBus())
    try:
        tab._vr_enable.setChecked(True)
        for _ in range(2):
            tab.shutdown()
            dock.shutdown()
        assert openvr.shutdowns == 1
        assert not tab._timer.isActive()
        assert not dock._avg_timer.isActive()
        assert not tab._source._timer.isActive()
        assert not dock._source._timer.isActive()
    finally:
        tab.deleteLater()
        dock.deleteLater()


# ---------------------------------------------------------------------------
# VR: failures are shown, retried with a delay, and SteamVR quitting is obeyed
# ---------------------------------------------------------------------------


def _change_both_modules(source) -> None:
    """New data for the two modules: each has a new picture to upload."""
    snap = source.snapshot
    gear = 3 if snap.get("view_gear") != 3 else 4
    source.feed(real_snapshot(view_gear=gear, view_speed_kmh=100.0 + gear))


def test_mirror_uploads_the_visible_modules(mirror_setup, openvr):
    mirror, _clock, _source, states = mirror_setup
    assert mirror.enable() is True
    mirror._tick()
    assert mirror.state == vm.STATE_ACTIVE
    assert states == [vm.STATE_ACTIVE]
    assert len(openvr.overlay.created) == 2
    assert len(openvr.overlay.uploads) == 2
    assert len(openvr.overlay.shown) == 2


def test_steamvr_quitting_closes_the_session(mirror_setup, openvr):
    mirror, _clock, _source, states = mirror_setup
    mirror.enable()
    mirror._tick()
    attempts = openvr.overlay.upload_attempts

    openvr.announce_quit()
    mirror._tick()

    assert mirror.state == vm.STATE_STOPPED
    assert mirror.stop_reason == vm.REASON_QUIT
    assert states[-1] == vm.STATE_STOPPED
    assert not mirror.is_enabled
    assert not mirror._timer.isActive()
    assert openvr.system.quit_acknowledged == 1
    assert openvr.shutdowns == 1 and not openvr.session_open

    # Nothing is sent to a runtime that has gone, however long we wait.
    for _ in range(100):
        mirror._tick()
    assert openvr.overlay.upload_attempts == attempts
    assert openvr.inits == 1, "the mirror does not restart SteamVR by itself"


def test_upload_failures_are_reported_and_retried_with_a_delay(mirror_setup, openvr):
    """They were logged at DEBUG and retried 30 times a second."""
    mirror, clock, source, _states = mirror_setup
    mirror.enable()
    mirror._tick()
    assert mirror.state == vm.STATE_ACTIVE

    openvr.overlay.fail_upload = RuntimeError("VROverlayError_RequestFailed")
    before = openvr.overlay.upload_attempts
    _change_both_modules(source)
    mirror._tick()
    assert mirror.state == vm.STATE_FAILING
    assert "VROverlayError_RequestFailed" in (mirror.last_error or "")
    assert openvr.overlay.upload_attempts == before + 2  # one attempt per module

    # A second of ticks at 30 Hz: one retry per module (after 0.5 s), not 30.
    for _ in range(30):
        clock.now += 1 / 30
        mirror._tick()
    assert openvr.overlay.upload_attempts == before + 4

    # SteamVR accepts frames again: back to normal, error cleared.
    openvr.overlay.fail_upload = None
    clock.now += vm.RETRY_MAX_S
    mirror._tick()
    assert mirror.state == vm.STATE_ACTIVE
    assert mirror.last_error is None


def test_mirror_gives_up_and_releases_the_session(mirror_setup, openvr):
    mirror, clock, source, states = mirror_setup
    mirror.enable()
    mirror._tick()
    openvr.overlay.fail_upload = RuntimeError("VROverlayError_RequestFailed")
    _change_both_modules(source)

    for _ in range(vm.GIVE_UP_AFTER + 2):
        mirror._tick()
        clock.now += vm.RETRY_MAX_S

    assert mirror.state == vm.STATE_STOPPED
    assert mirror.stop_reason == vm.REASON_FAILURES
    assert "VROverlayError_RequestFailed" in (mirror.last_error or "")
    assert states.count(vm.STATE_STOPPED) == 1
    assert not mirror._timer.isActive()
    assert openvr.shutdowns == 1 and not openvr.session_open
    assert openvr.overlay.upload_attempts <= 2 + 2 * vm.GIVE_UP_AFTER


def test_overlay_that_cannot_be_placed_is_destroyed_and_not_hammered(mirror_setup, openvr):
    """The handle used to leak, and its key then failed on every later tick."""
    mirror, clock, _source, _states = mirror_setup
    mirror.enable()
    openvr.overlay.fail_transform = TypeError("byref() argument must be a ctypes instance")
    mirror._tick()
    assert mirror.state == vm.STATE_FAILING
    assert openvr.overlay.created == {}, "the half-made overlays were destroyed"
    assert len(openvr.overlay.destroyed) == 2

    for _ in range(10):  # a third of a second: still inside the first delay
        clock.now += 1 / 30
        mirror._tick()
    assert len(openvr.overlay.destroyed) == 2

    openvr.overlay.fail_transform = None
    clock.now += vm.RETRY_MAX_S
    mirror._tick()
    assert mirror.state == vm.STATE_ACTIVE
    assert len(openvr.overlay.created) == 2, "the same keys can be created again"
    assert len(openvr.overlay.uploads) == 2


def test_session_is_closed_when_the_overlay_interface_is_missing(openvr):
    openvr.fail_overlay_interface = RuntimeError("VRInitError_Init_InterfaceNotFound")
    sink = OpenVROverlaySink()
    assert sink.available is False
    assert "InterfaceNotFound" in (sink.init_error or "")
    assert openvr.inits == 1 and openvr.shutdowns == 1


# ---------------------------------------------------------------------------
# VR status text in the Live tab
# ---------------------------------------------------------------------------


def test_status_text_shows_upload_failures(live_tab, openvr):
    """It kept saying "VR mirror active" while every frame was refused."""
    live_tab._checkboxes["gear"].setChecked(True)
    live_tab._vr_enable.setChecked(True)
    mirror = live_tab._vr_mirror
    mirror._tick()
    assert tr("VR mirror active (SteamVR overlay).") in live_tab._vr_status.text()

    openvr.overlay.fail_upload = RuntimeError("VROverlayError_RequestFailed")
    live_tab._source.feed(real_snapshot(view_gear=4))  # a new picture to send
    mirror._tick()
    text = live_tab._vr_status.text()
    assert tr("VR mirror active (SteamVR overlay).") not in text
    assert tr("VR mirror: SteamVR is refusing the overlays, retrying: ") in text
    assert "VROverlayError_RequestFailed" in text


def test_status_text_and_checkbox_follow_steamvr_quitting(live_tab, openvr):
    live_tab._checkboxes["gear"].setChecked(True)
    live_tab._vr_enable.setChecked(True)
    mirror = live_tab._vr_mirror
    mirror._tick()

    openvr.announce_quit()
    mirror._tick()

    assert live_tab._vr_enable.isChecked() is False
    assert not live_tab._vr_status_timer.isActive()
    assert live_tab._vr_status.text() == tr(
        "SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."
    )
    assert not openvr.session_open

    # Ticking the box again opens a new session.
    live_tab._vr_enable.setChecked(True)
    assert openvr.inits == 2 and openvr.session_open
    assert live_tab._vr_mirror.state == vm.STATE_ACTIVE


def test_status_text_when_vr_is_not_available(live_tab, monkeypatch):
    monkeypatch.setitem(sys.modules, "openvr", None)  # the package is not installed
    live_tab._vr_enable.setChecked(True)
    assert live_tab._vr_enable.isChecked() is False
    assert live_tab._vr_status.text().startswith(tr("VR mirror unavailable: "))


def test_unticking_the_vr_box_releases_the_session(live_tab, openvr):
    """A mirror that is off reads no events: it must not hold a session open."""
    live_tab._checkboxes["gear"].setChecked(True)
    live_tab._vr_enable.setChecked(True)
    live_tab._vr_mirror._tick()
    assert openvr.session_open

    live_tab._vr_enable.setChecked(False)
    assert not openvr.session_open
    assert openvr.overlay.created == {}

    live_tab._vr_enable.setChecked(True)  # a fresh session, not the old sink
    assert openvr.inits == 2 and openvr.session_open
    live_tab._vr_mirror._tick()
    assert live_tab._vr_mirror.state == vm.STATE_ACTIVE


def test_module_unticked_while_failing_does_not_leave_the_mirror_failing(mirror_setup, openvr):
    mirror, clock, _source, _states = mirror_setup
    windows = mirror._provider()
    mirror.enable()
    mirror._tick()
    # SteamVR refuses to create the overlay of a third module...
    from lfs_telemetry.studio.widgets.live_modules import RpmWindow

    extra = show(RpmWindow(windows["gear"]._source))
    mirror._provider = lambda: {**windows, "rpm": extra}
    try:
        openvr.overlay.fail_transform = RuntimeError("VROverlayError_RequestFailed")
        mirror._tick()
        assert mirror.state == vm.STATE_FAILING
        # ...and the user unticks that module before the mirror gives up.
        extra.hide()
        clock.now += vm.RETRY_MAX_S
        mirror._tick()
        assert mirror.state == vm.STATE_ACTIVE
        assert mirror.last_error is None
    finally:
        dispose(extra)
