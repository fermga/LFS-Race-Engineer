"""Simulated OpenVR placement, frame upload and graceful degradation."""

from __future__ import annotations

import sys
import types
from dataclasses import replace

import pytest

from tests.studio import _fake_openvr


@pytest.fixture()
def no_openvr(monkeypatch):
    """Ensure ``import openvr`` fails inside the sink."""
    # Hide any real openvr import. The sink imports it when it is built,
    # so the module itself does not need reloading.
    monkeypatch.setitem(sys.modules, "openvr", None)
    from lfs_telemetry.studio.vr import openvr_overlay

    return openvr_overlay


def test_sink_reports_unavailable_without_openvr(no_openvr):
    sink = no_openvr.OpenVROverlaySink()
    assert sink.available is False
    assert sink.init_error is not None


def test_api_is_safe_noop_without_openvr(no_openvr):
    sink = no_openvr.OpenVROverlaySink()
    # ensure_overlay returns False, never raises
    assert sink.ensure_overlay("speed") is False
    assert sink.anchor_here() is False
    # upload returns False, never raises (image arg is unused on no-op path)
    assert sink.upload("speed", image=types.SimpleNamespace()) is False
    # set_visible / destroy_overlay / shutdown are no-ops
    sink.set_visible("speed", True)
    sink.destroy_overlay("speed")
    sink.shutdown()


def test_overlay_pose_matrix_is_identity_rotation():
    from lfs_telemetry.studio.vr.openvr_overlay import OverlayPose

    pose = OverlayPose(x=0.1, y=-0.3, z=-2.0, width_m=0.5)
    m = pose.to_matrix34()
    assert m[0][:3] == (1.0, 0.0, 0.0)
    assert m[1][:3] == (0.0, 1.0, 0.0)
    assert m[2][:3] == (0.0, 0.0, 1.0)
    assert (m[0][3], m[1][3], m[2][3]) == (0.1, -0.3, -2.0)


@pytest.mark.parametrize("xyz", [(0.8, -0.45, -1.2), (-0.4, 0.7, -1.9), (0.0, 1.0, 0.0)])
def test_facing_the_seat_keeps_the_panel_orthonormal_and_level(xyz):
    import numpy as np

    from lfs_telemetry.studio.vr.openvr_overlay import OverlayPose

    matrix = np.array(OverlayPose(*xyz, face_center=True).to_matrix34())
    rotation = matrix[:, :3]
    assert matrix[:, 3] == pytest.approx(xyz)
    assert rotation[:, 2] == pytest.approx(-np.array(xyz) / np.linalg.norm(xyz))
    assert rotation[1, 0] == 0.0
    assert rotation.T @ rotation == pytest.approx(np.eye(3))
    assert np.linalg.det(rotation) == pytest.approx(1.0)


def test_width_update_is_retried_without_replacing_the_transform(monkeypatch):
    from lfs_telemetry.studio.vr.openvr_overlay import OpenVROverlaySink, OverlayPose

    fake = _fake_openvr.install(monkeypatch)
    sink = OpenVROverlaySink()
    try:
        initial = OverlayPose(width_m=0.25)
        wider = replace(initial, width_m=0.42)
        assert sink.ensure_overlay("speed", pose=initial)
        handle = fake.overlay.transforms[0][0]
        fake.overlay.fail_width = RuntimeError("width rejected")
        assert not sink.ensure_overlay("speed", pose=wider)
        assert "width rejected" in sink.last_error
        fake.overlay.fail_width = None
        assert sink.ensure_overlay("speed", pose=wider)
        assert sink.last_error is None
        assert sink.ensure_overlay("speed", pose=wider)
        assert fake.overlay.widths == [(handle, initial.width_m), (handle, wider.width_m)]
        assert len(fake.overlay.transforms) == 1
    finally:
        sink.shutdown()


# ---------------------------------------------------------------------------
# Live-conversion regression tests.
#
# These exercise the exact arguments the sink hands to pyopenvr, using
# real ``openvr`` ctypes types but a fake IVROverlay so no SteamVR /
# headset is needed. They guard the class of bug where a Python tuple or
# ``bytes`` object is passed to a pyopenvr method that internally calls
# ``ctypes.byref`` (which raises ``TypeError`` on non-ctypes objects and
# silently disabled the whole VR overlay path).
# ---------------------------------------------------------------------------


class _FakeOverlay:
    """Minimal IVROverlay stand-in that records the args it receives."""

    def __init__(self) -> None:
        self.transform = None
        self.tracking_origin = None
        self.raw_buffer = None
        self.shown: list[int] = []
        self._next_handle = 100

    def createOverlay(self, key, name):
        self._next_handle += 1
        return self._next_handle

    def setOverlayWidthInMeters(self, handle, width):
        self.width = width

    def setOverlayTransformAbsolute(
        self,
        handle,
        tracking_origin,
        transform,
    ):
        self.tracking_origin = tracking_origin
        self.transform = transform

    def setOverlayRaw(self, handle, buffer, w, h, bpp):
        self.raw_buffer = buffer

    def showOverlay(self, handle):
        self.shown.append(handle)


def _make_live_sink(openvr_mod, fake_overlay):
    """Build a sink with real openvr types but a fake IVROverlay.

    Bypasses ``__init__`` (which needs a live SteamVR) so the pixel and
    transform conversion logic can be exercised deterministically.
    """
    import threading

    from lfs_telemetry.studio.vr.openvr_overlay import OpenVROverlaySink

    sink = OpenVROverlaySink.__new__(OpenVROverlaySink)
    sink._lock = threading.Lock()
    sink._openvr = openvr_mod
    sink._vr_overlay = fake_overlay
    sink._initialized = True
    sink._init_error = None
    sink._last_error = None
    sink._entries = {}
    sink._seat_in_room = None
    return sink


