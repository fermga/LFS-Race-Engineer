"""Per-wheel grip panel: how close each tyre is to its limit, and past it, how."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QFont,
    QPainter,
    QPen,
)

from ....telemetry.constants import WHEEL_ORDER_CANON
from ....telemetry.tyre_state import MIN_LOAD_N, TyreState, state_of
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
    OVERLAY_TEXT,
)
from .._format import NO_VALUE
from ..live_data_source import LiveDataSource
from ._base import (
    CAPTION_PT,
    NOTE_PT,
    PAD,
    _LiveModuleWindow,
)

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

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
# * three lights say which way the tyre went past the limit: locked,
#   spinning, sliding sideways. A light that is on is orange, the colour of
#   "past the limit" in every module; its letter and its place say which
#   of the three it is.

#: Friction use (``|F| / load``) at which a tyre starts to work, and at
#: which it works fully: a tyre that is not loaded tells nothing about the
#: grip trend.
MU_DEMAND_LOW = 0.3
MU_DEMAND_HIGH = 1.0

#: Snapshots (ten a second) a light stays on after its event, so that a
#: lock-up of a tenth of a second can be read. The colour does not wait.
LIGHT_HOLD_TICKS = 3
#: Share of the width of a tyre's cell given to its three warnings.
LIGHTS_SHARE = 0.44
#: Size of the word in a warning box, in points at the default size.
LIGHT_PT = 7.0


def light_words() -> tuple[str, str, str]:
    """The words of the three warnings, in the order of :data:`LIGHTS`."""
    return (tr("LOCK"), tr("SPIN"), tr("SLIDE"))


#: The lights of a wheel, in the order they are drawn.
LIGHTS = ("lock", "spin", "slide")


def _ramp(value: float, start: float, full: float) -> float:
    """0 at *start*, 1 at *full*, linear in between."""
    return max(0.0, min(1.0, (value - start) / (full - start)))


def friction_use(row: Mapping[str, Any]) -> float:
    """``|F| / load`` of a tyre row; 0 for a wheel in the air."""
    load_n = float(row.get("load_n") or 0.0)
    if load_n < MIN_LOAD_N:
        return 0.0
    fx_n = float(row.get("fx_n") or 0.0)
    fy_n = float(row.get("fy_n") or 0.0)
    return math.hypot(fx_n, fy_n) / load_n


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


#: Change of the weighted grip trend below which the arrow stays flat.
TREND_DEADBAND = 0.01

# corner, grip %, colour band, (locked, spinning, sliding), temperature, trend sign
_WheelView = tuple[str, int, int, tuple[bool, bool, bool], str, int]
# wheels (None without wheel telemetry), corner with the least grip
_GripView = tuple[tuple[_WheelView, ...] | None, str]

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
        self._grip_short: dict[str, float] = dict.fromkeys(WHEEL_ORDER_CANON, 1.0)
        self._grip_long: dict[str, float] = dict.fromkeys(WHEEL_ORDER_CANON, 1.0)
        self._trend: dict[str, float] = dict.fromkeys(WHEEL_ORDER_CANON, 0.0)
        self._state: dict[str, TyreState] = dict.fromkeys(WHEEL_ORDER_CANON, _IN_THE_AIR)
        self._light_hold: dict[str, dict[str, int]] = {
            corner: dict.fromkeys(LIGHTS, 0) for corner in WHEEL_ORDER_CANON
        }
        # The number follows the tyre within two snapshots; the trend
        # compares the last third of a second with the last second and a half.
        self._ema_alpha = 0.5
        self._short_alpha = 0.35
        self._long_alpha = 0.06

    def _reset_smoothing(self) -> None:
        """Forget the grip history: the next rows start from full grip."""
        self._primed = False
        for corner in WHEEL_ORDER_CANON:
            self._grip_smoothed[corner] = 1.0
            self._grip_short[corner] = 1.0
            self._grip_long[corner] = 1.0
            self._trend[corner] = 0.0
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

            # Demand weighting: the trend only means something while the
            # tyre is loaded (cornering, braking, traction).
            demand = 0.0
            if isinstance(row, dict):
                demand = _ramp(friction_use(row), MU_DEMAND_LOW, MU_DEMAND_HIGH)
            grip = state.reserve
            if not self._primed:
                self._grip_short[corner] = self._grip_long[corner] = grip
                self._grip_smoothed[corner] = grip
            self._grip_short[corner] += self._short_alpha * (grip - self._grip_short[corner])
            self._grip_long[corner] += self._long_alpha * (grip - self._grip_long[corner])
            self._trend[corner] = (self._grip_short[corner] - self._grip_long[corner]) * demand
            self._grip_smoothed[corner] += self._ema_alpha * (grip - self._grip_smoothed[corner])
        self._primed = True

    def _build_view(self) -> _GripView:
        rows = self._snap.get("tyres")
        tyres = rows if isinstance(rows, list) else []
        by_corner = {str(r.get("corner") or "?"): r for r in tyres if isinstance(r, dict)}
        if not by_corner:
            return (None, NO_VALUE)
        wheels: list[_WheelView] = []
        lowest_corner = NO_VALUE
        lowest_grip = 1e9
        for corner in WHEEL_ORDER_CANON:
            row = by_corner.get(corner) or {}
            grip = self._grip_smoothed.get(corner, 0.0)
            if grip < lowest_grip:
                lowest_grip = grip
                lowest_corner = corner
            hold = self._light_hold[corner]
            lights = (hold["lock"] > 0, hold["spin"] > 0, hold["slide"] > 0)
            temp_c = row.get("temp_c")
            trend = self._trend.get(corner, 0.0)
            # The colour is of this tenth of a second: what the tyre does now.
            # The lights stay on a moment longer, so that a short event can be
            # read; a colour that stayed with them made a driver who slides
            # often see red half as long again as the tyres were far past.
            shown = self._state[corner]._replace(reserve=grip)
            wheels.append(
                (
                    corner,
                    round(grip * 100.0),
                    band_of(shown),
                    lights,
                    f"{float(temp_c):.0f} °C" if temp_c is not None else NO_VALUE,
                    1 if trend > TREND_DEADBAND else (-1 if trend < -TREND_DEADBAND else 0),
                )
            )
        return (tuple(wheels), lowest_corner)

    def _paint_content(self, p: QPainter, view: _GripView) -> None:
        wheels, lowest_corner = view
        pad = self._px(PAD)
        if wheels is None:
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
        # The tyre with the least grip is named beside the caption (it used
        # to be written over the bottom of the rear right tyre), in capitals
        # like every caption of the overlay.
        lowest = tr("low: {corner}").format(corner=lowest_corner).upper()
        self._draw_caption(p, tr("GRIP"), lowest)

        gap = self._px(8.0)
        top = self._px(24.0)
        card_w = (self.width() - 2.0 * pad - gap) / 2.0
        card_h = (self.height() - top - self._px(8.0) - gap) / 2.0
        small = self._font(CAPTION_PT, QFont.Weight.DemiBold)
        edge = self._px(6.0)

        for idx, (corner, pct, band, lights, temp_txt, trend) in enumerate(wheels):
            r = idx // 2
            c = idx % 2
            rect = QRectF(pad + c * (card_w + gap), top + r * (card_h + gap), card_w, card_h)

            p.setPen(QPen(OVERLAY_BORDER, 1))
            p.setBrush(self._inset())
            radius = self._px(6.0)
            p.drawRoundedRect(rect, radius, radius)

            # The tyre takes the left of the cell and the three warnings the
            # right, as tall as the cell allows: what a driver has to catch
            # at a glance is which of them came on, and a light the size of
            # a letter beside a circle four times as big was lost.
            lights_w = rect.width() * LIGHTS_SHARE
            left_w = rect.width() - lights_w - edge
            arrow_w = self._px(12.0)
            side = min(left_w - arrow_w - edge, rect.height() - self._px(26.0))
            cx = rect.left() + edge + (left_w - arrow_w - edge) / 2.0
            cy = rect.top() + rect.height() * 0.5
            circle = QRectF(cx - side / 2.0, cy - side / 2.0, side, side)
            p.setPen(QPen(OVERLAY_INK, 1))
            p.setBrush(_BAND_COLORS[band])
            p.drawEllipse(circle)
            p.setPen(QPen(OVERLAY_INK))
            p.setFont(self._font(10.0, QFont.Weight.Bold))
            p.drawText(circle, _CENTRE, f"{pct}%")

            row_h = self._px(12.0)
            self._draw_text(
                p,
                QRectF(rect.left() + edge, rect.top() + self._px(1.0), left_w, row_h),
                _LEFT,
                corner,
                small,
                OVERLAY_CAPTION,
            )
            self._draw_text(
                p,
                QRectF(rect.left() + edge, rect.bottom() - row_h - self._px(1.0), left_w, row_h),
                _LEFT,
                temp_txt,
                small,
                OVERLAY_CAPTION,
            )
            # Which way the grip of this tyre is going, beside its number.
            trend_txt = "↗" if trend > 0 else ("↘" if trend < 0 else "→")
            self._draw_text(
                p,
                QRectF(circle.right() + self._px(2.0), circle.top(), arrow_w, circle.height()),
                _LEFT,
                trend_txt,
                self._font(NOTE_PT, QFont.Weight.Bold),
                OVERLAY_TEXT,
            )

            # One box per way of going past the limit, top to bottom: locked
            # (brake), spinning (throttle), sliding sideways (steering,
            # speed). Each says its word; lit, it fills.
            box_gap = self._px(2.5)
            box_h = (rect.height() - 2.0 * self._px(4.0) - 2.0 * box_gap) / len(LIGHTS)
            box_x = rect.right() - self._px(4.0) - lights_w
            box_font = self._font(LIGHT_PT, QFont.Weight.Bold)
            for index, (word, active) in enumerate(zip(light_words(), lights, strict=True)):
                box = QRectF(
                    box_x, rect.top() + self._px(4.0) + index * (box_h + box_gap), lights_w, box_h
                )
                p.setPen(QPen(OVERLAY_INK, 1))
                p.setBrush(OVERLAY_PAST if active else self._surface(OVERLAY_INK))
                p.drawRoundedRect(box, self._px(3.0), self._px(3.0))
                p.setPen(QPen(OVERLAY_INK if active else OVERLAY_CAPTION))
                p.setFont(box_font)
                p.drawText(box, _CENTRE, word)
