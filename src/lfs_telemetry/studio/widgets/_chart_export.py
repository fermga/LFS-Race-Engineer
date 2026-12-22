"""PNG and CSV actions beside an analysis graph."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path

import pandas as pd
from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QToolButton,
    QWidget,
)

from ...telemetry import LapTelemetry
from .. import export
from ..charts import MultiChannelChart, XYScatterPanel
from ..charts.wheel_grid import WheelGridChart
from ..i18n import tr
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import BG_COLOR, WHEEL_GRID_LAYOUT, trace_color
from ..workbooks import workbook_filename

_Graph = MultiChannelChart | WheelGridChart | XYScatterPanel


def style_export_button(button: QToolButton) -> None:
    """Make export actions recognisable in both analysis and the workbook."""
    accent = trace_color(0)
    button.setStyleSheet(
        f"QToolButton {{ border-color: {accent}; color: {accent}; font-weight: 600; }}"
        f"QToolButton:hover, QToolButton:focus {{ background: {accent}; color: {BG_COLOR}; }}"
    )


def _label(extension: str) -> str:
    return tr("Export graph as PNG") if extension == "PNG" else tr("Export graph data as CSV")


def add_export_buttons(
    layout: QHBoxLayout, save: Callable[[str], None], *, title: str = ""
) -> None:
    """Call save with either PNG or CSV. Identify the graph for screen readers."""
    actions = QHBoxLayout()
    actions.setSpacing(4)
    for extension in ("PNG", "CSV"):
        label = _label(extension)
        button = QToolButton()
        button.setText(extension)
        button.setToolTip(label)
        button.setAccessibleName(f"{label} · {title}" if title else label)
        style_export_button(button)
        button.clicked.connect(partial(save, extension))
        actions.addWidget(button)
    layout.addLayout(actions)


def add_chart_exports(
    caption: QHBoxLayout, title: str, graph: _Graph, laps: LapSet, signals: SignalBus
) -> None:
    """Read the selection and zoom only when clicked."""
    add_export_buttons(caption, partial(_save, graph, title, laps, signals), title=title)


def add_table_exports(
    caption: QHBoxLayout,
    title: str,
    graph: QWidget,
    table: Callable[[], pd.DataFrame],
    laps: Callable[[], Sequence[LapTelemetry]],
    *,
    legend: QWidget | None = None,
    with_reference: bool = False,
) -> None:
    """Export a summary plot whose table already uses display units."""

    def save(extension: str) -> None:
        rows = table()
        if rows.empty:
            QMessageBox.information(graph, tr("Export"), tr("No data to export in this view."))
            return
        # A stint or a set of sectors has no single reference lap. Keep
        # the list in the CSV, where a long session cannot bury the plot.
        lines = export.lap_lines(laps())
        context = export.context_line(lines)
        if not with_reference:
            lines = [replace(lap, reference=False) for lap in lines]
        notes = [title, context, *(lap.text() for lap in lines)]
        image = None
        if extension == "PNG":
            parts = [
                export.Part(caption="", pixmap=w.grab()) for w in (legend, graph) if w is not None
            ]
            image = export.compose_image(title, [context], lines if with_reference else [], parts)
        _write(graph, title, image, lambda path: export.write_csv(path, rows, notes))

    add_export_buttons(caption, save, title=title)


def _samples(graph: _Graph) -> pd.DataFrame:
    if isinstance(graph, XYScatterPanel):
        return graph.frame()
    if isinstance(graph, MultiChannelChart):
        return graph.visible_frame()
    # All four wheels follow the same range and lap order. Keep the sample
    # order, including repeated positions while the car was stationary.
    frames = [graph.chart(wheel).visible_frame() for wheel, _, _ in WHEEL_GRID_LAYOUT]
    return pd.concat([frames[0], *(part.iloc[:, 2:] for part in frames[1:])], axis=1)


def _has_plot(graph: _Graph) -> bool:
    if isinstance(graph, XYScatterPanel):
        return any(graph.point_counts())
    if isinstance(graph, MultiChannelChart):
        return graph.has_visible_samples()
    return any(graph.chart(wheel).has_visible_samples() for wheel, _, _ in WHEEL_GRID_LAYOUT)


def _save(graph: _Graph, title: str, laps: LapSet, signals: SignalBus, extension: str) -> None:
    """Snapshot the current view before the file dialog lets more laps load."""
    if not _has_plot(graph):
        QMessageBox.information(graph, tr("Export"), tr("No data to export in this view."))
        return
    lines = export.lap_lines(laps.laps())
    axis = ""
    reading: list[str] = []
    if not isinstance(graph, XYScatterPanel):
        window = None if graph.x_is_auto() else graph.x_range()
        axis = export.axis_line(signals.x_axis_kind(), window)
        chart = graph.chart("FL") if isinstance(graph, WheelGridChart) else graph
        reading = export.reading_lines(
            splits=bool(chart.split_positions()),
            strips=chart.has_strips(),
            overlaid_laps=len(lines) > 1 and chart.has_shared_rows(),
        )
    image = None
    samples = None
    if extension == "PNG":
        image = export.compose_image(
            title,
            [export.context_line(lines), axis, *reading],
            lines,
            [export.Part(caption="", pixmap=graph.grab())],
        )
    else:
        samples = _samples(graph)

    def write_rows(path: Path) -> int:
        assert samples is not None
        table, columns = export.shown_table(
            samples,
            {
                "lap": export.lap_column(),
                "distance_m": export.x_column("distance"),
                "time_s": export.x_column("time"),
            },
        )
        content = (
            tr("every sample of the laps as a point, one row per sample and lap")
            if isinstance(graph, XYScatterPanel)
            else tr("every sample of the stretch in view, one row per sample and lap")
        )
        notes = export.preamble(
            title=title, content=content, laps=lines, axis=axis, columns=columns
        )
        return export.write_csv(path, table, notes)

    _write(graph, title, image, write_rows, signals)


def _write(
    graph: QWidget,
    title: str,
    image: QImage | None,
    write_rows: Callable[[Path], int],
    signals: SignalBus | None = None,
) -> None:
    path = destination(graph, title, "PNG" if image is not None else "CSV")
    if path is None:
        return
    snapshot = image if image is not None else write_rows
    write_export(graph, title, path, snapshot, signals)


def write_export(
    graph: QWidget,
    title: str,
    path: Path,
    snapshot: QImage | Callable[[Path], int],
    signals: SignalBus | None,
) -> None:
    """Save an image or the rows captured before the dialog opened."""
    try:
        written = (
            export.save_png(snapshot, path) if isinstance(snapshot, QImage) else snapshot(path)
        )
        if not written:
            QMessageBox.warning(
                graph, tr("Export"), tr("Could not write {path}.").format(path=path)
            )
            return
    except OSError as exc:
        QMessageBox.warning(
            graph, tr("Export"), tr("Could not write {path}.").format(path=path) + f"\n{exc}"
        )
        return
    message = tr("Exported ‘{title}’ to {path}.").format(title=title, path=path)
    window = graph.window()
    if signals is not None:
        signals.status_message.emit(message, 5000)
    elif isinstance(window, QMainWindow):
        window.statusBar().showMessage(message, 5000)


def destination(graph: QWidget, title: str, extension: str) -> Path | None:
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    stem = Path(workbook_filename(title)).stem
    suggested = Path(folder) / f"{stem}.{extension.lower()}"
    return choose_export_file(graph, _label(extension), suggested)


def choose_export_file(graph: QWidget, caption: str, suggested: Path) -> Path | None:
    """Let Qt add the default suffix before it asks about overwriting a file."""
    extension = suggested.suffix[1:].lower()
    pattern = tr("PNG image (*.png)") if extension == "png" else tr("CSV file (*.csv)")
    dialog = QFileDialog(graph, caption, str(suggested.parent), pattern)
    dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    dialog.setDefaultSuffix(extension)
    dialog.selectFile(suggested.name)
    try:
        return Path(dialog.selectedFiles()[0]) if dialog.exec() else None
    finally:
        dialog.deleteLater()
