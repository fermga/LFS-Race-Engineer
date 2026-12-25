"""Lap legend: which colour (and line style) is which lap.

Telemetry traces use a consistent line pattern for each lap. A lane with
a single channel also uses the lap's colour. In shared lanes, colours
identify channels. The first lap is the reference for the deltas.
"""

from __future__ import annotations

import html
from collections import Counter
from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QWidget

from ...telemetry import LapTelemetry
from .. import theme
from ..i18n import tr

# Text samples of the pen styles the chart cycles through for each lap:
# solid, dashed, dotted, dash-dot. Dashes and the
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


def lap_display_names(laps: Sequence[LapTelemetry]) -> list[str]:
    """Disambiguate repeated file names without exposing full local paths."""
    names = [lap_display_name(lap, index) for index, lap in enumerate(laps)]
    counts = Counter(names)
    for index, lap in enumerate(laps):
        path = lap.source_path
        if counts[names[index]] > 1 and path is not None and path.parent.name:
            names[index] = f"{path.parent.name}/{names[index]}"
    counts = Counter(names)
    return [
        f"{name} · {index + 1}" if counts[name] > 1 else name for index, name in enumerate(names)
    ]


class LapLegend(QLabel):
    """One wrapping line of ``● ─── name`` entries, the first tagged as reference."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        theme.set_style(self, "color: @ink;")
        theme.on_skin_change(self._render)
        self.setToolTip(
            tr(
                "Lap colours apply to lanes with a single channel. Lanes shared by "
                "several channels use one colour per channel and the line style "
                "shown here for each lap."
            )
        )
        self._names: list[str] = []
        self._reference: str | None = None
        self._compact = False
        self._focus: int | None = None
        self._styles = True

    def set_laps(
        self,
        laps: Sequence[LapTelemetry],
        *,
        focus: int | None = None,
        compact: bool = False,
        styles: bool = True,
    ) -> None:
        names = lap_display_names(laps)
        # The first lap is the reference once there is something to
        # compare it with.
        self._reference = names[0] if len(names) > 1 else None
        self._names = names
        if compact:
            self.setToolTip("\n".join(f"L{i} · {name}" for i, name in enumerate(names, 1)))
        self._compact, self._focus, self._styles = compact, focus, styles
        self._render()

    def _render(self) -> None:
        names = self._names
        compact, focus, styles = self._compact, self._focus, self._styles
        entries = []
        for index, name in enumerate(names):
            if compact or (focus is not None and len(names) > 3):
                # Large stints must leave the page enough room for the plots.
                if len(names) > 8 and index not in (0, focus):
                    continue
                name = f"L{index + 1}"
            style = _STYLE_SAMPLES[index % len(_STYLE_SAMPLES)] if styles else _STYLE_SAMPLES[0]
            entry = (
                f'<span style="color: {theme.trace_color(index)}; font-family: Segoe UI Symbol;">●&nbsp;{style}</span>'
                f"&nbsp;{html.escape(name)}"
            )
            if index == 0 and self._reference is not None:
                entry += f'<span style="color: {theme.current_skin().soft};">{html.escape(tr(" (ref)"))}</span>'
            entries.append(entry)
        if len(entries) < len(names):
            entries.append(f"+{len(names) - len(entries)}")
        self.setText(" &nbsp;&nbsp; ".join(entries))

    def lap_names(self) -> list[str]:
        """The names shown, in lap order."""
        return list(self._names)

    def reference_name(self) -> str | None:
        """The lap marked as reference, if more than one lap is loaded."""
        return self._reference


__all__ = ["LapLegend", "lap_display_name", "lap_display_names"]
