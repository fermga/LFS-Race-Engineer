"""Importing a RAF: sample rate, preamble, progress, cancellation, cost (OPT-16)."""

from __future__ import annotations

import os
import time

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.cli import main
from lfs_telemetry.telemetry import raf as raf_module
from lfs_telemetry.telemetry.csv_meta import read_preamble
from lfs_telemetry.telemetry.raf import (
    STAGE_CONVERT,
    STAGE_DONE,
    STAGE_READ,
    STAGE_WRITE,
    RafImportCancelled,
    import_raf,
    raf_table,
    raf_to_lap_csvs,
    read_raf,
    sample_step,
)
from tests.raf_builders import real_raf, synthetic_lap


def _read(path) -> pd.DataFrame:
    return pd.read_csv(path, comment="#", dtype={"car": str, "ctx_track": str})


# ---------------------------------------------------------------------------
# Sample rate
# ---------------------------------------------------------------------------


def test_default_import_is_100_hz_of_untouched_samples(tmp_path):
    """Every tenth block of a 1 kHz file, as it is: what OutSim would have sent."""
    lap = synthetic_lap(lap_time_s=12.0, block_ms=1.0)
    raf = lap.write(tmp_path / "lap.raf")

    result = import_raf(raf)

    assert result.source_blocks == 12_000
    assert result.block_interval_ms == pytest.approx(1.0)
    assert result.samples == 1_200
    assert result.sample_interval_ms == pytest.approx(10.0)
    table = _read(result.paths[0])
    assert len(table) == 1_200
    assert table["time_ms"].tolist() == list(range(0, 12_000, 10))
    kept = slice(None, None, 10)
    assert table["speed_ms"].to_numpy() == pytest.approx(lap.truth["speed"][kept], rel=1e-6)
    assert table["indexed_distance_m"].to_numpy() == pytest.approx(
        lap.truth["ruler"][kept], abs=1e-3
    )
    assert table["wheel_FL_vertical_load_n"].to_numpy() == pytest.approx(
        lap.truth["load_FL"][kept], rel=1e-5
    )
    # The rates are still taken from the neighbouring blocks of the file.
    assert table["ang_vel_z"].to_numpy()[1:-1] == pytest.approx(
        lap.truth["yaw_rate"][kept][1:-1], abs=0.01
    )


def test_every_block_is_kept_on_request(tmp_path):
    lap = synthetic_lap(lap_time_s=6.0, block_ms=1.0)
    raf = lap.write(tmp_path / "lap.raf")

    result = import_raf(raf, sample_rate_hz=None)

    assert result.samples == lap.num_blocks == 6_000
    assert result.sample_interval_ms == pytest.approx(1.0)
    table = _read(result.paths[0])
    assert len(table) == 6_000
    assert table["time_ms"].diff().dropna().eq(1).all()


def test_a_100_hz_file_is_written_block_by_block(tmp_path):
    lap = synthetic_lap(lap_time_s=6.0, block_ms=10.0, header_interval_ms=10)
    raf = lap.write(tmp_path / "old.raf")

    result = import_raf(raf)

    assert result.samples == lap.num_blocks == 600
    assert _read(result.paths[0])["time_ms"].tolist() == list(range(0, 6_000, 10))


@pytest.mark.parametrize(
    ("block_ms", "rate", "step"),
    [(1.0, 100.0, 10), (1.0, None, 1), (1.0, 0.0, 1), (1.0, 50.0, 20), (10.0, 100.0, 1)],
)
def test_sample_step(tmp_path, block_ms, rate, step):
    lap = synthetic_lap(lap_time_s=4.0, block_ms=block_ms)
    raf = read_raf(lap.write(tmp_path / "lap.raf"))
    assert sample_step(raf, rate) == step


