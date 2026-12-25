"""Per-wheel grip panel: how close each tyre is to its limit, and which events occurred."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)

from ....telemetry.constants import WHEEL_ORDER_CANON
from ....telemetry.tyre_state import TyreState, state_of
from ...i18n import tr
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_CAUTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_INSET,
    OVERLAY_LINE,
    OVERLAY_PAST,
    TYRE_LOCK,
    TYRE_SLIDE,
    TYRE_SPIN,
)
from .._format import NO_VALUE
from ..live_data_source import LiveDataSource
from ._base import NOTE_PT, PAD, _LiveModuleWindow
from .radar import _car_paths

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)

# ---------------------------------------------------------------------------
# What the panel shows
# ---------------------------------------------------------------------------
#
# The four tyres from above, each in its place around the car. The state of
# each one comes from :mod:`lfs_telemetry.telemetry.tyre_state`, the
# definition Studio uses for its channels too:
#
# * a tyre is as full as the share of its contact patch that still grips
#   (LFS's slip fraction, turned round): about 80 % at full throttle on a
#   straight, 40 to 50 % in a corner taken well inside the limit, empty with
#   the whole patch sliding;
# * the colour follows the rounded reserve. The same level always has the
#   same colour, even when a short lock-up was detected;
# * a tyre that locks, spins or slides lights up whole, in the colour of what
#   it does and with its sign as large as the tyre: a driver who looks at the
#   road has to notice it. By then the whole patch slides, so the level it
#   hides had nothing left to tell.

#: Snapshots (ten a second) a sign stays on after its event: half a second,
#: what it takes to look at it and know which one it is. Most lock-ups last
#: less than a tenth. With three snapshots, on fourteen laps of an XFG and an
#: FZR, up to half of the signs had gone before that.
LIGHT_HOLD_TICKS = 5
LIGHTS = ("lock", "spin", "slide")
LIGHT_COLORS = (TYRE_LOCK, TYRE_SPIN, TYRE_SLIDE)
#: The light round each of them. Dark red gives little of its own, so it takes
#: the red of an empty tyre.
_GLOWS = (OVERLAY_BAD, TYRE_SPIN, TYRE_SLIDE)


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
# colour of a tyre and its legend use just the level on screen.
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


def grip_scale() -> list[tuple[str, int | None, QColor]]:
    """What each colour means, for the editor's key: (range, a level in it, colour)."""
    return [
        (
            f"{low}–{high} %" if low != high else f"{low} %",
            (low + high) // 2,
            _BAND_COLORS[band],
        )
        for low, high, band in _RESERVE_BANDS
    ] + [(NO_VALUE, None, OVERLAY_ABSENT)]


# Corner, grip in hand, colour band, simultaneous alerts
_WheelView = tuple[str, int | None, int, tuple[bool, bool, bool]]
_GripView = tuple[_WheelView, ...]

_IN_THE_AIR = TyreState(False, 1.0, False, False, False)

