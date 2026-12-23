"""Exports that explain themselves.

A driver or team mate reading an exported table or picture later needs
to know which laps and measurements it shows.

**A CSV** starts with lines that begin with ``#``: what the table holds,
the car and the track, every lap with its time and which one is the
reference, what the x-axis is and which stretch was exported, and one
line per column with its meaning and the column of the capture it comes
from. Then the table, in the units Studio shows (km/h, %, degrees, g,
kN), each column named by its name and its unit (``Speed [km/h]``), with
the digits the unit deserves. ``pandas.read_csv(path, comment="#")`` and
any spreadsheet read it.

**A picture** carries a heading painted above the graph: the title, the
car and the track, what the x-axis is, and the laps with their colour,
their line style and their time. The same text goes into the file as its
description, for the programs that read it.

Texts are in the language of the interface.
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PySide6.QtCore import QByteArray, QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QImageWriter, QPainter, QPixmap

from .. import __version__
from ..telemetry import LapTelemetry, channel_info
from ..telemetry.display import FLAG, display_for
from ..telemetry.export_table import delta_to_reference, resample_by_distance, shown_column
from .charts.lap_legend import lap_display_names
from .i18n import channel_text, tr
from .theme import BG_COLOR, MUTED_COLOR, TEXT_COLOR, trace_color
from .widgets._format import format_lap_time_s

APP_NAME = "LFS Race Engineer"

_STORED_RANGE = re.compile(r"\s*\(0\s*(?:\.\.|–|-)\s*1\)")
# How the units of the capture file are written out for a reader.
_STORED_UNIT_NAMES = {
    "frac": "0..1",
    "rad": "rad",
    "m/s": "m/s",
    "m/s²": "m/s²",
    "N": "N",
    "W": "W",
}


@dataclass(frozen=True, slots=True)
class Column:
    """One column of an exported table."""

    header: str
    description: str
    #: The column of the capture it comes from ("" for one made here).
    source: str = ""
    #: The unit the capture stores it in, when it differs from the header's.
    stored_unit: str = ""


@dataclass(frozen=True, slots=True)
class LapLine:
    """What an export says of one lap."""

    name: str
    reference: bool
    lap_time_s: float | None
    car: str
    track: str
    note: str = ""

    def text(self) -> str:
        parts = [self.name]
        if self.reference:
            parts.append(tr("reference lap"))
        if self.lap_time_s is not None:
            parts.append(tr("lap time {time}").format(time=format_lap_time_s(self.lap_time_s)))
        if self.note:
            parts.append(self.note)
        return " · ".join(parts)


def lap_lines(laps: Sequence[LapTelemetry]) -> list[LapLine]:
    """The laps of an export, the first one marked as reference when there are several."""
    names = lap_display_names(laps)
    lines: list[LapLine] = []
    for index, lap in enumerate(laps):
        facts = lap.facts
        notes: list[str] = []
        if facts.is_race_start:
            notes.append(tr("starts from the grid"))
        if not facts.complete:
            notes.append(tr("not a complete lap"))
        lines.append(
            LapLine(
                name=names[index],
                reference=index == 0 and len(laps) > 1,
                lap_time_s=facts.lap_time_s,
                car=str(facts.car or ""),
                track=str(facts.track or ""),
                note=", ".join(notes),
            )
        )
    return lines


def context_line(laps: Sequence[LapLine]) -> str:
    """``Car: XFG · Track: BL1`` for the laps of an export ("" when unknown)."""
    cars = sorted({lap.car for lap in laps if lap.car})
    tracks = sorted({lap.track for lap in laps if lap.track})
    parts = []
    if cars:
        parts.append(tr("Car: {car}").format(car=", ".join(cars)))
    if tracks:
        parts.append(tr("Track: {track}").format(track=", ".join(tracks)))
    return " · ".join(parts)


def axis_line(axis_kind: str, window: tuple[float, float] | None) -> str:
    """What the x-axis is and which stretch of it the export holds."""
    if axis_kind == "distance":
        what = tr("X axis: distance on the lap in metres, 0 at the finish line")
        unit = "m"
    else:
        what = tr("X axis: time in seconds from the first sample of the file")
        unit = "s"
    if window is None:
        return what + " · " + tr("whole lap")
    # Match the precision of the exported time and distance samples.
    lo, hi = (f"{value:.3f}".rstrip("0").rstrip(".") for value in window)
    return what + " · " + tr("from {lo} to {hi} {unit}").format(lo=lo, hi=hi, unit=unit)


def x_column(axis_kind: str) -> Column:
    """The column of the x-axis."""
    if axis_kind == "distance":
        return Column(
            tr("Distance [m]"),
            tr("position on the lap, metres from the finish line"),
        )
    return Column(tr("Time [s]"), tr("seconds from the first sample of the file"))


def channel_column(column: str, taken: set[str] | None = None) -> Column:
    """How a channel is named and described in an exported table."""
    text = channel_text(column)
    display = display_for(column)
    label = text.label or column
    header = f"{label} [{display.unit}]" if display.unit else label
    if taken is not None and header in taken:
        header = f"{header} ({column})"
    # The registry describes the stored channel: a range it quotes in the
    # stored unit ("(0..1)") would contradict a header in per cent.
    described = _STORED_RANGE.sub("", " ".join(text.description.split()))
    parts = [described] if described else []
    if display.kind == FLAG:
        parts.append(tr("1 = yes, 0 = no"))
    return Column(header, "; ".join(parts), column, stored_unit=_stored_unit(column, display.unit))


def _stored_unit(column: str, shown: str) -> str:
    """The unit the capture stores ``column`` in, when it is not the one shown."""
    stored = channel_info(column).units
    if not stored or stored == shown or stored in ("bool", "enum", "bits", "text"):
        return ""
    return _STORED_UNIT_NAMES.get(stored, stored)


def shown_table(stored: pd.DataFrame, keys: dict[str, Column]) -> tuple[pd.DataFrame, list[Column]]:
    """``stored`` as it is exported: display units, rounded, readable headers.

    ``keys`` names the columns that are not channels (the lap, the
    x-axis) and how to call them; every other column is a channel in its
    stored unit and comes out in the unit shown.
    """
    out: dict[str, object] = {}
    columns: list[Column] = []
    taken: set[str] = set()
    for name in stored.columns:
        key = keys.get(str(name))
        if key is not None:
            column = key
            values = stored[name].to_numpy()
            if values.dtype.kind == "f":
                values = np.round(values, 3)
        else:
            column = channel_column(str(name), taken)
            values = shown_column(str(name), stored[name].to_numpy(dtype=float))
            if display_for(str(name)).kind == FLAG:
                # Whole numbers, with room for a gap: 1, 0 or empty.
                values = pd.array(np.where(np.isfinite(values), values, np.nan), dtype="Int64")
        taken.add(column.header)
        out[column.header] = values
        columns.append(column)
    return pd.DataFrame(out), columns


def compact_table(
    laps: Sequence[LapTelemetry],
    channels: Sequence[str],
    step_m: float,
    window: tuple[float, float] | None,
) -> tuple[pd.DataFrame, list[Column]]:
    """The laps one row every ``step_m`` metres, with the time and the delta.

    Columns: the lap, the position where the step starts, the lap clock
    there, the time lost or gained to the reference lap (with two laps or
    more) and the channels, in the units shown.
    """
    names = lap_display_names(laps)
    frames: list[pd.DataFrame] = []
    for index, lap in enumerate(laps):
        part = resample_by_distance(lap, channels, step_m, window)
        if part.empty:
            continue
        if len(laps) > 1:
            delta = (
                np.zeros(len(part))
                if index == 0
                else delta_to_reference(laps[0], lap, part["distance_m"].to_numpy())
            )
            part.insert(2, "delta_s", np.nan if delta is None else delta)
        part.insert(0, "lap", names[index])
        frames.append(part)
    if not frames:
        return pd.DataFrame(), []
    stored = pd.concat(frames, ignore_index=True)
    keys = {
        "lap": lap_column(),
        "distance_m": Column(
            tr("Distance [m]"),
            tr("where the step of {step} m starts on the lap, metres from the finish line").format(
                step=f"{step_m:g}"
            ),
        ),
        "time_s": Column(
            tr("Lap clock [s]"),
            tr("seconds since the finish line when the car enters the step"),
        ),
        "delta_s": Column(
            tr("Δt vs ref [s]"),
            tr(
                "time lost (+) or gained (-) to the reference lap up to this position; "
                "where it rises the lap is losing time, where it falls it is gaining"
            ),
        ),
    }
    return shown_table(stored, keys)


def lap_column() -> Column:
    return Column(tr("lap"), tr("name of the lap, as listed above"))


def preamble(
    *,
    title: str,
    content: str,
    laps: Sequence[LapLine],
    axis: str,
    columns: Sequence[Column],
    notes: Sequence[str] = (),
    now: dt.datetime | None = None,
) -> list[str]:
    """The lines that describe an exported table, without the ``#``."""
    stamp = (now or dt.datetime.now()).strftime("%Y-%m-%d %H:%M")
    lines = [
        f"{APP_NAME} {__version__} · {tr('telemetry export')} · {stamp}",
        tr("Title: {title}").format(title=title),
        tr("Content: {content}").format(content=content),
    ]
    context = context_line(laps)
    if context:
        lines.append(context)
    if axis:
        lines.append(axis)
    lines.append(tr("Laps:"))
    lines.extend(f"  {lap.text()}" for lap in laps)
    lines.append(tr("Columns:"))
    for column in columns:
        line = (
            f"  {column.header} = {column.description}"
            if column.description
            else f"  {column.header}"
        )
        if column.source and column.stored_unit:
            line += " " + tr("(capture column: {column}, stored in {unit})").format(
                column=column.source, unit=column.stored_unit
            )
        elif column.source:
            line += " " + tr("(capture column: {column})").format(column=column.source)
        lines.append(line)
    lines.append(tr("Notes:"))
    for note in (*notes, *standing_notes(len(laps))):
        lines.append(f"  {note}")
    return lines


