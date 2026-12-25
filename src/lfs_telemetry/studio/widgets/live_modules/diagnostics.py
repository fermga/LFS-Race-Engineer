"""Flags, pit limiter and G-meter overlay modules."""

from __future__ import annotations

import math
import time
from collections.abc import Mapping
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

from ....lfs_paths import settings_float
from ....telemetry.constants import GRAVITY
from ....telemetry.protocol.packets import DL_PITSPEED
from ...i18n import tr
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_BLUE_FLAG,
    OVERLAY_CAPTION,
    OVERLAY_CAUTION,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_PAST,
    OVERLAY_TEXT,
)
from .._format import NO_VALUE, format_g, format_speed_delta_kmh, format_speed_kmh
from ..live_data_source import LiveDataSource, snapshot_observed_row
from ._base import (
    BAR_VALUE_PT,
    CAPTION_PT,
    NOTE_PT,
    PAD,
    _LiveModuleWindow,
)

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_RIGHT_BOTTOM = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

# ---------------------------------------------------------------------------
# Thresholds (physical values)
# ---------------------------------------------------------------------------

#: Band around the pit-lane limit that counts as "on the limit", km/h.
#: Above it the readout is red (LFS penalises speeding in the pit lane),
#: below it green.
PIT_SPEED_TOLERANCE_KMH = 1.0

#: Combined acceleration, in g, at which the G-meter dot changes colour.
#: A road car corners at about 1 g: below half of that the tyres are
#: hardly loaded (green: grip in hand), above it they are at the limit of
#: grip (orange). The dial cannot know that the car is sliding (a car that
#: slides pulls *less* g), so it never shows the red of the grip panel.
G_MILD = 0.5
G_HARD = 1.0

_LEVEL_MILD = 0
_LEVEL_FIRM = 1
_LEVEL_HARD = 2


def _fit_label(font: QFont, text: str, width: float) -> QFont:
    """Keep translated labels on one line even with a wider fallback font."""
    advance = QFontMetricsF(font).horizontalAdvance(text)
    if advance > width:
        font.setStretch(max(1, int(100 * width / advance)))
    return font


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
    """Independent flag lights, blue on the left and yellow on the right."""

    MODULE_ID = "flags"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(180, 84),
            title="LFS Live - flags",
            opacity=opacity,
        )

    @staticmethod
    def raised_flags(snap: Mapping[str, Any]) -> tuple[bool, bool]:
        """Read the same pair for window visibility and painting."""
        traffic = snap.get("traffic")
        if not isinstance(traffic, Mapping):
            return False, False
        return bool(traffic.get("blue_flag")), bool(traffic.get("yellow_flag"))

    def _build_view(self) -> tuple[bool, bool]:
        return self.raised_flags(self._snap)

    def _card_rect(self) -> QRectF:
        rect = super()._card_rect()
        stale, (blue, yellow) = self._shown_state or self._state_now()
        if stale or (blue and yellow):
            return rect
        if blue:
            rect.setRight(rect.center().x())
        elif yellow:
            rect.setLeft(rect.center().x())
        else:
            return QRectF()
        return rect

    def _paint_content(self, p: QPainter, view: tuple[bool, bool]) -> None:
        m = self._px(6)
        width = self.width() / 2
        for column, colour in enumerate((OVERLAY_BLUE_FLAG, OVERLAY_CAUTION)):
            if not view[column]:
                continue
            rect = QRectF(column * width + m, m, width - 2 * m, self.height() - 2 * m)
            p.setPen(QPen(colour, max(1.0, self._px(1.6))))
            back = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            back.setColorAt(0, self._surface(colour.darker(420)))
            back.setColorAt(0.55, self._surface(OVERLAY_INK))
            back.setColorAt(1, self._surface(colour.darker(300)))
            p.setBrush(back)
            p.drawRoundedRect(rect, m, m)
            self._flag(p, rect.center(), colour)
        if self._example and self.isVisible():
            self._paint_badge(p, tr("SAMPLE"), at_top=True)

    def _flag(self, p: QPainter, centre: QPointF, colour: QColor) -> None:
        """A forward-leaning pole and a folded cloth, in design coordinates."""
        p.save()
        p.translate(centre)
        scale = self._unit() * 1.1
        p.scale(scale, scale)
        flag = QPainterPath(QPointF(-18, -19))
        flag.cubicTo(1, -30, 8, -8, 28, -20)
        flag.lineTo(22, 7)
        flag.cubicTo(3, 19, -6, -2, -24, 8)
        flag.closeSubpath()
        # Keep the middle at the exact warning colour. Only shade the folds.
        fabric = QLinearGradient(-18, -19, 26, -9)
        fabric.setColorAt(0, colour.lighter(124))
        fabric.setColorAt(0.18, colour)
        fabric.setColorAt(0.53, colour)
        fabric.setColorAt(0.76, colour.darker(135))
        fabric.setColorAt(1, colour.lighter(115))
        p.fillPath(flag, fabric)
        pole = QPen(OVERLAY_TEXT, 3.6)
        pole.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pole)
        p.drawLine(QPointF(-17.4, -22), QPointF(-27.6, 24))
        p.restore()


