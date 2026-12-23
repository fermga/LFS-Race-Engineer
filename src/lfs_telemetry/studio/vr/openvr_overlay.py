"""OpenVR / SteamVR overlay sink for live overlay modules.

This module lets every :class:`_LiveModuleWindow` from
:mod:`lfs_telemetry.studio.widgets.live_modules` push its current
``render_to_image()`` output to a SteamVR ``IVROverlay`` so the user
sees the same overlay layer in their HMD that they configured on the
desktop.

Design rules (kept deliberately small):

* **Single content model** — pixels come from
  ``_LiveModuleWindow.render_to_image()``. No re-painting, no parallel
  rendering pipeline. Visual parity with the desktop window is by
  construction.
* **One IVROverlay handle per module**, keyed by ``MODULE_ID``. SteamVR
  supports many simultaneous overlays, which mirrors our N independent
  draggable windows.
* **Graceful absence**: if ``openvr`` isn't installed, or SteamVR isn't
  running, or any OpenVR call fails at init time, the adapter logs the
  reason, sets ``available=False``, and the rest of the studio keeps
  working. We never crash the main app because the user doesn't have
  a headset on.
* **Failures are reported, not swallowed**: a call that fails after
  init returns ``False`` and leaves the reason in ``last_error``, so
  the orchestrator can back off and tell the user; ``poll_quit`` says
  when SteamVR is closing, which is when the session must be released.
* **Windows-only** in practice (matches the rest of this project's
  shipping target). The ``vr`` extra in ``pyproject.toml`` already
  guards the dep with ``sys_platform == 'win32'``.

VrMirror chooses which panels to place and when to upload frames. The
sink keeps each transform fixed in seated space or at a room-space
origin sampled once on explicit request.
"""

from __future__ import annotations

import contextlib
import ctypes
import logging
import math
import threading
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from PySide6.QtGui import QImage

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lazy-import wrapper so absence of the dep / SteamVR is non-fatal.
# ---------------------------------------------------------------------------


def _try_import_openvr() -> Any | None:
    try:
        import openvr
    except Exception as exc:  # pragma: no cover - environment dependent
        log.info("openvr not importable: %s", exc)
        return None
    return openvr


# ---------------------------------------------------------------------------
# Pose helpers
# ---------------------------------------------------------------------------


_Matrix34 = tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class OverlayPose:
    """Panel placement in metres from the fixed seat origin.

    +X points right, +Y up and -Z forward. With ``face_center``, the
    front of the panel points at that origin even when the head moves.
    """

    x: float = 0.0
    y: float = -0.2
    z: float = -1.5
    width_m: float = 0.40
    face_center: bool = False

    def to_matrix34(self) -> _Matrix34:
        """Build a row-major rigid transform with horizontal panel edges."""
        if self.face_center:
            x, y, z = self.x, self.y, self.z
            horizontal = math.hypot(x, z)
            distance = math.hypot(horizontal, y)
            if distance:
                # Local +Z faces the seat. +X is horizontal and +Y is
                # their cross product. Directly overhead, keep seat right.
                nx, ny, nz = -x / distance, -y / distance, -z / distance
                rx, rz = (-z / horizontal, x / horizontal) if horizontal else (1.0, 0.0)
                return (
                    (rx, ny * rz, nx, x),
                    (0.0, horizontal / distance, ny, y),
                    (rz, -ny * rx, nz, z),
                )
        return (
            (1.0, 0.0, 0.0, self.x),
            (0.0, 1.0, 0.0, self.y),
            (0.0, 0.0, 1.0, self.z),
        )


