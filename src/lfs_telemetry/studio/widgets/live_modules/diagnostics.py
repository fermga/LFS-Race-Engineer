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

from ....lfs_paths import settings_float
from ....telemetry.constants import GRAVITY
from ...i18n import tr
from ...theme import (
    OVERLAY_ABSENT,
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
from .._format import NO_VALUE, format_g, format_speed_delta_kmh, format_speed_kmh, with_unit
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
    """Blue flag and yellow flag: each has its place, its colour and its word."""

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
        """(blue flag, yellow flag)."""
        traffic = self._snap.get("traffic") or {}
        return (bool(traffic.get("blue_flag")), bool(traffic.get("yellow_flag")))

    def _paint_content(self, p: QPainter, view: tuple[bool, bool]) -> None:
        blue, yellow = view
        m = self._px(8.0)
        half_w = (self.width() - 3.0 * m) / 2.0
        radius = self._px(6.0)
        for column, (shown, fill, ink, word) in enumerate(
            (
                (blue, OVERLAY_BLUE_FLAG, OVERLAY_TEXT, tr("BLUE")),
                (yellow, OVERLAY_CAUTION, OVERLAY_INK, tr("YELLOW")),
            )
        ):
            rect = QRectF(m + column * (half_w + m), m, half_w, self.height() - 2.0 * m)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fill if shown else self._inset())
            p.drawRoundedRect(rect, radius, radius)
            if shown:
                p.setFont(self._font(9.5, QFont.Weight.Bold))
                p.setPen(QPen(ink))
                p.drawText(rect, _CENTRE, word)
            else:
                # The flag that is not out keeps its name, quietly: the
                # place of each flag is learnt before it is needed.
                self._draw_text(
                    p,
                    rect,
                    _CENTRE,
                    word,
                    self._font(CAPTION_PT, QFont.Weight.DemiBold),
                    OVERLAY_ABSENT,
                )


