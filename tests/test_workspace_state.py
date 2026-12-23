"""The in-memory lap cache of a workspace is small and tracks the files (OPT-01)."""

from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from lfs_telemetry.app.state import WorkspaceState
from lfs_telemetry.telemetry.lap import LapTelemetry

_LAP = (
    "# lfs-telemetry telemetry schema=1.1\n"
    "time_ms,car,ctx_track,speed_ms\n"
    "0,FBM,XX1,10.0\n10,FBM,XX1,11.0\n"
)


def _laps(tmp_path, n):
    out = []
    for i in range(n):
        p = tmp_path / f"lap{i:02d}.csv"
        p.write_text(_LAP)
        out.append(p)
    return out


def test_same_file_returns_the_same_object(tmp_path):
    ws = WorkspaceState(tmp_path)
    (lap,) = _laps(tmp_path, 1)
    assert ws.load_lap(lap) is ws.load_lap(lap)


def test_memory_cache_is_bounded_and_evicts_the_least_recently_used(tmp_path):
    ws = WorkspaceState(tmp_path, max_cached_laps=3)
    paths = _laps(tmp_path, 5)
    first = ws.load_lap(paths[0])
    ws.load_lap(paths[1])
    ws.load_lap(paths[2])
    assert ws.load_lap(paths[0]) is first  # refresh: now the most recent
    ws.load_lap(paths[3])  # evicts paths[1]
    ws.load_lap(paths[4])  # evicts paths[2]

    assert len(ws._lap_cache) == 3
    assert ws.load_lap(paths[0]) is first
    assert {k[0].name for k in ws._lap_cache} == {"lap00.csv", "lap03.csv", "lap04.csv"}


def test_a_rewritten_capture_is_loaded_again(tmp_path):
    ws = WorkspaceState(tmp_path)
    (lap,) = _laps(tmp_path, 1)
    old = ws.load_lap(lap)

    lap.write_text(_LAP + "20,FBM,XX1,12.0\n")
    later = lap.stat().st_mtime_ns + 5_000_000_000
    os.utime(lap, ns=(later, later))
    new = ws.load_lap(lap)

    assert new is not old
    assert len(new.raw) == 3
    assert len(ws._lap_cache) == 1, "the stale version is dropped"


def test_clear_cache_empties_memory(tmp_path):
    ws = WorkspaceState(tmp_path)
    (lap,) = _laps(tmp_path, 1)
    first = ws.load_lap(lap)
    ws.clear_cache()
    assert ws.load_lap(lap) is not first


@pytest.mark.parametrize("change", ["replace", "clear"])
def test_late_load_cannot_displace_a_newer_copy(tmp_path, monkeypatch, change):
    ws = WorkspaceState(tmp_path)
    (path,) = _laps(tmp_path, 1)
    parsed, release = threading.Event(), threading.Event()
    original = LapTelemetry.from_csv

    def read(cls, source):
        lap = original(source)
        if not parsed.is_set():
            parsed.set()
            assert release.wait(5)
        return lap

    monkeypatch.setattr(LapTelemetry, "from_csv", classmethod(read))
    with ThreadPoolExecutor(max_workers=1) as pool:
        old = pool.submit(ws.load_lap, path)
        try:
            assert parsed.wait(5)
            if change == "replace":
                path.write_text(_LAP + "20,FBM,XX1,12.0\n")
                latest = ws.load_lap(path)
            else:
                ws.clear_cache()
        finally:
            release.set()
        assert len(old.result().raw) == 2
    assert ws._loading == {}
    if change == "replace":
        assert ws.load_lap(path) is latest
        assert len(latest.raw) == 3
    else:
        assert not ws._lap_cache


def test_two_threads_asking_for_one_file_parse_it_once(tmp_path, monkeypatch):
    """OPT-11: simultaneous loads of one file are grouped."""
    import time

    (lap,) = _laps(tmp_path, 1)
    parsed: list[str] = []
    real = LapTelemetry.from_csv.__func__

    def slow_from_csv(cls, path, **kwargs):
        parsed.append(str(path))
        time.sleep(0.2)  # long enough for the other thread to arrive
        return real(cls, path, **kwargs)

    monkeypatch.setattr(LapTelemetry, "from_csv", classmethod(slow_from_csv))
    ws = WorkspaceState(tmp_path)
    results: list[object] = []
    threads = [threading.Thread(target=lambda: results.append(ws.load_lap(lap))) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert len(parsed) == 1
    assert len(results) == 4 and all(r is results[0] for r in results)
    assert ws._loading == {}, "no gate is left behind"


def test_a_load_that_fails_does_not_block_the_next_one(tmp_path):
    ws = WorkspaceState(tmp_path)
    missing = tmp_path / "later.csv"
    try:
        ws.load_lap(missing)
    except OSError:
        pass
    else:  # pragma: no cover
        raise AssertionError("loading a missing file must fail")
    assert ws._loading == {}
    missing.write_text(_LAP)
    assert len(ws.load_lap(missing).raw) == 2


def test_scan_lists_without_reading_and_refresh_reads(tmp_path):
    _laps(tmp_path, 2)
    ws = WorkspaceState(tmp_path)
    scan = ws.scan()
    assert len(scan.captures) == 2 and all(info.pending for info in scan.captures)
    assert len(scan.pending) == 2
    assert [info.samples for info in ws.refresh()] == [2, 2]
    assert ws.scan().pending == []
