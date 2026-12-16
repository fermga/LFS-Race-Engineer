"""Per-wheel grip panel: how close each tyre is to sliding."""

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
from ...i18n import tr
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)

# ---------------------------------------------------------------------------
# Thresholds (physical values)
# ---------------------------------------------------------------------------
#
# Every number below is in the unit of the quantity it is compared with.
# The reference values come from a real lap (XFG on road tyres at
# Blackwood, 24 000 samples):
#
# * friction use ``|F| / load``: median 0.3 to 0.6, 95th percentile 1.10
#   to 1.16, 99th percentile 1.20 to 1.29. It is the fraction of the
#   load the tyre turns into grip, so it cannot go far above the tyre's
#   friction coefficient; the peaks of 2 and more are single samples with
#   the wheel almost unloaded.
# * LFS slip fraction (share of the contact patch that is sliding): 0.20
#   at full throttle on a straight, 0.58 to 0.75 under threshold braking,
#   1.00 with the wheel locked, spinning or sliding sideways.
# * slip ratio: 0.05 to 0.06 under threshold braking (the tyre still
#   grips), -1 with the wheel locked, above 1 with wheelspin.
# * slip angle (tangent): below 0.06 in ordinary cornering, 0.10 to 0.13
#   at the limit, 0.5 and more in a slide.

#: Tyre load below which a wheel counts as in the air, N.
MIN_LOAD_N = 50.0

#: Friction use at which a tyre starts to work, and at which it works
#: fully: a tyre that is not loaded tells nothing about the grip trend.
MU_DEMAND_LOW = 0.3
MU_DEMAND_HIGH = 1.0
#: Friction use at which a road tyre leaves its linear range, and at
#: which it is saturated.
MU_SATURATION_START = 0.9
MU_SATURATION_FULL = 1.2

#: Slip fraction (0 to 1) below which the tyre is just rolling under
#: load, and at which the whole contact patch slides.
SLIP_FRACTION_ROLLING = 0.3
SLIP_FRACTION_SLIDING = 1.0

#: Slip ratio the tyre still holds (the peak of the longitudinal force),
#: and slip ratio of a wheel that is clearly spinning or locking.
SLIP_RATIO_GRIP = 0.06
SLIP_RATIO_SLIDING = 0.30
#: The same for the slip angle (tangent): 0.08 is 4.6 degrees, 0.25 is 14.
TAN_SLIP_GRIP = 0.08
TAN_SLIP_SLIDING = 0.25

#: Tyre air temperature at which grip starts to fall, and at which the
#: tyre is overheated, degrees Celsius.
TEMP_HOT_C = 102.0
TEMP_OVERHEATED_C = 132.0

#: Weight of each term of the risk, adding up to 1. A wheel that slides
#: (usage and sliding at 1) is past 0.65, the red band, on its own.
WEIGHT_USAGE = 0.34
WEIGHT_SLIDING = 0.44
WEIGHT_SATURATION = 0.14
WEIGHT_HEAT = 0.08

#: Grip (1 - risk) at which the wheel turns green, and yellow.
GRIP_GOOD = 0.65
GRIP_MARGINAL = 0.35

#: "S" (sliding) light: slip angle of a tyre at its limit, and the
#: combinations of slip fraction with slip angle or slip ratio that mean
#: the same before that angle is reached.
SLIDE_TAN_SLIP = 0.10
SLIDE_SLIP_FRACTION_WITH_ANGLE = 0.16
SLIDE_TAN_SLIP_WITH_FRACTION = 0.06
SLIDE_SLIP_FRACTION_WITH_RATIO = 0.22
SLIDE_SLIP_RATIO_WITH_FRACTION = 0.10
#: "L" (locking) light: only while braking, above walking pace.
LOCK_MIN_SPEED_KMH = 25.0
LOCK_SLIP_RATIO = 0.22
LOCK_MAX_TAN_SLIP = 0.11
LOCK_MIN_BRAKE = 0.18
LOCK_MIN_HANDBRAKE = 0.20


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
_BAND_SLIDING = 3
_BAND_COLORS = {
    _BAND_AIRBORNE: QColor(120, 120, 130),
    _BAND_GOOD: QColor(120, 230, 140),
    _BAND_MARGINAL: QColor(255, 220, 60),
    _BAND_SLIDING: QColor(255, 90, 90),
}

#: Change of the weighted grip trend below which the arrow stays flat.
TREND_DEADBAND = 0.01

# corner, grip %, colour band, sliding light, locking light, temperature, trend sign
_WheelView = tuple[str, int, int, bool, bool, str, int]
# wheels (None without wheel telemetry), corner with the least grip
_GripView = tuple[tuple[_WheelView, ...] | None, str]


