"""Per-lap files from a buffer of samples: ``write_per_lap_files``.

``skip_lap_indices`` names laps whose file is already on disk: they are
reported with ``rows=0`` and left alone, and the other laps keep their
numbers.
"""

from __future__ import annotations

from pathlib import Path

from lfs_telemetry.telemetry.lap_slicer import write_per_lap_files
from lfs_telemetry.telemetry.live import TelemetrySample
from tests._capture_sim import Drive, data_rows


def _three_lap_buffer() -> list[TelemetrySample]:
    """100 m to the line, three laps of 1000 m and 50 m more, without InSim."""
    drive = Drive(ctx=None)
    drive.run(100 + 3000 + 50)
    return drive.recorded()


def test_skip_lap_indices_skips_existing_files(tmp_path: Path) -> None:
    samples = _three_lap_buffer()
    first = write_per_lap_files(samples, out_dir=tmp_path, stem="cap", session_tag="t")
    lap_paths = {lap.lap_index: path for path, lap, _ in first}
    assert set(lap_paths) == {1, 2, 3}
    assert lap_paths[2].name == "cap_t_lap02.csv"

    # Tamper with lap 2 so that any rewrite would change its content.
    lap_paths[2].write_text("SENTINEL\n", encoding="utf-8")

    second = write_per_lap_files(
        samples, out_dir=tmp_path, stem="cap", session_tag="t", skip_lap_indices=[1, 2]
    )

    by_index = {lap.lap_index: (path, rows) for path, lap, rows in second}
    assert by_index[1][1] == 0
    assert by_index[2][1] == 0
    assert lap_paths[2].read_text(encoding="utf-8") == "SENTINEL\n"
    assert by_index[3][1] == 200
    assert len(data_rows(by_index[3][0])) == 200


def test_skip_lap_indices_does_not_shift_lap_numbering(tmp_path: Path) -> None:
    result = write_per_lap_files(
        _three_lap_buffer(), out_dir=tmp_path, stem="cap", skip_lap_indices=[1]
    )

    assert sorted(lap.lap_index for _, lap, _ in result) == [1, 2, 3]


def test_empty_skip_set_writes_everything(tmp_path: Path) -> None:
    result = write_per_lap_files(_three_lap_buffer(), out_dir=tmp_path / "new", stem="cap")

    assert [rows for _, _, rows in result] == [200, 200, 200]
    assert all(path.exists() for path, _, _ in result)


def test_the_pieces_that_are_not_laps_are_written_on_request(tmp_path: Path) -> None:
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 8 * 5)  # stops 0.8 s after the second crossing
    samples = drive.recorded()

    result = write_per_lap_files(samples, out_dir=tmp_path, stem="cap", include_out_lap=True)

    # The run to the line is written; the 8 samples after the last crossing
    # are too short to be a file, and take no number from anybody.
    assert [(path.name, lap.complete, rows) for path, lap, rows in result] == [
        ("cap_lap00.csv", False, 20),
        ("cap_lap01.csv", True, 200),
    ]
