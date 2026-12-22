"""Export an analysis graph directly from its heading."""

from __future__ import annotations

import sys

import pandas as pd
import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QFileDialog, QMessageBox, QToolButton

from lfs_telemetry.studio import export
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.question_page import PageSpec, QuestionPage
from lfs_telemetry.studio.widgets.question_pages import BALANCE, SUMMARY, TYRES
from tests.studio._workbook_fixtures import (
    FakeLoader,
    deliver_laps,
    dispose,
    forbid_modal_dialogs,
    make_lap,
)

SPEC = PageSpec(
    key="test",
    title="Summary",
    tiles=(),
    sections=(SUMMARY.sections[1], TYRES.sections[-1], BALANCE.sections[-1]),
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def page(qapp, tmp_path, monkeypatch):
    dialogs = forbid_modal_dialogs(monkeypatch)

    def choose(dialog):
        suffix = dialog.defaultSuffix()
        assert dialog.acceptMode() == QFileDialog.AcceptMode.AcceptSave
        assert dialog.selectedFiles()[0].endswith(f".{suffix}")
        dialog.selectFile(str(tmp_path / f"graph.{suffix}"))
        return QFileDialog.DialogCode.Accepted

    monkeypatch.setattr(QFileDialog, "exec", choose)
    bus, loader = SignalBus(), FakeLoader()
    widget = QuestionPage(SPEC, LapSet(loader, bus), bus)
    widget.resize(780, 850)
    widget.show()
    data = {
        "speed_ms": 40.0,
        "wheel_FL_vertical_load_n": 2000.0,
        "wheel_FR_vertical_load_n": 3000.0,
        "wheel_RL_vertical_load_n": 1500.0,
        "accel_lat_mps2": 9.81,
        "accel_long_mps2": -9.81,
    }
    laps = [make_lap(name, columns=(), extra=data) for name in ("a.csv", "b.csv")]
    deliver_laps(bus, loader, laps)
    qapp.processEvents()
    yield widget, bus
    dispose(widget)
    assert not dialogs


def _button(widget, extension, index):
    buttons = [b for b in widget._scroll.findChildren(QToolButton) if b.text() == extension]
    assert len(buttons) == 3
    button = buttons[index]
    assert button.isVisible() and button.isEnabled()
    assert tr(SPEC.sections[index].title) in button.accessibleName()
    return button


def test_delta_exports_the_plotted_comparison_and_follows_the_zoom(page, tmp_path):
    widget, bus = page
    actions = widget._delta_actions
    assert actions.isVisible()
    widget.delta_chart().set_x_range(1000, 1500)
    for button in actions.findChildren(QToolButton):
        button.click()
    table = pd.read_csv(tmp_path / "graph.csv", comment="#")
    assert not table.empty
    assert table[tr("Distance [m]")].between(1000, 1500).all()
    assert table[tr("Δt vs ref [s]")].eq(0).all()
    assert tr("reference lap") in QImage(str(tmp_path / "graph.png")).text("Description")
    bus.set_x_axis_kind("time")
    assert actions.isHidden()


def test_graph_csv_follows_the_current_selection_axis_and_zoom(page, tmp_path):
    widget, bus = page
    bus.set_x_axis_kind("time")
    widget.charts()[0].set_x_range(10, 20)
    _button(widget, "CSV", 0).click()
    path = tmp_path / "graph.csv"
    assert export.axis_line("time", (10, 20)) in path.read_text(encoding="utf-8")
    table = pd.read_csv(path, comment="#")
    assert list(table[tr("lap")].unique()) == ["a", "b"]
    assert len(table) == 200 and table[tr("Time [s]")].between(10, 20).all()
    assert (table[export.channel_column("speed_ms").header] == 144).all()


def test_wheel_csv_keeps_all_four_channels_and_gaps_per_sample(page, tmp_path):
    widget, _bus = page
    widget.charts()[1].set_x_range(1000, 1500)
    _button(widget, "CSV", 1).click()
    table = pd.read_csv(tmp_path / "graph.csv", comment="#")
    assert table.shape == (200, 6)
    assert table[tr("Distance [m]")].between(1000, 1500).all()
    assert table.iloc[0, 2:5].tolist() == [2.0, 3.0, 1.5]
    assert table.iloc[:, 5].isna().all()


def test_xy_csv_has_both_axes_and_no_lap_distance(page, tmp_path):
    widget, _bus = page
    widget.charts()[0].set_x_range(1000, 1500)
    _button(widget, "CSV", 2).click()
    table = pd.read_csv(tmp_path / "graph.csv", comment="#")
    assert table.shape == (1200, 3)
    assert list(table.columns[1:]) == [
        export.channel_column(c).header for c in SPEC.sections[2].channels
    ]
    assert table.iloc[0, 1:].tolist() == [1, -1]


@pytest.mark.parametrize("index", [0, 1, 2])
def test_png_contains_the_plot_and_context(page, tmp_path, index, monkeypatch):
    from lfs_telemetry.studio.widgets import _chart_export

    monkeypatch.setattr(_chart_export, "_samples", lambda *_: pytest.fail("PNG built a CSV table"))
    widget, _bus = page
    _button(widget, "PNG", index).click()
    image = QImage(str(tmp_path / "graph.png"))
    assert not image.isNull()
    assert image.text("Title") == tr(SPEC.sections[index].title)
    context = image.text("Description")
    assert tr("reference lap") in context
    assert (export.axis_line("distance", None) in context) == (index != 2)


def test_empty_window_and_cancel_do_not_write_files(page, tmp_path, monkeypatch):
    widget, _bus = page
    warnings = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: warnings.append(args[2]))
    widget.charts()[0].set_x_range(4100, 4200)
    _button(widget, "CSV", 0).click()
    assert warnings == [tr("No data to export in this view.")]
    monkeypatch.setattr(QFileDialog, "exec", lambda _dialog: QFileDialog.DialogCode.Rejected)
    _button(widget, "PNG", 1).click()
    assert not list(tmp_path.iterdir())
