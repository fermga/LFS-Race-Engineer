"""Independent overlay modules driven by :class:`LiveDataSource`.

Every datum the live snapshot carries is exposed as its own toggleable,
draggable, **resizable** frameless window. The Studio Live tab toggles
each module on/off independently so users can build whatever overlay
layout they want.

All windows share :class:`_LiveModuleWindow`, which provides:
* frameless / always-on-top / translucent chrome that never takes the
  keyboard focus from the game
* configurable opacity
* drag-anywhere-to-move (left-click anywhere on the window body)
* drag-bottom-right-corner-to-resize (within ``MIN_W/MIN_H``..)
* a *locked* state in which the window ignores the mouse altogether and
  clicks reach whatever is underneath (the game)
* automatic font/element scaling driven by current widget dimensions

A module is written in two halves: :meth:`_LiveModuleWindow._build_view`
turns the snapshot into the values it shows (texts already formatted by
:mod:`.._format`, colour levels, positions) and
:meth:`_LiveModuleWindow._paint_content` draws that view. The first half
has no painter in it, so what a module shows can be tested as data.

While the source has no live data (no capture, or one that stopped or
paused) every module is in its *no data* state: the snapshot is empty,
so every value is a dash, and the whole window is drawn dimmed with a
"NO DATA" caption. Nothing a previous moment left behind stays on show.

A module only follows the snapshots while it is on screen: showing it
registers it as a viewer of the source (which is what keeps the file
being read) and takes the current snapshot; a hidden module ignores them.

A window is repainted when what it shows changes, not with every
snapshot: the view of the new snapshot is compared with the one on
screen (the snapshot's ``ts`` is in no view, so it never counts). Each
change of the picture also bumps :attr:`_LiveModuleWindow.content_revision`,
which is how the VR mirror knows when a module has to be uploaded again.

Painting helpers (``_scale_pt``, ``_paint_card``) keep every module
visually consistent regardless of size.
"""

from __future__ import annotations

import contextlib
import logging
from typing import Any

from PySide6.QtCore import QPoint, QRectF, QSettings, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QMouseEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ....lfs_paths import settings as app_settings
from ...i18n import tr
from ...theme import (
    PROXIMITY_FAR,
    PROXIMITY_RED,
    PROXIMITY_WHITE,
    PROXIMITY_YELLOW,
)
from .._format import (
    LEVEL_CRITICAL,
    LEVEL_LOW,
    NO_VALUE,
    format_clock_ms,
    format_gap_seconds,
    format_signed_delta_ms,
)
from ..live_data_source import LiveDataSource

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_LOG = logging.getLogger(__name__)

MIN_W = 60
MIN_H = 40
RESIZE_GRIP_PX = 14

#: Settings key of the lock shared by every overlay window.
KEY_LOCKED = "overlay/locked"

#: Opacity of everything a module paints while there is no live data.
STALE_OPACITY = 0.45


def settings_bool(raw: object, default: bool) -> bool:
    """A boolean as it comes back from the settings file.

    An INI file stores text: ``true`` is read back as the string
    ``"true"``. A missing value (``None``) is *default*.
    """
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _fmt_clock(ms: int | None) -> str:
    return format_clock_ms(ms)


def _fmt_delta(ms: int | None) -> str:
    return format_signed_delta_ms(ms)


def _fmt_gap(seconds: float | None) -> str:
    return format_gap_seconds(seconds)


#: Colour of a plain value and of the two warning levels of ``_format``.
VALUE_COLOR = QColor(220, 220, 230)
LOW_COLOR = QColor(255, 220, 60)
CRITICAL_COLOR = QColor(255, 80, 80)


def level_color(level: str | None) -> QColor:
    """Colour of a value for a ``_format`` warning level (``None`` = plain)."""
    if level == LEVEL_CRITICAL:
        return QColor(CRITICAL_COLOR)
    if level == LEVEL_LOW:
        return QColor(LOW_COLOR)
    return QColor(VALUE_COLOR)


