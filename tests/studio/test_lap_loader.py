"""The background lap loader (OPT-11, ERR-55)."""

from __future__ import annotations

import gc
import sys
import threading
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models import LapLoader
from lfs_telemetry.studio.models.lap_loader import LapBatch
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry import lap as lap_module
from lfs_telemetry.telemetry import lap_cache
from lfs_telemetry.telemetry.lap import LapTelemetry
from tests.lap_builders import (
    GarbageWitness,
    automatic_collector,
    drive,
    eager_collector,
    flying_lap,
    schema_frame,
    settle_worker_gc,
    write_capture,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class Listener:
    """Records what a loader announces."""

    def __init__(self, loader: LapLoader) -> None:
        self.loaded: list[tuple[Path, LapTelemetry]] = []
        self.failed: list[tuple[Path, str]] = []
        self.batches: list[LapBatch] = []
        self.threads: list[threading.Thread] = []
        loader.lap_loaded.connect(self._on_loaded)
        loader.lap_failed.connect(self._on_failed)
        loader.batch_loaded.connect(self._on_batch)

    def _on_loaded(self, path: Path, lap: LapTelemetry) -> None:
        self.loaded.append((path, lap))
        self.threads.append(threading.current_thread())

    def _on_failed(self, path: Path, message: str) -> None:
        self.failed.append((path, message))
        self.threads.append(threading.current_thread())

    def _on_batch(self, batch: LapBatch) -> None:
        self.batches.append(batch)
        self.threads.append(threading.current_thread())


@pytest.fixture
def loads(monkeypatch) -> list[Path]:
    """Every file that is actually parsed."""
    parsed: list[Path] = []
    real = LapTelemetry.from_csv.__func__

    def counting(cls, path, **kwargs):
        parsed.append(Path(path))
        return real(cls, path, **kwargs)

    monkeypatch.setattr(LapTelemetry, "from_csv", classmethod(counting))
    return parsed


def test_selecting_ten_laps_is_ten_loads_and_one_batch(qapp, tmp_path: Path, loads: list[Path]):
    paths = [
        write_capture(tmp_path / f"s_lap{i:02d}.csv", drive(start_m=0.0, end_m=40.0 + i))
        for i in range(10)
    ]
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    try:
        # Five widgets react to the same selection, each asking for every lap.
        for _widget in range(5):
            for path in paths:
                loader.request(path)
        assert loader.is_loading()
        assert listener.loaded == [], "results are announced from the event loop, not re-entrantly"
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    assert sorted(loads) == sorted(p.resolve() for p in paths), "one load per file"
    assert sorted(path for path, _lap in listener.loaded) == sorted(paths)
    assert len(listener.loaded) == 10, "one announcement per lap, however many asked"
    assert len(listener.batches) == 1
    batch = listener.batches[0]
    assert sorted(batch.laps) == sorted(paths) and batch.failed == {} and len(batch) == 10
    assert all(batch.laps[path] is lap for path, lap in listener.loaded)
    assert set(listener.threads) == {threading.main_thread()}


def test_one_file_asked_for_under_two_spellings_is_still_one_load(
    qapp, tmp_path: Path, loads: list[Path]
):
    path = write_capture(tmp_path / "s_lap01.csv", drive(start_m=0.0, end_m=40.0))
    roundabout = tmp_path / "sub" / ".." / "s_lap01.csv"
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    try:
        loader.request(path)
        loader.request(roundabout)
        loader.request(str(path))
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    assert len(loads) == 1
    # Each spelling gets its answer (a widget recognises the path it asked for).
    assert [p for p, _lap in listener.loaded] == [path, roundabout]
    assert listener.loaded[0][1] is listener.loaded[1][1]
    assert len(listener.batches) == 1


def test_the_derived_channels_are_computed_and_cached_in_the_worker(
    qapp, tmp_path: Path, monkeypatch
):
    path = write_capture(tmp_path / "full_lap01.csv", schema_frame(n=600))
    enrich_threads: list[threading.Thread] = []
    save_threads: list[threading.Thread] = []
    real_enrich = lap_module.enrich_dataframe
    real_save = lap_cache.save

    def enrich(*args, **kwargs):
        enrich_threads.append(threading.current_thread())
        return real_enrich(*args, **kwargs)

    def save(*args, **kwargs):
        save_threads.append(threading.current_thread())
        return real_save(*args, **kwargs)

    monkeypatch.setattr(lap_module, "enrich_dataframe", enrich)
    monkeypatch.setattr(lap_cache, "save", save)
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    try:
        loader.request(path)
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    ((_path, lap),) = listener.loaded
    assert len(enrich_threads) == 1 and len(save_threads) == 1
    assert threading.main_thread() not in enrich_threads + save_threads
    # Everything a tab reads first is there already: using the lap on the
    # GUI thread computes nothing more.
    assert lap._enriched_cache is not None
    for name in ("facts", "summary", "axis", "_timeline", "lap_span"):
        assert name in lap.__dict__, name
    assert "wheel_FL_susp_speed_mps" in lap.enriched.columns
    assert lap.axis.available and lap.time_s.size == 600 and lap.summary["samples"] == 600
    assert len(enrich_threads) == 1


def test_a_lap_that_cannot_be_loaded_is_announced_as_failed(qapp, tmp_path: Path, monkeypatch):
    header_only = write_capture(
        tmp_path / "empty_lap01.csv", drive(start_m=0.0, end_m=5.0).iloc[:0]
    )
    zero_bytes = tmp_path / "zero_lap02.csv"
    zero_bytes.write_bytes(b"")
    missing = tmp_path / "missing_lap03.csv"
    breaks = write_capture(tmp_path / "breaks_lap04.csv", flying_lap())
    good = write_capture(tmp_path / "good_lap05.csv", flying_lap())
    real_enrich = lap_module.enrich_dataframe

    calls: list[int] = []

    def enrich(df, *args, **kwargs):
        calls.append(len(df))
        if len(calls) == 1:  # the first lap that gets this far: ``breaks``
            raise ValueError("cannot derive the channels of this lap")
        return real_enrich(df, *args, **kwargs)

    monkeypatch.setattr(lap_module, "enrich_dataframe", enrich)
    # One worker: the laps are loaded in the order they are asked for.
    loader = LapLoader(WorkspaceState(tmp_path), max_workers=1)
    listener = Listener(loader)
    try:
        for path in (header_only, zero_bytes, missing, breaks, good):
            loader.request(path)
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    failed = dict(listener.failed)
    assert [path for path, _lap in listener.loaded] == [good]
    assert failed[header_only] == tr("The file has no telemetry samples.")
    assert failed[zero_bytes] == tr("The file has no telemetry samples.")
    assert failed[missing]  # the reason the file could not be read
    # A failure while deriving the channels used to surface later, in a
    # slot of whichever tab touched ``lap.enriched`` first.
    assert failed[breaks] == "cannot derive the channels of this lap"
    (batch,) = listener.batches
    assert set(batch.failed) == {header_only, zero_bytes, missing, breaks}
    assert set(batch.laps) == {good}


def test_a_lap_asked_for_again_later_is_announced_again(qapp, tmp_path: Path, loads: list[Path]):
    path = write_capture(tmp_path / "s_lap01.csv", drive(start_m=0.0, end_m=40.0))
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    try:
        loader.request(path)
        assert loader.wait_idle()
        loader.request(path)  # a widget that had dropped it wants it back
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    assert len(loads) == 1, "the second answer comes from memory"
    assert len(listener.loaded) == 2 and listener.loaded[0][1] is listener.loaded[1][1]
    assert len(listener.batches) == 2


@pytest.mark.parametrize("missing", [False, True])
def test_request_after_replacement_supersedes_a_queued_result(qapp, tmp_path, missing):
    path = tmp_path / "s_lap01.csv"
    if not missing:
        write_capture(path, drive(start_m=0.0, end_m=40.0))
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    try:
        loader.request(path)
        # The worker is done, but the GUI has yet to process the result.
        assert loader._pool.waitForDone(5000)
        assert loader.is_loading() and not listener.loaded and not listener.failed
        replacement = drive(start_m=0.0, end_m=100.0)
        write_capture(path, replacement)
        loader.request(path)
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    assert not listener.failed
    ((loaded, lap),) = listener.loaded
    assert loaded == path and len(lap.raw) == len(replacement)
    (batch,) = listener.batches
    assert batch.laps == {path: lap} and not batch.failed


@pytest.mark.parametrize("missing", [False, True])
def test_retry_in_the_same_batch_has_only_one_final_outcome(qapp, tmp_path, missing):
    path = tmp_path / "s_lap01.csv"
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)

    def retry(*_args):
        if missing:
            write_capture(path, drive(start_m=0.0, end_m=40.0))
        else:
            path.unlink()
        loader.request(path)

    if missing:
        loader.lap_failed.connect(retry)
    else:
        write_capture(path, drive(start_m=0.0, end_m=40.0))
        loader.lap_loaded.connect(retry)
    try:
        loader.request(path)
        assert loader.wait_idle()
    finally:
        loader.shutdown()

    assert len(listener.loaded) == len(listener.failed) == 1
    (batch,) = listener.batches
    assert len(batch) == 1
    assert path in (batch.laps if missing else batch.failed)


