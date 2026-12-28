"""Independent overlay modules driven by :class:`LiveDataSource`.

Every datum the live snapshot carries is exposed as its own toggleable,
draggable, **resizable** frameless window. The Studio Live tab toggles
each module on/off independently so users can build whatever overlay
layout they want.

All windows share :class:`_LiveModuleWindow`, which provides:
* frameless / always-on-top / translucent chrome that never takes the
  keyboard focus from the game
* a card whose opacity the user sets: the background fades, the numbers
  do not (they get a dark edge instead, so that they still read over a
  bright sky)
* drag-anywhere-to-move (left-click anywhere on the window body)
* drag-bottom-right-corner-to-resize (down to a share of the size the
  module was designed for)
* a *locked* state in which the window ignores the mouse altogether and
  clicks reach whatever is underneath (the game)
* a place of its own on the screen the first time it is shown
  (:mod:`._layout`); from then on the place the user gave it

One look for all overlay modules
--------------------------------
Every module is designed at its default size and drawn at one scale,
:meth:`_LiveModuleWindow._unit` (1 at the default size): fonts, paddings
and marks all go by it, so a window dragged larger or smaller is the
same picture, with nothing clipped and nothing lost in empty space. The
type scale is :data:`CAPTION_PT`, :data:`NOTE_PT` and one value size per
kind of module. The letters are drawn for this project after the ones the
game writes on its own screen, with a second face for the lap clock. Segoe
UI only sets what they lack, such as Chinese.
The colours come from :mod:`...theme`, where each has one meaning.

A module is written in two halves: :meth:`_LiveModuleWindow._build_view`
turns the snapshot into the values it shows (texts already formatted by
:mod:`.._format`, colour levels, positions) and
:meth:`_LiveModuleWindow._paint_content` draws that view. The first half
has no painter in it, so what a module shows can be tested as data.

While the source has no live data (no capture, or one that stopped or
paused) every module is in its *no data* state: the snapshot is empty,
so every value is a dash, and what the window draws is dimmed under a
"NO DATA" label. Nothing a previous moment left behind stays on show,
and it cannot be taken for a real zero (a car standing in the pits at
0 km/h is data, and is drawn at full strength).

A module only follows the snapshots while it is on screen: showing it
registers it as a viewer of the source (which is what keeps the file
being read) and takes the current snapshot; a hidden module ignores them.

A window is repainted when what it shows changes, not with every
snapshot: the view of the new snapshot is compared with the one on
screen (the snapshot's ``ts`` is in no view, so it never counts). Each
change of the picture also bumps :attr:`_LiveModuleWindow.content_revision`,
which is how the VR mirror knows when a module has to be uploaded again.

What moves
----------
Ten snapshots a second are enough for a figure, but not for a needle, a lamp
that flashes or a road. A module that has one says when it is moving
(:meth:`_LiveModuleWindow._moving`). While it is, all of them make a picture at
the same moment, with each one of the screen (:mod:`.._beat`).
:meth:`_LiveModuleWindow._build_view` then has the last that was told of the
car (:meth:`_LiveModuleWindow._live`), and
:meth:`_LiveModuleWindow._in_motion` takes it on to the moment of the picture.
There is only a new picture if that moves something by half a pixel. A window
that is not on screen shows the exact readings.

Painting helpers (``_font``, ``_paint_card``, ``_draw_text``,
``_draw_value``, ``_paint_value_card``) keep every module visually
consistent regardless of size.
"""

from __future__ import annotations

import contextlib
import logging
import math
import time
from functools import lru_cache
from typing import Any

from PySide6.QtCore import QPoint, QRectF, QSettings, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QImage,
    QMouseEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import QWidget

from ....appearance import RACE_CLOCK, RACE_DISPLAY
from ....lfs_paths import settings as app_settings
from ....lfs_paths import settings_bool, settings_float
from ...i18n import tr
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_CARD,
    OVERLAY_CAUTION,
    OVERLAY_INK,
    OVERLAY_INSET,
    OVERLAY_TEXT,
)
from .._format import (
    LEVEL_CRITICAL,
    LEVEL_LOW,
    NO_VALUE,
)
from .._type import FONT_FAMILY, installed_family
from ..live_data_source import LiveDataSource
from ._example import ExampleSource
from ._layout import first_geometry
from ._stamp import stamp

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_LOG = logging.getLogger(__name__)

