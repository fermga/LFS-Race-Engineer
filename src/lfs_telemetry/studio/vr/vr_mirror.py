"""VR mirror: polls visible overlay modules and pushes them to OpenVR.

Keeps the on-screen ``_LiveModuleWindow`` instances as the single source
of truth for "what's enabled and how it looks". On every tick we:

1. Inspect the live tab's widget map.
2. For each *visible* module: ensure a SteamVR overlay exists and, if
   the module's picture changed since the last upload
   (``content_revision``), render and upload it. A SteamVR overlay keeps
   its last frame, so a module that shows the same thing costs nothing:
   the data change ten times a second at most, the tick runs at thirty.
3. For each module that became hidden / was destroyed: hide or destroy
   the matching SteamVR overlay.

This means the user gets full visual parity for free — there is one
content model (the Qt widget), one paint pipeline, and the VR sink is
just another delivery target.

Designed as an opt-in attachment so the studio works exactly as before
when VR is disabled or unavailable.

When something goes wrong after a successful start the mirror says so
(:attr:`VrMirror.state`, :attr:`VrMirror.last_error`,
:attr:`VrMirror.state_changed`) instead of failing in silence:

* a module whose overlay cannot be created or uploaded is retried with
  an increasing delay, not on every tick;
* after :data:`GIVE_UP_AFTER` failures in a row the mirror stops and
  releases the OpenVR session;
* when SteamVR announces that it is closing (``VREvent_Quit``) the
  mirror stops at once. It does not reconnect by itself: opening an
  overlay session starts SteamVR, which the user has just closed.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer, Signal

from .openvr_overlay import OpenVROverlaySink, OverlayPose, VRRuntimeStatus

if TYPE_CHECKING:  # pragma: no cover - typing only
    from ..widgets.live_modules import _LiveModuleWindow

log = logging.getLogger(__name__)

# 30 Hz default — visually smooth, low CPU. The user's HMD compositor
# reprojects to its native rate (typically 90 Hz) so we don't need to
# match that here. Heads-up data rarely benefits from > 30 Hz updates.
DEFAULT_TICK_HZ = 30

#: Delay before a module that failed is tried again: it doubles with each
#: failure in a row, from the first value up to the second, seconds.
RETRY_FIRST_S = 0.5
RETRY_MAX_S = 5.0
#: Failures in a row of one module after which the mirror stops (about
#: 12 s with the delays above): the session is not coming back.
GIVE_UP_AFTER = 6

#: Values of :attr:`VrMirror.state`.
STATE_OFF = "off"  # not enabled
STATE_ACTIVE = "active"  # mirroring, every upload accepted
STATE_FAILING = "failing"  # enabled, but SteamVR is refusing overlays; retrying
STATE_STOPPED = "stopped"  # was enabled and stopped itself: see stop_reason

#: Values of :attr:`VrMirror.stop_reason`.
REASON_QUIT = "steamvr_quit"  # SteamVR announced that it is closing
REASON_FAILURES = "failures"  # too many failed calls in a row


# Per-module default poses. Coordinates are seated-space meters
# (x=right, y=up, z=forward-negative), measured from the VR recenter
# point so the panels stay fixed in the cockpit. Values chosen so
# multiple enabled modules don't overlap by default. The user will be
# able to tweak these from the Overlay tab in a later step.
_DEFAULT_POSES: dict[str, OverlayPose] = {
    "speed": OverlayPose(x=-0.30, y=-0.20, z=-1.5, width_m=0.20),
    "gear": OverlayPose(x=0.00, y=-0.20, z=-1.5, width_m=0.18),
    "rpm": OverlayPose(x=0.30, y=-0.20, z=-1.5, width_m=0.30),
    "fuel_pct": OverlayPose(x=-0.55, y=-0.05, z=-1.5, width_m=0.18),
    "fuel_laps": OverlayPose(x=-0.55, y=-0.20, z=-1.5, width_m=0.18),
    "delta": OverlayPose(x=0.00, y=-0.05, z=-1.5, width_m=0.40),
    "speed_delta": OverlayPose(x=0.00, y=0.40, z=-1.5, width_m=0.40),
    "gap_ahead": OverlayPose(x=0.55, y=-0.05, z=-1.5, width_m=0.18),
    "gap_behind": OverlayPose(x=0.55, y=-0.20, z=-1.5, width_m=0.18),
    "grip": OverlayPose(x=-0.55, y=0.10, z=-1.5, width_m=0.18),
    # At full height the table extends 0.30 m above and below its centre.
    "session_info": OverlayPose(x=0.55, y=0.31, z=-1.5, width_m=0.30),
    "flags": OverlayPose(x=0.00, y=0.25, z=-1.5, width_m=0.30),
    "pit_limiter": OverlayPose(x=0.00, y=0.10, z=-1.5, width_m=0.20),
    "gmeter": OverlayPose(x=-0.40, y=-0.40, z=-1.5, width_m=0.25),
    "radar": OverlayPose(x=0.40, y=-0.40, z=-1.5, width_m=0.25),
    "track_traffic": OverlayPose(x=-0.55, y=0.31, z=-1.5, width_m=0.30),
    # Leave the full height of the right-hand standings column for a large grid.
    "track_map": OverlayPose(x=0.87, y=0.31, z=-1.5, width_m=0.30),
}


# ---------------------------------------------------------------------------
# Mirror
# ---------------------------------------------------------------------------


#: The modules by id; ``None`` for one whose window has not been created.
WidgetProvider = Callable[[], "Mapping[str, _LiveModuleWindow | None]"]


class VrMirror(QObject):
    """Polls a widget map and mirrors visible modules to a VR sink.

    Parameters
    ----------
    provider:
        Callable returning the *current* ``{module_id: widget}`` map.
        Pass ``LiveTab._widgets`` reader; we re-read every tick so the
        mirror picks up newly-toggled modules without explicit notify.
    sink:
        Optional pre-built sink. If ``None`` we lazily create an
        :class:`OpenVROverlaySink` the first time the mirror is enabled.
    tick_hz:
        Upload rate. Default 30 Hz.
    parent:
        Qt parent. The internal ``QTimer`` is owned by ``self`` so it
        gets cleaned up at parent destruction time.
    clock:
        Monotonic clock in seconds, for the retry delays (tests pass
        their own).
    """

    state_changed = Signal(str)
    """Emitted with the new :attr:`state` whenever it changes."""

    def __init__(
        self,
        provider: WidgetProvider,
        *,
        sink: OpenVROverlaySink | None = None,
        tick_hz: int = DEFAULT_TICK_HZ,
        parent: QObject | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(parent)
        self._provider = provider
        self._sink: OpenVROverlaySink | None = sink
        self._clock = clock
        self._tick_ms = max(10, round(1000 / max(1, tick_hz)))
        self._timer = QTimer(self)
        self._timer.setInterval(self._tick_ms)
        self._timer.timeout.connect(self._tick)
        # Tracks which module ids currently have an overlay handle, so
        # we can hide/destroy the ones whose widget disappeared.
        self._known: set[str] = set()
        self._enabled = False
        self._state = STATE_OFF
        self._stop_reason: str | None = None
        self._last_error: str | None = None
        # Per module: failures in a row, and when it may be tried again.
        self._failures: dict[str, int] = {}
        self._retry_at: dict[str, float] = {}
        # Only visible frames are reusable. Revisions belong to a window
        # instance, so a replacement may use the same number for a new frame.
        self._uploaded: dict[str, tuple[_LiveModuleWindow, int | None]] = {}

    # ----- Lifecycle ---------------------------------------------------

    def enable(self) -> bool:
        """Start mirroring. Returns ``True`` if the VR sink is alive.

        Calling this when ``openvr`` isn't installed or SteamVR isn't
        running leaves the mirror dormant and returns ``False`` — but
        does NOT raise, so UI code can simply attempt enable() and
        report the boolean to the user.
        """
        # A sink left over from a previous failed attempt (e.g. SteamVR or
        # the HMD were not ready yet) caches its init error and would never
        # reconnect. Discard it so this attempt re-runs openvr.init() — this
        # is what lets the user simply re-tick the box to retry once the
        # headset is live.
        if self._sink is not None and not self._sink.available:
            self._sink.shutdown()
            self._sink = None
        if self._sink is None:
            self._sink = OpenVROverlaySink()
        if not self._sink.available:
            log.info(
                "VR mirror requested but unavailable: %s",
                self._sink.init_error,
            )
            self._enabled = False
            return False
        self._enabled = True
        self._failures.clear()
        self._retry_at.clear()
        self._stop_reason = None
        self._last_error = None
        self._timer.start()
        self._set_state(STATE_ACTIVE)
        return True

    def disable(self) -> None:
        """Stop mirroring and tear down every active overlay handle.

        The OpenVR session stays open (and nobody answers SteamVR's quit
        request any more): use :meth:`shutdown` unless mirroring resumes
        at once.
        """
        self._teardown()
        self._set_state(STATE_OFF)

    def _teardown(self) -> None:
        self._timer.stop()
        self._enabled = False
        self._failures.clear()
        self._retry_at.clear()
        self._uploaded.clear()
        if self._sink is None:
            return
        for mid in list(self._known):
            self._sink.destroy_overlay(mid)
        self._known.clear()

    def shutdown(self) -> None:
        """Disable + close the underlying OpenVR session. Idempotent."""
        self.disable()
        self._close_session()

    def _close_session(self) -> None:
        if self._sink is not None:
            self._sink.shutdown()
            self._sink = None

    def _stop(self, reason: str, error: str | None) -> None:
        """Stop by ourselves: release the session and say why."""
        log.warning("VR mirror stopped (%s): %s", reason, error or "-")
        self._teardown()
        self._close_session()
        self._stop_reason = reason
        self._last_error = error
        self._set_state(STATE_STOPPED)

    def _set_state(self, state: str) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    @property
    def state(self) -> str:
        """``off``, ``active``, ``failing`` or ``stopped``."""
        return self._state

    @property
    def stop_reason(self) -> str | None:
        """Why the mirror stopped itself (:data:`REASON_QUIT` or :data:`REASON_FAILURES`)."""
        return self._stop_reason

    @property
    def last_error(self) -> str | None:
        """The failure behind ``failing`` / ``stopped``, as reported by the sink."""
        return self._last_error

    @property
    def init_error(self) -> str | None:
        """Why the last :meth:`enable` could not open a VR session."""
        return self._sink.init_error if self._sink is not None else None

    def runtime_status(self) -> VRRuntimeStatus | None:
        """SteamVR runtime status of the open session, or ``None`` without one."""
        if self._sink is None or not self._sink.available:
            return None
        return self._sink.runtime_status()

    @property
    def is_available(self) -> bool:
        if self._sink is None:
            # Probe lazily so the UI can decide whether to even show
            # the "Enable VR" toggle.
            self._sink = OpenVROverlaySink()
        return self._sink.available

    # ----- Tick --------------------------------------------------------

    def _tick(self) -> None:
        sink = self._sink
        if not self._enabled or sink is None or not sink.available:
            return
        if sink.poll_quit():
            self._stop(REASON_QUIT, None)
            return
        try:
            widgets = self._provider()
        except Exception as exc:
            log.debug("VrMirror provider failed: %s", exc)
            return

        now = self._clock()
        seen: set[str] = set()
        for mid, win in widgets.items():
            if win is None:
                continue
            try:
                visible = bool(win.isVisible())
            except RuntimeError:
                # Widget already deleted on the C++ side.
                continue
            if not visible:
                continue
            seen.add(mid)
            if now < self._retry_at.get(mid, 0.0):
                continue  # failed a moment ago: wait before trying again
            if not self._mirror_module(sink, mid, win):
                if self._note_failure(mid, now, sink.last_error):
                    return  # gave up: the mirror has stopped
            elif mid in self._failures:
                del self._failures[mid]
                self._retry_at.pop(mid, None)

        # Hide overlays for modules that disappeared from the map or
        # were toggled off in the UI.
        for mid in self._uploaded.keys() - seen:
            del self._uploaded[mid]
            if not sink.set_visible(mid, False):
                # Retire a stuck alert, or disconnect if it cannot be removed.
                if not sink.destroy_overlay(mid):
                    self._stop(REASON_FAILURES, sink.last_error)
                    return
                self._known.discard(mid)
        # A module that left the screen is no longer failing, whether or
        # not its overlay was ever created.
        for mid in [m for m in self._failures if m not in seen]:
            del self._failures[mid]
            self._retry_at.pop(mid, None)

        if not self._failures:
            self._last_error = None
        self._set_state(STATE_FAILING if self._failures else STATE_ACTIVE)

    def _mirror_module(self, sink: OpenVROverlaySink, mid: str, win: _LiveModuleWindow) -> bool:
        """Create the overlay if needed and upload the window; ``False`` on failure."""
        if mid not in self._known:
            pose = _DEFAULT_POSES.get(mid, OverlayPose())
            if not sink.ensure_overlay(mid, pose=pose):
                return False
            self._known.add(mid)
        revision = getattr(win, "content_revision", None)
        cached = self._uploaded.get(mid)
        if (
            revision is not None
            and cached is not None
            and cached[0] is win
            and cached[1] == revision
        ):
            return True  # SteamVR already has this picture
        try:
            img = win.render_to_image()
        except Exception as exc:
            log.debug("render_to_image failed for %s: %s", mid, exc)
            return True  # nothing to do with SteamVR: try again next tick
        # upload shows a hidden overlay only after accepting the fresh frame.
        if not sink.upload(mid, img):
            return False
        self._uploaded[mid] = (win, revision)
        return True

    def _note_failure(self, mid: str, now: float, error: str | None) -> bool:
        """Schedule the retry of *mid*; ``True`` when the mirror gave up."""
        n = self._failures.get(mid, 0) + 1
        self._failures[mid] = n
        self._last_error = error
        if n >= GIVE_UP_AFTER:
            self._stop(REASON_FAILURES, error)
            return True
        self._retry_at[mid] = now + min(RETRY_MAX_S, RETRY_FIRST_S * 2 ** (n - 1))
        return False


__all__ = [
    "DEFAULT_TICK_HZ",
    "GIVE_UP_AFTER",
    "REASON_FAILURES",
    "REASON_QUIT",
    "RETRY_FIRST_S",
    "RETRY_MAX_S",
    "STATE_ACTIVE",
    "STATE_FAILING",
    "STATE_OFF",
    "STATE_STOPPED",
    "VrMirror",
]