def test_nothing_is_announced_after_shutdown(qapp, tmp_path: Path):
    path = write_capture(tmp_path / "s_lap01.csv", drive(start_m=0.0, end_m=40.0))
    loader = LapLoader(WorkspaceState(tmp_path))
    listener = Listener(loader)
    loader.request(path)
    loader.shutdown()
    loader.request(path)
    assert loader.wait_idle(timeout_s=1.0)
    qapp.processEvents()

    assert listener.loaded == [] and listener.failed == [] and listener.batches == []


def test_garbage_is_never_collected_on_a_worker_thread(qapp, tmp_path: Path):
    # The collector runs on whichever thread trips its threshold, and a
    # worker that loads a lap is the one that does. What a collection frees
    # includes the widgets of windows closed earlier: destroyed on a worker,
    # Qt and Python wait for each other for ever (the worker for the GIL
    # inside ~QObject, the GUI thread for the lock ~QObject holds).
    paths = [write_capture(tmp_path / f"s_lap{i:02d}.csv", flying_lap()) for i in range(4)]
    settle_worker_gc()
    loader = LapLoader(WorkspaceState(tmp_path), max_workers=2)
    listener = Listener(loader)
    try:
        with eager_collector():
            loader.request_many(paths)
            assert not gc.isenabled(), "no automatic collection while laps are loading"
            freed_on = GarbageWitness.scatter()
            assert loader.wait_idle()
            assert gc.isenabled(), "the collector is back once the batch is announced"
            assert len(listener.loaded) == 4 and len(listener.batches) == 1
            # Collected, and by the GUI thread: when the pause ended.
            assert freed_on and set(freed_on) == {threading.main_thread()}

            # Closing the loader in the middle of a load ends the pause too.
            lap_cache.clear()
            loader.workspace.clear_cache()
            loader.request_many(paths)
            assert not gc.isenabled()
            loader.shutdown()
            assert gc.isenabled()
    finally:
        loader.shutdown()


def test_a_loader_deleted_while_loading_does_not_leave_the_collector_off(qapp, tmp_path: Path):
    from PySide6.QtCore import QCoreApplication, QEvent

    paths = [write_capture(tmp_path / f"s_lap{i:02d}.csv", flying_lap()) for i in range(2)]
    settle_worker_gc()
    with automatic_collector():
        loader = LapLoader(WorkspaceState(tmp_path))
        loader.request_many(paths)
        assert not gc.isenabled()
        # Deleted without shutdown(), as a window closed by a test is.
        loader.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        assert gc.isenabled()
