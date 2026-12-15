"""A CSV that is not ours must never break the workspace scan (ERR-41)."""

from __future__ import annotations

import pandas as pd

from lfs_telemetry.telemetry.catalog import discover_captures, inspect_capture
from lfs_telemetry.telemetry.replay import (
    _SCHEMA_HEADER,
    detect_schema_version,
    read_csv_dataframe,
)

_CAPTURE = (
    f"{_SCHEMA_HEADER}\n"
    "time_ms,car,ctx_track,current_lap_dist_m,speed_ms\n"
    "0,XFG,BL1,0.0,10.0\n"
    "10,XFG,BL1,0.1,10.0\n"
    "20,XFG,BL1,0.2,10.0\n"
)


def test_scan_skips_a_csv_in_another_encoding(tmp_path):
    (tmp_path / "ours.csv").write_text(_CAPTURE, encoding="utf-8")
    # A spreadsheet export in cp1252 with bytes that are invalid UTF-8.
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "gastos.csv").write_bytes("año;señal;€\n2026;sí;10\n".encode("cp1252"))

    items = discover_captures(tmp_path)

    assert [i.path.name for i in items] == ["ours.csv"]
    assert items[0].samples == 3


def test_foreign_file_alone_yields_none_not_an_exception(tmp_path):
    foreign = tmp_path / "other.csv"
    foreign.write_bytes(b"\xff\xfe\x00garbage\x85\x90\n1,2\n")
    assert inspect_capture(foreign) is None
    assert detect_schema_version(foreign) is None


def test_capture_saved_with_a_byte_order_mark_is_listed_and_loads(tmp_path):
    bom = tmp_path / "resaved.csv"
    bom.write_text(_CAPTURE, encoding="utf-8-sig")

    items = discover_captures(tmp_path)

    assert [i.path.name for i in items] == ["resaved.csv"]
    assert items[0].car == "XFG"
    assert items[0].track == "BL1"
    assert detect_schema_version(bom) == _SCHEMA_HEADER.split("=", 1)[1]
    df = read_csv_dataframe(bom)
    assert isinstance(df, pd.DataFrame)
    assert list(df["time_ms"]) == [0, 10, 20]
