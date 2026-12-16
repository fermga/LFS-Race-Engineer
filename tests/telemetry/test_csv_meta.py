"""The CSV preamble: schema line and ``# meta`` object (OPT-10)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry import csv_meta
from lfs_telemetry.telemetry.csv_meta import (
    Preamble,
    format_meta_line,
    parse_preamble,
    read_preamble,
)
from lfs_telemetry.telemetry.replay import _SCHEMA_HEADER, detect_schema_version, read_csv_dataframe


def write(path, *lines, encoding="utf-8"):
    path.write_text("\n".join(lines) + "\n", encoding=encoding)
    return path


def test_meta_line_is_one_ascii_line_and_round_trips():
    meta = {
        "kind": csv_meta.KIND_LAP,
        "samples": np.int64(10637),
        "lap_time_ms": 106580,
        "car": "XFG",
        "track": "BL1",
        "driver": "Jörg\nÑu",  # a writer may add keys; text may hold anything
        "complete": True,
        "duration_s": np.float32(106.5),
        "nothing": None,
    }
    line = format_meta_line(meta)
    assert line.startswith("# meta ") and "\n" not in line and line.isascii()
    back = parse_preamble(_SCHEMA_HEADER + "\n" + line + "\ntime_ms\n").meta
    assert back["samples"] == 10637 and back["driver"] == "Jörg\nÑu"
    assert back["duration_s"] == pytest.approx(106.5)
    assert "nothing" not in back


def test_values_json_cannot_hold_are_refused():
    with pytest.raises(TypeError):
        format_meta_line({"bad": object()})


def test_read_preamble_of_a_file_of_ours(tmp_path):
    path = write(
        tmp_path / "lap.csv",
        _SCHEMA_HEADER,
        format_meta_line({"samples": 2}),
        "time_ms,speed_ms",
        "0,1",
        "10,2",
    )
    pre = read_preamble(path)
    assert pre.is_ours and pre.schema_version == _SCHEMA_HEADER.split("=")[1]
    assert pre.meta == {"samples": 2}
    assert detect_schema_version(path) == pre.schema_version
    # The data readers skip both comment lines.
    assert read_csv_dataframe(path)["speed_ms"].tolist() == [1, 2]


def test_files_written_before_the_meta_line_existed(tmp_path):
    path = write(tmp_path / "old.csv", _SCHEMA_HEADER, "time_ms", "0")
    assert read_preamble(path) == Preamble(schema_version=_SCHEMA_HEADER.split("=")[1], meta={})


def test_byte_order_mark_is_ignored(tmp_path):
    path = write(
        tmp_path / "bom.csv",
        _SCHEMA_HEADER,
        format_meta_line({"car": "XFG"}),
        "time_ms",
        encoding="utf-8-sig",
    )
    assert read_preamble(path).meta == {"car": "XFG"}


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"time_ms,speed\n0,1\n",
        b"\xff\xfe\x00binary\x00\x01\x02",
        b"# someone else's comment\n# meta not json\na,b\n",
        b"# lfs-telemetry telemetry schema=3\n# meta [1, 2]\n# meta {broken\nx\n",
    ],
)
def test_foreign_or_damaged_files_never_raise(tmp_path, content):
    path = tmp_path / "x.csv"
    path.write_bytes(content)
    pre = read_preamble(path)
    assert pre.meta == {}
    assert pre.is_ours == content.startswith(b"# lfs-telemetry")


def test_a_meta_like_line_after_the_header_is_data_not_metadata():
    text = _SCHEMA_HEADER + "\ntime_ms\n" + format_meta_line({"samples": 9}) + "\n"
    assert parse_preamble(text).meta == {}


def test_only_the_start_of_the_file_is_read(tmp_path, monkeypatch):
    path = tmp_path / "big.csv"
    with path.open("w", encoding="utf-8", newline="\n") as fp:
        fp.write(_SCHEMA_HEADER + "\n" + format_meta_line({"samples": 200000}) + "\ntime_ms\n")
        fp.write("0\n" * 200000)

    sizes: list[int] = []
    real_open = Path.open

    class Recorder:
        def __init__(self, fp):
            self._fp = fp

        def read(self, size=-1):
            sizes.append(size)
            return self._fp.read(size)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self._fp.close()

    monkeypatch.setattr(Path, "open", lambda self, *a, **k: Recorder(real_open(self, *a, **k)))
    assert read_preamble(path).meta == {"samples": 200000}
    assert sizes and all(0 < size <= 16384 for size in sizes)
    assert sum(sizes) < path.stat().st_size / 10
