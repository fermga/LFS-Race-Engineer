"""The lap fixed as reference: chosen in the Captures panel, in front of what compares laps."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry import lfs_paths
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models.captures_model import REFERENCE_MARK
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import CapturesDock
from lfs_telemetry.studio.widgets.captures_dock import SETTINGS_REFERENCE_LAPS
from lfs_telemetry.studio.workspace_state import WorkspaceState
from tests.lap_builders import flying_lap, write_capture
from tests.studio._workbook_fixtures import FakeLoader, dispose
from tests.studio.test_captures_dock import _meta_capture


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


# ---------------------------------------------------------------------------
# The bus: the selection, with the reference lap in front
# ---------------------------------------------------------------------------


def test_without_a_fixed_reference_the_laps_to_compare_are_the_selection(qapp):
    bus = SignalBus()
    heard: list[list[Path]] = []
    bus.laps_compared.connect(lambda paths: heard.append(list(paths)))
    a, b = Path("a.csv"), Path("b.csv")

    bus.laps_selected.emit([a, b])

    assert heard == [[a, b]] and bus.reference_lap() is None


def test_a_fixed_reference_goes_first_selected_or_not(qapp):
    bus = SignalBus()
    heard: list[list[Path]] = []
    changes: list[object] = []
    bus.laps_compared.connect(lambda paths: heard.append(list(paths)))
    bus.reference_lap_changed.connect(changes.append)
    a, b, ref = Path("a.csv"), Path("b.csv"), Path("best.csv")

    bus.laps_selected.emit([a, b])
    bus.set_reference_lap(ref)
    assert heard[-1] == [ref, a, b], "in front, though it is not selected"
    assert changes == [ref] and bus.reference_lap() == ref

    bus.laps_selected.emit([b, ref, a])
    assert heard[-1] == [ref, b, a], "moved to the front, not twice"

    bus.set_reference_lap(ref)  # the same again: nothing to say
    assert len(heard) == 3 and changes == [ref]

    bus.laps_selected.emit([])
    assert heard[-1] == [], "a reference alone is not something to draw"

    bus.set_reference_lap(None)
    assert changes == [ref, None]


def test_a_reference_set_quietly_waits_for_the_selection_that_follows(qapp):
    bus = SignalBus()
    heard: list[list[Path]] = []
    bus.laps_compared.connect(lambda paths: heard.append(list(paths)))
    bus.laps_selected.emit([Path("old.csv")])
    heard.clear()

    bus.set_reference_lap(Path("best.csv"), announce=False)
    assert heard == [], "no picture of the new reference with the old selection"
    bus.laps_selected.emit([Path("new.csv")])

    assert heard == [[Path("best.csv"), Path("new.csv")]]


# ---------------------------------------------------------------------------
# The Captures panel: fixing a lap, by car and track
# ---------------------------------------------------------------------------


@pytest.fixture
def panel(qapp, tmp_path):
    """``(dock, bus, heard, laps)``: three XFG laps at BL1 and one at another track."""
    laps = {
        "a": _meta_capture(tmp_path, "s_lap01.csv", lap_index=1),
        "b": _meta_capture(tmp_path, "s_lap02.csv", lap_index=2),
        "best": _meta_capture(tmp_path, "best_lap01.csv", lap_index=1),
        "other": _meta_capture(tmp_path, "as_lap01.csv", lap_index=1, track="AS1"),
        "cut": _meta_capture(tmp_path, "cut_lap03.csv", lap_index=3, complete=False),
    }
    bus = SignalBus()
    heard: list[list[Path]] = []
    bus.laps_compared.connect(lambda paths: heard.append(list(paths)))
    dock = CapturesDock(WorkspaceState(tmp_path), bus)
    yield dock, bus, heard, laps
    dock.shutdown()
    dispose(dock)


def _name_shown(dock: CapturesDock, path: Path) -> str:
    return str(dock._model.index(dock._model.row_of(path), 0).data())


def test_a_lap_fixed_as_reference_leads_every_selection_of_its_car_and_track(panel):
    dock, bus, heard, laps = panel

    assert dock.set_reference(laps["best"]) is True
    assert _name_shown(dock, laps["best"]).startswith(REFERENCE_MARK)
    assert not _name_shown(dock, laps["a"]).startswith(REFERENCE_MARK)

    dock.select_paths([laps["a"]])
    assert heard[-1] == [laps["best"], laps["a"]]
    assert bus.reference_lap() == laps["best"]

    dock.select_paths([laps["b"], laps["a"]])
    assert heard[-1][0] == laps["best"] and set(heard[-1][1:]) == {laps["a"], laps["b"]}

    # Another track has no reference of its own: the selection as it is.
    dock.select_paths([laps["other"]])
    assert heard[-1] == [laps["other"]] and bus.reference_lap() is None


def test_fixing_and_clearing_a_reference_redraws_the_selection_on_screen(panel):
    dock, bus, heard, laps = panel
    dock.select_paths([laps["a"]])
    assert heard[-1] == [laps["a"]]

    dock.set_reference(laps["best"])
    assert heard[-1] == [laps["best"], laps["a"]], "at once, without selecting again"

    dock.set_reference(laps["b"])  # one reference per car and track
    assert heard[-1] == [laps["b"], laps["a"]]
    assert not dock._model.is_reference(laps["best"]) and dock._model.is_reference(laps["b"])

    dock.clear_reference(laps["a"])  # asked on any lap of that car and track
    assert heard[-1] == [laps["a"]] and bus.reference_lap() is None
    assert not dock._model.is_reference(laps["b"])


def test_only_a_whole_lap_of_a_known_car_and_track_can_be_a_reference(panel):
    dock, _bus, _heard, laps = panel
    assert dock.can_be_reference(laps["best"])
    assert not dock.can_be_reference(laps["cut"])
    assert dock.set_reference(laps["cut"]) is False
    assert not dock._model.is_reference(laps["cut"])
    assert not dock.can_be_reference(Path("not_listed.csv"))


def test_the_reference_is_remembered_and_a_file_that_is_gone_is_not_used(panel, tmp_path):
    dock, bus, heard, laps = panel
    dock.set_reference(laps["best"])
    assert laps["best"].name in str(lfs_paths.settings().value(SETTINGS_REFERENCE_LAPS))

    again = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        assert again._model.is_reference(laps["best"])
        assert again.reference_for(laps["a"]) == laps["best"]
    finally:
        again.shutdown()
        dispose(again)

    laps["best"].unlink()
    dock.select_paths([laps["a"]])
    assert heard[-1] == [laps["a"]] and bus.reference_lap() is None


def test_reference_resolves_when_the_first_selected_capture_finishes_indexing(panel, tmp_path):
    dock, bus, heard, laps = panel
    dock.set_reference(laps["best"])
    old = write_capture(tmp_path / "old_lap02.csv", flying_lap(track="BL1", length_m=3296.5))
    dock.refresh()
    selections = []
    bus.laps_selected.connect(selections.append)
    dock.select_paths([old, laps["a"]])
    assert bus.reference_lap() is None
    assert dock.wait_until_indexed()
    assert bus.reference_lap() == laps["best"]
    assert heard == [[old, laps["a"]], [laps["best"], old, laps["a"]]]
    assert selections == [[old, laps["a"]]], "a reference change does not reload the stint"


def test_refresh_drops_a_missing_reference_even_if_selection_is_unchanged(panel):
    dock, bus, heard, laps = panel
    dock.set_reference(laps["best"])
    dock.select_paths([laps["a"]])
    dock.refresh()
    assert heard == [[laps["best"], laps["a"]]]
    laps["best"].unlink()
    dock.refresh()
    assert bus.reference_lap() is None
    assert heard == [[laps["best"], laps["a"]], [laps["a"]]]


def test_the_tooltip_of_the_row_says_it_is_the_reference(panel):
    from PySide6.QtCore import Qt

    dock, _bus, _heard, laps = panel
    dock.set_reference(laps["best"])
    index = dock._model.index(dock._model.row_of(laps["best"]), 0)
    assert tr("Reference lap for this car and track.") in index.data(Qt.ItemDataRole.ToolTipRole)


# ---------------------------------------------------------------------------
# What compares laps gets the reference first
# ---------------------------------------------------------------------------


def test_the_laps_of_the_question_pages_start_with_the_fixed_reference(qapp):
    from tests.studio._workbook_fixtures import make_lap

    bus, loader = SignalBus(), FakeLoader()
    laps = LapSet(loader, bus)
    best, mine = make_lap("best.csv"), make_lap("mine.csv", seed=1)

    bus.laps_selected.emit([mine.source_path])
    bus.set_reference_lap(best.source_path)
    assert best.source_path in loader.requested, "the reference is loaded too"
    loader.lap_loaded.emit(mine.source_path, mine)
    loader.lap_loaded.emit(best.source_path, best)

    assert laps.laps() == [best, mine]


def test_a_page_names_its_reference_lap_and_marks_one_that_is_fixed(qapp):
    from lfs_telemetry.studio.widgets.question_page import QuestionPage
    from lfs_telemetry.studio.widgets.question_pages import ENGINE
    from tests.studio._workbook_fixtures import deliver_laps, make_lap

    bus, loader = SignalBus(), FakeLoader()
    page = QuestionPage(ENGINE, LapSet(loader, bus), bus)
    page.resize(1000, 700)
    page.show()
    try:
        best, mine = make_lap("best.csv"), make_lap("mine.csv", seed=1)
        deliver_laps(bus, loader, [mine])
        assert page.reference_text() == "", "one lap: nothing is compared"

        deliver_laps(bus, loader, [mine, best])
        assert page.reference_text() == tr("Reference: {lap}").format(lap="mine")

        bus.set_reference_lap(best.source_path)
        wanted = tr("Reference: {lap}").format(lap="best")
        assert page.reference_text() == f"{REFERENCE_MARK} {wanted}"
        assert page.study_lap() is mine, "the figures are of the lap compared with it"
    finally:
        dispose(page)