def proximity_color(distance_m: float, *, red_m: float, yellow_m: float, white_m: float) -> QColor:
    """Detect&Monitor / helicorsa proximity ramp."""
    if distance_m <= red_m:
        return QColor(PROXIMITY_RED)
    if distance_m <= yellow_m:
        return QColor(PROXIMITY_YELLOW)
    if distance_m <= white_m:
        return QColor(PROXIMITY_WHITE)
    return QColor(PROXIMITY_FAR)


# ---------------------------------------------------------------------------
# Base window: frameless, top-most, draggable, RESIZABLE
# ---------------------------------------------------------------------------


class _LiveModuleWindow(QWidget):
    """Common chrome + drag/resize behaviour for every overlay module."""

    MODULE_ID: str = ""

    def __init__(
        self,
        source: LiveDataSource,
        *,
        size: tuple[int, int],
        title: str,
        opacity: float = 0.85,
    ) -> None:
        super().__init__()
        self._source = source
        self._snap: dict[str, Any] = source.snapshot
        self._stale = source.is_stale
        # (no data, view) as on screen; ``None`` until the first paint
        # and after anything but the data changed the picture.
        self._shown_state: tuple[bool, Any] | None = None
        self._revision = 0
        # Is a snapshot the module cannot read being shown as "no data"
        # (logged once per run of them), and did the current one fail?
        self._unreadable = False
        self._failed_now = False
        #: Times the window has been painted (diagnostics, tests).
        self.paint_count = 0
        self._drag_offset: QPoint | None = None
        self._resizing = False
        self._size_at_press = (0, 0)
        self._default_size = size
        self._fullscreen_compat = self._load_fullscreen_compat()
        self._locked = settings_bool(self._settings().value(KEY_LOCKED), False)
        # True while the window is re-created for new flags: it leaves
        # the screen for an instant but is still a viewer of the source.
        self._reflagging = False

        self.setWindowFlags(self._window_flags())
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        # Without tracking, move events only arrive with a button down
        # and the resize cursor over the corner never showed.
        self.setMouseTracking(True)
        self.setMinimumSize(MIN_W, MIN_H)
        self.resize(*size)
        self.setWindowTitle(title)

        # Restore previously-saved geometry + opacity (per module id).
        restored_opacity = self._load_opacity(opacity)
        self.setWindowOpacity(restored_opacity)
        self._restore_geometry()

        source.snapshot_changed.connect(self._on_snapshot)

    # ----- Persistence -------------------------------------------------

    def _settings(self) -> QSettings:
        return app_settings()

    def _settings_key(self, suffix: str) -> str:
        mid = self.MODULE_ID or self.__class__.__name__
        return f"overlay/{mid}/{suffix}"

    def _load_opacity(self, default: float) -> float:
        if not self.MODULE_ID:
            return default
        raw = self._settings().value(self._settings_key("opacity"), None)
        if raw is None:
            return default
        try:
            return max(0.1, min(1.0, float(raw)))
        except (TypeError, ValueError):
            return default

    def _load_fullscreen_compat(self) -> bool:
        return settings_bool(self._settings().value("overlay/fullscreen_compat"), True)

    def _window_flags(self) -> Qt.WindowType:
        """Flags of an overlay window in its current mode.

        ``WindowDoesNotAcceptFocus`` in every mode: clicking a module
        (to drag it) must not take the keyboard away from the game.
        Locked, the window is also transparent for input (on Windows
        ``WS_EX_TRANSPARENT``): the mouse does not see it at all.
        """
        kind = Qt.WindowType.Window if self._fullscreen_compat else Qt.WindowType.Tool
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | kind
        )
        if self._locked:
            flags |= Qt.WindowType.WindowTransparentForInput
        return flags

    def _save_opacity(self) -> None:
        if not self.MODULE_ID:
            return
        self._settings().setValue(
            self._settings_key("opacity"),
            self.windowOpacity(),
        )

    def _restore_geometry(self) -> None:
        if not self.MODULE_ID:
            return
        geo = self._settings().value(self._settings_key("geometry"))
        if geo is not None:
            with contextlib.suppress(TypeError, ValueError):
                self.restoreGeometry(geo)

    def _save_geometry(self) -> None:
        if not self.MODULE_ID:
            return
        self._settings().setValue(
            self._settings_key("geometry"),
            self.saveGeometry(),
        )

    # ----- API ---------------------------------------------------------

    def set_opacity_pct(self, pct: int) -> None:
        self.setWindowOpacity(max(0.1, min(1.0, pct / 100.0)))
        self._save_opacity()

    def current_opacity_pct(self) -> int:
        return round(self.windowOpacity() * 100)

    def reset_size(self) -> None:
        """Back to the size the module was designed for (and remember it)."""
        self.resize(*self._default_size)
        self._save_geometry()

    @property
    def is_locked(self) -> bool:
        return self._locked

    def set_locked(self, locked: bool) -> None:
        """Lock the window: it ignores the mouse, clicks go to the game.

        Unlocked it can be dragged and resized again. Changing the flags
        of a window re-creates it, so it is shown again if it was on
        screen; its place, size and data are kept.
        """
        locked = bool(locked)
        if locked == self._locked:
            return
        self._locked = locked
        self._drag_offset = None
        self._resizing = False
        self.unsetCursor()
        was_visible = self.isVisible()
        self._reflagging = True
        try:
            self.setWindowFlags(self._window_flags())
            if was_visible:
                self.show()
        finally:
            self._reflagging = False
        self._invalidate()  # the resize grip is only drawn while unlocked

    # ----- Drag + resize ----------------------------------------------

    def _in_resize_zone(self, pos: QPoint) -> bool:
        return (
            pos.x() >= self.width() - RESIZE_GRIP_PX and pos.y() >= self.height() - RESIZE_GRIP_PX
        )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self._in_resize_zone(event.position().toPoint()):
                self._resizing = True
                self._size_at_press = (self.width(), self.height())
            else:
                self._drag_offset = (
                    event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                )
            event.accept()
        # Any other button does nothing: a stray right click over the
        # game used to reset the size of the module under the pointer
        # (the Live tab has a button for that).

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._resizing and event.buttons() & Qt.MouseButton.LeftButton:
            local = event.position().toPoint()
            new_w = max(MIN_W, local.x())
            new_h = max(MIN_H, local.y())
            self.resize(new_w, new_h)
            event.accept()
        elif self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
        else:
            if self._in_resize_zone(event.position().toPoint()):
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            else:
                self.unsetCursor()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None or self._resizing:
            self._save_geometry()
        if self._resizing and (self.width(), self.height()) != self._size_at_press:
            # A click on the corner that moved nothing is not a resize.
            self._on_user_resized()
        self._drag_offset = None
        self._resizing = False
        self.unsetCursor()

    def _on_user_resized(self) -> None:
        """Hook: the user has just given the window a size by dragging."""

    def closeEvent(self, event) -> None:
        # Persist the final spot so re-enabling brings the module back
        # to where the user last left it.
        self._save_geometry()
        super().closeEvent(event)

    def hideEvent(self, event) -> None:
        if self.isVisible() or self.geometry().isValid():
            self._save_geometry()
        if not self._reflagging:
            self._source.remove_viewer(self)
        super().hideEvent(event)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # On screen: the source must be read for us, and what it holds
        # now replaces whatever the window showed when it was hidden.
        self._source.add_viewer(self)
        self._apply_snapshot(self._source.snapshot)

    # ----- Data hook ---------------------------------------------------

    def _on_snapshot(self, snap: dict[str, Any]) -> None:
        """Slot of ``snapshot_changed``: nothing to do while hidden."""
        try:
            visible = self.isVisible()
        except RuntimeError:  # the C++ window is already gone
            return
        if visible:
            self._apply_snapshot(snap)

    def _apply_snapshot(self, snap: dict[str, Any]) -> None:
        """Take *snap* as what the window shows."""
        self._snap = snap
        # The source empties the snapshot when its data stop being live.
        self._stale = self._source.is_stale
        self._failed_now = False
        try:
            self._ingest(snap)
        except Exception:
            self._show_unreadable()
        self._refresh()
        if not self._failed_now:
            self._unreadable = False

    def _show_unreadable(self) -> None:
        """The snapshot has something this module cannot read.

        An exception here used to be an exception in the slot: the view
        on screen was not replaced, so the window stayed frozen on its
        last picture as if the data were live. It is shown as "no data"
        instead, and logged once per run of such snapshots.
        """
        self._failed_now = True
        if not self._unreadable:
            self._unreadable = True
            _LOG.exception(
                "overlay module %s cannot read the live snapshot; showing no data",
                self.MODULE_ID or type(self).__name__,
            )
        self._snap = {}
        self._stale = True
        with contextlib.suppress(Exception):
            self._ingest(self._snap)

    def _state_now(self) -> tuple[bool, Any]:
        """(no data, view) for the current snapshot; never raises."""
        try:
            return (self._stale, self._build_view())
        except Exception:
            self._show_unreadable()
            return (True, self._build_view())

    def _ingest(self, snap: dict[str, Any]) -> None:
        """Hook for modules that keep state between snapshots (smoothing)."""

    def _refresh(self) -> None:
        """Repaint if what the window shows has changed.

        Most snapshots change nothing a given module shows (the fuel
        level, the gear, the flags), and a repaint of a translucent
        top-level window is not free.
        """
        state = self._state_now()
        if state != self._shown_state:
            self._shown_state = state
            self._revision += 1
            self.update()

    def _invalidate(self) -> None:
        """The picture changed for a reason other than the data (a setting)."""
        self._shown_state = None
        self._revision += 1
        self.update()

    @property
    def content_revision(self) -> int:
        """A number that changes whenever the picture of the window does."""
        return self._revision

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        # Qt repaints by itself; the VR copy must follow, and a view that
        # is rounded to the pixel has to be rebuilt for the new size.
        self._shown_state = None
        self._revision += 1

    @property
    def is_stale(self) -> bool:
        """Is the window in its "no data" state?"""
        return self._stale

    # ----- View + painting ---------------------------------------------

    def _build_view(self) -> Any:
        """What the window shows for ``self._snap``: plain, comparable data.

        Everything that depends on the snapshot is decided here (texts,
        colour levels, positions in physical units), so that
        :meth:`_paint_content` only draws.
        """
        return None

    def _paint_content(self, p: QPainter, view: Any) -> None:
        """Draw *view* (the result of :meth:`_build_view`) over the card."""

    def paintEvent(self, event) -> None:
        if self._shown_state is None:
            self._shown_state = self._state_now()
        stale, view = self._shown_state
        self.paint_count += 1
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            if stale:
                p.setOpacity(STALE_OPACITY)
            self._paint_card(p)
            self._paint_content(p, view)
            if stale:
                self._paint_no_data(p)
        finally:
            p.end()

    def _paint_no_data(self, p: QPainter) -> None:
        """Caption of the "no data" state, over the dimmed content."""
        p.setOpacity(1.0)
        p.setPen(QPen(QColor(200, 200, 210)))
        p.setFont(QFont("Segoe UI", max(6, min(10, self.height() // 9)), QFont.Weight.DemiBold))
        p.drawText(
            QRectF(0, self.height() * 0.72, self.width(), self.height() * 0.26),
            int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom),
            tr("NO DATA"),
        )

    def _pixel_step(self, full_scale: float) -> float:
        """About half a pixel, in the unit in which *full_scale* spans the
        radius of a dial that fills the window: differences below it do
        not show, so they are not worth a repaint."""
        return full_scale / max(1.0, float(min(self.width(), self.height())))

    def _paint_card(self, p: QPainter) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15, 15, 18, 230))
        p.drawRoundedRect(self.rect(), 12, 12)
        if self._locked:
            return  # nothing to grab: no resize grip
        p.setPen(QPen(QColor(120, 120, 130, 180), 1))
        x0 = self.width() - 4
        y0 = self.height() - 4
        for d in (3, 6, 9):
            p.drawLine(x0 - d, y0, x0, y0 - d)

    def _scale_pt(self, base_pt: int, ref_dim: int = 160) -> int:
        cur = min(self.width(), self.height())
        return max(6, round(base_pt * cur / ref_dim))

    def _font(self, base_pt: int, weight=QFont.Weight.Bold, family: str = "Segoe UI") -> QFont:
        return QFont(family, self._scale_pt(base_pt), weight)

    # ----- Off-screen render (for VR / capture sinks) ------------------

    def render_to_image(self) -> QImage:
        """Render the current widget contents to an off-screen ARGB image.

        The image is rendered at the widget's *device pixel ratio*, so on
        high-DPI displays (e.g. 150%/200% scaling on a 4K panel) glyphs and
        shapes rasterise at full resolution. Rendering into a logical-size,
        DPR-1 buffer can drop text entirely from the off-screen image on
        those setups, even though the on-screen window paints fine.

        The background is fully transparent so alternate sinks (OpenVR /
        OpenXR overlay, screenshot tool) can composite it without depending
        on the on-screen window being mapped. Safe to call whether or not
        the window is currently visible.
        """
        from PySide6.QtCore import QSize

        if not self.isVisible():
            # A hidden window does not follow the source: catch up first.
            self._apply_snapshot(self._source.snapshot)
        size = self.size()
        if size.width() <= 0 or size.height() <= 0:
            size = QSize(*self._default_size)
        # Physical buffer = logical size × DPR; setDevicePixelRatio keeps
        # QWidget.render() drawing in logical coordinates so the layout is
        # unchanged, just sampled at native resolution.
        dpr = self.devicePixelRatioF()
        pw = max(1, round(size.width() * dpr))
        ph = max(1, round(size.height() * dpr))
        img = QImage(pw, ph, QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(0)  # fully transparent background
        self.render(img)
        return img


# ---------------------------------------------------------------------------
# Generic LABEL + VALUE module (used by most atomic modules)
# ---------------------------------------------------------------------------


class _LabeledValueWindow(_LiveModuleWindow):
    LABEL: str = ""
    DEFAULT_SIZE: tuple[int, int] = (140, 80)

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=self.DEFAULT_SIZE,
            title=f"LFS Live - {self.LABEL or self.__class__.__name__}",
            opacity=opacity,
        )

    def _value_text(self) -> str:
        return NO_VALUE

    def _value_color(self) -> QColor:
        return QColor(235, 235, 245)

    def _build_view(self) -> tuple[str, int]:
        return (self._value_text(), self._value_color().rgba())

    def _paint_content(self, p: QPainter, view: tuple[str, int]) -> None:
        text, rgba = view
        p.setPen(QPen(QColor(150, 150, 160)))
        p.setFont(self._font(11, QFont.Weight.Normal))
        p.drawText(
            QRectF(8, 4, self.width() - 16, self.height() * 0.30),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            self.LABEL,
        )
        p.setPen(QPen(QColor.fromRgba(rgba)))
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(28),
                QFont.Weight.Bold,
            )
        )
        p.drawText(
            QRectF(8, self.height() * 0.28, self.width() - 16, self.height() * 0.70),
            int(Qt.AlignmentFlag.AlignCenter),
            text,
        )


# ---------------------------------------------------------------------------
# Atomic value modules
# ---------------------------------------------------------------------------
