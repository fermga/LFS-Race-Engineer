"""``lfs-telemetry raf-import`` starts and converts a file (ERR-39)."""

from __future__ import annotations

from lfs_telemetry.cli import main
from tests.test_raf_reader import _build_block, _build_header


def _write_raf(path) -> None:
    """One full lap over a 1000 m ruler, then a short in-lap fragment."""
    blocks = [_build_block(index_distance_m=i * 5.0, car_distance_m=i * 5.0) for i in range(200)]
    blocks += [
        _build_block(index_distance_m=i * 0.5, car_distance_m=1000.0 + i * 0.5) for i in range(220)
    ]
    header = _build_header(num_blocks=len(blocks), track_ruler_length_m=1000.0)
    path.write_bytes(header + b"".join(blocks))


def test_raf_import_subcommand_writes_lap_csvs(tmp_path, capsys):
    raf = tmp_path / "stint.raf"
    _write_raf(raf)
    out_dir = tmp_path / "laps"

    rc = main(["raf-import", str(raf), "--out-dir", str(out_dir)])

    assert rc == 0, capsys.readouterr().err
    written = sorted(out_dir.glob("*.csv"))
    assert len(written) == 1
    assert written[0].read_text(encoding="utf-8").startswith("# lfs-telemetry telemetry schema=")


def test_raf_import_reports_a_missing_file(tmp_path, capsys):
    assert main(["raf-import", str(tmp_path / "nope.raf")]) == 2
    assert "does not exist" in capsys.readouterr().err
