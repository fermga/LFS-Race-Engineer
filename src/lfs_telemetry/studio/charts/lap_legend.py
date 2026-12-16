"""Lap legend: which colour (and line style) is which lap.

The Studio encodes the lap two ways. A lane with a single channel draws
one trace per lap in the lap's colour; a lane shared by several channels
gives each channel a colour and tells the laps apart by line style. The
legend shows both for every loaded lap and marks the first one as the
reference lap (the one deltas are measured against).
"""

from __future__ import annotations

import html
from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QWidget

from ...telemetry import LapTelemetry
from ..i18n import tr
from ..theme import MUTED_COLOR, TEXT_COLOR, trace_color

# Text samples of the pen styles the chart cycles through for the laps
# of a shared lane: solid, dashed, dotted, dash-dot. Dashes and the
# middle dot are in every text font, which box-drawing characters are
# not; the spaces are no-break ones so a sample never wraps.
_STYLE_SAMPLES: tuple[str, ...] = (
    "\u2014\u2014",
    "\u2013\u00a0\u2013\u00a0\u2013",
    "\u00b7\u00a0\u00b7\u00a0\u00b7",
    "\u2013\u00a0\u00b7\u00a0\u2013",
)


def lap_display_name(lap: LapTelemetry, index: int) -> str:
    """Name of a lap for legends and exports: its file stem, or ``lapN``."""
    path = lap.source_path
    return path.stem if path is not None else f"lap{index + 1}"


class LapLegend(QLabel):
    """One wrapping line of ``● ─── name`` entries, the first tagged as reference."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setStyleSheet(f"color: {TEXT_COLOR};")
        self.setToolTip(
            tr(
                "Lap colours apply to lanes with a single channel. Lanes shared by "
                "several channels use one colour per channel and the line style "
                "shown here for each lap."
            )
        )
        self._names: list[str] = []
        self._reference: str | None = None

    def set_laps(self, laps: Sequence[LapTelemetry]) -> None:
        names = [lap_display_name(lap, index) for index, lap in enumerate(laps)]
        # The first lap is the reference once there is something to
        # compare it with.
        self._reference = names[0] if len(names) > 1 else None
        self._names = names
        entries = []
        for index, name in enumerate(names):
            style = _STYLE_SAMPLES[index % len(_STYLE_SAMPLES)]
            entry = (
                f'<span style="color: {trace_color(index)};">●&nbsp;{style}</span>'
                f"&nbsp;{html.escape(name)}"
            )
            if index == 0 and self._reference is not None:
                entry += f'<span style="color: {MUTED_COLOR};">{html.escape(tr(" (ref)"))}</span>'
            entries.append(entry)
        self.setText(" &nbsp;&nbsp; ".join(entries))

    def lap_names(self) -> list[str]:
        """The names shown, in lap order."""
        return list(self._names)

    def reference_name(self) -> str | None:
        """The lap marked as reference, if more than one lap is loaded."""
        return self._reference


__all__ = ["LapLegend", "lap_display_name"]