def _seat_in_room(hmd: Any) -> _Matrix34:
    """Keep the headset's position and horizontal heading, dropping pitch and roll."""
    m = hmd.mDeviceToAbsoluteTracking.m
    if not all(math.isfinite(value) for row in m for value in row):
        raise ValueError("Non-finite headset pose")
    # Project local +Z onto the room floor. Looking vertically up or
    # down gives no reliable forward direction for the cockpit.
    length = math.hypot(m[0][2], m[2][2])
    if length < 1e-6:
        raise ValueError("No horizontal headset heading")
    s, c = m[0][2] / length, m[2][2] / length
    return (
        (c, 0.0, s, m[0][3]),
        (0.0, 1.0, 0.0, m[1][3]),
        (-s, 0.0, c, m[2][3]),
    )


def _in_room(seat: _Matrix34, panel: _Matrix34) -> _Matrix34:
    """Rotate all four columns into room space and translate only the last."""
    return tuple(
        tuple(
            sum(row[k] * panel[k][j] for k in range(3)) + (row[3] if j == 3 else 0.0)
            for j in range(4)
        )
        for row in seat
    )


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------


@dataclass
class _OverlayEntry:
    handle: int
    width_m: float | None = None
    transform: tuple[int, _Matrix34] | None = None
    visible: bool = False


@dataclass(frozen=True)
class VRRuntimeStatus:
    """Snapshot of the live SteamVR runtime as we see it.

    Used by the UI to confirm that (a) we are talking to a real HMD and
    (b) LFS is the currently focused VR scene application — i.e. our
    overlay layer is going to be composited on top of LFS's frames.
    """

    hmd_connected: bool = False
    hmd_model: str | None = None
    scene_app_pid: int | None = None
    scene_app_name: str | None = None  # e.g. "LFS.exe"
    scene_app_is_lfs: bool = False


def _process_name_for_pid(pid: int) -> str | None:
    """Best-effort PID → executable basename on Windows.

    Used to confirm whether the active VR scene-app is ``LFS.exe``.
    Returns ``None`` if anything fails (non-Windows host, access
    denied, process gone, etc.) — we never raise to the caller.
    """
    if pid is None or pid <= 0:
        return None
    try:
        import ctypes
        from ctypes import wintypes
    except Exception:  # pragma: no cover - non-Windows
        return None
    try:
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        OpenProcess = kernel32.OpenProcess
        OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        OpenProcess.restype = wintypes.HANDLE
        QueryFullProcessImageNameW = kernel32.QueryFullProcessImageNameW
        QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        QueryFullProcessImageNameW.restype = wintypes.BOOL
        CloseHandle = kernel32.CloseHandle
        CloseHandle.argtypes = [wintypes.HANDLE]
        CloseHandle.restype = wintypes.BOOL

        h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not h:
            return None
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buf))
            if not QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                return None
            from pathlib import Path as _Path

            return _Path(buf.value).name or None
        finally:
            CloseHandle(h)
    except Exception:  # pragma: no cover - defensive
        return None


