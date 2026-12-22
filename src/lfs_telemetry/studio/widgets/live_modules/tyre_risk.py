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
# * the colour follows the rounded reserve on screen. The same number
#   always has the same colour, even when a short lock-up was detected;
# * each event has a dedicated lamp. Glyph and position distinguish them
#   even without colour. Multiple alerts can light at once.

#: Snapshots (ten a second) a light stays on after its event, so that a
#: lock-up of a tenth of a second can be read.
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


# The map classifies the physical state with band_of. On the overlay the
# coloured number and its legend use just the displayed percentage.
_RESERVE_BANDS = (
    (31, 100, _BAND_GOOD),
    (16, 30, _BAND_MARGINAL),
    (1, 15, _BAND_PAST),
    (0, 0, _BAND_SLIDING),
)


def _reserve_band(pct: int | None) -> int:
    if pct is not None:
        for low, high, band in _RESERVE_BANDS:
            if low <= pct <= high:
                return band
    return _BAND_AIRBORNE


def grip_scale() -> list[tuple[str, QColor]]:
    """Labels and colours for the editor's percentage key."""
    labels = [
        (f"{low}–{high} %" if low != high else f"{low} %", _BAND_COLORS[band])
        for low, high, band in _RESERVE_BANDS
    ]
    return [*labels, (NO_VALUE, OVERLAY_ABSENT)]


# Corner, grip in hand, colour band, simultaneous alerts
_WheelView = tuple[str, int | None, int, tuple[bool, bool, bool]]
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
        # A wheel starts its own average at the first valid measurement.
        self._primed = False
        self._grip_smoothed: dict[str, float] = {}
        self._light_hold: dict[str, dict[str, int]] = {
            corner: dict.fromkeys(LIGHTS, 0) for corner in WHEEL_ORDER_CANON
        }
        # The number follows the tyre within two snapshots.
        self._ema_alpha = 0.5

    def _reset_smoothing(self) -> None:
        """Forget all measurements and held lights when telemetry stops."""
        self._primed = False
        self._grip_smoothed.clear()
        for corner in WHEEL_ORDER_CANON:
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
            for light, on in zip(LIGHTS, (state.lock, state.spin, state.slide), strict=True):
                if on:
                    hold[light] = LIGHT_HOLD_TICKS

            # An unloaded wheel has a nominal reserve of 1 in the physics
            # model. Feeding it to the average would inflate grip on landing.
            fraction = row.get("slip_frac") if row is not None else None
            if (
                not state.on_ground
                or isinstance(fraction, bool)
                or not isinstance(fraction, (int, float))
                or not 0.0 <= fraction <= 1.0
            ):
                self._grip_smoothed.pop(corner, None)
                continue
            previous = self._grip_smoothed.get(corner, state.reserve)
            self._grip_smoothed[corner] = previous + self._ema_alpha * (state.reserve - previous)
        self._primed = True

    def _build_view(self) -> _GripView:
        if not self._primed:
            return ()
        wheels: list[_WheelView] = []
        for corner in WHEEL_ORDER_CANON:
            grip = self._grip_smoothed.get(corner)
            pct = round(grip * 100.0) if grip is not None else None
            hold = self._light_hold[corner]
            lights = (hold["lock"] > 0, hold["spin"] > 0, hold["slide"] > 0)
            wheels.append((corner, pct, _reserve_band(pct), lights))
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
            value = f"{pct}%" if pct is not None else NO_VALUE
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


__all__ = [
    "LIGHTS",
    "LIGHTS_SHARE",
    "LIGHT_COLORS",
    "LIGHT_HOLD_TICKS",
    "TyreRiskWindow",
    "band_of",
    "grip_scale",
    "paint_lamp",
]
