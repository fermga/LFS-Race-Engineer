"""The lap legend of the Telemetry tab (MEJ-12)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import LapLegend, lap_display_name
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import trace_color
from tests.studio._workbook_fixtures import dispose, make_lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def legend(qapp):
    legend = LapLegend()
    yield legend
    dispose(legend)


def test_laps_are_named_by_their_file(qapp):
    lap = make_lap("stint_lap01.csv", columns=[])
    assert lap_display_name(lap, 0) == "stint_lap01"
    lap.source_path = None
    assert lap_display_name(lap, 2) == "lap3"
    lap.source_path = Path("C:/captures/session/fast lap.csv")
    assert lap_display_name(lap, 0) == "fast lap"


def test_the_first_of_several_laps_is_marked_as_reference(legend):
    laps = [make_lap(f"{name}.csv", columns=[]) for name in ("ref", "second", "third")]

    legend.set_laps(laps)

    assert legend.lap_names() == ["ref", "second", "third"]
    assert legend.reference_name() == "ref"
    text = legend.text()
    assert text.count(tr(" (ref)")) == 1
    assert text.index("ref") < text.index(tr(" (ref)")) < text.index("second")
    # Each lap is shown in the colour its traces have.
    for index in range(3):
        assert trace_color(index) in text


def test_a_single_lap_is_not_a_reference(legend):
    legend.set_laps([make_lap("only.csv", columns=[])])

    assert legend.lap_names() == ["only"]
    assert legend.reference_name() is None
    assert tr(" (ref)") not in legend.text()


def test_no_laps_is_an_empty_legend(legend):
    legend.set_laps([make_lap("a.csv", columns=[]), make_lap("b.csv", columns=[])])

    legend.set_laps([])

    assert legend.lap_names() == []
    assert legend.reference_name() is None
    assert legend.text() == ""


def test_a_file_name_cannot_inject_markup(legend):
    legend.set_laps([make_lap("<b>bold & co.csv", columns=[])])

    assert "<b>" not in legend.text()
    assert "&lt;b&gt;bold &amp; co" in legend.text()
