"""Flags, pit limiter and G-meter overlay modules."""

from __future__ import annotations

import math
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
)

from ....telemetry.constants import GRAVITY
from .._format import NO_VALUE, format_speed_kmh
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)

# ---------------------------------------------------------------------------
# Thresholds (physical values)
# ---------------------------------------------------------------------------

#: Band around the pit-lane limit that counts as "on the limit", km/h.
#: Above it the readout is red (LFS penalises speeding in the pit lane),
#: below it green.
PIT_SPEED_TOLERANCE_KMH = 1.0

#: Combined acceleration, in g, at which the G-meter dot changes colour.
#: A road car corners at about 1 g: below half of that the tyres are
#: hardly loaded, above it they are at the limit of grip.
G_MILD = 0.5
G_HARD = 1.0

_LEVEL_MILD = 0
_LEVEL_FIRM = 1
_LEVEL_HARD = 2


def clip_to_circle(x: float, y: float, radius: float) -> tuple[float, float]:
    """Pull ``(x, y)`` back onto the circle of *radius* when it lies outside.

    The direction is kept, so a 1.4 g diagonal load on a 1 g dial shows
    on the rim along the same diagonal. Clamping each axis on its own
    would move it to the corner of the square around the dial, outside
    the circle that is drawn.
    """
    r = math.hypot(x, y)
    if r <= radius or r == 0.0:
        return (x, y)
    k = radius / r
    return (x * k, y * k)


class FlagsWindow(_LiveModuleWindow):
    """Big BLUE/YELLOW flag indicator."""

    MODULE_ID = "flags"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(160, 90),
            title="LFS Live - flags",
            opacity=opacity,
        )

    def _build_view(self) -> tuple[bool, bool]:
        """(blue flag, yellow flag)."""
        traffic = self._snap.get("traffic") or {}
        return (bool(traffic.get("blue_flag")), bool(traffic.get("yellow_flag")))

    def _paint_content(self, p: QPainter, view: tuple[bool, bool]) -> None:
        blue, yellow = view
        m = 8
        half_w = (self.width() - 3 * m) / 2
        rect_b = QRectF(m, m, half_w, self.height() - 2 * m)
        rect_y = QRectF(m + half_w + m, m, half_w, self.height() - 2 * m)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(60, 110, 220) if blue else QColor(40, 40, 50))
        p.drawRoundedRect(rect_b, 6, 6)
        p.setBrush(QColor(255, 220, 60) if yellow else QColor(40, 40, 50))
        p.drawRoundedRect(rect_y, 6, 6)
        p.setPen(QPen(QColor(20, 20, 28)))
        p.setFont(self._font(12, QFont.Weight.Bold))
        p.drawText(rect_b, int(Qt.AlignmentFlag.AlignCenter), "BLUE")
        p.drawText(rect_y, int(Qt.AlignmentFlag.AlignCenter), "YELLOW")


class PitLimiterWindow(_LiveModuleWindow):
    """Flashing band + speed-vs-limit delta while the pit limiter is on.

    Reads ``view_pit_limiter`` (OutGauge ``show_lights & DL_PITSPEED``)
    and ``view_speed_kmh`` from the live snapshot. The pit-lane speed
    limit defaults to 80 km/h (LFS standard) and is persisted per-user
    via ``QSettings`` so each driver can tune it for tracks that differ.
    """

    MODULE_ID = "pit_limiter"
    DEFAULT_LIMIT_KMH = 80.0

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(240, 90),
            title="LFS Live - pit limiter",
            opacity=opacity,
        )
        raw = self._settings().value(
            "overlay/pit_limiter/limit_kmh",
            self.DEFAULT_LIMIT_KMH,
        )
        try:
            self._limit_kmh = max(20.0, min(200.0, float(raw)))
        except (TypeError, ValueError):
            self._limit_kmh = self.DEFAULT_LIMIT_KMH
        # Clock of the flashing band (tests replace it).
        self._clock = time.monotonic

    def set_limit_kmh(self, value: float) -> None:
        self._limit_kmh = max(20.0, min(200.0, float(value)))
        self._settings().setValue(
            "overlay/pit_limiter/limit_kmh",
            self._limit_kmh,
        )
        self._invalidate()

    def limit_kmh(self) -> float:
        return self._limit_kmh

    def _build_view(self) -> tuple[bool, int, str, str, int | None]:
        """(limiter on, blink phase, speed / limit, delta, delta level).

        The delta level is -1 below the limit, 0 on it and +1 above it
        (``None`` without a speed).
        """
        active = bool(self._snap.get("view_pit_limiter"))
        speed = self._snap.get("view_speed_kmh")
        limit = float(self._limit_kmh)
        speed_txt = f"{format_speed_kmh(speed)} / {limit:3.0f}"
        if not isinstance(speed, int | float) or isinstance(speed, bool):
            return (active, self._blink_phase() if active else 0, speed_txt, NO_VALUE, None)
        delta = float(speed) - limit
        if delta > PIT_SPEED_TOLERANCE_KMH:
            level = 1
        elif delta > -PIT_SPEED_TOLERANCE_KMH:
            level = 0
        else:
            level = -1
        return (active, self._blink_phase() if active else 0, speed_txt, f"{delta:+.1f}", level)

    def _blink_phase(self) -> int:
        # The phase toggles every 400 ms of wall clock (1.25 Hz). It is
        # part of the view, so the window is repainted when it flips:
        # the view is rebuilt with every snapshot, ten times a second.
        return int(self._clock() * 2.5) % 2

    def _paint_content(self, p: QPainter, view: tuple[bool, int, str, str, int | None]) -> None:
        active, phase, speed_txt, delta_txt, level = view
        m = 6
        band = QRectF(m, m, self.width() - 2 * m, self.height() * 0.42)
        if active:
            if level == 1:
                base = QColor(220, 40, 40) if phase else QColor(120, 20, 20)
            else:
                base = QColor(255, 200, 40) if phase else QColor(150, 110, 20)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(base)
            p.drawRoundedRect(band, 6, 6)
            p.setPen(QPen(QColor(20, 20, 24)))
            p.setFont(self._font(13, QFont.Weight.Black))
            p.drawText(
                band,
                int(Qt.AlignmentFlag.AlignCenter),
                "PIT LIMITER",
            )
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(40, 40, 50))
            p.drawRoundedRect(band, 6, 6)
            p.setPen(QPen(QColor(120, 120, 130)))
            p.setFont(self._font(12, QFont.Weight.Bold))
            p.drawText(
                band,
                int(Qt.AlignmentFlag.AlignCenter),
                "PIT LIMITER OFF",
            )

        # ----- Bottom row: SPEED / LIMIT and DELTA --------------------
        row_top = self.height() * 0.50
        row_h = self.height() - row_top - 4
        left = QRectF(m, row_top, (self.width() - 2 * m) * 0.55, row_h)
        right = QRectF(
            left.right() + 4,
            row_top,
            self.width() - m - left.right() - 4,
            row_h,
        )

        p.setPen(QPen(QColor(220, 220, 230)))
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(15),
                QFont.Weight.Bold,
            )
        )
        p.drawText(
            left,
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            speed_txt,
        )

        if level is None:
            delta_col = QColor(180, 180, 190)
        elif level > 0:
            delta_col = QColor(255, 90, 90)
        elif level == 0:
            delta_col = QColor(255, 220, 60)
        else:
            delta_col = QColor(120, 230, 140)
        p.setPen(QPen(delta_col))
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(18),
                QFont.Weight.Black,
            )
        )
        p.drawText(
            right,
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            delta_txt,
        )