MIN_W = 60
MIN_H = 40
RESIZE_GRIP_PX = 14

#: Settings key of the lock shared by every overlay window.
KEY_LOCKED = "overlay/locked"

#: A module cannot be dragged smaller than this share of its default size:
#: below it the captions can no longer be read.
MIN_SCALE = 0.6

#: Opacity of the card of a module until the user sets another.
DEFAULT_OPACITY = 0.85
#: Opacity of what a module draws on its card while there is no live data.
STALE_OPACITY = 0.3

#: Opacity of the card in the picture that goes to VR, where the opacity
#: chosen for the desktop does not apply.
EXPORT_CARD_OPACITY = 0.9
#: Below this opacity of the card the texts are drawn with a dark edge.
EDGED_TEXT_BELOW = 0.75
#: Qt keeps the pictures of its letters, but not of big ones: those are kept
#: here, like every text with an edge.
STAMPED_TEXT_FROM_PT = 20.0

#: The type scale, in points at the default size of a module: captions
#: (always upper case) and the marks of a scale; units and second values;
#: the value of a window that shows one value.
CAPTION_PT = 9.5
NOTE_PT = 11.0
VALUE_PT = 30.0
#: Distance from the edge of the card to what is drawn on it, at the
#: default size, and the corner radius of the card.
PAD = 10.0
CARD_RADIUS = 10.0


@lru_cache(maxsize=256)
def _race_font(point_size: float, *families: str) -> QFont:
    font = QFont([*families, FONT_FAMILY])
    font.setWeight(QFont.Weight.Bold)  # their only weight
    font.setPointSizeF(point_size)
    return font


@lru_cache(maxsize=4096)
def text_width(font: QFont, text: str) -> float:
    """How much room *text* takes from side to side."""
    return QFontMetricsF(font).horizontalAdvance(text)


def fit_width(font: QFont, text: str, width: float) -> QFont:
    """*font*, narrowed until *text* fits. The height and the baseline stay."""
    advance = text_width(font, text)
    if not 0 < width < advance:
        return font
    fitted = QFont(font)
    fitted.setStretch(max(1, int(100 * width / advance)))
    return fitted


# Where the dark edge of a text is drawn: all round it.
_EDGE_OFFSETS = (
    (-1.0, 0.0),
    (1.0, 0.0),
    (0.0, -1.0),
    (0.0, 1.0),
    (-0.7, -0.7),
    (0.7, -0.7),
    (-0.7, 0.7),
    (0.7, 0.7),
)

#: Where a text goes in its room.
LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
CENTRE = int(Qt.AlignmentFlag.AlignCenter)
WRAP = int(Qt.TextFlag.TextWordWrap)


def faded(colour: QColor, alpha: float) -> QColor:
    """*colour*, as opaque as *alpha* says from 0 to 1."""
    out = QColor(colour)
    out.setAlphaF(alpha)
    return out


