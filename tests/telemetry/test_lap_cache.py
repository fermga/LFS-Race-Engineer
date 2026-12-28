"""The on-disk lap cache: validity, size limit and what it stores."""

from __future__ import annotations

import os
import pickle

import pandas as pd
import pytest

from lfs_telemetry.telemetry import lap_cache


def _csv(tmp_path, name="lap.csv", body="a,b\n1,2\n3,4\n"):
    p = tmp_path / name
    p.write_text(body)
    return p


def _frames():
    raw = pd.DataFrame({"a": [1, 3], "b": [2, 4]})
    enriched = raw.assign(c=[10, 20])
    return raw, enriched


def test_cache_lives_in_the_user_data_folder():
    from lfs_telemetry import user_dirs

    assert lap_cache.cache_dir() == user_dirs.data_dir() / "cache"


def test_save_then_load_roundtrip(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched, "sig-1")

    entry = lap_cache.load(src)

    assert entry is not None
    assert entry.signature == "sig-1"
    pd.testing.assert_frame_equal(entry.enriched, enriched)
    pd.testing.assert_frame_equal(entry.raw(), raw)


def test_only_the_enriched_frame_is_stored(tmp_path):
    """ERR-12: raw is recovered from enriched instead of being stored twice."""
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched, "sig")
    with open(next(lap_cache.cache_dir().glob("*.pkl")), "rb") as fp:
        payload = pickle.load(fp)
    assert "raw" not in payload
    assert payload["raw_columns"] == ["a", "b"]


def test_not_cached_when_enriched_lost_a_raw_column(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched.drop(columns=["b"]), "sig")
    assert lap_cache.load(src) is None


def test_miss_when_file_missing(tmp_path):
    assert lap_cache.load(tmp_path / "nope.csv") is None


def test_invalidates_on_size_change(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched)
    assert lap_cache.load(src) is not None

    src.write_text("a,b\n1,2\n3,4\n5,6\n")  # different bytes/size
    assert lap_cache.load(src) is None


def test_invalidates_on_mtime_change(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched)

    # Same size but different mtime → different key.
    new_mtime = src.stat().st_mtime_ns + 10_000_000_000  # +10s
    os.utime(src, ns=(new_mtime, new_mtime))
    assert lap_cache.load(src) is None


def test_corrupt_entry_is_dropped(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched)
    cache_file = next(lap_cache.cache_dir().glob("*.pkl"))
    cache_file.write_bytes(b"not a pickle")

    assert lap_cache.load(src) is None
    assert not cache_file.exists()  # dropped


def test_entry_in_another_payload_format_is_ignored(tmp_path):
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched)
    cache_file = next(lap_cache.cache_dir().glob("*.pkl"))
    with open(cache_file, "wb") as fp:
        pickle.dump({"format": 999, "raw": raw, "enriched": enriched}, fp)
    assert lap_cache.load(src) is None


def test_clear_removes_entries_and_reports_the_count(tmp_path):
    src1 = _csv(tmp_path, name="a.csv")
    src2 = _csv(tmp_path, name="b.csv", body="a,b\n9,8\n")
    raw, enriched = _frames()
    lap_cache.save(src1, raw, enriched)
    lap_cache.save(src2, raw, enriched)
    assert lap_cache.total_bytes() > 0

    assert lap_cache.clear() == 2
    assert lap_cache.total_bytes() == 0
    assert lap_cache.load(src1) is None


class _Unpicklable:
    """Stands in for a class that another pandas version cannot rebuild."""

    def __reduce__(self):
        return (_raise_attribute_error, ())


def _raise_attribute_error():
    raise AttributeError("Can't get attribute 'new_block' on module 'pandas'")


