"""VR mirror availability, seated panel placement and conditional alerts."""

# ruff: noqa: E402 -- Qt is optional and needs an offscreen platform before import.

from __future__ import annotations

import os
import sys
from dataclasses import replace

import pytest

PySide6 = pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.vr import vr_mirror as vm
from lfs_telemetry.studio.vr.openvr_overlay import OverlayPose
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import FlagsWindow, GearWindow, SpeedWindow
from tests.studio import _fake_openvr
from tests.studio._live_fixtures import ManualClock, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def no_openvr(monkeypatch, qapp):
    """Make ``import openvr`` fail, as on a machine without the package.

    The sink imports ``openvr`` when it is built, not when its module is
    loaded, so nothing needs reloading (reloading left two copies of
    every class in the process).
    """
    monkeypatch.setitem(sys.modules, "openvr", None)
    from lfs_telemetry.studio.vr import vr_mirror

    return vr_mirror


def test_mirror_enable_returns_false_without_openvr(no_openvr):
    mirror = no_openvr.VrMirror(provider=dict)
    try:
        assert mirror.enable() is False
        assert mirror.is_enabled is False
        assert mirror.is_available is False
    finally:
        mirror.shutdown()


def test_mirror_disable_is_safe_when_never_enabled(no_openvr):
    mirror = no_openvr.VrMirror(provider=dict)
    # disable() before enable() must not raise.
    mirror.disable()
    mirror.shutdown()


def test_mirror_provider_called_on_demand(no_openvr):
    """Even without VR, the provider isn't called until enable()."""
    calls = {"n": 0}

    def provider():
        calls["n"] += 1
        return {}

    mirror = no_openvr.VrMirror(provider=provider)
    try:
        assert calls["n"] == 0
        mirror.enable()  # returns False, never starts ticking
        assert calls["n"] == 0
    finally:
        mirror.shutdown()


def test_pose_changes_are_seated_independent_of_frames_and_local_to_one_panel(qapp, monkeypatch):
    fake = _fake_openvr.install(monkeypatch)
    overlay = fake.overlay
    source = LiveDataSource()
    windows = {"speed": show(SpeedWindow(source)), "gear": show(GearWindow(source))}
    source.feed(real_snapshot())
    mirror = vm.VrMirror(provider=lambda: windows)
    try:
        initial = OverlayPose(x=0.1, y=0.2, z=-1.2, width_m=0.32)
        mirror.set_pose("speed", initial)
        assert fake.inits == 0
        assert mirror.enable()
        mirror._tick()
        speed, gear = overlay.shown
        origin = fake.TrackingUniverseSeated
        assert overlay.transforms == [
            (speed, origin, initial.to_matrix34()),
            (gear, origin, vm._DEFAULT_POSES["gear"].to_matrix34()),
        ]
        assert overlay.widths == [
            (speed, initial.width_m),
            (gear, vm._DEFAULT_POSES["gear"].width_m),
        ]

        moved = replace(initial, x=-0.3, y=0.05, z=-1.9)
        mirror.set_pose("speed", moved)
        mirror._tick()
        mirror.set_pose("speed", moved)
        for _ in range(10):
            mirror._tick()
        assert len(overlay.transforms) == 3 and len(overlay.widths) == 2
        assert overlay.transforms[-1] == (speed, origin, moved.to_matrix34())

        mirror.set_pose("speed", replace(moved, width_m=0.24))
        mirror._tick()
        assert len(overlay.transforms) == 3 and len(overlay.widths) == 3
        assert overlay.widths[-1] == (speed, 0.24)

        default = vm._DEFAULT_POSES["speed"]
        mirror.set_pose("speed", default)
        mirror._tick()
        assert overlay.transforms[-1] == (speed, origin, default.to_matrix34())
        assert overlay.widths[-1] == (speed, default.width_m)
        assert len(overlay.uploads) == 2 and not overlay.destroyed
        assert not fake.system.pose_queries
    finally:
        mirror.shutdown()
        dispose(*windows.values())


