"""``lfs-telemetry raf-import`` starts and converts a file (ERR-39)."""

from __future__ import annotations

from lfs_telemetry.cli import main
from tests.raf_builders import synthetic_lap


def test_raf_import_subcommand_writes_the_lap_csv(tmp_path, capsys):
    raf = synthetic_lap(lap_time_s=4.0, car="FBM").write(tmp_path / "stint.raf")
    out_dir = tmp_path / "laps"

    rc = main(["raf-import", str(raf), "--out-dir", str(out_dir)])

    captured = capsys.readouterr()
    assert rc == 0, captured.err
    written = sorted(out_dir.glob("*.csv"))
    assert [p.name for p in written] == ["raf_Tester_BL1_FBM_lap01.csv"]
    assert written[0].read_text(encoding="utf-8").startswith("# lfs-telemetry telemetry schema=")
    assert "lap 4.000 s" in captured.out
    assert str(written[0]) in captured.out


def test_raf_import_reports_a_missing_file(tmp_path, capsys):
    assert main(["raf-import", str(tmp_path / "nope.raf")]) == 2
    assert "does not exist" in capsys.readouterr().err


def test_raf_import_reports_a_file_that_is_not_a_raf(tmp_path, capsys):
    bogus = tmp_path / "bogus.raf"
    bogus.write_bytes(b"not a raf at all" * 100)

    assert main(["raf-import", str(bogus)]) == 2
    assert "LFSRAF" in capsys.readouterr().err


def test_raf_import_says_when_the_file_is_not_a_whole_lap(tmp_path, capsys):
    raf = synthetic_lap(lap_time_s=8.0, blocks_written=2000).write(tmp_path / "part.raf")

    assert main(["raf-import", str(raf), "--out-dir", str(tmp_path / "a")]) == 1
    assert "--keep-outlap" in capsys.readouterr().err

    rc = main(["raf-import", str(raf), "--out-dir", str(tmp_path / "b"), "--keep-outlap"])
    assert rc == 0
    assert len(list((tmp_path / "b").glob("*.csv"))) == 1


def test_raf_inspect_prints_what_was_detected(tmp_path, capsys):
    raf = synthetic_lap(lap_time_s=4.0).write(tmp_path / "lap.raf")

    assert main(["raf-import", str(raf), "--inspect", "2"]) == 0

    out = capsys.readouterr().out
    assert "block interval     = 1 ms (from lap_time)" in out
    assert "complete lap       = True" in out
    assert "--- block 1 @ file offset 1216 ---" in out
    assert not list(tmp_path.glob("*_raf_laps")), "--inspect writes nothing"
