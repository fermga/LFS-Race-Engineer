"""Per-wheel grip panel: how close each tyre is to its limit, and which events occurred."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ....signs import (
    AXLE,
    GRIP_CAR,
    GRIP_LEVELS,
    GRIP_PICTURE,
    TYRE,
    TYRE_CUTS,
    TYRE_GROOVES,
    TYRE_SHAPE,
)
from ....telemetry.constants import SPEED_MS_TO_KMH, WHEEL_ORDER_CANON
from ....telemetry.tyre_state import TyreState, grip_in_hand, state_of
from ...i18n import tr
from ...theme import (
    MAP_ARROW_COLORS,
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_CAUTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_INSET,
    OVERLAY_PAST,
    TYRE_LOCK,
    TYRE_SLIDE,
    TYRE_SPIN,
)
from .._format import NO_VALUE
from ..live_data_source import LiveDataSource
from ._base import NOTE_PT, PAD, _LiveModuleWindow
from ._glide import MOST_S, Glide
from ._stamp import stamp
from ._symbols import paint_car, sign_path, svg_path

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
#: How far from the tyre it goes.
_GLOW = 10.0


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
# colour of a tyre and its legend use just the level on screen, as Observer does.
_RESERVE_BANDS = tuple(
    (*GRIP_LEVELS[level], band)
    for level, band in (
        ("good", _BAND_GOOD),
        ("near", _BAND_MARGINAL),
        ("past", _BAND_PAST),
        ("far", _BAND_SLIDING),
    )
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
            size=GRIP_PICTURE,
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
        self._levels = {corner: Glide(MOST_S) for corner in WHEEL_ORDER_CANON}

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
        speed_ms = float(snap.get("view_speed_kmh") or 0.0) / SPEED_MS_TO_KMH
        for corner in WHEEL_ORDER_CANON:
            hold = self._light_hold[corner]
            for light in LIGHTS:
                hold[light] = max(0, hold[light] - 1)

            row = by_corner.get(corner)
            state = state_of(row, speed_ms) if isinstance(row, dict) else _IN_THE_AIR
            for light, on in zip(LIGHTS, (state.lock, state.spin, state.slide), strict=True):
                if on:
                    hold[light] = LIGHT_HOLD_TICKS

            grip = grip_in_hand(row) if row is not None else None
            if grip is None:
                self._grip_smoothed.pop(corner, None)
                continue
            previous = self._grip_smoothed.get(corner, grip)
            self._grip_smoothed[corner] = previous + self._ema_alpha * (grip - previous)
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

    def _moving(self) -> bool:
        return self._primed

    def _in_motion(self, view: _GripView) -> _GripView:
        now = self._source.moment
        wheels: list[_WheelView] = []
        for corner, pct, band, lights in view:
            if pct is not None:
                pct = round(self._levels[corner].to(pct, now))
                band = _reserve_band(pct)
            wheels.append((corner, pct, band, lights))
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
        # The arrow of the maps says which way is forward.
        paint_car(p, middle, px(GRIP_CAR), 0.0, MAP_ARROW_COLORS["own"], edge=px(1.7))
        width, height = px(TYRE[0]), px(TYRE[1])
        for index, (_corner, pct, _band, lights) in enumerate(view):
            row, column = divmod(index, 2)
            spot = middle + QPointF(
                px(AXLE[0]) * (1 if column else -1), px(AXLE[1]) * (1 if row else -1)
            )
            box = QRectF(spot.x() - width / 2.0, spot.y() - height / 2.0, width, height)
            signs = [sign for sign, lit in enumerate(lights) if lit]
            paint_tyre(p, box, pct, signs, edged=self._edged())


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
    shape = svg_path(TYRE_SHAPE)
    # Empty, a tyre has nothing but its outline to say so.
    outline = QPen(colour, 3.6 if pct == 0 else 2.2)

    def under(p: QPainter) -> None:
        if edged:
            p.strokePath(shape, QPen(OVERLAY_INK, 6.0))
        p.fillPath(shape, OVERLAY_INSET)

    def over(p: QPainter) -> None:
        p.strokePath(svg_path(TYRE_GROOVES), QPen(_faded(OVERLAY_INK, 0.84), 2.0))
        p.strokePath(svg_path(TYRE_CUTS), QPen(_faded(OVERLAY_INK, 0.75), 1.6))
        p.strokePath(shape, outline)

    def alight(p: QPainter) -> None:
        _paint_light(p, shape, signs)
        p.strokePath(shape, outline)

    def bounds() -> QRectF:
        return _part(0.0, 1.0).adjusted(-_GLOW, -_GLOW, _GLOW, _GLOW)

    p.save()
    # From here on, in the units of the drawing and from the centre of the tyre.
    p.translate(box.center())
    p.scale(box.width() / TYRE[0], box.height() / TYRE[1])
    look = (colour.rgba(), outline.widthF())
    if signs:
        stamp(p, QPointF(), ("tyre, alight", *look, *signs), bounds, alight)
    else:
        stamp(p, QPointF(), ("tyre", edged), bounds, under)
        if pct:
            _fill_part(p, shape, _part(1.0 - pct / 100.0, 1.0), colour)
        stamp(p, QPointF(), ("tyre, over", *look), bounds, over)
    p.restore()


def _part(top: float, bottom: float) -> QRectF:
    """A tyre from one share of its length to another, counted from the top."""
    width, length = TYRE
    return QRectF(-width / 2, (top - 0.5) * length, width, (bottom - top) * length)


def _fill_part(p: QPainter, shape: QPainterPath, part: QRectF, colour: QColor) -> None:
    p.save()
    p.setClipRect(part, Qt.ClipOperation.IntersectClip)
    p.fillPath(shape, colour)
    p.restore()


def _paint_light(p: QPainter, shape: QPainterPath, signs: Sequence[int]) -> None:
    """The tyre lit up: a part for each sign, one under the other, and their glow."""
    parts = [_part(n / len(signs), (n + 1) / len(signs)) for n in range(len(signs))]
    for part, sign in zip(parts, signs, strict=True):
        p.save()
        p.setClipRect(
            part.adjusted(
                -_GLOW,
                -_GLOW if part is parts[0] else 0.0,
                _GLOW,
                _GLOW if part is parts[-1] else 0.0,
            ),
            Qt.ClipOperation.IntersectClip,
        )
        for width, alpha in ((17.0, 0.10), (12.0, 0.16), (8.0, 0.26)):
            p.strokePath(shape, QPen(_faded(_GLOWS[sign], alpha), width))
        p.restore()
    p.strokePath(shape, QPen(OVERLAY_INK, 5.0))
    for part, sign in zip(parts, signs, strict=True):
        _fill_part(p, shape, part, LIGHT_COLORS[sign])
        if part is not parts[0]:
            p.fillRect(QRectF(part.left(), part.top() - 1.4, part.width(), 2.8), OVERLAY_INK)
        margin = min(part.width(), part.height()) * 0.11
        room = part.adjusted(margin, margin, -margin, -margin)
        p.fillPath(sign_path(LIGHTS[sign], room), OVERLAY_INK)


__all__ = [
    "LIGHTS",
    "LIGHT_COLORS",
    "LIGHT_HOLD_TICKS",
    "TyreRiskWindow",
    "band_of",
    "grip_scale",
    "paint_tyre",
]