def _shown_flag(key: str):
    source = LiveDataSource()
    win = show(FlagsWindow(source))
    source.feed(real_snapshot(traffic={key: True}))
    return win


@pytest.fixture()
def flags(qapp, monkeypatch):
    fake = _fake_openvr.install(monkeypatch)
    clock = ManualClock()
    windows = {"flags": _shown_flag("blue_flag")}
    mirror = vm.VrMirror(provider=lambda: windows, clock=clock)
    try:
        assert mirror.enable()
        mirror._tick()
        assert len(fake.overlay.shown) == 1
        yield mirror, windows, fake, clock
    finally:
        mirror.shutdown()
        dispose(*windows.values())


def test_hidden_panel_keeps_its_pose_across_visibility_and_session_changes(flags):
    mirror, windows, fake, _clock = flags
    overlay = fake.overlay
    win = windows["flags"]
    win.hide()
    mirror._tick()
    pose = OverlayPose(x=-0.6, y=0.1, z=-1.0, width_m=0.27)
    mirror.set_pose("flags", pose)
    mirror._tick()
    assert len(overlay.transforms) == len(overlay.shown) == 1
    win.show()
    mirror._tick()
    assert overlay.transforms[-1] == (
        overlay.shown[0],
        fake.TrackingUniverseSeated,
        pose.to_matrix34(),
    )
    mirror.shutdown()
    assert mirror.enable()
    mirror._tick()
    handle = overlay.shown[-1]
    assert handle != overlay.shown[0]
    assert overlay.transforms[-1] == (handle, fake.TrackingUniverseSeated, pose.to_matrix34())
    assert overlay.widths[-1] == (handle, pose.width_m)


def test_failed_pose_change_retries_without_recreating_or_reuploading_the_panel(flags):
    mirror, _windows, fake, clock = flags
    overlay = fake.overlay
    handle = overlay.shown[0]
    pose = OverlayPose(x=0.3, y=0.5, width_m=0.25)
    overlay.fail_transform = RuntimeError("position rejected")
    mirror.set_pose("flags", pose)
    mirror._tick()
    assert mirror.state == vm.STATE_FAILING and "position rejected" in mirror.last_error
    assert len(overlay.transforms) == 1
    assert overlay.widths[-1] == (handle, pose.width_m)
    overlay.fail_transform = None
    mirror._tick()
    assert overlay.transform_attempts == 2
    clock.now += vm.RETRY_FIRST_S
    mirror._tick()
    assert mirror.state == vm.STATE_ACTIVE and mirror.last_error is None
    assert overlay.transforms[-1] == (handle, fake.TrackingUniverseSeated, pose.to_matrix34())
    assert len(overlay.widths) == 2
    assert len(overlay.uploads) == 1 and not overlay.destroyed


