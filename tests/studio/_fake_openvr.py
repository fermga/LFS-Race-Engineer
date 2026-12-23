"""A stand-in for the ``openvr`` package (pyopenvr), for the VR tests.

The real package is optional, needs SteamVR and a headset, and is not
installed in CI. :func:`install` puts a module with the same names in
``sys.modules``, so :class:`OpenVROverlaySink` finds it through its
normal lazy import. The fake records every call and can be told to
fail, or to announce that SteamVR is closing.
"""

from __future__ import annotations

import ctypes
import sys
import types
from typing import Any

import pytest

#: Same numeric value as the real ``openvr.VREvent_Quit``.
VREVENT_QUIT = 700
VREVENT_OTHER = 100


class FakeOverlay:
    """``IVROverlay``: overlay handles and the frames uploaded to them."""

    def __init__(self) -> None:
        self.created: dict[int, str] = {}  # handle -> key, overlays that exist
        self.destroyed: list[int] = []
        self.uploads: list[tuple[int, int, int]] = []  # handle, width, height
        self.upload_attempts = 0
        self.widths: list[tuple[int, float]] = []
        self.transforms: list[tuple[int, int, tuple[tuple[float, ...], ...]]] = []
        self.transform_attempts = 0
        self.shown: list[int] = []
        self.hidden: list[int] = []
        self.fail_upload: Exception | None = None
        self.fail_width: Exception | None = None
        self.fail_transform: Exception | None = None
        self.fail_hide: Exception | None = None
        self.fail_destroy: Exception | None = None
        self._next_handle = 100

    def createOverlay(self, key: str, name: str) -> int:
        if key in self.created.values():
            # What SteamVR does: an overlay key can exist only once.
            raise RuntimeError("VROverlayError_KeyInUse")
        self._next_handle += 1
        self.created[self._next_handle] = key
        return self._next_handle

    def setOverlayWidthInMeters(self, handle: int, width: float) -> None:
        if self.fail_width is not None:
            raise self.fail_width
        self.widths.append((handle, width))

    def setOverlayTransformAbsolute(self, handle: int, origin: Any, transform: Any) -> None:
        self.transform_attempts += 1
        if self.fail_transform is not None:
            raise self.fail_transform
        self.transforms.append((handle, origin, tuple(tuple(row) for row in transform.m)))

    def setOverlayRaw(self, handle: int, buffer: Any, w: int, h: int, bpp: int) -> None:
        self.upload_attempts += 1
        if self.fail_upload is not None:
            raise self.fail_upload
        assert len(bytes(buffer)) == w * h * bpp
        self.uploads.append((handle, w, h))

    def showOverlay(self, handle: int) -> None:
        self.shown.append(handle)

    def hideOverlay(self, handle: int) -> None:
        if self.fail_hide is not None:
            raise self.fail_hide
        self.hidden.append(handle)

    def destroyOverlay(self, handle: int) -> None:
        if self.fail_destroy is not None:
            raise self.fail_destroy
        self.created.pop(handle, None)
        self.destroyed.append(handle)


class FakeSystem:
    """``IVRSystem``: the event queue and the headset."""

    def __init__(self) -> None:
        self.events: list[int] = []
        self.quit_acknowledged = 0
        self.pose_queries: list[tuple[int, float, int]] = []
        self.hmd = types.SimpleNamespace(
            bDeviceIsConnected=True,
            bPoseIsValid=True,
            eTrackingResult=200,
            mDeviceToAbsoluteTracking=types.SimpleNamespace(
                m=[[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 1.5], [0.0, 0.0, 1.0, 0.0]]
            ),
        )

    def getDeviceToAbsoluteTrackingPose(self, origin: int, delay: float, poses: Any) -> Any:
        self.pose_queries.append((origin, delay, len(poses)))
        poses[0] = self.hmd
        return poses

    def pollNextEvent(self, event: Any) -> bool:
        if not self.events:
            return False
        event.eventType = self.events.pop(0)
        return True

    def acknowledgeQuit_Exiting(self) -> None:
        self.quit_acknowledged += 1

    def isTrackedDeviceConnected(self, index: int) -> bool:
        return True

    def getStringTrackedDeviceProperty(self, index: int, prop: int) -> str:
        return "fake-hmd" if prop == 1001 else "fake-tracker"


class FakeApplications:
    def getCurrentSceneProcessId(self) -> int:
        return 0


class _Matrix34:
    def __init__(self) -> None:
        self.m = [[0.0] * 4 for _ in range(3)]


class _Event:
    def __init__(self) -> None:
        self.eventType = 0


class FakeOpenVR(types.ModuleType):
    """The module itself: ``openvr.init()``, ``openvr.VROverlay()``..."""

    VRApplication_Overlay = 2
    TrackingUniverseSeated = 0
    TrackingUniverseStanding = 1
    TrackingResult_Running_OK = 200
    k_unTrackedDeviceIndex_Hmd = 0
    TrackedDevicePose_t = ctypes.py_object
    VREvent_Quit = VREVENT_QUIT
    Prop_TrackingSystemName_String = 1000
    Prop_ModelNumber_String = 1001
    HmdMatrix34_t = _Matrix34
    VREvent_t = _Event

    def __init__(self) -> None:
        super().__init__("openvr")
        self.overlay = FakeOverlay()
        self.system = FakeSystem()
        self.applications = FakeApplications()
        self.inits = 0
        self.shutdowns = 0
        self.fail_init: Exception | None = None
        self.fail_overlay_interface: Exception | None = None

    @property
    def session_open(self) -> bool:
        """Is there an OpenVR session that nobody has closed?"""
        return self.inits > self.shutdowns

    def init(self, app_type: int) -> None:
        if self.fail_init is not None:
            raise self.fail_init
        self.inits += 1

    def shutdown(self) -> None:
        self.shutdowns += 1

    def VROverlay(self) -> FakeOverlay:
        if self.fail_overlay_interface is not None:
            raise self.fail_overlay_interface
        return self.overlay

    def VRSystem(self) -> FakeSystem:
        return self.system

    def VRApplications(self) -> FakeApplications:
        return self.applications

    def announce_quit(self) -> None:
        """SteamVR is closing: queue ``VREvent_Quit`` among other events."""
        self.system.events += [VREVENT_OTHER, VREVENT_QUIT, VREVENT_OTHER]


def install(monkeypatch: pytest.MonkeyPatch) -> FakeOpenVR:
    """Make ``import openvr`` return a fresh fake for the rest of the test."""
    fake = FakeOpenVR()
    monkeypatch.setitem(sys.modules, "openvr", fake)
    return fake
