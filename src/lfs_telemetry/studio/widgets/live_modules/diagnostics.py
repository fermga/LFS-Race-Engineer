"""Flags, pit limiter and G-meter overlay modules."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QPainter,
    QPen,
)

from ....lfs_paths import settings_float
from ....signs import PIT_LIMIT_KMH, PIT_SPEED_TOLERANCE_KMH
from ....telemetry.car_alerts import pit_limiter_on
from ....telemetry.constants import GRAVITY
from ...i18n import tr
from ...theme import (
    LAMP_ORANGE,
    OVERLAY_BAD,
    OVERLAY_BLUE_FLAG,
    OVERLAY_BORDER,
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
    CAPTION_PT,
    NOTE_PT,
    PAD,
    _LiveModuleWindow,
    fit_width,
)
from ._glide import Glide
from ._lamp import _FlashingWindow, paint_glow, paint_lamp
from ._round import _GlassWindow

_CENTRE = int(Qt.AlignmentFlag.AlignCenter)
_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_RIGHT_BOTTOM = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

# ---------------------------------------------------------------------------
# Thresholds (physical values)
# ---------------------------------------------------------------------------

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


def _faded(colour: QColor, alpha: int) -> QColor:
    out = QColor(colour)
    out.setAlpha(alpha)
    return out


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
    """Two pilot lamps, as on a control panel: blue on the left, yellow on the right.

    They stay in place, dark, and light up while their flag is out.
    """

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

    def _build_view(self) -> tuple[bool, bool]:
        """(blue, yellow). Both go out when the race data are lost."""
        snap = self._snap
        traffic = snap.get("traffic")
        lost = snap.get("insim_connected") is False or snap.get("capture_ended")
        if lost or not isinstance(traffic, Mapping):
            return False, False
        return bool(traffic.get("blue_flag")), bool(traffic.get("yellow_flag"))

    def _paint_content(self, p: QPainter, view: tuple[bool, bool]) -> None:
        middle = QRectF(self.rect()).center()
        for side, colour, lit in zip(
            (-1, 1), (OVERLAY_BLUE_FLAG, OVERLAY_CAUTION), view, strict=True
        ):
            at = middle + QPointF(side * self._px(45.0), 0.0)
            if lit:
                paint_glow(p, at, self._px(28.0), colour)
            paint_lamp(p, at, self._px(28.0), colour, lit)


class PitLimiterWindow(_FlashingWindow):
    """A pilot lamp for the limiter, with the limit and the speed against it.

    The lamp is lit when OutGauge confirms that the limiter is on, and
    flashes until the car is down to the limit. The difference is also
    shown in the pit lane with the limiter off (InSim says where the car
    is). The limit is 80 km/h until the user sets that of the session.
    """

    MODULE_ID = "pit_limiter"
    DEFAULT_LIMIT_KMH = PIT_LIMIT_KMH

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

    def set_limit_kmh(self, value: float) -> None:
        self._limit_kmh = max(20.0, min(200.0, float(value)))
        self._settings().setValue(
            "overlay/pit_limiter/limit_kmh",
            self._limit_kmh,
        )
        self._invalidate()

    def _limiter_on(self) -> bool:
        """Only trust lamps matched to the observed car.

        The preview and older snapshots only have the standalone lamp.
        """
        if "view_show_lights" not in self._snap:
            return bool(self._snap.get("view_pit_limiter"))
        return pit_limiter_on(self._snap["view_show_lights"]) is True

    def _over_limit(self) -> float | None:
        """How far the car is over the limit, in km/h; ``None`` without a speed."""
        speed = self._snap.get("view_speed_kmh")
        if not isinstance(speed, int | float) or isinstance(speed, bool):
            return None
        return float(speed) - self._limit_kmh

    def _flashing(self) -> bool:
        over = self._over_limit()
        return over is not None and over > PIT_SPEED_TOLERANCE_KMH and self._limiter_on()

    def _build_view(self) -> tuple[bool, bool, str, str, str, int | None]:
        """(limiter on, lamp lit, limit, speed / limit, delta, delta level).

        The delta level is -1 below the limit, 0 on it and +1 above it
        (``None`` without a speed).
        """
        active, flash = self._limiter_on(), self._flash_lit()
        lit = flash if self._flashing() else active
        limit_txt = format_speed_kmh(self._limit_kmh)
        own = snapshot_observed_row(self._snap)
        in_pit_lane = bool(own.get("in_pit")) if own is not None else False
        if not (active or in_pit_lane):
            return (False, False, limit_txt, "", NO_VALUE, None)
        speed_txt = f"{format_speed_kmh(self._snap.get('view_speed_kmh'))} / {limit_txt}"
        over = self._over_limit()
        if over is None:
            return (active, lit, limit_txt, speed_txt, NO_VALUE, None)
        level = (over > PIT_SPEED_TOLERANCE_KMH) - (over <= -PIT_SPEED_TOLERANCE_KMH)
        return (active, lit, limit_txt, speed_txt, format_speed_delta_kmh(over, 1), level)

    def _paint_content(
        self, p: QPainter, view: tuple[bool, bool, str, str, str, int | None]
    ) -> None:
        active, lit, limit_txt, speed_txt, delta_txt, level = view
        at = QPointF(self._px(44.0), self.height() / 2.0)
        if lit:
            paint_glow(p, at, self._px(28.0), LAMP_ORANGE)
        paint_lamp(p, at, self._px(28.0), LAMP_ORANGE, lit)

        # ----- Beside it: its name, and the speed against the limit --------
        left = self._px(80.0)
        width = self.width() - left - self._px(PAD)

        def row(top: float, height: float) -> QRectF:
            middle = self.height() / 2.0
            return QRectF(left, middle + self._px(top), width, self._px(height))

        label = tr("PIT LIMITER") if active else tr("PIT LIMITER OFF")
        name = row(-38, 20) if speed_txt else row(-25, 22)
        self._draw_text(
            p,
            name,
            _CENTRE,
            label,
            fit_width(self._font(NOTE_PT + 1), label, width),
            OVERLAY_TEXT if active else OVERLAY_CAPTION,
        )
        if not speed_txt:
            limit = row(1, 24)
            label = tr("LIMIT {speed}").format(speed="").strip()
            centre = limit.center().x() - self._px(12)
            self._draw_text(
                p,
                QRectF(limit.left(), limit.top(), centre - limit.left(), limit.height()),
                _RIGHT,
                label,
                self._font(NOTE_PT),
                OVERLAY_CAPTION,
            )
            self._draw_value(
                p,
                QRectF(centre, limit.top(), self._px(90), limit.height()),
                limit_txt,
                unit="km/h",
                template="88",
                colour=OVERLAY_CAPTION,
                base_pt=NOTE_PT + 4,
                unit_pt=CAPTION_PT,
            )
            return
        colour = (
            OVERLAY_TEXT
            if level is None
            else (OVERLAY_CAUTION, OVERLAY_BAD, OVERLAY_GOOD)[level]  # on it, over it, under it
        )
        self._draw_value(
            p,
            row(-18, 34),
            delta_txt,
            unit="km/h",
            template="+88.8",
            colour=colour,
            base_pt=22.0,
            unit_pt=NOTE_PT - 1.0,
        )
        self._draw_text(p, row(17, 20), _CENTRE, speed_txt, self._font(NOTE_PT), OVERLAY_CAPTION)


class GMeterWindow(_GlassWindow):
    """The acceleration as a dot, in the instrument of the radar and the line.

    The dot goes the way the tyres push the car: up while it speeds up, down
    under braking, and to the side it turns to. The rings are half a g apart,
    or a whole one on a long scale. The figure is the size of the load, and it
    still grows past the last ring.
    """

    MODULE_ID = "gmeter"
    TITLE = "LFS Live - g-meter"
    #: Nothing here belongs to one side: the glass takes the room of the lamps.
    GLASS = 90.0

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
        full_scale_g: float = 2.0,
    ) -> None:
        super().__init__(source, opacity=opacity)
        self._full_scale_g = max(0.5, float(full_scale_g))
        # The tyres shake more than an eye can follow.
        self._dot = Glide(0.1), Glide(0.1)

    def set_full_scale_g(self, g: float) -> None:
        self._full_scale_g = max(0.5, float(g))
        self._invalidate()

    def _look(self) -> tuple[Any, ...]:
        return (self._full_scale_g,)

    def _reach(self) -> float:
        """Where the end of the scale is, a little inside the edge."""
        return self._px(self.GLASS - 4.0)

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
        mag = math.hypot(float(ax), float(ay)) / GRAVITY
        if mag < G_MILD:
            level = _LEVEL_MILD
        elif mag < G_HARD:
            level = _LEVEL_FIRM
        else:
            level = _LEVEL_HARD
        full = GRAVITY * self._full_scale_g
        x, y = (float(self._live(f"view_accel_{way}_ms2")) / full for way in ("lat", "lon"))
        return (*self._kept(*clip_to_circle(x, y, 1.0)), format_g(mag), level)

    def _kept(self, x: float, y: float) -> tuple[float, float]:
        """The place of the dot, to half a pixel of the dial as it is now."""
        step = self._pixel_step(1.0)
        return round(round(x / step) * step, 4), round(round(y / step) * step, 4)

    def _moving(self) -> bool:
        return self._build_view() is not None

    def _in_motion(
        self, view: tuple[float, float, str, int] | None
    ) -> tuple[float, float, str, int] | None:
        if view is None:
            return None
        now = self._source.moment
        x, y, figure, level = view
        across, up = self._dot
        return (*self._kept(across.to(x, now), up.to(y, now)), figure, level)

    # ----- Painting -------------------------------------------------------

    def _figure_rect(self) -> QRectF:
        """At the top of the glass: no car speeds up as hard as it brakes and turns."""
        middle, px = self._middle(), self._px
        return QRectF(middle.x() - px(36), middle.y() - px(82), px(72), px(27))

    def _labels(self) -> list[tuple[QRectF, str, QFont]]:
        """The whole rings and the end of the scale, along the line to the right."""
        centre, gap = self._middle(), self._px(4)
        per_g = self._reach() / self._full_scale_g
        labels = []
        for n in range(1, math.ceil(self._full_scale_g - 1e-6) + 1):
            g = min(n, self._full_scale_g)
            label = f"{g:g} g"
            font = self._caption_font()
            font.setPointSizeF(max(6.0, font.pointSizeF()))
            if g == n:
                font = fit_width(font, label, per_g - gap)
            metrics = QFontMetricsF(font)
            width, height = metrics.horizontalAdvance(label), metrics.height()
            # A fractional limit can be very close to the last whole ring.
            # Move it across the axis only when the two would collide.
            below = g < n and width + gap > (g - (n - 1)) * per_g
            x = centre.x() + g * per_g - width - self._px(3)
            y = centre.y() + (gap if below else -gap - height)
            labels.append((QRectF(x, y, width, height), label, font))
        return labels

    def _paint_guides(self, p: QPainter) -> None:
        """The rings and their figures, cut out of the lines they are written on."""
        p.save()
        self._to_design(p)
        faint = QColor(OVERLAY_LINE)
        faint.setAlphaF(0.75)
        p.setBrush(Qt.BrushStyle.NoBrush)
        per_g = (self.GLASS - 4.0) / self._full_scale_g
        crowded = self._full_scale_g > 3.0
        for halves in range(1 + crowded, math.ceil(2 * (self._full_scale_g - 1e-6)), 1 + crowded):
            whole = halves % 2 == 0
            p.setPen(QPen(OVERLAY_BORDER, 1.2) if whole else QPen(faint, 1.0, Qt.PenStyle.DashLine))
            p.drawEllipse(QPointF(), per_g * halves / 2.0, per_g * halves / 2.0)
        self._paint_cross(p)
        p.restore()
        labels = self._labels()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        for box in (self._figure_rect(), *(box for box, _label, _font in labels)):
            p.fillRect(box, OVERLAY_INK)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        for box, label, font in labels:
            self._draw_text(p, box, _RIGHT_BOTTOM, label, font, OVERLAY_CAPTION)
        self._paint_rim(p)

    def _paint_content(self, p: QPainter, view: tuple[float, float, str, int] | None) -> None:
        centre, px = self._middle(), self._px
        self._paint_ground(p)
        x, y, readout, level = view or (0.0, 0.0, NO_VALUE, _LEVEL_MILD)
        colour = (OVERLAY_GOOD, OVERLAY_CAUTION, OVERLAY_PAST)[level]
        point = centre + QPointF(x, -y) * self._reach()
        if view is not None:
            # Keep the direction visible when the dot reaches the rim.
            ray = QColor(colour)
            ray.setAlphaF(0.65)
            p.setPen(QPen(ray, max(1.0, px(2))))
            p.drawLine(centre, point)
        self._draw_still(p, self._paint_guides)
        self._draw_value(
            p,
            self._figure_rect(),
            readout,
            unit="g",
            template="8.8",
            colour=OVERLAY_TEXT,
            base_pt=17.0,
            unit_pt=CAPTION_PT + 1,
        )
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_CAPTION)
        p.drawEllipse(centre, px(2), px(2))
        if view is not None:
            p.setBrush(colour)
            p.setPen(QPen(OVERLAY_INK, max(1.0, px(1.5))))
            p.drawEllipse(point, px(7.5), px(7.5))