def test_load_treats_a_version_incompatible_pickle_as_a_miss(tmp_path):
    """ERR-11: pickles from another pandas fail with more than UnpicklingError."""
    src = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(src, raw, enriched)
    cache_file = next(lap_cache.cache_dir().glob("*.pkl"))
    cache_file.write_bytes(pickle.dumps(_Unpicklable()))

    assert lap_cache.load(src) is None
    assert not cache_file.exists(), "the unreadable entry must be dropped"

    # The next save/load cycle works again.
    lap_cache.save(src, raw, enriched)
    assert lap_cache.load(src) is not None


# --- size limit (ERR-12) ------------------------------------------------------


def _big_frames(rows: int = 20_000):
    raw = pd.DataFrame({"a": range(rows), "b": range(rows)})
    return raw, raw.assign(c=1.0, d=2.0)


def test_cache_is_bounded_and_drops_the_least_recently_used(tmp_path, monkeypatch):
    raw, enriched = _big_frames()
    sources = [_csv(tmp_path, name=f"lap{i}.csv", body=f"a,b\n{i},{i}\n") for i in range(6)]
    lap_cache.save(sources[0], raw, enriched)
    one = lap_cache.total_bytes()
    # Room for about three entries.
    monkeypatch.setenv("LFS_RACE_ENGINEER_CACHE_MB", str(3.5 * one / (1024 * 1024)))

    now = 1_700_000_000
    for i, src in enumerate(sources):
        lap_cache.save(src, raw, enriched)
        target = lap_cache.cache_dir() / lap_cache.CacheKey.for_path(src).filename()
        if target.exists():
            os.utime(target, (now + i, now + i))  # deterministic "last used" order

    assert lap_cache.total_bytes() <= lap_cache.max_bytes()
    assert lap_cache.load(sources[0]) is None, "the oldest entry is evicted first"
    assert lap_cache.load(sources[-1]) is not None, "the newest entry survives"


def test_a_hit_counts_as_use(tmp_path, monkeypatch):
    raw, enriched = _big_frames()
    old = _csv(tmp_path, name="old.csv", body="a,b\n0,0\n")
    mid = _csv(tmp_path, name="mid.csv", body="a,b\n1,1\n")
    new = _csv(tmp_path, name="new.csv", body="a,b\n2,2\n")
    past = 1_600_000_000
    for i, src in enumerate((old, mid)):
        lap_cache.save(src, raw, enriched)
        target = lap_cache.cache_dir() / lap_cache.CacheKey.for_path(src).filename()
        os.utime(target, (past + i, past + i))
    one = lap_cache.total_bytes() / 2
    assert lap_cache.load(old) is not None  # touching "old" makes "mid" the oldest

    monkeypatch.setenv("LFS_RACE_ENGINEER_CACHE_MB", str(2.9 * one / (1024 * 1024)))
    lap_cache.save(new, raw, enriched)

    assert lap_cache.load(mid) is None
    assert lap_cache.load(old) is not None


def test_limit_from_environment_and_bad_values(monkeypatch):
    monkeypatch.setenv("LFS_RACE_ENGINEER_CACHE_MB", "64")
    assert lap_cache.max_bytes() == 64 * 1024 * 1024
    monkeypatch.setenv("LFS_RACE_ENGINEER_CACHE_MB", "not-a-number")
    assert lap_cache.max_bytes() == 512 * 1024 * 1024


@pytest.mark.parametrize("value", ["inf", "-inf", "nan", "1e999", "Infinity"])
def test_a_limit_that_is_not_a_finite_number_is_the_default(monkeypatch, tmp_path, value):
    """``inf`` and ``nan`` are numbers to ``float``: opening a lap raised on saving it."""
    monkeypatch.setenv("LFS_RACE_ENGINEER_CACHE_MB", value)

    assert lap_cache.max_bytes() == 512 * 1024 * 1024

    path = _csv(tmp_path)
    raw, enriched = _frames()
    lap_cache.save(path, raw, enriched)
    assert lap_cache.load(path) is not None


# --- validity beyond the CSV itself (ERR-61) ----------------------------------

