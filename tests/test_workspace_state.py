"""The in-memory lap cache of a workspace is small and tracks the files (OPT-01)."""

from __future__ import annotations

import os

from lfs_telemetry.app.state import WorkspaceState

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