def test_room_anchor_is_sampled_once_and_rotates_new_panels_without_head_following(flags):
    import numpy as np

    mirror, windows, fake, _clock = flags
    overlay = fake.overlay
    hmd = fake.system.hmd.mDeviceToAbsoluteTracking.m
    # Facing room -X and looking up. Only yaw and the position should survive.
    hmd[:] = [[0, 0.6, 0.8, 2], [0, 0.8, -0.6, 1.4], [-1, 0, 0, -3]]
    assert mirror.anchor_here()
    mirror._tick()
    handle, origin, matrix = overlay.transforms[-1]
    assert handle == overlay.shown[0] and origin == fake.TrackingUniverseStanding
    seat = np.array([2, 1.4, -3])
    yaw = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    assert np.array(matrix)[:, :3] == pytest.approx(yaw)
    assert np.array(matrix)[:, 3] == pytest.approx(seat + yaw @ np.array([0, 0.25, -1.5]))

    # Looking elsewhere and leaning over should not move even a newly added panel.
    hmd[:] = [[1, 0, 0, 6], [0, 1, 0, 4], [0, 0, 1, 2]]
    pose = OverlayPose(x=0.3, y=-0.2, z=-1.2, face_center=True)
    mirror.set_pose("speed", pose)
    windows["speed"] = show(SpeedWindow(LiveDataSource()))
    for _ in range(12):
        mirror._tick()
    assert fake.system.pose_queries == [(fake.TrackingUniverseStanding, 0.0, 1)]
    assert len(overlay.transforms) == 3 and len(overlay.uploads) == 2
    speed, origin, matrix = overlay.transforms[-1]
    assert speed != handle and origin == fake.TrackingUniverseStanding
    world = np.array(matrix)
    assert world[:, :3] == pytest.approx(yaw @ np.array(pose.to_matrix34())[:, :3])
    assert world[:, 3] == pytest.approx(seat + yaw @ np.array([pose.x, pose.y, pose.z]))
    normal = seat - world[:, 3]
    assert world[:, 2] == pytest.approx(normal / np.linalg.norm(normal))

    assert mirror.anchor_here()
    mirror._tick()
    assert len(fake.system.pose_queries) == 2 and len(overlay.transforms) == 5
    assert np.array(overlay.transforms[-1][2])[:, 3] == pytest.approx([6.3, 3.8, 0.8])
    assert len(overlay.uploads) == 2


@pytest.mark.parametrize("bad", ["disconnected", "invalid", "lost", "vertical", "nan"])
def test_invalid_tracking_preserves_the_last_good_room_anchor(flags, bad):
    mirror, _windows, fake, _clock = flags
    assert mirror.anchor_here()
    mirror._tick()
    hmd = fake.system.hmd
    hmd.mDeviceToAbsoluteTracking.m[1][3] = 9.0
    if bad == "disconnected":
        hmd.bDeviceIsConnected = False
    elif bad == "invalid":
        hmd.bPoseIsValid = False
    elif bad == "lost":
        hmd.eTrackingResult = 201
    elif bad == "vertical":
        hmd.mDeviceToAbsoluteTracking.m[2][2] = 0.0
    else:
        hmd.mDeviceToAbsoluteTracking.m[0][3] = float("nan")
    assert not mirror.anchor_here()
    mirror.set_pose("flags", OverlayPose(y=-0.1))
    mirror._tick()
    _, origin, matrix = fake.overlay.transforms[-1]
    assert origin == fake.TrackingUniverseStanding
    assert matrix[1][3] == pytest.approx(1.4)
    assert mirror.state == vm.STATE_ACTIVE
    assert len(fake.system.pose_queries) == 2


@pytest.mark.parametrize("stop", ["disable", "shutdown"])
def test_reactivation_returns_to_seated_space_and_keeps_custom_placements(flags, stop):
    mirror, _windows, fake, _clock = flags
    pose = OverlayPose(x=0.24, y=0.6, z=-1.4, face_center=True)
    mirror.set_pose("flags", pose)
    assert mirror.anchor_here()
    mirror._tick()
    assert fake.overlay.transforms[-1][1] == fake.TrackingUniverseStanding
    getattr(mirror, stop)()
    assert not mirror.anchor_here()
    assert mirror.enable()
    mirror._tick()
    assert fake.overlay.transforms[-1][1:] == (fake.TrackingUniverseSeated, pose.to_matrix34())
    assert len(fake.system.pose_queries) == 1


def test_hidden_flag_waits_for_a_successful_upload_before_reappearing(flags):
    mirror, windows, fake, clock = flags
    win, overlay = windows["flags"], fake.overlay
    handle = overlay.shown[0]
    win.hide()
    mirror._tick()
    assert overlay.hidden == [handle]
    win.show()
    win._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    overlay.fail_upload = RuntimeError("frame rejected")
    mirror._tick()
    assert mirror.state == vm.STATE_FAILING
    assert overlay.shown == [handle], "the old blue flag must stay hidden"
    overlay.fail_upload = None
    clock.now += vm.RETRY_FIRST_S
    mirror._tick()
    assert overlay.shown == [handle, handle]
    assert len(overlay.uploads) == 2 and mirror.state == vm.STATE_ACTIVE