def test_a_stepped_table_is_the_matching_rows_of_the_full_one(tmp_path):
    raf = read_raf(synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf"))

    full = raf_table(raf)
    tenth = raf_table(raf, step=10)

    pd.testing.assert_frame_equal(tenth, full.iloc[::10].reset_index(drop=True))


def test_raf_to_lap_csvs_takes_the_sample_rate(tmp_path):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")

    default = raf_to_lap_csvs(raf, out_dir=tmp_path / "a")
    full = raf_to_lap_csvs(raf, out_dir=tmp_path / "b", sample_rate_hz=None)

    assert len(_read(default[0])) == 400
    assert len(_read(full[0])) == 4_000


def test_full_rate_flag_of_the_command(tmp_path, capsys):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")

    assert main(["raf-import", str(raf), "--out-dir", str(tmp_path / "a")]) == 0
    assert "400 samples at 100 Hz, complete lap" in capsys.readouterr().out
    assert main(["raf-import", str(raf), "--out-dir", str(tmp_path / "b"), "--full-rate"]) == 0
    assert "4000 samples at 1000 Hz, complete lap" in capsys.readouterr().out
    assert len(_read(next((tmp_path / "b").glob("*.csv")))) == 4_000


# ---------------------------------------------------------------------------
# Preamble
# ---------------------------------------------------------------------------


def test_meta_line_describes_the_lap(tmp_path):
    lap = synthetic_lap(lap_time_s=6.0, car="LX4", short_track="AS3")
    result = import_raf(lap.write(tmp_path / "lap.raf"))

    preamble = read_preamble(result.paths[0])

    assert preamble.is_ours
    assert preamble.meta == {
        "kind": "import",
        "source": "raf",
        "samples": 600,
        "car": "LX4",
        "track": "AS3",
        "lap_index": 1,
        "lap_time_ms": 6000,
        "complete": True,
        "duration_s": 6.0,
    }
    lines = result.paths[0].read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# lfs-telemetry telemetry schema=")
    assert lines[1].startswith("# meta ")
    assert lines[2].startswith("time_ms,")


def test_an_unfinished_lap_is_marked_and_has_no_lap_time(tmp_path):
    """The header's lap time is not the time of a file that stops early."""
    lap = synthetic_lap(lap_time_s=8.0, blocks_written=7_000)
    result = import_raf(lap.write(tmp_path / "lap.raf"))

    meta = read_preamble(result.paths[0]).meta

    assert result.complete is False
    assert result.lap_time_ms is None
    assert meta["complete"] is False
    assert "lap_time_ms" not in meta
    assert meta["duration_s"] == 7.0
    assert meta["samples"] == 700


def test_a_car_id_that_looks_like_a_number_stays_text(tmp_path):
    """Mod ids are hex strings: ``012345`` and ``12e345`` are not numbers."""
    for car in ("012345", "12e345"):
        lap = synthetic_lap(lap_time_s=4.0, car=car)
        result = import_raf(lap.write(tmp_path / f"{car}.raf"), out_dir=tmp_path / car)

        assert result.paths[0].name == f"raf_Tester_BL1_{car}_lap01.csv"
        assert read_preamble(result.paths[0]).meta["car"] == car
        table = _read(result.paths[0])
        assert (table["car"] == car).all()


# ---------------------------------------------------------------------------
# Progress and cancellation
# ---------------------------------------------------------------------------


def test_progress_goes_from_0_to_1_through_the_stages(tmp_path):
    raf = synthetic_lap(lap_time_s=6.0).write(tmp_path / "lap.raf")
    seen: list[tuple[float, str]] = []

    import_raf(raf, sample_rate_hz=None, progress=lambda f, stage: seen.append((f, stage)))

    fractions = [f for f, _ in seen]
    stages = [stage for _, stage in seen]
    assert fractions[0] == 0.0
    assert fractions[-1] == 1.0
    assert fractions == sorted(fractions), "progress never goes back"
    assert list(dict.fromkeys(stages)) == [STAGE_READ, STAGE_CONVERT, STAGE_WRITE, STAGE_DONE]
    assert stages.count(STAGE_WRITE) >= 3, "writing reports as it goes"


def test_cancelling_while_writing_leaves_no_file(tmp_path):
    raf = synthetic_lap(lap_time_s=6.0).write(tmp_path / "lap.raf")
    out_dir = tmp_path / "out"
    writing = []

    def progress(fraction: float, stage: str) -> None:
        if stage == STAGE_WRITE and fraction > 0.5:
            writing.append(fraction)

    with pytest.raises(RafImportCancelled):
        import_raf(
            raf,
            out_dir,
            sample_rate_hz=None,
            progress=progress,
            cancelled=lambda: bool(writing),
        )

    assert writing, "the import was stopped half way through the file"
    assert list(out_dir.iterdir()) == [], "neither the lap nor a partial file"


def test_cancelling_before_the_start_reads_nothing(tmp_path):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")
    out_dir = tmp_path / "out"

    with pytest.raises(RafImportCancelled):
        import_raf(raf, out_dir, cancelled=lambda: True)

    assert not out_dir.exists()


def test_a_cancelled_import_keeps_the_lap_that_was_there(tmp_path):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")
    first = import_raf(raf, tmp_path / "out").paths[0]
    before = first.read_bytes()
    calls = iter([False, False, False, True])

    with pytest.raises(RafImportCancelled):
        import_raf(raf, tmp_path / "out", cancelled=lambda: next(calls, True))

    assert first.read_bytes() == before
    assert [p.name for p in (tmp_path / "out").iterdir()] == [first.name]


def test_a_failed_write_leaves_no_partial_file(tmp_path, monkeypatch):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")
    out_dir = tmp_path / "out"

    def refuse(src, dst):
        raise PermissionError("the lap is open in another program")

    monkeypatch.setattr(raf_module.os, "replace", refuse)
    with pytest.raises(PermissionError):
        import_raf(raf, out_dir)

    assert list(out_dir.iterdir()) == []


def test_nothing_to_write_is_a_result_not_an_error(tmp_path):
    lap = synthetic_lap(lap_time_s=8.0, blocks_written=2_000)
    out_dir = tmp_path / "out"
    seen: list[float] = []

    result = import_raf(
        lap.write(tmp_path / "lap.raf"), out_dir, progress=lambda f, _stage: seen.append(f)
    )

    assert result.paths == ()
    assert result.samples == 0
    assert "of a" in (result.skipped or "")
    assert seen[-1] == 1.0, "the caller's progress bar still reaches the end"
    assert not out_dir.exists()


# ---------------------------------------------------------------------------
# Cost
# ---------------------------------------------------------------------------


def test_a_full_1_khz_lap_imports_in_under_2_s_into_under_10_mb(tmp_path):
    """Acceptance of OPT-16, on a lap the size of a real one (90 s at 1 kHz)."""
    lap = synthetic_lap(lap_time_s=90.0, block_ms=1.0)
    raf = lap.write(tmp_path / "long.raf")
    assert raf.stat().st_size > 17_000_000

    # CPU time of this process: other test runs on the machine do not count.
    start = time.process_time()
    result = import_raf(raf)
    elapsed = time.process_time() - start

    assert result.samples == 9_000
    assert elapsed < 2.0, f"import took {elapsed:.2f} s of CPU"
    assert result.paths[0].stat().st_size < 10_000_000


def test_reading_does_not_copy_the_file_into_python_objects(tmp_path):
    """The blocks are a numpy view on the file's bytes, one record per block."""
    lap = synthetic_lap(lap_time_s=4.0)
    raf = read_raf(lap.write(tmp_path / "lap.raf"))

    assert isinstance(raf.blocks, np.ndarray)
    assert raf.blocks.dtype.itemsize == raf.header.block_size == 192
    assert raf.blocks.shape == (lap.num_blocks,)
    assert not raf.blocks.flags.owndata, "a view, not a copy"


def test_real_lap_imports_fast_and_small(tmp_path):
    raf = real_raf()

    start = time.process_time()
    result = import_raf(raf, tmp_path)
    elapsed = time.process_time() - start

    assert elapsed < 2.0, f"import took {elapsed:.2f} s of CPU"
    size = result.paths[0].stat().st_size
    assert size < 10_000_000
    assert result.complete
    assert result.sample_interval_ms == pytest.approx(10.0)
    meta = read_preamble(result.paths[0]).meta
    assert meta["lap_time_ms"] == result.header.lap_time_ms
    assert meta["samples"] == result.samples == len(_read(result.paths[0]))
    assert os.listdir(tmp_path) == [result.paths[0].name]