class OpenVROverlaySink:
    """Holds a SteamVR overlay-app session and one IVROverlay per module.

    Thread-safety: all OpenVR calls are serialized behind ``self._lock``
    so a future render thread and the Qt main thread can both poke the
    sink without tearing handles.
    """

    APP_KEY = "lfs_race_engineer.overlay"
    APP_NAME = "LFS Race Engineer Overlay"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._openvr = _try_import_openvr()
        self._vr_overlay: Any | None = None
        self._initialized = False
        self._init_error: str | None = None
        self._last_error: str | None = None
        self._entries: dict[str, _OverlayEntry] = {}
        self._seat_in_room: _Matrix34 | None = None

        if self._openvr is None:
            self._init_error = "openvr package not installed"
            return

        session_open = False
        try:
            self._openvr.init(self._openvr.VRApplication_Overlay)
            session_open = True
            self._vr_overlay = self._openvr.VROverlay()
            self._initialized = True
            log.info("OpenVR overlay sink initialized")
        except Exception as exc:
            self._init_error = f"{type(exc).__name__}: {exc}"
            log.info("OpenVR init failed: %s", self._init_error)
            if session_open:
                # init() succeeded and the next step did not: without this
                # the session would stay open with nobody left to close it.
                with contextlib.suppress(Exception):
                    self._openvr.shutdown()
            self._openvr = None
            self._vr_overlay = None

    # ----- Properties --------------------------------------------------

    @property
    def available(self) -> bool:
        """``True`` if SteamVR is up and overlays can be created."""
        return self._initialized and self._vr_overlay is not None

    @property
    def init_error(self) -> str | None:
        return self._init_error

    @property
    def last_error(self) -> str | None:
        """Why the most recent overlay call failed (``None`` after a success)."""
        return self._last_error

    def _failed(self, what: str, exc: BaseException) -> None:
        """Record a failed call; log it once per run of identical failures."""
        error = f"{what}: {type(exc).__name__}: {exc}"
        if error != self._last_error:
            log.warning("VR overlay call failed (%s)", error)
        self._last_error = error

    # ----- Internal helpers -------------------------------------------

    @staticmethod
    def _build_transform(openvr: Any, rows: _Matrix34) -> Any:
        """Convert a panel's absolute transform to an OpenVR ``HmdMatrix34_t``.

        pyopenvr forwards this structure through ``ctypes.byref``, so it
        must be a real ctypes structure. A plain Python tuple raises
        ``TypeError`` inside pyopenvr, which would silently disable the
        overlay (handle created but never positioned or shown).
        """
        matrix = openvr.HmdMatrix34_t()
        for i in range(3):
            for j in range(4):
                matrix.m[i][j] = rows[i][j]
        return matrix

    # ----- Overlay lifecycle ------------------------------------------

    def anchor_here(self) -> bool:
        """Sample the headset once. A failed reading leaves the previous seat intact."""
        with self._lock:
            openvr = self._openvr
            if openvr is None or not self.available:
                return False
            try:
                hmd_index = openvr.k_unTrackedDeviceIndex_Hmd
                poses = (openvr.TrackedDevicePose_t * (hmd_index + 1))()
                openvr.VRSystem().getDeviceToAbsoluteTrackingPose(
                    openvr.TrackingUniverseStanding, 0.0, poses
                )
                hmd = poses[hmd_index]
                if (
                    not hmd.bDeviceIsConnected
                    or not hmd.bPoseIsValid
                    or hmd.eTrackingResult != openvr.TrackingResult_Running_OK
                ):
                    raise ValueError("Headset tracking unavailable")
                self._seat_in_room = _seat_in_room(hmd)
            except Exception as exc:
                self._failed("anchor cockpit", exc)
                return False
            self._last_error = None
            return True

    def clear_anchor(self) -> None:
        """Use SteamVR's seated origin again on the next placement."""
        with self._lock:
            self._seat_in_room = None

    def ensure_overlay(
        self,
        module_id: str,
        *,
        pose: OverlayPose | None = None,
    ) -> bool:
        """Create or reposition a panel. An omitted pose keeps an existing placement."""
        if not self.available:
            return False
        with self._lock:
            # Read under the lock: a shutdown may have ended the session
            # since ``available`` was checked.
            openvr, overlay = self._openvr, self._vr_overlay
            if openvr is None or overlay is None:
                return False
            entry = self._entries.get(module_id)
            creating = entry is None
            if pose is None and not creating:
                return True
            if pose is None:
                pose = OverlayPose()
            try:
                if entry is None:
                    key = f"{self.APP_KEY}.{module_id}"
                    entry = _OverlayEntry(overlay.createOverlay(key, f"LFS RE — {module_id}"))
                origin = openvr.TrackingUniverseSeated
                rows = pose.to_matrix34()
                if self._seat_in_room is not None:
                    origin = openvr.TrackingUniverseStanding
                    rows = _in_room(self._seat_in_room, rows)
                # Each call can fail independently. Remember only accepted
                # changes, including a width accepted before a failed move.
                if entry.width_m != pose.width_m:
                    overlay.setOverlayWidthInMeters(entry.handle, pose.width_m)
                    entry.width_m = pose.width_m
                if entry.transform != (origin, rows):
                    overlay.setOverlayTransformAbsolute(
                        entry.handle, origin, self._build_transform(openvr, rows)
                    )
                    entry.transform = (origin, rows)
                if creating:
                    self._entries[module_id] = entry
                    log.info("Created VR overlay '%s' (handle=%s)", module_id, entry.handle)
                self._last_error = None
                return True
            except Exception as exc:
                operation = "create" if creating else "place"
                self._failed(f"{operation} overlay {module_id}", exc)
                if creating and entry is not None:
                    # Created but not placed: destroy it, or the key stays
                    # taken and every later attempt fails for good.
                    with contextlib.suppress(Exception):
                        overlay.destroyOverlay(entry.handle)
                return False

    def destroy_overlay(self, module_id: str) -> bool:
        if not self.available:
            return False
        with self._lock:
            overlay = self._vr_overlay
            if overlay is None:
                return False
            entry = self._entries.get(module_id)
            if entry is None:
                return True
            try:
                overlay.destroyOverlay(entry.handle)
            except Exception as exc:
                self._failed(f"destroy overlay {module_id}", exc)
                return False
            del self._entries[module_id]
            self._last_error = None
            return True

    # ----- Frame upload ------------------------------------------------

    def upload(self, module_id: str, image: QImage) -> bool:
        """Upload a QImage frame to the overlay for ``module_id``.

        Converts to RGBA8888 (byte-order RGBA on all platforms) before
        handing the buffer to ``setOverlayRaw``. Returns ``False`` if VR
        isn't available, the overlay doesn't exist yet, or the upload
        fails.
        """
        if not self.available:
            return False
        entry = self._entries.get(module_id)
        if entry is None:
            return False

        # Local import keeps this module importable in headless contexts
        # (e.g. CLI capture) where PySide6 might be absent.
        from PySide6.QtGui import QImage

        if image.isNull() or image.width() <= 0 or image.height() <= 0:
            return False

        # OpenVR's setOverlayRaw expects a tightly packed RGBA byte buffer.
        # Qt's Format_RGBA8888 has byte order R,G,B,A regardless of CPU
        # endianness, which is what we want.
        if image.format() != QImage.Format.Format_RGBA8888:
            image = image.convertToFormat(QImage.Format.Format_RGBA8888)

        w, h = image.width(), image.height()
        # Strip per-row padding if Qt aligned scanlines.
        expected_stride = w * 4
        if image.bytesPerLine() != expected_stride:
            # Force a packed copy.
            image = image.copy()
        # ``constBits()`` is a memoryview over the image's backing store
        # (length == sizeInBytes()), so we can fill the ctypes buffer in
        # a single copy instead of routing through an intermediate
        # ``bytes`` object — this runs once per visible module at the
        # mirror tick rate. pyopenvr forwards the buffer through
        # ``ctypes.byref``, so it must be a real ctypes object; a plain
        # ``bytes``/memoryview would raise and silently drop every frame.
        buf = (ctypes.c_char * (w * h * 4)).from_buffer_copy(
            image.constBits(),
        )

        with self._lock:
            overlay = self._vr_overlay
            if overlay is None:
                return False
            try:
                overlay.setOverlayRaw(entry.handle, buf, w, h, 4)
                if not entry.visible:
                    overlay.showOverlay(entry.handle)
                    entry.visible = True
                self._last_error = None
                return True
            except Exception as exc:
                self._failed(f"upload {module_id}", exc)
                return False

    # ----- Visibility --------------------------------------------------

    def set_visible(self, module_id: str, visible: bool) -> bool:
        if not self.available:
            return False
        with self._lock:
            overlay = self._vr_overlay
            entry = self._entries.get(module_id)
            if overlay is None or entry is None:
                return False
            try:
                if visible and not entry.visible:
                    overlay.showOverlay(entry.handle)
                elif not visible and entry.visible:
                    overlay.hideOverlay(entry.handle)
                entry.visible = visible
                self._last_error = None
                return True
            except Exception as exc:
                self._failed(f"set visibility {module_id}", exc)
                return False

    # ----- Runtime events ----------------------------------------------

    def poll_quit(self) -> bool:
        """Drain SteamVR's event queue; ``True`` when it asks us to quit.

        SteamVR sends ``VREvent_Quit`` when it is closing. An application
        that neither answers nor releases its session keeps calling into
        a runtime that is going away (every upload then fails, for ever)
        and may be killed by it. The caller must :meth:`shutdown` the
        sink when this returns ``True``.
        """
        openvr = self._openvr
        if not self.available or openvr is None:
            return False
        quit_type = getattr(openvr, "VREvent_Quit", None)
        if quit_type is None:
            return False
        with self._lock:
            try:
                vrsys = openvr.VRSystem()
                event = openvr.VREvent_t()
                quitting = False
                while vrsys.pollNextEvent(event):
                    if event.eventType == quit_type:
                        quitting = True
                if quitting:
                    log.info("SteamVR is quitting")
                    with contextlib.suppress(Exception):
                        vrsys.acknowledgeQuit_Exiting()
                return quitting
            except Exception as exc:
                self._failed("poll events", exc)
                return False

    # ----- Runtime introspection --------------------------------------

    def runtime_status(self) -> VRRuntimeStatus:
        """Return live evidence that our VR layer is wired up.

        Best-effort: every probe is wrapped so a missing pyopenvr API
        on older versions never breaks the call. The result is meant
        for the UI status label, never for control-flow decisions.
        """
        openvr = self._openvr
        if not self.available or openvr is None:
            return VRRuntimeStatus()

        hmd_connected = False
        hmd_model: str | None = None
        scene_pid: int | None = None
        scene_name: str | None = None

        with self._lock:
            try:
                vrsys = openvr.VRSystem()
                # k_unTrackedDeviceIndex_Hmd == 0
                hmd_connected = bool(vrsys.isTrackedDeviceConnected(0))
                if hmd_connected:
                    try:
                        prop = openvr.Prop_ModelNumber_String
                        hmd_model = vrsys.getStringTrackedDeviceProperty(
                            0,
                            prop,
                        )
                        if isinstance(hmd_model, bytes):
                            hmd_model = hmd_model.decode(
                                "utf-8",
                                errors="replace",
                            )
                        hmd_model = (hmd_model or "").strip() or None
                    except Exception:  # pragma: no cover - runtime
                        hmd_model = None
            except Exception:  # pragma: no cover - runtime
                pass

            try:
                vrapps = openvr.VRApplications()
                pid = int(vrapps.getCurrentSceneProcessId() or 0)
                if pid > 0:
                    scene_pid = pid
                    scene_name = _process_name_for_pid(pid)
            except Exception:  # pragma: no cover - runtime
                pass

        is_lfs = bool(scene_name and scene_name.lower() in {"lfs.exe", "lfs"})
        return VRRuntimeStatus(
            hmd_connected=hmd_connected,
            hmd_model=hmd_model,
            scene_app_pid=scene_pid,
            scene_app_name=scene_name,
            scene_app_is_lfs=is_lfs,
        )

    # ----- Shutdown ----------------------------------------------------

    def shutdown(self) -> None:
        if not self._initialized:
            return
        with self._lock:
            overlay = self._vr_overlay
            if overlay is not None:
                for entry in list(self._entries.values()):
                    with contextlib.suppress(Exception):  # pragma: no cover
                        overlay.destroyOverlay(entry.handle)
            self._entries.clear()
            self._seat_in_room = None
            try:
                if self._openvr is not None:
                    self._openvr.shutdown()
            except Exception:  # pragma: no cover - runtime
                pass
            self._initialized = False
            self._vr_overlay = None
            log.info("OpenVR overlay sink shut down")


__all__ = ["OpenVROverlaySink", "OverlayPose", "VRRuntimeStatus"]