_LAP_CSV = (
    "# lfs-telemetry telemetry schema=1.1\n"
    "time_ms,car,ctx_track,speed_ms,heading,accel_x,accel_y,accel_z\n"
    + "".join(f"{i * 10},FBM,XX1,30.0,0.3,3.0,-8.0,0.0\n" for i in range(50))
)


@pytest.fixture
def count_enrich(monkeypatch):
    from lfs_telemetry.telemetry import lap as lap_mod

    calls = {"n": 0}
    real = lap_mod.enrich_dataframe

    def counting(df, spec):
        calls["n"] += 1
        return real(df, spec)

    monkeypatch.setattr(lap_mod, "enrich_dataframe", counting)
    return calls


def test_second_load_hits_the_cache_and_gives_the_same_frames(tmp_path, count_enrich):
    from lfs_telemetry.telemetry.lap import LapTelemetry

    csv = tmp_path / "lap.csv"
    csv.write_text(_LAP_CSV)

    first = LapTelemetry.from_csv(csv)
    enriched_first = first.enriched
    second = LapTelemetry.from_csv(csv)
    enriched_second = second.enriched

    assert count_enrich["n"] == 1
    pd.testing.assert_frame_equal(second.raw, first.raw)
    pd.testing.assert_frame_equal(enriched_second, enriched_first)


@pytest.mark.parametrize("change", ["append", "replace"])
def test_lazy_enrichment_never_stores_old_rows_under_a_new_csv_key(tmp_path, change):
    from lfs_telemetry.telemetry.lap import LapTelemetry

    csv = _csv(tmp_path, body=_LAP_CSV)
    old = LapTelemetry.from_csv(csv)
    if change == "append":
        with csv.open("a") as out:
            out.write("500,FBM,XX1,50.0,0.3,3.0,-8.0,0.0\n")
    else:
        # Same size, new timestamp, different readings.
        modified = csv.stat().st_mtime_ns + 10_000_000_000
        csv.write_text(_LAP_CSV.replace("30.0", "50.0"))
        os.utime(csv, ns=(modified, modified))

    assert old.enriched["speed_ms"].iloc[-1] == 30.0
    assert lap_cache.load(csv) is None
    current = LapTelemetry.from_csv(csv)
    assert len(current.raw) == (51 if change == "append" else 50)
    assert current.raw["speed_ms"].iloc[-1] == 50.0
    _ = current.enriched
    pd.testing.assert_frame_equal(LapTelemetry.from_csv(csv).raw, current.raw)


def test_a_warm_hit_recovers_the_raw_frame_only_once(tmp_path, monkeypatch):
    from lfs_telemetry.telemetry.lap import LapTelemetry

    csv = _csv(tmp_path, body=_LAP_CSV)
    first = LapTelemetry.from_csv(csv)
    _ = first.enriched
    raw = lap_cache.CacheEntry.raw
    calls = 0

    def counted(entry):
        nonlocal calls
        calls += 1
        return raw(entry)

    monkeypatch.setattr(lap_cache.CacheEntry, "raw", counted)
    pd.testing.assert_frame_equal(LapTelemetry.from_csv(csv).raw, first.raw)
    assert calls == 1


def test_changing_the_car_parameters_recomputes_the_derived_channels(tmp_path, count_enrich):
    """A calibration must not leave stale channels behind the cache."""
    import dataclasses

    from lfs_telemetry.telemetry.lap import LapTelemetry
    from lfs_telemetry.telemetry.observables import car_spec_for

    csv = tmp_path / "lap.csv"
    csv.write_text(_LAP_CSV)
    light = car_spec_for("FBM")
    heavy = dataclasses.replace(light, mass_kg=light.mass_kg * 2.0)

    a = LapTelemetry.from_csv(csv, car=light).enriched
    b = LapTelemetry.from_csv(csv, car=heavy).enriched
    again = LapTelemetry.from_csv(csv, car=heavy).enriched

    assert count_enrich["n"] == 2, "a different CarSpec is a miss; the same one is a hit"
    mass_dependent = [c for c in a.columns if c.startswith("transfer_") and "theoretical" in c]
    assert mass_dependent, "expected a mass-dependent derived channel in the frame"
    assert any(not a[c].equals(b[c]) for c in mass_dependent), "channels were not recomputed"
    pd.testing.assert_frame_equal(again, b)