class PitLimiterWindow(_LiveModuleWindow):
    """Keep the limit visible on approach and show the delta during use.

    The lamps flash when OutGauge confirms that the limiter is active.
    InSim also enables the delta in the pit lane with the limiter off. The speed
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
            size=(240, 96),
            title="LFS Live - pit limiter",
            opacity=opacity,
        )
        raw = self._settings().value(
            "overlay/pit_limiter/limit_kmh",
            self.DEFAULT_LIMIT_KMH,
        )
        self._limit_kmh = max(20.0, min(200.0, settings_float(raw, self.DEFAULT_LIMIT_KMH)))
        # Clock of the flashing lamps (tests replace it).
        self._clock = time.monotonic

    def set_limit_kmh(self, value: float) -> None:
        self._limit_kmh = max(20.0, min(200.0, float(value)))
        self._settings().setValue(
            "overlay/pit_limiter/limit_kmh",
            self._limit_kmh,
        )
        self._invalidate()

    @staticmethod
    def limiter_on(snap: Mapping[str, Any]) -> bool:
        """Only trust lamps matched to the observed car."""
        lights = snap.get("view_show_lights")
        return type(lights) is int and lights >= 0 and bool(lights & DL_PITSPEED)

    def _build_view(self) -> tuple[bool, int, str, str, str, int | None]:
        """(limiter on, blink phase, limit, speed / limit, delta, delta level).

        The delta level is -1 below the limit, 0 on it and +1 above it
        (``None`` without a speed).

        The preview and older snapshots only have the standalone lamp.
        """
        active = (
            self.limiter_on(self._snap)
            if "view_show_lights" in self._snap
            else bool(self._snap.get("view_pit_limiter"))
        )
        limit = float(self._limit_kmh)
        limit_txt = format_speed_kmh(limit)
        own = snapshot_observed_row(self._snap)
        in_pit_lane = bool(own.get("in_pit")) if own is not None else False
        if not (active or in_pit_lane):
            return (False, 0, limit_txt, "", NO_VALUE, None)
        speed = self._snap.get("view_speed_kmh")
        phase = self._blink_phase() if active else 0
        speed_txt = f"{format_speed_kmh(speed)} / {limit_txt}"
        if not isinstance(speed, int | float) or isinstance(speed, bool):
            return (active, phase, limit_txt, speed_txt, NO_VALUE, None)
        delta = float(speed) - limit
        if delta > PIT_SPEED_TOLERANCE_KMH:
            level = 1
        elif delta > -PIT_SPEED_TOLERANCE_KMH:
            level = 0
        else:
            level = -1
        return (active, phase, limit_txt, speed_txt, format_speed_delta_kmh(delta, 1), level)

    def _blink_phase(self) -> int:
        # The phase toggles every 400 ms of wall clock (1.25 Hz). It is
        # part of the view, so the window is repainted when it flips:
        # the view is rebuilt with every snapshot, ten times a second.
        return int(self._clock() * 2.5) % 2

    def _paint_content(
        self, p: QPainter, view: tuple[bool, int, str, str, str, int | None]
    ) -> None:
        active, phase, limit_txt, speed_txt, delta_txt, level = view
        m = self._px(8.0)
        radius = self._px(6.0)
        # Flash only the side lamps. The state and its contrast stay steady.
        lamp_w = self._px(16)
        inset = m + lamp_w + self._px(4)
        band = QRectF(inset, m, self.width() - 2.0 * inset, self._px(34.0))
        warning = OVERLAY_BAD if level == 1 else OVERLAY_CAUTION
        p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1))))
        p.setBrush(warning if active and phase else self._inset())
        for x in (m, self.width() - m - lamp_w):
            p.drawRoundedRect(QRectF(x, m, lamp_w, band.height()), radius, radius)
        p.setBrush(warning if active else self._inset())
        p.drawRoundedRect(band, radius, radius)
        label = tr("PIT LIMITER") if active else tr("PIT LIMITER OFF")
        font = _fit_label(self._font(NOTE_PT + 1), label, band.width() - m)
        if active:
            p.setPen(QPen(OVERLAY_INK))
            p.setFont(font)
            p.drawText(band, _CENTRE, label)
        else:
            self._draw_text(p, band, _CENTRE, label, font, OVERLAY_CAPTION)

        # ----- Under the band: the speed against the limit ----------------
        pad = self._px(PAD)
        row = QRectF(pad, band.bottom(), self.width() - 2.0 * pad, self.height() - band.bottom())
        if not speed_txt:
            label = tr("LIMIT {speed}").format(speed="").strip()
            centre = row.center().x() - self._px(12)
            self._draw_text(
                p,
                QRectF(row.left(), row.top(), centre - row.left(), row.height()),
                _RIGHT,
                label,
                self._font(NOTE_PT, QFont.Weight.DemiBold),
                OVERLAY_CAPTION,
            )
            self._draw_value(
                p,
                QRectF(centre, row.top(), self._px(90), row.height()),
                limit_txt,
                unit="km/h",
                template="88",
                colour=OVERLAY_CAPTION,
                base_pt=NOTE_PT + 4,
                unit_pt=CAPTION_PT,
            )
            return
        if level is None:
            colour = QColor(OVERLAY_TEXT)
        elif level > 0:
            colour = QColor(OVERLAY_BAD)
        elif level == 0:
            colour = QColor(OVERLAY_CAUTION)
        else:
            colour = QColor(OVERLAY_GOOD)
        divider = row.left() + row.width() * 0.63
        p.setPen(QPen(OVERLAY_LINE, max(1.0, self._px(1))))
        p.drawLine(QPointF(divider, row.top() + pad), QPointF(divider, row.bottom() - pad))
        self._draw_value(
            p,
            QRectF(row.left(), row.top(), divider - row.left(), row.height()),
            delta_txt,
            unit="km/h",
            template="+88.8",
            colour=colour,
            base_pt=BAR_VALUE_PT - 1,
            unit_pt=NOTE_PT - 1.0,
        )
        speeds = row.adjusted(divider - row.left() + self._px(5), 0, 0, 0)
        font = _fit_label(self._font(NOTE_PT), "888 / 888", speeds.width())
        self._draw_text(p, speeds, _CENTRE, speed_txt, font, OVERLAY_CAPTION)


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
            format_g(mag),
            level,
        )

    def _paint_dial(self, p: QPainter, rect: QRectF, radius: float) -> None:
        """Half-g guides and fixed orientation marks behind the moving dot."""
        centre = rect.center()
        cx, cy = centre.x(), centre.y()
        hairline = max(0.8, self._px(1))
        p.setPen(QPen(OVERLAY_LINE, hairline))
        p.setBrush(self._inset())
        p.drawEllipse(rect)
        faint = QColor(OVERLAY_LINE)
        faint.setAlphaF(0.55)
        p.setPen(QPen(faint, hairline, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(rect.left(), cy), QPointF(rect.right(), cy))
        p.drawLine(QPointF(cx, rect.top()), QPointF(cx, rect.bottom()))
        p.save()
        p.translate(centre)
        rim = rect.width() / 2
        for n in range(12):
            major = n % 3 == 0
            tick = self._px(6 if major else 3)
            p.setPen(
                QPen(OVERLAY_CAPTION if major else OVERLAY_LINE, hairline * (2 if major else 1))
            )
            p.drawLine(QPointF(0, -rim), QPointF(0, -rim + tick))
            p.rotate(30)
        p.restore()

        per_g = radius / self._full_scale_g
        p.setBrush(Qt.BrushStyle.NoBrush)
        for halves in range(1, math.ceil(2 * (self._full_scale_g - 1e-6))):
            r = per_g * halves * 0.5
            whole = halves % 2 == 0
            p.setPen(
                QPen(
                    OVERLAY_LINE if whole else faint,
                    hairline,
                    Qt.PenStyle.SolidLine if whole else Qt.PenStyle.DashLine,
                )
            )
            p.drawEllipse(centre, r, r)

    def _paint_scale(self, p: QPainter, centre: QPointF, radius: float) -> None:
        """Label the whole rings and the rim, keeping the dot in front."""
        per_g = radius / self._full_scale_g
        gap = self._px(4)
        for n in range(1, math.ceil(self._full_scale_g - 1e-6) + 1):
            g = min(n, self._full_scale_g)
            label = f"{g:g} g"
            font = self._caption_font()
            font.setPointSizeF(max(6.0, font.pointSizeF()))
            if g == n:
                font = _fit_label(font, label, per_g - gap)
            metrics = QFontMetricsF(font)
            width, height = metrics.horizontalAdvance(label), metrics.height()
            # A fractional limit can be very close to the last whole ring.
            # Move it across the axis only when the two would collide.
            below = g < n and width + gap > (g - (n - 1)) * per_g
            x = centre.x() + g * per_g - width - self._px(3)
            y = centre.y() + (gap if below else -gap - height)
            box = QRectF(x, y, width, height)
            p.fillRect(box, self._inset())
            self._draw_text(p, box, _RIGHT_BOTTOM, label, font, OVERLAY_CAPTION)

    def _paint_content(self, p: QPainter, view: tuple[float, float, str, int] | None) -> None:
        centre = QRectF(self.rect()).center()
        side = min(self.width(), self.height()) - self._px(16)
        rect = QRectF(0, 0, side, side)
        rect.moveCenter(centre)
        radius = side / 2 - self._px(4)
        self._paint_dial(p, rect, radius)
        corners = self._caption_rect()
        self._draw_text(p, corners, _LEFT, "G", self._caption_font(), OVERLAY_CAPTION)
        if view is None:
            self._paint_scale(p, centre, radius)
            return
        x, y, readout, level = view
        # Leave room for the dot even at full load in the upper-right quadrant.
        width = self._px(36)
        right = self.width() - self._px(7)
        self._draw_value(
            p,
            QRectF(right - width, self._px(4), width, corners.height()),
            readout,
            unit="g",
            template="8.8",
            colour=OVERLAY_TEXT,
            base_pt=NOTE_PT + (5 if len(readout) <= 3 else 2),
            unit_pt=CAPTION_PT + 1,
        )
        if level == _LEVEL_MILD:
            col = OVERLAY_GOOD
        elif level == _LEVEL_FIRM:
            col = OVERLAY_CAUTION
        else:
            col = OVERLAY_PAST
        point = centre + QPointF(x * radius, -y * radius)
        # Keep the direction visible when the dot reaches the rim.
        ray = QColor(col)
        ray.setAlphaF(0.65)
        p.setPen(QPen(ray, max(1.0, self._px(2))))
        p.drawLine(centre, point)
        self._paint_scale(p, centre, radius)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_CAPTION)
        p.drawEllipse(centre, self._px(2), self._px(2))
        dot = self._px(7.5)
        p.setBrush(col)
        p.setPen(QPen(OVERLAY_INK, max(1.0, self._px(1.5))))
        p.drawEllipse(point, dot, dot)