@pytest.mark.parametrize("failure", ["upload", "render"])
def test_changed_flag_is_hidden_until_its_replacement_succeeds(flags, monkeypatch, failure):
    mirror, windows, fake, clock = flags
    win, overlay = windows["flags"], fake.overlay
    handle = overlay.shown[0]
    win._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    assert win.isVisible() and win._build_view() == (False, True)

    def broken_render():
        raise RuntimeError("frame rejected")

    with monkeypatch.context() as patch:
        if failure == "upload":
            patch.setattr(overlay, "fail_upload", RuntimeError("frame rejected"))
        else:
            patch.setattr(win, "render_to_image", broken_render)
        mirror._tick()
        assert overlay.hidden == [handle], "the blue flag no longer applies"
        assert mirror.state == vm.STATE_FAILING and "frame rejected" in mirror.last_error

    mirror._tick()
    assert overlay.shown == [handle] and len(overlay.uploads) == 1
    clock.now += vm.RETRY_FIRST_S
    mirror._tick()
    assert overlay.shown == [handle, handle] and len(overlay.uploads) == 2
    assert mirror.state == vm.STATE_ACTIVE and mirror.last_error is None


def test_flag_changed_while_waiting_for_a_move_retires_only_the_outdated_image(flags):
    mirror, windows, fake, clock = flags
    overlay = fake.overlay
    handle = overlay.shown[0]
    overlay.fail_transform = RuntimeError("move rejected")
    mirror.set_pose("flags", OverlayPose(x=0.25))
    mirror._tick()
    assert not overlay.hidden  # The blue flag is still correct at its previous position.
    windows["flags"]._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    mirror._tick()
    assert overlay.hidden == [handle]
    assert overlay.transform_attempts == 2
    overlay.fail_transform = None
    clock.now += vm.RETRY_FIRST_S
    mirror._tick()
    assert overlay.shown == [handle, handle] and len(overlay.uploads) == 2
    assert mirror.state == vm.STATE_ACTIVE


def test_replacing_a_window_with_the_same_revision_still_uploads_its_picture(flags):
    mirror, windows, fake, _clock = flags
    original = windows["flags"]
    windows["flags"] = _shown_flag("yellow_flag")
    dispose(original)
    assert windows["flags"].content_revision == original.content_revision
    mirror._tick()
    mirror._tick()
    assert len(fake.overlay.uploads) == 2
    assert len(fake.overlay.created) == 1


def test_failed_hide_retires_the_handle_and_creates_a_fresh_one_on_return(flags):
    mirror, windows, fake, _clock = flags
    overlay = fake.overlay
    handle = overlay.shown[0]
    overlay.fail_hide = RuntimeError("hide rejected")
    windows["flags"].hide()
    mirror._tick()
    assert overlay.destroyed == [handle] and not overlay.created
    assert mirror.state == vm.STATE_ACTIVE
    windows["flags"].show()
    windows["flags"]._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    mirror._tick()
    assert len(overlay.shown) == 2 and overlay.shown[-1] != handle


def test_rejected_hide_and_destruction_close_the_session_instead_of_leaving_a_flag(flags):
    mirror, windows, fake, _clock = flags
    fake.overlay.fail_hide = RuntimeError("hide rejected")
    fake.overlay.fail_destroy = RuntimeError("destroy rejected")
    windows["flags"].hide()
    mirror._tick()
    assert mirror.state == vm.STATE_STOPPED and mirror.stop_reason == vm.REASON_FAILURES
    assert "destroy rejected" in mirror.last_error
    assert not fake.session_open
