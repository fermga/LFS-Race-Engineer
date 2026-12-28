"""Drivetrain overlay modules: gear and shift lights."""

from __future__ import annotations

from bisect import bisect_right

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter

from ....signs import (
    END_LAMPS,
    LAMPS_PER_COLOUR,
    REV_LIMIT_RPM,
    RPM_RED_FROM,
    SHIFT_LIGHT_STEPS,
)
from ....telemetry.car_alerts import shift_lamp_on
from ...i18n import tr
from ...theme import (
    LAMP_ORANGE,
    OVERLAY_ABSENT,
    OVERLAY_CAUTION,
    OVERLAY_DRIVER,
    OVERLAY_TEXT,
    SHIFT_LIGHTS,
)
from .._format import NO_VALUE, format_gear, format_rpm
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, NOTE_PT, VALUE_PT, _LiveModuleWindow, fit_width
from ._lamp import _FlashingWindow, paint_row

#: The lowest rev limit that can be set.
MIN_REV_LIMIT_RPM = 2000.0


class GearWindow(_LiveModuleWindow):
    """Big gear digit (no label)."""

    MODULE_ID = "gear"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        super().__init__(
            source,
            size=(110, 130),
            title="LFS Live - gear",
            opacity=opacity,
        )

    def _build_view(self) -> str:
        return format_gear(self._live("view_gear"))

    def _moving(self) -> bool:
        return self._snap.get("view_gear") is not None  # a change is seen at once

    def _paint_content(self, p: QPainter, view: str) -> None:
        absent = view == NO_VALUE
        font = self._font(46.0 if absent else 72.0)
        colour = OVERLAY_ABSENT if absent else OVERLAY_TEXT
        if view == "N":
            colour = OVERLAY_DRIVER
        elif view == "R":
            colour = OVERLAY_CAUTION
        self._draw_text(
            p,
            QRectF(self.rect()).translated(0, self._px(4.0)),
            int(Qt.AlignmentFlag.AlignCenter),
            view,
            fit_width(font, view, self.width() - self._px(12.0)),
            colour,
        )


class RpmWindow(_FlashingWindow):
    """The revs as the shift lights on the wheel of a single-seater, and as a number.

    Fifteen lamps in a row light up one by one as the revs rise: five
    green, five red and five blue. Two orange ones at the end are the red
    of the rev counter: they flash when it is time to change up. At the
    limit the fifteen turn blue. The number of lamps says the same as
    their colour.

    The limit is set by hand, because LFS does not tell it. LFS does light
    the shift lamp of the car: when it does and not one lamp of the row is
    lit, the limit is too high for that car, and the row says so until the
    limit is changed.
    """

    MODULE_ID = "rpm"

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
        rev_limit: float = REV_LIMIT_RPM,
    ) -> None:
        super().__init__(
            source,
            size=(260, 84),
            title="LFS Live - rpm",
            opacity=opacity,
        )
        self._rev_limit = max(MIN_REV_LIMIT_RPM, float(rev_limit))
        # The car that LFS lit its shift lamp for while the whole row was dark.
        self._too_high_for: str | None = None

    def set_rev_limit(self, rpm: float) -> None:
        self._rev_limit = max(MIN_REV_LIMIT_RPM, float(rpm))
        self._too_high_for = None
        self._invalidate()

    def _limit_too_high(self) -> bool:
        """Has LFS lit the shift lamp of the driver's car with the whole row dark?

        Lamp and revs are those of the snapshot, read at the same moment: the
        revs told since may already be those of the next gear. Once seen, it
        stays so until the limit is changed. Another car is another matter,
        and so is a car that somebody else drives.
        """
        snap = self._snap
        car = snap.get("view_car_id") if snap.get("view_local_driver") is True else None
        if not isinstance(car, str):
            return False
        rpm = snap.get("view_rpm")
        if (
            shift_lamp_on(snap.get("view_show_lights"))
            and rpm is not None
            and format_rpm(rpm) != NO_VALUE
            and float(rpm) / self._rev_limit < SHIFT_LIGHT_STEPS[0]
        ):
            self._too_high_for = car
        return self._too_high_for == car

    def _share(self) -> float:
        """The revs as a share of the limit; 0 without a reading."""
        rpm = self._live("view_rpm")
        if rpm is None or format_rpm(rpm) == NO_VALUE:
            return 0.0
        return float(rpm) / self._rev_limit

    def _moving(self) -> bool:
        return self._share() > 0.0

    def _flashing(self) -> bool:
        return self._share() >= RPM_RED_FROM

    def _build_view(self) -> tuple[str, int, bool, bool]:
        """(readout, lamps lit in the row, those at the end lit, the limit is too high).

        One lamp more than the row has: the limit.
        """
        lit = bisect_right(SHIFT_LIGHT_STEPS, self._share())
        text = format_rpm(self._snap.get("view_rpm"))
        return (text, lit, self._flash_lit(), self._limit_too_high())

    def _paint_content(self, p: QPainter, view: tuple[str, int, bool, bool]) -> None:
        text, lit, end, too_high = view
        px = self._px
        strip = QRectF(px(8.0), px(9.0), self.width() - 2.0 * px(8.0), px(24.0))
        if too_high and not lit:
            # Where the lamps would be, as dark as they all are: what to do about it.
            paint_row(p, strip, self._unit(), [])
            notice = tr("Lower the rev limit in Studio")
            self._draw_text(
                p,
                strip,
                int(Qt.AlignmentFlag.AlignCenter),
                notice,
                fit_width(self._font(NOTE_PT), notice, strip.width() - px(16.0)),
                OVERLAY_CAUTION,
            )
            self._paint_figure(p, strip, text)
            return
        count = len(SHIFT_LIGHTS) * LAMPS_PER_COLOUR
        row = [
            (SHIFT_LIGHTS[-1 if lit > count else n // LAMPS_PER_COLOUR], n < lit)
            for n in range(count)
        ]
        row += [(LAMP_ORANGE, end)] * END_LAMPS
        gap = px(5.0)  # before the lamps at the end
        pitch = (strip.width() - px(6.0) - gap) / len(row)
        first = strip.left() + px(3.0) + pitch / 2.0
        paint_row(
            p,
            strip,
            self._unit(),
            [
                (first + pitch * n + (gap if n >= count else 0.0), colour, float(on))
                for n, (colour, on) in enumerate(row)
            ],
        )
        self._paint_figure(p, strip, text)

    def _paint_figure(self, p: QPainter, strip: QRectF, text: str) -> None:
        """The revs in figures, under the row."""
        self._draw_value(
            p,
            QRectF(
                0.0,
                strip.bottom(),
                self.width(),
                self.height() - strip.bottom() - self._px(3.0),
            ),
            text,
            unit="rpm",
            template="88888",
            colour=OVERLAY_TEXT,
            base_pt=VALUE_PT,
        )