def test_ensure_overlay_passes_ctypes_transform():
    """Overlays anchor in seated space with a real ``HmdMatrix34_t``.

    Using an absolute (seated) transform keeps each panel fixed in the
    cockpit instead of following the gaze. pyopenvr calls
    ``ctypes.byref`` on the matrix; a plain tuple would raise and leave
    the overlay created-but-invisible.
    """
    import ctypes

    openvr = pytest.importorskip("openvr")
    fake = _FakeOverlay()
    sink = _make_live_sink(openvr, fake)

    assert sink.ensure_overlay("speed") is True
    assert fake.tracking_origin == openvr.TrackingUniverseSeated
    assert isinstance(fake.transform, openvr.HmdMatrix34_t)
    # Must not raise — this is what pyopenvr does internally.
    ctypes.byref(fake.transform)


def test_anchor_here_uses_the_pyopenvr_pose_array_without_initialising_steamvr(monkeypatch):
    """Run the real pyopenvr argument conversion against a fake function table."""
    import ctypes

    openvr = pytest.importorskip("openvr")
    calls = []

    def read_headset(origin, delay, pointer, count):
        calls.append((origin, delay, count))
        pose = ctypes.cast(pointer, ctypes.POINTER(openvr.TrackedDevicePose_t))[0]
        pose.bDeviceIsConnected = pose.bPoseIsValid = True
        pose.eTrackingResult = openvr.TrackingResult_Running_OK
        m = pose.mDeviceToAbsoluteTracking.m
        m[0][0] = m[1][1] = m[2][2] = 1.0
        m[1][3] = 1.5

    system = types.SimpleNamespace(
        function_table=types.SimpleNamespace(getDeviceToAbsoluteTrackingPose=read_headset)
    )
    system.getDeviceToAbsoluteTrackingPose = types.MethodType(
        openvr.IVRSystem.getDeviceToAbsoluteTrackingPose, system
    )
    monkeypatch.setattr(openvr, "VRSystem", lambda: system)
    overlay = _FakeOverlay()
    sink = _make_live_sink(openvr, overlay)
    assert sink.anchor_here()
    assert sink.ensure_overlay("speed")
    assert calls == [(openvr.TrackingUniverseStanding, 0.0, 1)]
    assert overlay.tracking_origin == openvr.TrackingUniverseStanding
    assert overlay.transform.m[1][3] == pytest.approx(1.3)


def test_upload_passes_ctypes_pixel_buffer():
    """The pixel buffer must be a ctypes array, not raw ``bytes``.

    pyopenvr calls ``ctypes.byref`` on it before handing it to
    ``setOverlayRaw``; raw ``bytes`` would raise and drop the frame.
    """
    import ctypes

    openvr = pytest.importorskip("openvr")
    QImage = pytest.importorskip("PySide6.QtGui").QImage

    fake = _FakeOverlay()
    sink = _make_live_sink(openvr, fake)
    assert sink.ensure_overlay("speed") is True

    img = QImage(8, 4, QImage.Format.Format_RGBA8888)
    img.fill(0xFF112233)
    assert sink.upload("speed", img) is True

    # Must not raise, and must carry the full RGBA payload.
    ctypes.byref(fake.raw_buffer)
    assert len(bytes(fake.raw_buffer)) == 8 * 4 * 4
    # First upload also shows the overlay.
    assert fake.shown


class _SessionEndsAtTheLock:
    """A lock under which the session turns out to be gone.

    What a ``shutdown()`` from another thread does to a call that checked
    ``available`` first and took the lock afterwards.
    """

    def __init__(self, sink) -> None:
        self._sink = sink

    def __enter__(self):
        self._sink._vr_overlay = None
        return self

    def __exit__(self, *exc) -> bool:
        return False


def test_a_session_that_ends_between_the_check_and_the_call_is_not_a_failure():
    """MEJ-03: the calls read the session under the lock, not before it.

    They used to check ``available`` outside the lock and then use
    ``self._vr_overlay`` inside it: a shutdown in between made them call a
    method of ``None``, which was caught and recorded as a failed overlay
    call. The session being over is not a failure of the call.
    """
    QImage = pytest.importorskip("PySide6.QtGui").QImage
    image = QImage(8, 4, QImage.Format.Format_RGBA8888)
    image.fill(0xFF112233)

    def sink_with_an_overlay():
        fake = _FakeOverlay()
        sink = _make_live_sink(types.SimpleNamespace(), fake)
        sink._entries["speed"] = sink_module._OverlayEntry(handle=7, width_m=0.3)
        return sink

    from lfs_telemetry.studio.vr import openvr_overlay as sink_module

    for call in (
        lambda sink: sink.upload("speed", image),
        lambda sink: sink.ensure_overlay("rpm"),
        lambda sink: sink.set_visible("speed", True),
        lambda sink: sink.destroy_overlay("speed"),
    ):
        sink = sink_with_an_overlay()
        sink._lock = _SessionEndsAtTheLock(sink)

        assert not call(sink)  # False or None: nothing was done

        assert sink.last_error is None
        assert "speed" in sink._entries  # and nothing was forgotten half-way