# The picture, in pixels of the design and from its centre.
_SIZE = (186, 180)
_CAR = (62.0, 156.0)
_TYRE = (44.0, 72.0)
#: Centre of the rear right tyre. The other three mirror it.
_AXLE = (57.0, 44.0)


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
            size=_SIZE,
            title="LFS Live - grip",
            opacity=opacity,
        )
        # A wheel starts its own average at the first valid measurement.
        self._primed = False
        self._grip_smoothed: dict[str, float] = {}
        self._light_hold: dict[str, dict[str, int]] = {
            corner: dict.fromkeys(LIGHTS, 0) for corner in WHEEL_ORDER_CANON
        }
        # The level follows the tyre within two snapshots.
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
        if not view:
            pad = self._px(PAD)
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
                self._font(NOTE_PT),
                OVERLAY_CAPTION,
            )
            return

        px = self._px
        # Around the middle, so that a window of another shape keeps the
        # tyres beside the car.
        middle = QRectF(self.rect()).center()
        self._paint_car(p, middle)
        width, height = px(_TYRE[0]), px(_TYRE[1])
        for index, (_corner, pct, _band, lights) in enumerate(view):
            row, column = divmod(index, 2)
            spot = middle + QPointF(
                px(_AXLE[0]) * (1 if column else -1), px(_AXLE[1]) * (1 if row else -1)
            )
            box = QRectF(spot.x() - width / 2.0, spot.y() - height / 2.0, width, height)
            signs = [sign for sign, lit in enumerate(lights) if lit]
            paint_tyre(p, box, pct, signs, edged=self._edged())

    def _paint_car(self, p: QPainter, middle: QPointF) -> None:
        """The car the tyres belong to, faint: it only says which way is forward."""
        px = self._px
        body, details = _car_paths((px(_CAR[0]), px(_CAR[1])), False)
        p.save()
        p.translate(middle)
        if self._edged():
            p.setPen(QPen(OVERLAY_INK, px(3.4)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(body)
        p.setPen(QPen(OVERLAY_CAPTION, px(1.4)))
        p.setBrush(_faded(OVERLAY_LINE, 0.28))
        p.drawPath(body)
        p.fillPath(details, _faded(OVERLAY_INK, 0.67))
        p.restore()


def _faded(colour: QColor, alpha: float) -> QColor:
    faded = QColor(colour)
    faded.setAlphaF(alpha)
    return faded


def paint_tyre(
    p: QPainter,
    box: QRectF,
    pct: int | None,
    signs: Sequence[int] = (),
    *,
    edged: bool = False,
) -> None:
    """A tyre from above: full up to *pct* per cent, or lit with its *signs*.

    Without a reading it is grey and empty.
    """
    colour = _BAND_COLORS[_reserve_band(pct)]
    unit = box.width() / _TYRE[0]
    shape = QPainterPath()
    shape.addRoundedRect(box, 11.5 * unit, 11.5 * unit)
    p.save()
    p.setBrush(Qt.BrushStyle.NoBrush)
    if signs:
        _paint_light(p, box, shape, signs, unit)
    else:
        if edged:
            p.setPen(QPen(OVERLAY_INK, 6.0 * unit))
            p.drawPath(shape)
        p.fillPath(shape, OVERLAY_INSET)
        if pct:
            level = QRectF(box)
            level.setTop(box.bottom() - box.height() * pct / 100.0)
            _fill_part(p, shape, level, colour)
        _paint_tread(p, box, unit)
    # Empty, a tyre has nothing but its outline to say so.
    p.setPen(QPen(colour, (3.6 if pct == 0 else 2.2) * unit))
    p.drawPath(shape)
    p.restore()


def _fill_part(p: QPainter, shape: QPainterPath, part: QRectF, colour: QColor) -> None:
    p.save()
    p.setClipRect(part, Qt.ClipOperation.IntersectClip)
    p.fillPath(shape, colour)
    p.restore()


def _paint_tread(p: QPainter, box: QRectF, unit: float) -> None:
    """Two grooves along the tyre and the cuts of its shoulders."""
    p.setPen(QPen(_faded(OVERLAY_INK, 0.84), 2.0 * unit))
    for share in (1 / 3, 2 / 3):
        x = box.left() + box.width() * share
        p.drawLine(QPointF(x, box.top()), QPointF(x, box.bottom()))
    p.setPen(QPen(_faded(OVERLAY_INK, 0.75), 1.6 * unit))
    for cut in range(1, 6):
        y = box.top() + box.height() * cut / 6.0
        for side, inwards in ((box.left(), 1.0), (box.right(), -1.0)):
            p.drawLine(
                QPointF(side, y + 3.0 * unit),
                QPointF(side + inwards * 9.0 * unit, y - unit),
            )


def _paint_light(
    p: QPainter, box: QRectF, shape: QPainterPath, signs: Sequence[int], unit: float
) -> None:
    """The tyre lit up: a part for each sign, one under the other, and their glow."""
    height = box.height() / len(signs)
    parts = [
        QRectF(box.left(), box.top() + n * height, box.width(), height) for n in range(len(signs))
    ]
    beyond = 10.0 * unit
    for part, sign in zip(parts, signs, strict=True):
        p.save()
        p.setClipRect(
            part.adjusted(
                -beyond,
                -beyond if part is parts[0] else 0.0,
                beyond,
                beyond if part is parts[-1] else 0.0,
            ),
            Qt.ClipOperation.IntersectClip,
        )
        for width, alpha in ((17.0, 0.10), (12.0, 0.16), (8.0, 0.26)):
            p.setPen(QPen(_faded(_GLOWS[sign], alpha), width * unit))
            p.drawPath(shape)
        p.restore()
    p.setPen(QPen(OVERLAY_INK, 5.0 * unit))
    p.drawPath(shape)
    for part, sign in zip(parts, signs, strict=True):
        _fill_part(p, shape, part, LIGHT_COLORS[sign])
        if part is not parts[0]:
            seam = QRectF(part.left(), part.top() - 1.4 * unit, part.width(), 2.8 * unit)
            p.fillRect(seam, OVERLAY_INK)
        _paint_sign(p, part, sign)


# Room each sign takes in its own drawing, with its line: width, height.
_SIGN_ROOM = ((13.0, 14.6), (15.0, 14.0), (18.4, 10.4))


def _paint_sign(p: QPainter, box: QRectF, index: int) -> None:
    """A padlock, a rotating wheel or a two-way arrow, filling *box*. No font glyphs."""
    p.save()
    p.translate(box.center())
    margin = min(box.width(), box.height()) * 0.22
    width, height = _SIGN_ROOM[index]
    scale = min((box.width() - margin) / width, (box.height() - margin) / height)
    p.scale(scale, scale)
    pen = QPen(OVERLAY_INK, 2.1)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if index == 0:
        p.translate(0.0, 0.3)
        p.drawArc(QRectF(-3.5, -6.5, 7, 9), 0, 180 * 16)
        p.setBrush(OVERLAY_INK)
        p.drawRoundedRect(QRectF(-5.5, -1.5, 11, 7.5), 1.5, 1.5)
        pen.setColor(LIGHT_COLORS[index])
        p.setPen(pen)
        p.drawLine(QPointF(0, 1.5), QPointF(0, 3))
    elif index == 1:
        p.translate(-0.6, 0.0)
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
    "LIGHT_COLORS",
    "LIGHT_HOLD_TICKS",
    "TyreRiskWindow",
    "band_of",
    "grip_scale",
    "paint_tyre",
]