def standing_notes(n_laps: int) -> list[str]:
    """What holds for every export."""
    notes = [
        tr(
            "Values are in the units shown, not in those of the capture file; "
            "the capture column of each is named above."
        ),
        tr("FL, FR, RL, RR: front left, front right, rear left and rear right wheel."),
        tr("An empty cell is a sample without that value."),
    ]
    if n_laps > 1:
        notes.append(
            tr(
                "The reference lap is the first lap of the selection; deltas are measured against it."
            )
        )
    return notes


def _write_export(path: str | Path, write: Callable[[Path], bool]) -> bool:
    """Replace a previous export only after its successor is complete."""
    target = Path(path)
    # Keep both files on one volume and close the handle before reopening
    # the file in Python or Qt on Windows.
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".part", delete=False) as temp:
        pending = Path(temp.name)
    try:
        if not write(pending):
            return False
        pending.replace(target)
        return True
    finally:
        pending.unlink(missing_ok=True)


def write_csv(path: str | Path, table: pd.DataFrame, lines: Sequence[str]) -> int:
    """Write ``lines`` as ``#`` comments and then ``table``; returns its rows."""
    if table.empty:
        return 0

    def write(output: Path) -> bool:
        with output.open("w", encoding="utf-8", newline="") as stream:
            for line in lines:
                stream.write(f"# {line}\n" if line else "#\n")
            # A lap name such as "#1" must survive read_csv(..., comment="#").
            table.to_csv(stream, index=False, lineterminator="\n", quoting=csv.QUOTE_NONNUMERIC)
        return True

    return len(table) if _write_export(path, write) else 0


