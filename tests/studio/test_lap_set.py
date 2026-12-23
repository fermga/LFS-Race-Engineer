"""The laps of the selection, shared by the question pages (``models.lap_set``)."""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.models.lap_loader import LapLoader
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry.lap import LapTelemetry
from tests.lap_builders import drive, write_capture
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


@pytest.mark.parametrize("refresh", [True, False])
def test_changed_csv_replaces_only_the_stale_lap_in_both_selections(qapp, tmp_path, refresh):
    first = drive(start_m=0.0, end_m=40.0, speed=lambda _: 25.0)
    a = write_capture(tmp_path / "a.csv", first)
    b = write_capture(tmp_path / "b.csv", first)
    loader = LapLoader(WorkspaceState(tmp_path))
    bus = SignalBus()
    compared, stint = LapSet(loader, bus), LapSet(loader, bus, compare=False)
    updates = []
    compared.changed.connect(updates.append)
    try:
        bus.laps_selected.emit([a, b])
        assert loader.wait_idle()
        original, retained = compared.laps()
        updates.clear()
        bus.captures_refreshed.emit()
        assert not loader.is_loading() and not updates

        # A rewrite can change the readings while keeping the file size.
        original_size = a.stat().st_size
        modified = a.stat().st_mtime_ns + 10_000_000_000
        write_capture(a, first.assign(speed_ms=first["speed_ms"] + 1))
        assert a.stat().st_size == original_size
        os.utime(a, ns=(modified, modified))
        if refresh:
            bus.captures_refreshed.emit()
        else:
            bus.laps_selected.emit([a, b])
        for selection in (compared, stint):
            assert selection.laps() == [retained] and selection.pending() == 1
        assert loader.wait_idle()
        updated, second = compared.laps()
        assert updated is not original and second is retained
        assert updated.raw.speed_ms.iloc[-1] == original.raw.speed_ms.iloc[-1] + 1
        assert stint.laps() == [updated, retained]
    finally:
        loader.shutdown()


def test_rescan_drops_a_replaced_lap_even_before_the_whole_stint_is_ready(wired, tmp_path):
    bus, loader, laps, told = wired
    paths = [tmp_path / f"lap{i}.csv" for i in range(4)]
    first = write_capture(paths[0], drive(start_m=0.0, end_m=30.0))
    bus.laps_selected.emit(paths)
    loader.lap_loaded.emit(first, LapTelemetry.from_csv(first))
    loader.requested.clear()
    write_capture(first, drive(start_m=0.0, end_m=80.0))
    bus.captures_refreshed.emit()
    assert first in loader.requested and laps.pending() == 4
    for path in paths[1:]:
        loader.lap_loaded.emit(path, make_lap(str(path)))
    assert not any(told)
    current = LapTelemetry.from_csv(first)
    loader.lap_loaded.emit(first, current)
    assert laps.laps()[0] is current and len(laps.laps()) == 4


def test_repeated_delivery_is_silent_only_until_the_stint_is_published(wired):
    bus, loader, laps, told = wired
    files = [make_lap(f"lap{i}.csv") for i in range(4)]
    first = files[0]
    progress = []
    laps.progress.connect(lambda left, total: progress.append((left, total)))
    bus.laps_selected.emit([lap.source_path for lap in files])
    loader.lap_loaded.emit(first.source_path, first)
    loader.lap_loaded.emit(first.source_path, first)
    assert progress == [(4, 4), (3, 4)] and told == [[]]

    for lap in files[1:]:
        loader.lap_loaded.emit(lap.source_path, lap)
    assert told == [[], files]
    loader.lap_loaded.emit(first.source_path, first)
    assert told == [[], files, files] and laps.laps() == files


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


def test_large_selection_publishes_once_even_if_the_last_result_is_a_failure(wired):
    bus, loader, laps, told = wired
    files = [make_lap(f"lap{i}.csv") for i in range(5)]
    paths = [lap.source_path for lap in files]
    progress = []
    laps.progress.connect(lambda left, total: progress.append((left, total)))
    bus.laps_selected.emit(paths)
    for lap in reversed(files[1:]):
        loader.lap_loaded.emit(lap.source_path, lap)
    assert told == [[]] and laps.laps() == []
    loader.lap_failed.emit(paths[0], "no samples")
    assert told == [[], files[1:]]
    assert laps.failed == {paths[0]: "no samples"}
    assert progress == [(left, 5) for left in range(5, -1, -1)]

    loader.requested.clear()
    bus.laps_selected.emit(paths)
    assert not laps.failed and loader.requested == paths[:1]
    assert laps.laps() == [], "a retry must not expose a partial export"
    loader.lap_loaded.emit(paths[0], files[0])
    assert laps.laps() == files

    reference = make_lap("new_reference.csv")
    loader.requested.clear()
    bus.set_reference_lap(reference.source_path)
    assert laps.laps() == [] and laps.pending() == 1
    assert loader.requested == [reference.source_path]
    loader.lap_loaded.emit(reference.source_path, reference)
    assert laps.laps() == [reference, *files]


def test_changing_the_reference_reuses_arrivals_and_does_not_wait_for_old_paths(wired):
    bus, loader, laps, told = wired
    files = [make_lap(f"lap{i}.csv") for i in range(6)]
    paths = [lap.source_path for lap in files]
    bus.laps_selected.emit(paths)
    for i in (0, 3):
        loader.lap_loaded.emit(paths[i], files[i])
    assert laps.pending() == 4 and laps.laps() == []
    loader.requested.clear()
    bus.set_reference_lap(paths[3], announce=False)
    bus.laps_selected.emit([paths[1], paths[0]])
    assert loader.requested == [paths[1]]
    assert laps.laps() == [files[3], files[0]]
    loader.lap_loaded.emit(paths[1], files[1])
    assert laps.laps() == [files[3], files[1], files[0]] and not laps.pending()
    told.clear()
    loader.lap_failed.emit(paths[4], "obsolete")
    loader.lap_loaded.emit(paths[5], files[5])
    assert not told and not laps.failed

    bus.laps_selected.emit(paths)
    loader.lap_loaded.emit(paths[2], files[2])
    bus.laps_selected.emit([])
    assert not laps.pending() and not laps.laps()
    loader.requested.clear()
    bus.set_reference_lap(None)
    bus.laps_selected.emit([paths[2]])
    assert loader.requested == [paths[2]]
