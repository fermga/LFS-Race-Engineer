"""Gap to the car ahead / behind (seconds, metres and its position)."""

from __future__ import annotations

from PySide6.QtGui import QPainter

from ...i18n import tr, tr_noop
from ...theme import OVERLAY_TEXT
from .._format import format_gap_meters, format_gap_seconds, format_position
from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)


class _GapWindow(_LiveModuleWindow):
    """The gap in seconds, big; whose car it is and the metres, small above it."""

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
            size=(190, 84),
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
            format_gap_meters(traffic.get(f"{self.DIRECTION}_gap_m"), fallback=""),
            gap_s is not None,
        )

    def _paint_content(self, p: QPainter, view: tuple[str, str, str, bool]) -> None:
        head, seconds, metres, _has_car = view
        self._paint_value_card(
            p,
            caption=head,
            value=seconds,
            unit="s",
            template="88.8",
            colour=OVERLAY_TEXT,
            note=metres,
        )


class GapAheadWindow(_GapWindow):
    MODULE_ID = "gap_ahead"
    DIRECTION = "ahead"
    LABEL = tr_noop("AHEAD")


class GapBehindWindow(_GapWindow):
    MODULE_ID = "gap_behind"
    DIRECTION = "behind"
    LABEL = tr_noop("BEHIND")