def test_signature_depends_on_car_geometry_file_and_code(tmp_path, monkeypatch):
    from lfs_telemetry.telemetry.observables import car_spec_for
    from lfs_telemetry.telemetry.track import loader

    spec = car_spec_for("FBM")
    base = lap_cache.enrichment_signature(spec, "XX1")
    assert lap_cache.enrichment_signature(spec, "XX1") == base
    assert lap_cache.enrichment_signature(car_spec_for("XFG"), "XX1") != base

    geometry = tmp_path / "XX1_racing.csv"
    geometry.write_text("s_m\n0\n")
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda track: geometry)
    with_geometry = lap_cache.enrichment_signature(spec, "XX1")
    assert with_geometry != base
    geometry.write_text("s_m\n0\n1\n")  # regenerated racing line
    assert lap_cache.enrichment_signature(spec, "XX1") != with_geometry

    monkeypatch.setattr(lap_cache, "_code_token", lambda: "another-build")
    assert lap_cache.enrichment_signature(spec, "XX1") != with_geometry


def test_a_source_checkout_signs_every_module_the_derived_channels_come_from(monkeypatch):
    """``tyre_state.py`` was not signed: its lock-up and spin columns stayed stale."""
    import ast
    from pathlib import Path
    from types import SimpleNamespace

    from lfs_telemetry import build_info
    from lfs_telemetry.telemetry import derived

    checkout = SimpleNamespace(version="0.0.0", commit="")
    monkeypatch.setattr(build_info, "get_build_info", lambda: checkout)
    token = lap_cache._code_token()

    tree = ast.parse(Path(derived.__file__).read_text(encoding="utf-8"))
    imported = {
        node.module.replace(".", "/") + ".py"
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module
    }
    assert "tyre_state.py" in imported, "read from the imports of derived.py"
    assert sorted(name for name in imported if f"{name}:" not in token) == []


def test_an_edited_lap_is_not_written_back_under_the_files_key(tmp_path):
    from lfs_telemetry.telemetry.lap import LapTelemetry

    csv = tmp_path / "lap.csv"
    csv.write_text(_LAP_CSV)
    lap = LapTelemetry.from_csv(csv)
    lap.raw["speed_ms"] = 0.0
    lap.reset_cache()
    _ = lap.enriched  # recomputed from the edited frame

    fresh = LapTelemetry.from_csv(csv)
    assert float(fresh.raw["speed_ms"].iloc[0]) == 30.0


def test_a_lap_read_without_the_cache_neither_uses_it_nor_adds_to_it(tmp_path, count_enrich):
    """The reader that goes through every lap of a race must not fill the cache with them."""
    from lfs_telemetry.telemetry.lap import LapTelemetry

    csv = tmp_path / "lap.csv"
    csv.write_text(_LAP_CSV)

    passing = LapTelemetry.from_csv(csv, cache=False)
    enriched = passing.enriched
    assert count_enrich["n"] == 1
    assert lap_cache.total_bytes() == 0 and lap_cache.load(csv) is None

    kept = LapTelemetry.from_csv(csv)
    pd.testing.assert_frame_equal(kept.enriched, enriched)
    assert count_enrich["n"] == 2 and lap_cache.load(csv) is not None

    # A warm entry is not read either: the file is, and the entry stays as it was.
    again = LapTelemetry.from_csv(csv, cache=False)
    pd.testing.assert_frame_equal(again.enriched, enriched)
    assert count_enrich["n"] == 3