class TyreRiskWindow(_LiveModuleWindow):
    """Per-wheel grip panel for race/long-run management."""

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
        # Full grip until the first rows arrive: starting at 0 made a
        # freshly enabled module ramp from red to green for a second.
        self._grip_smoothed: dict[str, float] = {
            "FL": 1.0,
            "FR": 1.0,
            "RL": 1.0,
            "RR": 1.0,
        }
        self._grip_short: dict[str, float] = {
            "FL": 1.0,
            "FR": 1.0,
            "RL": 1.0,
            "RR": 1.0,
        }
        self._grip_long: dict[str, float] = {
            "FL": 1.0,
            "FR": 1.0,
            "RL": 1.0,
            "RR": 1.0,
        }
        self._trend: dict[str, float] = {
            "FL": 0.0,
            "FR": 0.0,
            "RL": 0.0,
            "RR": 0.0,
        }
        self._state_hold: dict[str, dict[str, int]] = {
            "FL": {"S": 0, "L": 0},
            "FR": {"S": 0, "L": 0},
            "RL": {"S": 0, "L": 0},
            "RR": {"S": 0, "L": 0},
        }
        # 10 Hz snapshot updates -> alpha 0.25 is responsive
        # without flicker.
        self._ema_alpha = 0.25
        self._short_alpha = 0.35
        self._long_alpha = 0.06
        # Keep S/L LEDs lit briefly so fast events are readable.
        self._state_hold_ticks = 4

    @staticmethod
    def _wheel_states(
        row: dict[str, Any],
        *,
        speed_kmh: float,
        brake: float,
        handbrake: float,
    ) -> tuple[bool, bool]:
        """Return (sliding, locked) inferred from live tyre telemetry."""
        touching = bool(row.get("touching", False))
        load_n = float(row.get("load_n") or 0.0)
        if not touching or load_n < MIN_LOAD_N:
            return (False, False)

        slip_frac = abs(float(row.get("slip_frac") or 0.0))
        slip_ratio = abs(float(row.get("slip_ratio") or 0.0))
        tan_slip = abs(float(row.get("tan_slip") or 0.0))

        # S = lateral/combined sliding event.
        sliding = (
            tan_slip >= SLIDE_TAN_SLIP
            or (
                slip_frac >= SLIDE_SLIP_FRACTION_WITH_ANGLE
                and tan_slip >= SLIDE_TAN_SLIP_WITH_FRACTION
            )
            or (
                slip_frac >= SLIDE_SLIP_FRACTION_WITH_RATIO
                and slip_ratio >= SLIDE_SLIP_RATIO_WITH_FRACTION
            )
        )

        # L = wheel lock tendency while braking (heuristic, no direct
        # lock bit from this telemetry stream).
        braking = max(0.0, float(brake))
        hb = max(0.0, float(handbrake))
        locked = (
            speed_kmh >= LOCK_MIN_SPEED_KMH
            and slip_ratio >= LOCK_SLIP_RATIO
            and tan_slip <= LOCK_MAX_TAN_SLIP
            and (braking >= LOCK_MIN_BRAKE or hb >= LOCK_MIN_HANDBRAKE)
        )

        return (sliding, locked)

    def _reset_smoothing(self) -> None:
        """Forget the grip history: the next rows start from full grip."""
        for corner in WHEEL_ORDER_CANON:
            self._grip_smoothed[corner] = 1.0
            self._grip_short[corner] = 1.0
            self._grip_long[corner] = 1.0
            self._trend[corner] = 0.0
            self._state_hold[corner] = {"S": 0, "L": 0}

    def _ingest(self, snap: dict[str, Any]) -> None:
        rows = snap.get("tyres")
        tyres = rows if isinstance(rows, list) else []
        by_corner = {str(r.get("corner") or "?"): r for r in tyres if isinstance(r, dict)}
        if not by_corner:
            # No wheel data (or no data at all): what was measured before
            # says nothing about the tyres when the data come back.
            self._reset_smoothing()
            return
        speed_kmh = float(snap.get("view_speed_kmh") or 0.0)
        brake = float(snap.get("view_brake") or 0.0)
        handbrake = float(snap.get("view_handbrake") or 0.0)
        for corner in WHEEL_ORDER_CANON:
            hold = self._state_hold.setdefault(corner, {"S": 0, "L": 0})
            hold["S"] = max(0, int(hold.get("S", 0)) - 1)
            hold["L"] = max(0, int(hold.get("L", 0)) - 1)

            row = by_corner.get(corner)
            raw_risk = self._risk_level(row) if isinstance(row, dict) else 0.0
            raw_grip = max(0.0, min(1.0, 1.0 - raw_risk))

            # Demand weighting: trend is only meaningful when tyres are
            # actually loaded (cornering/braking/traction).
            demand = 0.0
            if isinstance(row, dict):
                demand = _ramp(friction_use(row), MU_DEMAND_LOW, MU_DEMAND_HIGH)

                sliding_now, locked_now = self._wheel_states(
                    row,
                    speed_kmh=speed_kmh,
                    brake=brake,
                    handbrake=handbrake,
                )
                if sliding_now:
                    hold["S"] = self._state_hold_ticks
                if locked_now:
                    hold["L"] = self._state_hold_ticks

            prev_s = self._grip_short.get(corner, raw_grip)
            prev_l = self._grip_long.get(corner, raw_grip)
            self._grip_short[corner] = prev_s + self._short_alpha * (raw_grip - prev_s)
            self._grip_long[corner] = prev_l + self._long_alpha * (raw_grip - prev_l)
            self._trend[corner] = (self._grip_short[corner] - self._grip_long[corner]) * demand

            prev = self._grip_smoothed.get(corner, raw_grip)
            a = self._ema_alpha
            blended = max(
                0.0,
                min(
                    1.0,
                    0.70 * self._grip_short[corner] + 0.30 * self._grip_long[corner],
                ),
            )
            self._grip_smoothed[corner] = prev + a * (blended - prev)

    @staticmethod
    def _risk_level(row: Mapping[str, Any]) -> float:
        """How close a tyre is to sliding: 0 rolling freely, 1 sliding and hot.

        The sum of four terms, each a ramp between two physical values
        (see the constants at the top of the module):

        * usage: how much of the contact patch slides (LFS slip fraction);
        * sliding: how far the slip ratio or the slip angle, whichever is
          worse, is past what the tyre holds. A locked wheel and a
          sideways slide both count in full;
        * saturation: friction use near the tyre's limit;
        * heat: tyre air temperature above its working range.

        A wheel in the air has no risk (it is drawn grey instead).
        """
        touching = bool(row.get("touching", False))
        load_n = float(row.get("load_n") or 0.0)
        if not touching or load_n < MIN_LOAD_N:
            return 0.0
        slip_frac = abs(float(row.get("slip_frac") or 0.0))
        slip_ratio = abs(float(row.get("slip_ratio") or 0.0))
        tan_slip = abs(float(row.get("tan_slip") or 0.0))
        temp_c = float(row.get("temp_c") or 0.0)

        usage = _ramp(slip_frac, SLIP_FRACTION_ROLLING, SLIP_FRACTION_SLIDING)
        sliding = max(
            _ramp(slip_ratio, SLIP_RATIO_GRIP, SLIP_RATIO_SLIDING),
            _ramp(tan_slip, TAN_SLIP_GRIP, TAN_SLIP_SLIDING),
        )
        saturation = _ramp(friction_use(row), MU_SATURATION_START, MU_SATURATION_FULL)
        heat = _ramp(temp_c, TEMP_HOT_C, TEMP_OVERHEATED_C)
        return (
            WEIGHT_USAGE * usage
            + WEIGHT_SLIDING * sliding
            + WEIGHT_SATURATION * saturation
            + WEIGHT_HEAT * heat
        )

    @staticmethod
    def _grip_band(grip: float, *, touching: bool) -> int:
        """Colour band of a wheel: airborne, good, marginal or sliding."""
        if not touching:
            return _BAND_AIRBORNE
        if grip >= GRIP_GOOD:
            return _BAND_GOOD
        if grip >= GRIP_MARGINAL:
            return _BAND_MARGINAL
        return _BAND_SLIDING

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
            hold = self._state_hold.get(corner, {})
            temp_c = row.get("temp_c")
            trend = self._trend.get(corner, 0.0)
            wheels.append(
                (
                    corner,
                    round(grip * 100.0),
                    self._grip_band(grip, touching=bool(row.get("touching", False))),
                    int(hold.get("S", 0)) > 0,
                    int(hold.get("L", 0)) > 0,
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

        for idx, (corner, pct, band, sliding, locking, temp_txt, trend) in enumerate(wheels):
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

            # S/L realtime state badges (Sliding / Locked).
            led_h = max(10.0, min(14.0, rect.height() * 0.24))
            led_w = led_h + 2.0
            y_led = rect.top() + 3.0
            x_l = rect.right() - 6.0 - led_w
            x_s = x_l - 3.0 - led_w

            for ch, x_led, active_col, active in (
                ("S", x_s, QColor(255, 180, 70), sliding),
                ("L", x_l, QColor(255, 95, 95), locking),
            ):
                led_rect = QRectF(x_led, y_led, led_w, led_h)
                p.setPen(QPen(QColor(28, 28, 32), 1))
                p.setBrush(active_col if active else QColor(48, 48, 56))
                p.drawRoundedRect(led_rect, 3, 3)
                p.setPen(QPen(QColor(20, 20, 24) if active else QColor(155, 155, 165)))
                p.setFont(QFont("Consolas", self._scale_pt(7), QFont.Weight.Bold))
                p.drawText(
                    led_rect,
                    int(Qt.AlignmentFlag.AlignCenter),
                    ch,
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