class PitLimiterWindow(_LiveModuleWindow):
    """Flashing band + speed-vs-limit delta while the pit limiter is on.

    Reads ``view_pit_limiter`` (OutGauge ``show_lights & DL_PITSPEED``),
    ``view_speed_kmh`` and, from the observed car's own row of the
    standings, whether it is in the pit lane. The pit-lane speed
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
        # Clock of the flashing band (tests replace it).
        self._clock = time.monotonic

    def set_limit_kmh(self, value: float) -> None:
        self._limit_kmh = max(20.0, min(200.0, float(value)))
        self._settings().setValue(
            "overlay/pit_limiter/limit_kmh",
            self._limit_kmh,
        )
        self._invalidate()

    def _build_view(self) -> tuple[bool, int, str, str, str, int | None]:
        """(limiter on, blink phase, limit, speed / limit, delta, delta level).

        The delta level is -1 below the limit, 0 on it and +1 above it
        (``None`` without a speed).

        The speed against the limit only means something in the pit lane:
        with the limiter off and the car out on the track (or with no
        word from the game on where it is) the window says that the
        limiter is off and what the limit is, and nothing else. It used
        to show ``+102.6`` in red all the way down the straight.
        """
        active = bool(self._snap.get("view_pit_limiter"))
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
        band = QRectF(m, m, self.width() - 2.0 * m, self._px(34.0))
        p.setPen(Qt.PenStyle.NoPen)
        if active:
            base = QColor(OVERLAY_BAD if level == 1 else OVERLAY_CAUTION)
            p.setBrush(base if phase else base.darker(175))
            p.drawRoundedRect(band, radius, radius)
            p.setPen(QPen(OVERLAY_INK))
            p.setFont(self._font(11.5, QFont.Weight.Black))
            p.drawText(band, _CENTRE, tr("PIT LIMITER"))
        else:
            p.setBrush(self._inset())
            p.drawRoundedRect(band, radius, radius)
            self._draw_text(
                p,
                band,
                _CENTRE,
                tr("PIT LIMITER OFF"),
                self._font(NOTE_PT, QFont.Weight.DemiBold),
                OVERLAY_CAPTION,
            )

        # ----- Under the band: the speed against the limit ----------------
        pad = self._px(PAD)
        row = QRectF(pad, band.bottom(), self.width() - 2.0 * pad, self.height() - band.bottom())
        if not speed_txt:
            self._draw_text(
                p,
                row,
                _CENTRE,
                tr("LIMIT {speed}").format(speed=with_unit(limit_txt, "km/h")),
                self._font(NOTE_PT, QFont.Weight.DemiBold),
                OVERLAY_CAPTION,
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
        self._draw_value(
            p,
            QRectF(row.left(), row.top(), row.width() * 0.62, row.height()),
            delta_txt,
            unit="km/h",
            template="+88.8",
            colour=colour,
            base_pt=BAR_VALUE_PT,
            unit_pt=NOTE_PT - 1.0,
        )
        self._draw_text(
            p,
            row,
            _RIGHT,
            speed_txt,
            self._font(NOTE_PT + 1.0, QFont.Weight.DemiBold),
            OVERLAY_CAPTION,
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
            format_g(mag),
            level,
        )

    def _paint_content(self, p: QPainter, view: tuple[float, float, str, int] | None) -> None:
        m = self._px(8.0)
        side = min(self.width(), self.height()) - 2.0 * m
        rect = QRectF((self.width() - side) / 2.0, (self.height() - side) / 2.0, side, side)
        centre = rect.center()
        cx, cy = centre.x(), centre.y()
        radius = side / 2.0 - self._px(4.0)
        p.setPen(QPen(OVERLAY_LINE, 1))
        p.setBrush(self._inset())
        p.drawEllipse(rect)
        # A ring every half g: the whole ones solid and named, and the
        # full scale named at the rim.
        mark_font = self._font(CAPTION_PT - 1.5, QFont.Weight.DemiBold)
        faint = QColor(OVERLAY_LINE)
        faint.setAlphaF(0.6)
        p.setBrush(Qt.BrushStyle.NoBrush)
        halves = 1
        while halves * 0.5 < self._full_scale_g - 1e-6:
            ring_g = halves * 0.5
            r = radius * (ring_g / self._full_scale_g)
            whole = halves % 2 == 0
            p.setPen(
                QPen(
                    OVERLAY_LINE if whole else faint,
                    1,
                    Qt.PenStyle.SolidLine if whole else Qt.PenStyle.DashLine,
                )
            )
            p.drawEllipse(centre, r, r)
            if whole:
                self._paint_ring_name(p, cx + r, cy, f"{ring_g:g} g", mark_font)
            halves += 1
        self._paint_ring_name(p, cx + radius, cy, f"{self._full_scale_g:g} g", mark_font)
        p.setPen(QPen(faint, 1))
        p.drawLine(QPointF(cx - radius, cy), QPointF(cx + radius, cy))
        p.drawLine(QPointF(cx, cy - radius), QPointF(cx, cy + radius))
        # In the corners the dial leaves free: what it is, and the load now.
        corners = self._caption_rect()
        self._draw_text(p, corners, _LEFT, "G", self._caption_font(), OVERLAY_CAPTION)
        if view is None:
            return
        x, y, readout, level = view
        self._draw_text(
            p,
            corners,
            _RIGHT,
            with_unit(readout, "g"),
            self._font(NOTE_PT + 1.0, QFont.Weight.Bold),
            OVERLAY_TEXT,
        )
        if level == _LEVEL_MILD:
            col = OVERLAY_GOOD
        elif level == _LEVEL_FIRM:
            col = OVERLAY_CAUTION
        else:
            col = OVERLAY_PAST
        dot = self._px(5.5)
        p.setBrush(col)
        p.setPen(QPen(OVERLAY_INK, 1))
        p.drawEllipse(QPointF(cx + x * radius, cy - y * radius), dot, dot)

    def _paint_ring_name(self, p: QPainter, x: float, y: float, name: str, font: QFont) -> None:
        """*name* just inside a ring, over the right arm of the cross."""
        width, height = self._px(40.0), self._px(13.0)
        self._draw_text(
            p,
            QRectF(x - width - self._px(2.0), y - height - 1.0, width, height),
            _RIGHT_BOTTOM,
            name,
            font,
            OVERLAY_CAPTION,
        )