class GMeterWindow(_LiveModuleWindow):
    """Lateral/longitudinal G dot inside a friction circle."""

    MODULE_ID = "gmeter"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
        full_scale_g: float = 2.0,
    ) -> None:
        super().__init__(
            source,
            size=(180, 180),
            title="LFS Live - g-meter",
            opacity=opacity,
        )
        self._full_scale_g = max(0.5, float(full_scale_g))

    def set_full_scale_g(self, g: float) -> None:
        self._full_scale_g = max(0.5, float(g))
        self._invalidate()

    def _build_view(self) -> tuple[float, float, str, int] | None:
        """(dot x, dot y, readout, colour level), or ``None`` without data.

        The dot is in units of the dial radius (+x right, +y forward)
        and never leaves the dial: beyond full scale it stays on the rim
        in the direction of the load.
        """
        ax = self._snap.get("view_accel_lat_ms2")
        ay = self._snap.get("view_accel_lon_ms2")
        if ax is None or ay is None:
            return None
        gx = float(ax) / GRAVITY
        gy = float(ay) / GRAVITY
        mag = math.hypot(gx, gy)
        x, y = clip_to_circle(gx / self._full_scale_g, gy / self._full_scale_g, 1.0)
        if mag < G_MILD:
            level = _LEVEL_MILD
        elif mag < G_HARD:
            level = _LEVEL_FIRM
        else:
            level = _LEVEL_HARD
        # The dot is kept to half a pixel of the dial as it is now.
        step = self._pixel_step(1.0)
        return (
            round(round(x / step) * step, 4),
            round(round(y / step) * step, 4),
            f"{mag:4.2f} g",
            level,
        )

    def _paint_content(self, p: QPainter, view: tuple[float, float, str, int] | None) -> None:
        m = 8
        side = min(self.width(), self.height()) - 2 * m
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        cx = rect.center().x()
        cy = rect.center().y()
        radius = side / 2.0 - 4
        p.setPen(QPen(QColor(80, 80, 90), 1))
        p.setBrush(QColor(28, 28, 34, 220))
        p.drawEllipse(rect)
        for ring_g in (0.5, 1.0, 1.5):
            r = radius * (ring_g / self._full_scale_g)
            if r <= 1:
                continue
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(70, 70, 80), 1, Qt.PenStyle.DashLine))
            p.drawEllipse(QPointF(cx, cy), r, r)
        p.setPen(QPen(QColor(70, 70, 80), 1))
        p.drawLine(int(cx - radius), int(cy), int(cx + radius), int(cy))
        p.drawLine(int(cx), int(cy - radius), int(cx), int(cy + radius))
        if view is None:
            return
        x, y, readout, level = view
        if level == _LEVEL_MILD:
            col = QColor(120, 230, 140)
        elif level == _LEVEL_FIRM:
            col = QColor(255, 220, 60)
        else:
            col = QColor(255, 80, 80)
        p.setBrush(col)
        p.setPen(QPen(QColor(20, 20, 24), 1))
        p.drawEllipse(QPointF(cx + x * radius, cy - y * radius), 6, 6)
        p.setPen(QPen(QColor(220, 220, 230)))
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(11),
                QFont.Weight.Bold,
            )
        )
        p.drawText(
            QRectF(0, rect.bottom() - 18, self.width(), 16),
            int(Qt.AlignmentFlag.AlignCenter),
            readout,
        )