# ---------------------------------------------------------------------------
# Pictures
# ---------------------------------------------------------------------------

# Text samples of the pen styles of the laps (see ``charts.lap_legend``).
_STYLE_SAMPLES: tuple[str, ...] = ("——", "– – –", "· · ·", "– · –")

_MARGIN = 12
_GAP = 6


def reading_lines(*, splits: bool, strips: bool, overlaid_laps: bool) -> list[str]:
    """How to read what a picture of graphs draws, one line per thing drawn."""
    lines: list[str] = []
    if overlaid_laps:
        lines.append(
            tr(
                "A graph of one channel draws each lap in its colour; a graph shared by "
                "several channels gives each channel a colour and each lap a line style."
            )
        )
    if splits:
        lines.append(tr("Dotted vertical lines: the splits of LFS."))
    if strips:
        lines.append(
            tr("Strips: one lane per lap, in the colour of the lap, filled where it is on.")
        )
    return lines


@dataclass(frozen=True, slots=True)
class Part:
    """One piece of an exported picture: a caption and the widget's image under it."""

    caption: str
    pixmap: QPixmap
    #: A second line under the caption, in small print ("" for none).
    hint: str = ""


def description(title: str, lines: Sequence[str], laps: Sequence[LapLine]) -> str:
    """The heading of a picture as plain text (also stored in the file)."""
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = [title, *[line for line in lines if line]]
    out.extend(lap.text() for lap in laps)
    out.append(f"{APP_NAME} {__version__} · {stamp}")
    return "\n".join(out)


