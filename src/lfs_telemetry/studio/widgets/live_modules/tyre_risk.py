"""Per-wheel grip panel: how close each tyre is to its limit, and past it, how."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
)

from ....telemetry.constants import WHEEL_ORDER_CANON
from ....telemetry.tyre_state import MIN_LOAD_N, TyreState, state_of
from ...i18n import tr
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)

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
#   spinning, sliding sideways.

#: Friction use (``|F| / load``) at which a tyre starts to work, and at
#: which it works fully: a tyre that is not loaded tells nothing about the
#: grip trend.
MU_DEMAND_LOW = 0.3
MU_DEMAND_HIGH = 1.0

#: Snapshots (ten a second) a light stays on after its event, so that a
#: lock-up of a tenth of a second can be read. The colour does not wait.
LIGHT_HOLD_TICKS = 3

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
    _BAND_AIRBORNE: QColor(120, 120, 130),
    _BAND_GOOD: QColor(120, 230, 140),
    _BAND_MARGINAL: QColor(255, 220, 60),
    _BAND_PAST: QColor(255, 150, 50),
    _BAND_SLIDING: QColor(255, 80, 80),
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
            return (None, "--")
        wheels: list[_WheelView] = []
        lowest_corner = "--"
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
                    f"{float(temp_c):.0f}°C" if temp_c is not None else "--",
                    1 if trend > TREND_DEADBAND else (-1 if trend < -TREND_DEADBAND else 0),
                )
            )
        return (tuple(wheels), lowest_corner)

    def _paint_content(self, p: QPainter, view: _GripView) -> None:
        wheels, lowest_corner = view

        p.setPen(QPen(QColor(150, 150, 160)))
        p.setFont(self._font(10, QFont.Weight.Normal))
        p.drawText(
            QRectF(10, 6, self.width() - 20, 18),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            tr("GRIP"),
        )

        if wheels is None:
            p.setPen(QPen(QColor(180, 180, 190)))
            p.setFont(QFont("Consolas", self._scale_pt(10), QFont.Weight.Normal))
            p.drawText(
                QRectF(10, 30, self.width() - 20, self.height() - 40),
                int(Qt.AlignmentFlag.AlignCenter),
                tr("no wheel telemetry"),
            )
            return

        card_w = (self.width() - 30) / 2.0
        card_h = (self.height() - 44) / 2.0

        for idx, (corner, pct, band, lights, temp_txt, trend) in enumerate(wheels):
            r = idx // 2
            c = idx % 2
            x = 10 + c * (card_w + 10)
            y = 26 + r * (card_h + 8)
            rect = QRectF(x, y, card_w, card_h)

            p.setPen(QPen(QColor(60, 60, 70), 1))
            p.setBrush(QColor(24, 24, 30, 220))
            p.drawRoundedRect(rect, 6, 6)

            side = min(rect.width(), rect.height()) - 22
            cx = rect.left() + rect.width() / 2.0
            cy = rect.top() + rect.height() * 0.47
            circle = QRectF(cx - side / 2.0, cy - side / 2.0, side, side)
            p.setPen(QPen(QColor(30, 30, 36), 2))
            p.setBrush(QColor(34, 34, 40))
            p.drawEllipse(circle)
            p.setPen(QPen(QColor(20, 20, 24), 1))
            p.setBrush(_BAND_COLORS[band])
            p.drawEllipse(circle.adjusted(2, 2, -2, -2))

            p.setPen(QPen(QColor(170, 170, 180)))
            p.setFont(self._font(8, QFont.Weight.Normal))
            p.drawText(
                QRectF(
                    rect.left() + 6,
                    rect.top() + 2,
                    rect.width() - 12,
                    12,
                ),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                corner,
            )

            # One light per way of going past the limit: locked (brake),
            # spinning (throttle), sliding sideways (steering, speed).
            led_h = max(10.0, min(14.0, rect.height() * 0.24))
            led_w = led_h + 2.0
            y_led = rect.top() + 3.0
            x_led = rect.right() - 6.0 - len(LIGHTS) * led_w - (len(LIGHTS) - 1) * 3.0
            for letter, active_col, active in (
                (tr("L"), QColor(255, 95, 95), lights[0]),
                (tr("W"), QColor(255, 140, 60), lights[1]),
                (tr("S"), QColor(255, 200, 70), lights[2]),
            ):
                led_rect = QRectF(x_led, y_led, led_w, led_h)
                x_led += led_w + 3.0
                p.setPen(QPen(QColor(28, 28, 32), 1))
                p.setBrush(active_col if active else QColor(48, 48, 56))
                p.drawRoundedRect(led_rect, 3, 3)
                p.setPen(QPen(QColor(20, 20, 24) if active else QColor(155, 155, 165)))
                p.setFont(QFont("Consolas", self._scale_pt(7), QFont.Weight.Bold))
                p.drawText(
                    led_rect,
                    int(Qt.AlignmentFlag.AlignCenter),
                    letter,
                )

            p.setPen(QPen(QColor(15, 15, 18)))
            p.setFont(QFont("Consolas", self._scale_pt(11), QFont.Weight.Bold))
            p.drawText(
                circle,
                int(Qt.AlignmentFlag.AlignCenter),
                f"{pct}%",
            )

            trend_txt = "↗" if trend > 0 else ("↘" if trend < 0 else "→")
            p.setPen(QPen(QColor(190, 190, 205)))
            p.setFont(QFont("Consolas", self._scale_pt(9), QFont.Weight.Normal))
            p.drawText(
                QRectF(
                    rect.left() + 6,
                    rect.bottom() - 16,
                    rect.width() - 12,
                    12,
                ),
                int(Qt.AlignmentFlag.AlignCenter),
                f"T {temp_txt}  {trend_txt}",
            )

        p.setPen(QPen(QColor(140, 140, 150)))
        p.setFont(self._font(8, QFont.Weight.Normal))
        p.drawText(
            QRectF(10, self.height() - 16, self.width() - 20, 12),
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            tr("low: {corner}").format(corner=lowest_corner),
        )
