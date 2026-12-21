"""The laps of the selection, shared by the question pages (``models.lap_set``)."""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, make_lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def wired(qapp):
    bus, loader = SignalBus(), FakeLoader()
    laps = LapSet(loader, bus)
    told: list[list] = []
    laps.changed.connect(told.append)
    return bus, loader, laps, told


def test_a_selection_is_asked_for_once_and_handed_over_in_its_order(wired):
    bus, loader, laps, told = wired
    a, b = make_lap("a.csv"), make_lap("b.csv", seed=1)

    bus.laps_selected.emit([a.source_path, b.source_path])
    assert loader.requested == [a.source_path, b.source_path]
    assert laps.laps() == [] and laps.pending() == 2

    loader.lap_loaded.emit(b.source_path, b)  # the second one arrives first
    assert laps.laps() == [b] and laps.pending() == 1
    loader.lap_loaded.emit(a.source_path, a)
    assert laps.laps() == [a, b], "the order of the selection, not of arrival"
    assert told[-1] == [a, b]


def test_a_lap_that_stays_selected_is_not_loaded_again(wired):
    bus, loader, laps, _told = wired
    a, b = make_lap("a.csv"), make_lap("b.csv", seed=1)
    deliver_laps(bus, loader, [a, b])
    loader.requested.clear()

    bus.laps_selected.emit([b.source_path, a.source_path])  # the reference changes

    assert loader.requested == []
    assert laps.laps() == [b, a]


def test_a_lap_that_arrives_late_for_another_selection_is_ignored(wired):
    bus, loader, laps, told = wired
    a, b = make_lap("a.csv"), make_lap("b.csv", seed=1)
    bus.laps_selected.emit([a.source_path])
    bus.laps_selected.emit([b.source_path])
    told.clear()

    loader.lap_loaded.emit(a.source_path, a)

    assert laps.laps() == [] and told == []
    bus.laps_selected.emit([])
    assert laps.laps() == [] and laps.pending() == 0
