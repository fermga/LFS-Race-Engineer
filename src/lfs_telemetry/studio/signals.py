"""Process-wide signal bus.

A single :class:`SignalBus` instance is shared by every dock so panels
stay decoupled: the captures dock emits ``laps_selected``, the channels
dock emits ``channels_changed``, the chart dock listens to both. The
crosshair cursor on any chart broadcasts ``cursor_moved`` so all sibling
charts (and a future track-map dock) follow it in lockstep.

Why a singleton-via-attribute instead of qApp dependency injection?
Subclassing :class:`QApplication` works but breaks isolated widget tests;
a plain :class:`QObject` you instantiate once in :func:`run` is trivial
to mock in unit tests.

The x-axis kind
---------------
Whether the charts run along distance or time is one fact for the whole
window: a cursor value on the bus is metres of lap position in one case
and seconds in the other. The bus is its single owner. It keeps the
current kind (:meth:`SignalBus.x_axis_kind`), so a widget asks for it
when it needs it instead of keeping a copy that may never have heard the
first announcement, and it tells every listener when it changes
(``x_axis_changed``). The bus rather than the main window because every
dock and tab is handed the bus, and is built and tested without a window.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ..telemetry.track_map import AXIS_DISTANCE, AXIS_TIME

_LOG = logging.getLogger(__name__)

#: The two kinds of x axis. Cursor values are metres of lap position on
#: the first and seconds since the start of the file on the second.
AXIS_KINDS = (AXIS_DISTANCE, AXIS_TIME)


class SignalBus(QObject):
    """Cross-dock signal hub. Created once per :class:`QApplication`."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._x_axis_kind = AXIS_DISTANCE
        # Connected first, so the kind is up to date before any other
        # listener runs, whoever emitted the signal and however.
        self.x_axis_changed.connect(self._remember_x_axis_kind)
        self._selection: list[Path] = []
        self._reference: Path | None = None
        # Every selection is passed on as the laps to compare, with the
        # reference lap in front (see ``laps_compared``).
        self.laps_selected.connect(self._on_selection)

    # ----- Workspace / capture catalog -----------------------------
    workspace_changed = Signal(Path)
    """Workspace directory was rescanned. Argument: new root path."""

    captures_refreshed = Signal()
    """The captures table was repopulated (no payload)."""

    capture_lap_streamed = Signal()
    """A live capture just wrote a new per-lap CSV to disk (streaming
    per-lap mode). Listeners (the captures dock) should rescan the
    workspace so the new file appears without manual F5. No payload."""

    # ----- Lap selection -------------------------------------------
    laps_selected = Signal(list)
    """User selected one or more laps. Argument: list[Path]."""

    laps_compared = Signal(list)
    """The laps to draw against each other. Argument: list[Path].

    The selection with the reference lap first: the lap the user fixed as
    reference for that car and track (:meth:`set_reference_lap`), whether
    it is selected or not, and then the rest of the selection in its
    order. Without a fixed reference it is the selection as it is, whose
    first lap is then the reference. Emitted after every ``laps_selected``
    and when the fixed reference changes. What compares laps (the graphs,
    the question pages, the map) listens to this; what looks at the
    selected laps as a set (sectors, stint, dampers) to ``laps_selected``."""

    reference_lap_changed = Signal(object)
    """The fixed reference lap in force is now this one. Argument: Path | None."""

    def reference_lap(self) -> Path | None:
        """The lap fixed as reference for what is selected (``None``: none is)."""
        return self._reference

    def set_reference_lap(self, path: Path | None, *, announce: bool = True) -> None:
        """Make ``path`` the fixed reference lap in force (``None``: none).

        With ``announce`` off the laps to compare are not sent again:
        for whoever is about to emit ``laps_selected`` anyway.
        """
        new = Path(path) if path is not None else None
        if new == self._reference:
            return
        self._reference = new
        self.reference_lap_changed.emit(new)
        if announce:
            self.laps_compared.emit(self.compared_paths())

    def compared_paths(self) -> list[Path]:
        """The selection with the reference lap first (see ``laps_compared``)."""
        reference = self._reference
        if reference is None or not self._selection:
            return list(self._selection)
        same = os.path.normcase(str(reference))
        rest = [p for p in self._selection if os.path.normcase(str(p)) != same]
        return [reference, *rest]

    def _on_selection(self, paths: list) -> None:
        self._selection = [Path(p) for p in paths]
        self.laps_compared.emit(self.compared_paths())

    # ----- Channel selection ---------------------------------------
    channels_changed = Signal(list)
    """User toggled channel checkboxes. Argument: list[str] (column names)."""

    channels_requested = Signal(list)
    """Show this channel selection in the channels dock (sent by the
    workbook tab when a card becomes active). The dock mirrors the list
    and emits nothing: only a change the user makes in the dock goes out
    as ``channels_changed``. Argument: list[str] (column names, in the
    card's order)."""

    available_columns_changed = Signal(list)
    """Columns present on the currently-loaded reference lap. Argument: list[str]."""

    # ----- X-axis kind ---------------------------------------------
    x_axis_changed = Signal(str)
    """The x-axis kind is now this one. Argument: 'distance' or 'time'.

    Emit it through :meth:`set_x_axis_kind`. Listeners refresh what they
    show; the current kind is always available from :meth:`x_axis_kind`."""

    def x_axis_kind(self) -> str:
        """The x-axis kind in force: ``"distance"`` or ``"time"``."""
        return self._x_axis_kind

    def set_x_axis_kind(self, kind: str, *, announce: bool = False) -> None:
        """Make ``kind`` the x-axis kind and tell every listener.

        Nothing is emitted when it already is, unless ``announce`` is set:
        the window does that once at start-up, when every listener is
        connected, with the kind restored from the settings. An unknown
        kind is refused (logged, nothing changes).
        """
        if kind not in AXIS_KINDS:
            _LOG.warning("x-axis kind %r refused: it is not one of %s", kind, AXIS_KINDS)
            return
        if kind != self._x_axis_kind or announce:
            self.x_axis_changed.emit(kind)

    def _remember_x_axis_kind(self, kind: str) -> None:
        if kind in AXIS_KINDS:
            self._x_axis_kind = kind
        else:
            _LOG.warning("x_axis_changed emitted with unknown kind %r: ignored", kind)

    # ----- Cursor sync ---------------------------------------------
    cursor_moved = Signal(float)
    """A chart's crosshair was moved. Argument: x in current axis units."""

    cursor_left = Signal()
    """The pointer left every chart; siblings should hide their crosshairs."""

    # ----- Setup garage editor ------------------------------------
    setup_overrides_changed = Signal(str, object)
    """User edited the in-app garage form for a car.

    Arguments:
        car_key: 4-letter car short-name the overrides apply to
            (e.g. ``"FBM"``). Empty string means "no car selected".
        bin: A :class:`~telemetry.car_info_bin.CarInfoBin` with the
            user's overrides merged on top of the loaded baseline.
            ``None`` means "fall back to the on-disk baseline".
    """

    # ----- Status -------------------------------------------------
    status_message = Signal(str, int)
    """Show ``msg`` in the status bar for ``timeout_ms`` (0 = persistent)."""


__all__ = ["AXIS_DISTANCE", "AXIS_KINDS", "AXIS_TIME", "SignalBus"]
