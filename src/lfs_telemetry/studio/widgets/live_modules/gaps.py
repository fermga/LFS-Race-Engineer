"""Gap to the car ahead / behind (seconds, metres and its position)."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen, QPolygonF

from ...i18n import tr, tr_noop
from ...theme import (
    OVERLAY_ABSENT,
    OVERLAY_BORDER,
    OVERLAY_CAPTION,
    OVERLAY_INK,
    OVERLAY_LINE,
    OVERLAY_TEXT,
)
from .._format import format_gap_meters, format_gap_seconds, format_position
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, NOTE_PT, PAD, VALUE_PT, _LiveModuleWindow

_POSITION_SEPARATOR = "  "


class _GapWindow(_LiveModuleWindow):
    """The rival's place in the standings above the time and distance gaps."""

    DIRECTION = "ahead"
    LABEL = tr_noop("AHEAD")

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        super().__init__(
            source,
            size=(190, 84),
            title=f"LFS Live - gap {self.DIRECTION}",
            opacity=opacity,
        )

    def _build_view(self) -> tuple[str, str, str, bool]:
        """(header, seconds, distance, whether the time gap is available)."""
        traffic = self._snap.get("traffic") or {}
        gap_s = traffic.get(f"{self.DIRECTION}_gap_s")
        rival = format_position(traffic.get(f"{self.DIRECTION}_pos"), fallback="")
        return (
            f"{tr(self.LABEL)}{_POSITION_SEPARATOR}{rival}" if rival else tr(self.LABEL),
            format_gap_seconds(gap_s),
            format_gap_meters(traffic.get(f"{self.DIRECTION}_gap_m"), fallback=""),
            gap_s is not None,
        )

    def _paint_header(self, p: QPainter, row: QRectF, head: str, has_gap: bool) -> None:
        label, _, position = head.partition(_POSITION_SEPARATOR)
        px = self._px

        # A fixed direction marker, like the radar's rim arrows. Neither
        # direction implies a gain, a loss or a proximity warning.
        x, y = row.left() + px(7), row.center().y()
        tip = px(-6 if self.DIRECTION == "ahead" else 6)
        p.setPen(QPen(OVERLAY_INK, max(1.0, px(1))) if self._edged() else Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_TEXT if has_gap or position else OVERLAY_ABSENT)
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(x, y + tip),
                    QPointF(x - px(7), y - tip * 0.65),
                    QPointF(x + px(7), y - tip * 0.65),
                ]
            )
        )
        self._draw_text(
            p,
            row.adjusted(px(21), 0, 0, 0),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            label,
            self._font(NOTE_PT),
            OVERLAY_CAPTION,
        )
        if position:
            badge = QRectF(row.right() - px(38), row.top(), px(38), row.height())
            p.setPen(QPen(OVERLAY_BORDER, max(0.8, px(1))))
            p.setBrush(self._inset())
            p.drawRoundedRect(badge, px(4), px(4))
            self._draw_text(
                p,
                badge,
                int(Qt.AlignmentFlag.AlignCenter),
                position,
                self._font(NOTE_PT),
                OVERLAY_TEXT,
            )

    def _paint_content(self, p: QPainter, view: tuple[str, str, str, bool]) -> None:
        head, seconds, metres, has_time = view
        px = self._px
        pad = px(PAD)
        row = QRectF(pad, px(5), self.width() - 2 * pad, px(20))
        self._paint_header(p, row, head, has_time or bool(metres))

        # A stopped car can have a distance without a time gap.
        area = QRectF(0, row.bottom(), self.width(), self.height() - row.bottom() - px(5))
        if metres:
            split = area.width() * 0.55
            p.setPen(QPen(OVERLAY_LINE, max(0.8, px(1))))
            p.drawLine(QPointF(split, area.top() + px(10)), QPointF(split, area.bottom() - px(10)))
            distance, unit = metres.split()
            self._draw_value(
                p,
                area.adjusted(split, 0, 0, 0),
                distance,
                unit=unit,
                template="8.8" if unit == "km" else "888",
                colour=OVERLAY_TEXT,
                base_pt=16 * min(1.0, 4 / len(distance)),
            )
            area.setRight(split)
        self._draw_value(
            p,
            area,
            seconds,
            unit="s",
            template="8.8",
            colour=OVERLAY_TEXT,
            # At walking speed the estimate can grow to four or five digits.
            base_pt=VALUE_PT * min(1.0, 3 / len(seconds)),
            unit_pt=NOTE_PT + 2,
            clock=True,
        )


class GapAheadWindow(_GapWindow):
    MODULE_ID = "gap_ahead"
    DIRECTION = "ahead"
    LABEL = tr_noop("AHEAD")


class GapBehindWindow(_GapWindow):
    MODULE_ID = "gap_behind"
    DIRECTION = "behind"
    LABEL = tr_noop("BEHIND")