def level_color(level: str | None) -> QColor:
    """Colour of a value for a ``_format`` warning level (``None`` = plain)."""
    if level == LEVEL_CRITICAL:
        return QColor(OVERLAY_BAD)
    if level == LEVEL_LOW:
        return QColor(OVERLAY_CAUTION)
    return QColor(OVERLAY_TEXT)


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
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        super().__init__()
        self._source = source
        self._example = isinstance(source, ExampleSource)
        self._snap: dict[str, Any] = source.snapshot
        self._stale = source.is_stale
        # (no data, view) as on screen; ``None`` until the first paint
        # and after anything but the data changed the picture.
        self._shown_state: tuple[bool, Any] | None = None
        self._revision = 0
        # The revision on screen, and whether the window is called for each
        # picture of it because something in it moves.
        self._painted = -1
        self._in_step = False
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
        # Opacity of the card (the texts stay solid), and whether the
        # picture being painted is the one for VR.
        self._opacity = max(0.0, min(1.0, float(opacity)))
        self._exporting = False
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
        self.setMinimumSize(*self._minimum_size())
        self.resize(*size)
        self.setWindowTitle(title)

        # Restore previously-saved geometry + opacity (per module id).
        if not self._example:
            self._opacity = self._load_opacity(self._opacity)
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
        stored = settings_float(raw, math.nan)
        return default if math.isnan(stored) else max(0.0, min(1.0, stored))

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
        self._settings().setValue(self._settings_key("opacity"), self._opacity)

    def _minimum_size(self) -> tuple[int, int]:
        """The smallest size the user can give the window."""
        width, height = self._default_size
        return (max(MIN_W, round(width * MIN_SCALE)), max(MIN_H, round(height * MIN_SCALE)))

    def _restore_geometry(self) -> None:
        if not self.MODULE_ID:
            return
        geo = self._settings().value(self._settings_key("geometry"))
        if geo is not None:
            # The place and size the user left it with: never moved.
            with contextlib.suppress(TypeError, ValueError):
                self.restoreGeometry(geo)
            return
        # Never on screen before: its own place around the edges, not the
        # corner the window system gives every new window.
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            place = first_geometry(
                self.MODULE_ID, (self.width(), self.height()), screen.availableGeometry()
            )
            self.move(place.topLeft())

    def _save_geometry(self) -> None:
        if not self.MODULE_ID:
            return
        self._settings().setValue(
            self._settings_key("geometry"),
            self.saveGeometry(),
        )

    # ----- API ---------------------------------------------------------

    def set_opacity_pct(self, pct: int) -> None:
        """How solid the card is, in per cent. The values drawn on it stay solid."""
        self._opacity = max(0.0, min(1.0, pct / 100.0))
        self._save_opacity()
        self._invalidate()

    def current_opacity_pct(self) -> int:
        return round(self._opacity * 100)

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
            new_w = max(self.minimumWidth(), local.x())
            new_h = max(self.minimumHeight(), local.y())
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
            self._in_step = False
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
            self._follow()
        except Exception:
            self._show_unreadable()
            self._follow()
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
            view = self._build_view()
            return (self._stale, self._in_motion(view) if self._in_step else view)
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
        if self._renew():
            self.update()

    def _renew(self) -> bool:
        """Look at what the window shows. Has it changed?"""
        state = self._state_now()
        if state == self._shown_state:
            return False
        self._shown_state = state
        self._revision += 1
        return True

    # ----- What moves --------------------------------------------------

    def _moving(self) -> bool:
        """Hook: does the picture change between one snapshot and the next?"""
        return False

    def _in_motion(self, view: Any) -> Any:
        """Hook: *view* with what moves in its place at ``self._source.moment``."""
        return view

    def _live(self, key: str) -> Any:
        """*key* of the snapshot, or what has been told of the car since."""
        told = None if self._stale else self._source.car.get(key)
        return self._snap.get(key) if told is None else told

    def _cars_age_s(self) -> float:
        """How long ago the cars were where the snapshot has them, in the picture now made."""
        return self._source.cars_age_s if self._in_step else 0.0

    def _follow(self) -> None:
        """Be called for each picture of the screen while something moves."""
        follow = self.isVisible() and not (self._stale or self._example) and self._moving()
        if follow != self._in_step:
            self._in_step = follow
            self._source.set_mover(self, self._next_picture if follow else None)

    def _next_picture(self) -> None:
        """Make the picture of this moment. Now: a moment later is the next one."""
        self._renew()
        if self._painted != self._revision:
            self.repaint()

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
        began = time.perf_counter()
        if self._shown_state is None:
            self._shown_state = self._state_now()
        stale, view = self._shown_state
        self.paint_count += 1
        if not self._exporting:
            self._painted = self._revision
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
            self._paint_card(p)
            if stale:
                # The card stays: over a bright sky a card that faded with
                # its content left the "NO DATA" label unreadable.
                p.setOpacity(STALE_OPACITY)
            self._paint_content(p, view)
            if stale:
                p.setOpacity(1.0)
                self._paint_no_data(p)
        finally:
            p.end()
            self._source.note_work(time.perf_counter() - began)

    def _paint_no_data(self, p: QPainter) -> None:
        """The label of the "no data" state, over the dimmed content.

        The same in every module, whatever its size: a pill in the middle
        of the window.
        """
        font = self._font(CAPTION_PT + 0.5)
        font.setPointSizeF(max(6.5, min(11.0, font.pointSizeF())))
        metrics = QFontMetricsF(font)
        text = tr("NO DATA")
        height = metrics.height() * 1.45
        width = min(self.width() - 4.0, metrics.horizontalAdvance(text) + height)
        pill = QRectF((self.width() - width) / 2.0, (self.height() - height) / 2.0, width, height)
        back = QColor(OVERLAY_CARD)
        back.setAlpha(240)
        p.setPen(QPen(OVERLAY_BORDER, 1))
        p.setBrush(back)
        p.drawRoundedRect(pill, height / 2.0, height / 2.0)
        p.setFont(font)
        p.setPen(QPen(OVERLAY_TEXT))
        p.drawText(pill, CENTRE, text)

    def _pixel_step(self, full_scale: float) -> float:
        """About half a pixel, in the unit in which *full_scale* spans the
        radius of a dial that fills the window: differences below it do
        not show, so they are not worth a repaint."""
        return full_scale / max(1.0, float(min(self.width(), self.height())))

    # ----- The card -----------------------------------------------------

    def _card_opacity(self) -> float:
        """How solid the card is in the picture being painted."""
        return EXPORT_CARD_OPACITY if self._exporting else self._opacity

    def _surface(self, colour: QColor) -> QColor:
        """*colour* for a surface of the card (the card itself, the track of
        a bar, the face of a dial): as see-through as the user set the card."""
        surface = QColor(colour)
        surface.setAlphaF(colour.alphaF() * self._card_opacity())
        return surface

    def _inset(self) -> QColor:
        """Fill of a bar track, a dial face or a light that is off."""
        return self._surface(OVERLAY_INSET)

    def _paint_card(self, p: QPainter) -> None:
        # At zero the frame goes with the background. Keep the resize grip
        # available while positioning an unlocked layer.
        if self._card_opacity() > 0:
            self._paint_backing(p)
        if self._locked:
            return  # nothing to grab: no resize grip
        x0, y0 = self.width() - 4, self.height() - 4
        # Windows gives the clicks on a clear pixel to the game: where there
        # is no card, a fill nobody can see is what the mouse takes hold of.
        hold = QColor(OVERLAY_CARD)
        hold.setAlpha(1)
        size = RESIZE_GRIP_PX
        p.fillRect(self.width() - size, self.height() - size, size, size, hold)
        p.setPen(QPen(OVERLAY_BORDER, 1))
        for d in (3, 6, 9):
            p.drawLine(x0 - d, y0, x0, y0 - d)

    def _paint_backing(self, p: QPainter) -> None:
        """The card itself, as see-through as the user set it."""
        radius = max(5.0, min(24.0, self._px(CARD_RADIUS)))
        p.setPen(QPen(OVERLAY_BORDER, 1))
        p.setBrush(self._surface(OVERLAY_CARD))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

    # ----- Scale and type -------------------------------------------------

    def _unit(self) -> float:
        """Scale of everything that is drawn: 1 at the default size.

        The smaller of the two ratios, so that a window stretched in one
        direction only keeps its proportions and gains room.
        """
        width, height = self._default_size
        return min(self.width() / width, self.height() / height)

    def _px(self, design_px: float) -> float:
        """A length given at the default size, at the current one."""
        return design_px * self._unit()

    def _scale_pt(self, base_pt: float) -> float:
        """A point size given at the default size, at the current one."""
        return max(1.0, base_pt * self._unit())

    def _font(self, base_pt: float, *, clock: bool = False) -> QFont:
        """The race letters, or those of the lap *clock*, at the current scale."""
        names = (RACE_CLOCK, RACE_DISPLAY) if clock else (RACE_DISPLAY,)
        return QFont(_race_font(self._scale_pt(base_pt), *map(installed_family, names)))

    def _caption_font(self) -> QFont:
        return self._font(CAPTION_PT)

    def _edged(self) -> bool:
        """Do the texts need a dark edge (a card the user made see-through)?"""
        return self._card_opacity() < EDGED_TEXT_BELOW

    def _draw_text(
        self, p: QPainter, rect: QRectF, flags: int, text: str, font: QFont, colour: QColor
    ) -> None:
        """*text* in *rect*; with a dark edge when the card is see-through.

        Never clipped to *rect*: at small sizes the first letter of a
        caption starts a fraction of a pixel left of it, and lost its edge.
        What must not run over is cut by its caller (``elidedText``).
        """
        flags |= int(Qt.TextFlag.TextDontClip)
        edge = max(1.0, font.pointSizeF() / 14.0) if self._edged() else 0.0
        if not edge and font.pointSizeF() < STAMPED_TEXT_FROM_PT:
            p.setFont(font)
            p.setPen(QPen(colour))
            p.drawText(rect, flags, text)
            return
        font = QFont(font)  # the picture keeps it, and its owner may go on changing it
        width, height = rect.width(), rect.height()
        room = QRectF(0.0, 0.0, width, height)

        def bounds() -> QRectF:
            over = edge + 2.0 + font.pointSizeF() / 8.0  # letters may lean out of their place
            return (
                QFontMetricsF(font)
                .boundingRect(room, flags, text)
                .adjusted(-over, -over, over, over)
            )

        def write(p: QPainter) -> None:
            p.setFont(font)
            if edge:
                p.setPen(QPen(OVERLAY_INK))
                for dx, dy in _EDGE_OFFSETS:
                    p.drawText(room.translated(dx * edge, dy * edge), flags, text)
            p.setPen(QPen(colour))
            p.drawText(room, flags, text)

        key = (text, font, colour.rgba(), edge, flags, width, height)
        stamp(p, rect.topLeft(), key, bounds, write)

    def _draw_value(
        self,
        p: QPainter,
        area: QRectF,
        text: str,
        *,
        unit: str,
        template: str,
        colour: QColor,
        base_pt: float,
        unit_pt: float = NOTE_PT,
        clock: bool = False,
    ) -> None:
        """A value, the biggest thing of its window, with its unit small beside it.

        The digits are set flush right in a box as wide as *template* (the
        widest text the value takes), and box and unit are centred in
        *area* together: when the value changes, or gains a digit, the
        digits that stay do not move sideways.
        """
        absent = text == NO_VALUE
        if absent:
            unit = ""  # dashes have no unit
        font = self._font(base_pt, clock=clock and not absent)
        metrics = QFontMetricsF(font)
        unit_font = self._font(unit_pt)
        unit_metrics = QFontMetricsF(unit_font)
        # Size against the template so 99 and 100 keep the same digit width.
        template_w = text_width(font, template)
        text_w = text_width(font, text)
        sample = template if template_w >= text_w else text
        box_w = max(template_w, text_w)
        gap = text_width(font, "0") * 0.22 if unit else 0.0
        unit_w = text_width(unit_font, unit) if unit else 0.0
        # The unit's ink can extend two pixels beyond its advance. Reserve
        # that space at both edges of the centred pair, even at minimum scale.
        overhang = 2.0
        room = max(1.0, area.width() - gap - unit_w - 2 * overhang - 1.0)
        if room < box_w:
            font = fit_width(font, sample, room)
            box_w = room
        left = area.center().x() - (box_w + gap + unit_w) / 2.0
        line = QRectF(left, area.top(), box_w, area.height())
        self._draw_text(
            p,
            line,
            CENTRE if absent else RIGHT,
            text,
            font,
            OVERLAY_ABSENT if absent else colour,
        )
        if unit:
            baseline = area.center().y() + (metrics.ascent() - metrics.descent()) / 2.0
            unit_rect = QRectF(
                left + box_w + gap,
                baseline - unit_metrics.ascent(),
                unit_w + overhang,
                unit_metrics.height(),
            )
            self._draw_text(p, unit_rect, LEFT, unit, unit_font, OVERLAY_CAPTION)

    def _caption_rect(self) -> QRectF:
        """The row of the caption, along the top of the card."""
        pad = self._px(PAD)
        return QRectF(pad, self._px(5.0), self.width() - 2.0 * pad, self._px(16.0))

    def _draw_caption(
        self, p: QPainter, caption: str, note: str = "", note_colour: QColor | None = None
    ) -> None:
        """The caption of the window, top left, and a second value top right."""
        row = self._caption_rect()
        note_w = 0.0
        if note:
            font = self._font(NOTE_PT)
            note_w = text_width(font, note) + self._px(6.0)
            self._draw_text(p, row, RIGHT, note, font, note_colour or OVERLAY_CAPTION)
        font = self._caption_font()
        room = row.adjusted(0.0, 0.0, -note_w, 0.0)
        shown = QFontMetricsF(font).elidedText(
            caption, Qt.TextElideMode.ElideRight, max(0.0, room.width())
        )
        self._draw_text(p, room, LEFT, shown, font, OVERLAY_CAPTION)

    def _paint_value_card(
        self,
        p: QPainter,
        *,
        caption: str,
        value: str,
        unit: str,
        template: str,
        colour: QColor,
        note: str = "",
        note_colour: QColor | None = None,
    ) -> None:
        """The picture of a window that shows one value under its caption."""
        self._draw_caption(p, caption, note, note_colour)
        top = self._caption_rect().bottom()
        area = QRectF(0.0, top, self.width(), self.height() - top - self._px(9.0))
        self._draw_value(
            p,
            area,
            value,
            unit=unit,
            template=template,
            colour=colour,
            base_pt=VALUE_PT + 5.0,
            unit_pt=NOTE_PT + 2.0,
        )

    # ----- Off-screen render (for VR / capture sinks) ------------------

    def render_to_image(self) -> QImage:
        """Render the current widget contents to an off-screen ARGB image.

        The image is rendered at the widget's *device pixel ratio*, so on
        high-DPI displays (e.g. 150%/200% scaling on a 4K panel) glyphs and
        shapes rasterise at full resolution. Rendering into a logical-size,
        DPR-1 buffer can drop text entirely from the off-screen image on
        those displays, even though the on-screen window paints fine.

        The background is fully transparent so alternate sinks (OpenVR /
        OpenXR overlay, screenshot tool) can composite it without depending
        on the on-screen window being mapped. Safe to call whether or not
        the window is currently visible. The card has the same opacity for
        every module (:data:`EXPORT_CARD_OPACITY`), not the one set for the
        desktop.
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
        # The opacity the user chose for the desktop does not apply there.
        self._exporting = not self._example
        try:
            self.render(img)
        finally:
            self._exporting = False
        return img


# ---------------------------------------------------------------------------
# Generic LABEL + VALUE module (used by most atomic modules)
# ---------------------------------------------------------------------------


class _LabeledValueWindow(_LiveModuleWindow):
    """A caption, one big value with its unit, and room for a second value."""

    LABEL: str = ""
    #: Name of the window, for a module without a caption to take it from.
    TITLE: str = ""
    #: Unit written small beside the value ("" when the caption says it).
    UNIT: str = ""
    #: The widest text the value takes: the digits are laid out for it.
    TEMPLATE: str = "888"
    DEFAULT_SIZE: tuple[int, int] = (170, 84)

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        super().__init__(
            source,
            size=self.DEFAULT_SIZE,
            title=self.TITLE or f"LFS Live - {self.LABEL or self.__class__.__name__}",
            opacity=opacity,
        )

    def _value_text(self) -> str:
        return NO_VALUE

    def _value_color(self) -> QColor:
        return QColor(OVERLAY_TEXT)

    def _note_text(self) -> str:
        """A short second value, shown beside the caption; empty for none."""
        return ""

    def _build_view(self) -> tuple[str, int, str]:
        return (self._value_text(), self._value_color().rgba(), self._note_text())

    def _paint_content(self, p: QPainter, view: tuple[str, int, str]) -> None:
        text, rgba, note = view
        colour = QColor.fromRgba(rgba)
        self._paint_value_card(
            p,
            caption=tr(self.LABEL),
            value=text,
            unit=self.UNIT,
            template=self.TEMPLATE,
            colour=colour,
            note=note,
            note_colour=colour,
        )
