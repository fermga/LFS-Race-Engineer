"""Per-wheel grip panel: how close each tyre is to its limit, and which events occurred."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
    QPolygonF,
)

from ....telemetry.constants import WHEEL_ORDER_CANON
from ....telemetry.tyre_state import TyreState, state_of
from ...i18n import tr
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_CAUTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_PAST,
    TYRE_LOCK,
    TYRE_SLIDE,
    TYRE_SPIN,
)
from .._format import NO_VALUE
from ..live_data_source import LiveDataSource
from ._base import (
    NOTE_PT,
    PAD,
    _LiveModuleWindow,
    display_font,
)

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)

# ---------------------------------------------------------------------------
# What the panel shows
# ---------------------------------------------------------------------------
#
# The state of each tyre comes from :mod:`lfs_telemetry.telemetry.tyre_state`,
# the definition Studio uses for its channels too:
#
# * the number is the share of the contact patch that still grips (LFS's
#   slip fraction, turned round): about 80 % at full throttle on a
#   straight, 40 to 50 % in a corner taken well inside the limit, 0 % with
#   the whole patch sliding;
# * green while there is grip in hand, yellow near the limit (a fast lap
#   is driven in yellow), orange past it and red far past it: with one
#   colour for both, a driver with on-off controls saw the panel go from
#   green to red with nothing in between;
# * each event has a dedicated lamp. Glyph and position distinguish them
#   even without colour. Multiple alerts can light at once.

#: Snapshots (ten a second) a light stays on after its event, so that a
#: lock-up of a tenth of a second can be read. The colour does not wait.
LIGHT_HOLD_TICKS = 3
#: Share of the width of a tyre's cell given to its three warnings.
LIGHTS_SHARE = 0.31
LIGHTS = ("lock", "spin", "slide")
LIGHT_COLORS = (TYRE_LOCK, TYRE_SPIN, TYRE_SLIDE)


_BAND_AIRBORNE = 0
_BAND_GOOD = 1
_BAND_MARGINAL = 2
_BAND_PAST = 3
_BAND_SLIDING = 4
_BAND_COLORS = {
    _BAND_AIRBORNE: OVERLAY_ABSENT,
    _BAND_GOOD: OVERLAY_GOOD,
    _BAND_MARGINAL: OVERLAY_CAUTION,
    _BAND_PAST: OVERLAY_PAST,
    _BAND_SLIDING: OVERLAY_BAD,
}


def band_of(state: TyreState) -> int:
    """Colour band of a wheel: airborne, good, near the limit, past it or far past it."""
    if not state.on_ground:
        return _BAND_AIRBORNE
    if state.far_past_limit:
        return _BAND_SLIDING
    if state.past_limit:
        return _BAND_PAST
    if state.near_limit:
        return _BAND_MARGINAL
    return _BAND_GOOD


# Corner, grip in hand, colour band, simultaneous alerts
_WheelView = tuple[str, int, int, tuple[bool, bool, bool]]
_GripView = tuple[_WheelView, ...]

_IN_THE_AIR = TyreState(False, 1.0, False, False, False)


class TyreRiskWindow(_LiveModuleWindow):
    """Per-wheel grip panel: grip in hand, and what a tyre past its limit is doing."""

    MODULE_ID = "grip"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(280, 180),
            title="LFS Live - grip",
            opacity=opacity,
        )
        # Full grip until the first rows arrive, and then what they say at
        # once: starting at 0 made a freshly enabled module ramp from red to
        # green for a second.
        self._primed = False
        self._grip_smoothed: dict[str, float] = dict.fromkeys(WHEEL_ORDER_CANON, 1.0)
        self._state: dict[str, TyreState] = dict.fromkeys(WHEEL_ORDER_CANON, _IN_THE_AIR)
        self._light_hold: dict[str, dict[str, int]] = {
            corner: dict.fromkeys(LIGHTS, 0) for corner in WHEEL_ORDER_CANON
        }
        # The number follows the tyre within two snapshots.
        self._ema_alpha = 0.5

    def _reset_smoothing(self) -> None:
        """Forget the grip history: the next rows start from full grip."""
        self._primed = False
        for corner in WHEEL_ORDER_CANON:
            self._grip_smoothed[corner] = 1.0
            self._state[corner] = _IN_THE_AIR
            self._light_hold[corner] = dict.fromkeys(LIGHTS, 0)

    def _ingest(self, snap: dict[str, Any]) -> None:
        rows = snap.get("tyres")
        tyres = rows if isinstance(rows, list) else []
        by_corner = {str(r.get("corner") or "?"): r for r in tyres if isinstance(r, dict)}
        if not by_corner:
            # No wheel data (or no data at all): what was measured before
            # says nothing about the tyres when the data come back.
            self._reset_smoothing()
            return
        speed_ms = float(snap.get("view_speed_kmh") or 0.0) / 3.6
        for corner in WHEEL_ORDER_CANON:
            hold = self._light_hold[corner]
            for light in LIGHTS:
                hold[light] = max(0, hold[light] - 1)

            row = by_corner.get(corner)
            state = state_of(row, speed_ms) if isinstance(row, dict) else _IN_THE_AIR
            self._state[corner] = state
            for light, on in zip(LIGHTS, (state.lock, state.spin, state.slide), strict=True):
                if on:
                    hold[light] = LIGHT_HOLD_TICKS

            grip = state.reserve
            if not self._primed:
                self._grip_smoothed[corner] = grip
            else:
                self._grip_smoothed[corner] += self._ema_alpha * (
                    grip - self._grip_smoothed[corner]
                )
        self._primed = True

    def _build_view(self) -> _GripView:
        if not self._primed:
            return ()
        wheels: list[_WheelView] = []
        for corner in WHEEL_ORDER_CANON:
            grip = self._grip_smoothed.get(corner, 0.0)
            hold = self._light_hold[corner]
            lights = (hold["lock"] > 0, hold["spin"] > 0, hold["slide"] > 0)
            # The colour is of this tenth of a second: what the tyre does now.
            # The lights stay on a moment longer, so that a short event can be
            # read; a colour that stayed with them made a driver who slides
            # often see red half as long again as the tyres were far past.
            shown = self._state[corner]._replace(reserve=grip)
            wheels.append((corner, round(grip * 100.0), band_of(shown), lights))
        return tuple(wheels)

    def _paint_content(self, p: QPainter, view: _GripView) -> None:
        pad = self._px(PAD)
        if not view:
            self._draw_caption(p, tr("GRIP"))
            if self.is_stale:
                return  # no data at all: the label of that state says it
            self._draw_text(
                p,
                QRectF(
                    pad, self._px(26.0), self.width() - 2.0 * pad, self.height() - self._px(36.0)
                ),
                _CENTRE,
                tr("no wheel telemetry"),
                self._font(NOTE_PT, QFont.Weight.Normal),
                OVERLAY_CAPTION,
            )
            return

        gap = self._px(8.0)
        top = self._px(8.0)
        card_w = (self.width() - 2.0 * pad) / 2.0
        card_h = (self.height() - top - self._px(8.0) - gap) / 2.0
        for idx, (corner, pct, band, lights) in enumerate(view):
            row, col = divmod(idx, 2)
            cell = QRectF(pad + col * card_w, top + row * (card_h + gap), card_w, card_h)
            if col == 0:
                # Both percentages share a row. Mirror the lamp columns,
                # keeping each wheel on its physical side of the car.
                p.setPen(QPen(OVERLAY_BORDER, 1))
                p.setBrush(self._inset())
                p.drawRoundedRect(
                    QRectF(cell.left(), cell.top(), card_w * 2, card_h), self._px(6), self._px(6)
                )
                p.drawLine(
                    QPointF(cell.right(), cell.top() + gap),
                    QPointF(cell.right(), cell.bottom() - gap),
                )

            # Fixed columns keep all three alerts in the same position at
            # every wheel. The percentage has its own independent colour.
            inset = self._px(5)
            lights_w = card_w * LIGHTS_SHARE
            value_w = card_w - lights_w - inset * 3
            lamp_x = cell.left() + inset if col == 0 else cell.right() - lights_w - inset
            x = lamp_x + lights_w + inset if col == 0 else cell.left() + inset
            tile = QRectF(x, cell.top() + inset, value_w, card_h - 2 * inset)
            centre = tile.center().y()
            self._draw_text(
                p,
                QRectF(x, centre - self._px(27), value_w, self._px(17)),
                _CENTRE,
                corner,
                self._font(11.0, QFont.Weight.Bold),
                OVERLAY_CAPTION,
            )
            value = f"{pct}%" if band != _BAND_AIRBORNE else NO_VALUE
            self._draw_text(
                p,
                QRectF(x, centre - self._px(7), value_w, self._px(32)),
                _CENTRE,
                value,
                display_font(self._font(21), "100%", value_w),
                _BAND_COLORS[band],
            )

            box_gap = self._px(3)
            box_h = (tile.height() - 2 * box_gap) / len(LIGHTS)
            for index, active in enumerate(lights):
                box = QRectF(lamp_x, tile.top() + index * (box_h + box_gap), lights_w, box_h)
                paint_lamp(p, box, index, active, self._surface(OVERLAY_INK))


def paint_lamp(p: QPainter, box: QRectF, index: int, active: bool, off: QColor) -> None:
    """A padlock, a rotating wheel and a two-way arrow. No font glyphs."""
    p.save()
    p.setPen(QPen(OVERLAY_INK, 1))
    p.setBrush(LIGHT_COLORS[index] if active else off)
    radius = box.height() * 0.21
    p.drawRoundedRect(box, radius, radius)
    p.translate(box.center())
    scale = min(box.height() / 18, box.width() / 24)
    p.scale(scale, scale)
    pen = QPen(OVERLAY_INK if active else OVERLAY_ABSENT, 2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if index == 0:
        p.drawArc(QRectF(-3.5, -6.5, 7, 9), 0, 180 * 16)
        p.drawRoundedRect(QRectF(-5.5, -1.5, 11, 7.5), 1.5, 1.5)
        p.drawLine(QPointF(0, 1.5), QPointF(0, 3))
    elif index == 1:
        p.drawArc(QRectF(-5.8, -5.8, 11.6, 11.6), 15 * 16, 290 * 16)
        p.drawPolyline(QPolygonF([QPointF(1, -2.5), QPointF(6, -1), QPointF(7, -6)]))
    else:
        p.drawLine(QPointF(-8, 0), QPointF(8, 0))
        for sign in (-1, 1):
            p.drawPolyline(
                QPolygonF([QPointF(sign * 4, -4), QPointF(sign * 8, 0), QPointF(sign * 4, 4)])
            )
    p.restore()