def compose_image(
    title: str,
    lines: Sequence[str],
    laps: Sequence[LapLine],
    parts: Sequence[Part],
) -> QImage:
    """A picture of ``parts`` under a heading that says what they show."""
    title_font = QFont("Segoe UI", 13, QFont.Weight.DemiBold)
    text_font = QFont("Segoe UI", 10)
    caption_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
    small_font = QFont("Segoe UI", 9)
    title_h = QFontMetrics(title_font).height()
    text_h = QFontMetrics(text_font).height()
    caption_h = QFontMetrics(caption_font).height()
    small_h = QFontMetrics(small_font).height()

    width = max([p.pixmap.width() for p in parts] + [640]) + 2 * _MARGIN
    kept = [line for line in lines if line]
    height = _MARGIN + title_h + _GAP
    height += len(kept) * text_h + len(laps) * text_h + _GAP
    for part in parts:
        height += _GAP + (caption_h if part.caption else 0) + (small_h if part.hint else 0)
        height += part.pixmap.height()
    height += _GAP + small_h + _MARGIN

    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(QColor(BG_COLOR))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    inner = width - 2 * _MARGIN
    y = _MARGIN

    def write(text: str, font: QFont, colour: str, h: int, x: int = _MARGIN) -> None:
        nonlocal y
        painter.setFont(font)
        painter.setPen(QColor(colour))
        shown = QFontMetrics(font).elidedText(
            text, Qt.TextElideMode.ElideRight, inner - (x - _MARGIN)
        )
        painter.drawText(QRect(x, y, inner - (x - _MARGIN), h), align, shown)
        y += h

    write(title, title_font, TEXT_COLOR, title_h)
    y += _GAP
    for line in kept:
        write(line, text_font, MUTED_COLOR if line is not kept[0] else TEXT_COLOR, text_h)
    for index, lap in enumerate(laps):
        # The colour and the line style of the lap, then what it is.
        painter.setFont(text_font)
        painter.setPen(QColor(trace_color(index)))
        sample = "● " + _STYLE_SAMPLES[index % len(_STYLE_SAMPLES)]
        sample_w = QFontMetrics(text_font).horizontalAdvance(sample + "  ")
        painter.drawText(QRect(_MARGIN, y, sample_w, text_h), align, sample)
        write(lap.text(), text_font, TEXT_COLOR, text_h, x=_MARGIN + sample_w)
    y += _GAP
    for part in parts:
        y += _GAP
        if part.caption:
            write(part.caption, caption_font, TEXT_COLOR, caption_h)
        if part.hint:
            write(part.hint, small_font, MUTED_COLOR, small_h)
        # The image reserves physical pixels, even if the source monitor
        # uses a scale factor and grab() returns a high-DPI pixmap.
        painter.drawPixmap(_MARGIN, y, part.pixmap.width(), part.pixmap.height(), part.pixmap)
        y += part.pixmap.height()
    y += _GAP
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    write(f"{APP_NAME} {__version__} · {stamp}", small_font, MUTED_COLOR, small_h)
    painter.end()
    image.setText("Title", title)
    image.setText("Description", description(title, lines, laps))
    image.setText("Software", f"{APP_NAME} {__version__}")
    return image


def save_png(image: QImage, path: str | Path) -> bool:
    """Write ``image`` to ``path`` as PNG, whatever its extension, with its texts."""

    def write(output: Path) -> bool:
        return bool(QImageWriter(str(output), QByteArray(b"png")).write(image))

    try:
        return _write_export(path, write)
    except OSError:
        return False


__all__ = [
    "APP_NAME",
    "Column",
    "LapLine",
    "Part",
    "axis_line",
    "channel_column",
    "compact_table",
    "compose_image",
    "context_line",
    "description",
    "lap_column",
    "lap_lines",
    "preamble",
    "reading_lines",
    "save_png",
    "shown_table",
    "standing_notes",
    "write_csv",
    "x_column",
]
