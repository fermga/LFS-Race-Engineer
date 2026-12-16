"""Gap to the car ahead / behind (seconds, metres and its position)."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
)

from ...i18n import tr, tr_noop
from .._format import NO_VALUE, format_gap_meters, format_gap_seconds, format_position
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)


class _GapWindow(_LiveModuleWindow):
    DIRECTION = "ahead"
    LABEL = tr_noop("AHEAD")

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(200, 90),
            title=f"LFS Live - gap {self.DIRECTION}",
            opacity=opacity,
        )

    def _build_view(self) -> tuple[str, str, str, bool]:
        """(header, gap in seconds, gap in metres, is there a car)."""
        traffic = self._snap.get("traffic") or {}
        gap_s = traffic.get(f"{self.DIRECTION}_gap_s")
        rival = format_position(traffic.get(f"{self.DIRECTION}_pos"), fallback="")
        return (
            f"{tr(self.LABEL)}  {rival}" if rival else tr(self.LABEL),
            format_gap_seconds(gap_s),
            format_gap_meters(traffic.get(f"{self.DIRECTION}_gap_m"), fallback=NO_VALUE),
            gap_s is not None,
        )

    def _paint_content(self, p: QPainter, view: tuple[str, str, str, bool]) -> None:
        head, seconds, metres, has_car = view
        p.setPen(QPen(QColor(150, 150, 160)))
        p.setFont(self._font(11, QFont.Weight.Normal))
        p.drawText(
            QRectF(8, 4, self.width() - 16, self.height() * 0.28),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            head,
        )
        p.setPen(QPen(QColor(235, 235, 245) if has_car else QColor(180, 180, 190)))
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(22),
                QFont.Weight.Bold,
            )
        )
        p.drawText(
            QRectF(8, self.height() * 0.25, self.width() - 16, self.height() * 0.45),
            int(Qt.AlignmentFlag.AlignCenter),
            seconds,
        )
        p.setPen(QPen(QColor(180, 180, 190)))
        p.setFont(QFont("Consolas", self._scale_pt(10)))
        p.drawText(
            QRectF(8, self.height() * 0.70, self.width() - 16, self.height() * 0.30),
            int(Qt.AlignmentFlag.AlignCenter),
            metres,
        )


class GapAheadWindow(_GapWindow):
    MODULE_ID = "gap_ahead"
    DIRECTION = "ahead"
    LABEL = tr_noop("AHEAD")


class GapBehindWindow(_GapWindow):
    MODULE_ID = "gap_behind"
    DIRECTION = "behind"
    LABEL = tr_noop("BEHIND")
