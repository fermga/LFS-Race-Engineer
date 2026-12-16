"""Loading captures that are not perfect (ERR-55).

A capture killed while it was being written, an empty file, a car whose
name looks like a number, a damaged track table: each of these used to
make the lap fail to load, or load as another car.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import lap_cache
from lfs_telemetry.telemetry.derived import (
    TEXT_COLUMNS,
    coerce_numeric_columns,
    enrich_dataframe,
)
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.observables import car_spec_for
from lfs_telemetry.telemetry.replay import _SCHEMA_HEADER
from lfs_telemetry.telemetry.track import loader
from tests.lap_builders import drive, write_capture


def _blackwood_frame(n: int = 150) -> pd.DataFrame:
    """A car that follows the centre line of Blackwood, node by node."""
    table = pd.read_csv(loader.find_racing_line_csv("BL1")).iloc[:n]
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 100,
            "pos_x": table["x_center_m"].to_numpy(),
            "pos_y": table["y_center_m"].to_numpy(),
            "pos_z": table["z_center_m"].to_numpy(),
            "speed_ms": 30.0,
            "indexed_distance_m": table["s_m"].to_numpy(),
            "car": "XFG",
            "ctx_track": "BL1",
        }
    )


# ---------------------------------------------------------------------------
# Rows that are not whole
# ---------------------------------------------------------------------------


def test_a_row_without_position_does_not_stop_the_track_channels(tmp_path: Path):
    frame = _blackwood_frame()
    frame.loc[70, ["pos_x", "pos_y"]] = np.nan
    lap = LapTelemetry.from_csv(write_capture(tmp_path / "x_lap01.csv", frame))

    enriched = lap.enriched  # used to raise ValueError: 'x' must be finite
    assert len(enriched) == len(frame)
    assert np.isnan(enriched["track_s_m"].iloc[70])
    assert enriched["segment_id"].iloc[70] == -1
    others = enriched["track_s_m"].drop(index=70)
    assert others.notna().all()
    # On the centre line: the projected position is the ruler, the offset zero.
    np.testing.assert_allclose(others, frame["indexed_distance_m"].drop(index=70), atol=0.05)
    assert enriched["track_offset_m"].drop(index=70).abs().max() < 0.05


@pytest.mark.parametrize("tail", ["-", "1e", "12", "\n"])
def test_the_half_written_last_row_of_a_killed_capture_is_a_missing_sample(
    tmp_path: Path, tail: str
):
    frame = drive(start_m=0.0, end_m=120.0, speed=lambda s: 30.0)
    path = write_capture(tmp_path / "killed_lap01.csv", frame)
    with path.open("a", encoding="utf-8", newline="") as fp:
        fp.write(f"9990,12.5,{tail}")  # time, ruler, and the start of the next number

    lap = LapTelemetry.from_csv(path)

    whole_rows = len(frame)
    assert len(lap.raw) in (whole_rows, whole_rows + 1)
    assert all(
        pd.api.types.is_numeric_dtype(lap.raw[c]) for c in lap.raw.columns if c not in TEXT_COLUMNS
    )
    np.testing.assert_allclose(lap.raw["speed_ms"].iloc[:whole_rows], 30.0)
    assert lap.summary["top_speed_kmh"] == pytest.approx(108.0)
    assert len(lap.enriched) == len(lap.raw)
    assert lap.facts.samples == len(lap.raw)


def test_a_header_repeated_in_the_middle_is_a_missing_sample(tmp_path: Path):
    # Two captures glued into one file.
    frame = drive(start_m=0.0, end_m=60.0, speed=lambda s: 30.0)
    path = tmp_path / "glued.csv"
    with path.open("w", encoding="utf-8", newline="") as fp:
        fp.write(_SCHEMA_HEADER + "\n")
        frame.to_csv(fp, index=False, lineterminator="\n")
        frame.to_csv(fp, index=False, lineterminator="\n")

    lap = LapTelemetry.from_csv(path)

    assert len(lap.raw) == 2 * len(frame) + 1
    assert pd.api.types.is_numeric_dtype(lap.raw["speed_ms"])
    assert int(lap.raw["speed_ms"].isna().sum()) == 1
    assert lap.raw["car"].iloc[0] == "XFG"
    assert len(lap.enriched) == len(lap.raw)


def test_numeric_columns_are_repaired_and_text_columns_left_alone():
    frame = pd.DataFrame(
        {
            "time_ms": ["0", "10", "time_ms", "30"],
            "speed_ms": ["1.5", "2.5", "speed_ms", "-"],
            "car": ["012345", "012345", "car", "012345"],
            "gear_label": ["R", "N", "1", "2"],
            "driver": ["ann", "bob", "cy", "di"],  # text nobody told us about
            "throttle": [0.1, 0.2, 0.3, 0.4],
        }
    )
    fixed = coerce_numeric_columns(frame)

    assert fixed is not frame and frame["speed_ms"].iloc[0] == "1.5"  # the input is untouched
    assert fixed["time_ms"].tolist()[:2] == [0, 10] and np.isnan(fixed["time_ms"].iloc[2])
    np.testing.assert_array_equal(fixed["speed_ms"].to_numpy(), [1.5, 2.5, np.nan, np.nan])
    assert fixed["car"].tolist() == frame["car"].tolist()
    assert fixed["gear_label"].tolist() == ["R", "N", "1", "2"]
    assert fixed["driver"].tolist() == ["ann", "bob", "cy", "di"]
    # Nothing to repair: the very same table comes back.
    clean = pd.DataFrame({"time_ms": [0, 10], "car": ["XFG", "XFG"]})
    assert coerce_numeric_columns(clean) is clean


def test_enrichment_takes_a_table_with_a_bad_cell(tmp_path: Path):
    path = write_capture(tmp_path / "x_lap01.csv", drive(start_m=0.0, end_m=60.0))
    with path.open("a", encoding="utf-8", newline="") as fp:
        fp.write("9990,12.5,1e")
    # As a script reads it with pandas alone: the cell that is not a number
    # turns its whole column into text.
    table = pd.read_csv(path, comment="#", encoding="utf-8-sig")
    assert not pd.api.types.is_numeric_dtype(table["speed_ms"])

    enriched = enrich_dataframe(table, car_spec_for("XFG"))
    assert len(enriched) == len(table)
    assert np.isnan(enriched["speed_ms"].iloc[-1])


# ---------------------------------------------------------------------------
# Files without samples
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("content", ["", _SCHEMA_HEADER + "\n", "header"])
def test_a_file_without_samples_is_an_empty_lap_not_an_error(tmp_path: Path, content: str):
    path = tmp_path / "nothing_lap01.csv"
    if content == "header":
        write_capture(path, drive(start_m=0.0, end_m=5.0).iloc[:0])
    else:
        path.write_text(content, encoding="utf-8")

    lap = LapTelemetry.from_csv(path)

    assert lap.is_empty
    assert lap.enriched.empty and len(lap.enriched) == 0
    assert lap.summary["samples"] == 0
    assert not lap.is_flying and not lap.axis.available
    assert lap.time_s.size == 0 and lap.lap_span is None
    # Nothing is derived from nothing, and nothing is cached for it.
    assert list(lap.enriched.columns) == list(lap.raw.columns)
    assert lap_cache.load(path) is None
    with_samples = write_capture(tmp_path / "ok.csv", drive(start_m=0.0, end_m=5.0))
    assert not LapTelemetry.from_csv(with_samples).is_empty


def test_enrichment_of_an_empty_table_is_the_empty_table():
    empty = pd.DataFrame({"time_ms": pd.Series(dtype=float), "speed_ms": pd.Series(dtype=float)})
    out = enrich_dataframe(empty)
    assert out.empty and list(out.columns) == ["time_ms", "speed_ms"]
    assert out is not empty


# ---------------------------------------------------------------------------
# The car is text
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("car", ["012345", "12e345", "000000", "DBF12E", "XFG"])
def test_a_mod_car_whose_id_looks_like_a_number_keeps_its_name(tmp_path: Path, car: str):
    frame = drive(start_m=0.0, end_m=60.0, car=car, track="BL1")
    lap = LapTelemetry.from_csv(write_capture(tmp_path / f"{car}_lap01.csv", frame))

    assert lap.raw["car"].iloc[0] == car
    assert lap.summary["car"] == car and lap.facts.car == car
    assert lap.track == "BL1"
    assert lap.car == car_spec_for(car)
    # Loaded again from the lap cache it is still that car.
    assert lap.enriched["car"].iloc[0] == car
    again = LapTelemetry.from_csv(lap.source_path)
    assert again.summary["car"] == car and again.enriched["car"].iloc[-1] == car


def test_a_cache_entry_written_with_the_car_as_a_number_is_not_used(tmp_path: Path):
    path = write_capture(tmp_path / "mod_lap01.csv", drive(start_m=0.0, end_m=60.0, car="012345"))
    # What an earlier version left in the cache: the car read as 12345,
    # which is what pandas makes of it when nobody says it is text.
    mistyped = pd.read_csv(path, comment="#", encoding="utf-8-sig")
    assert mistyped["car"].iloc[0] == 12345
    lap_cache.save(path, mistyped, mistyped.assign(marker=1.0), "whatever")

    lap = LapTelemetry.from_csv(path)
    assert lap.summary["car"] == "012345"
    assert "marker" not in lap.enriched.columns  # the stale enriched table went with it
    assert lap.enriched["car"].iloc[0] == "012345"


# ---------------------------------------------------------------------------
# The track table
# ---------------------------------------------------------------------------


def test_a_track_table_with_bad_cells_is_still_usable(tmp_path: Path):
    table = pd.read_csv(loader.find_racing_line_csv("BL1")).astype({"slope_pct": object})
    table.loc[5, "segment_id"] = np.nan
    table.loc[9, "slope_pct"] = "abc"
    damaged = tmp_path / "BL1_racing.csv"
    table.to_csv(damaged, index=False)

    geometry = loader.load_track_geometry("BL1", path=damaged)

    assert geometry is not None and geometry.num_nodes == len(table)
    assert geometry.segment_id[5] == -1 and geometry.segment_id.dtype == np.int64
    assert np.isnan(geometry.slope_pct[9]) and np.isfinite(geometry.slope_pct[10])
    values = geometry.lookup(geometry.xy[:20, 0], geometry.xy[:20, 1])
    assert np.isfinite(values["track_s_m"]).all()

    # A position that is not a number makes the table useless, not a crash.
    table.loc[3, "x_center_m"] = np.nan
    table.to_csv(damaged, index=False)
    assert loader.load_track_geometry("BL1", path=damaged) is None


def test_a_track_table_that_cannot_be_used_never_stops_a_lap_from_loading(
    tmp_path: Path, monkeypatch
):
    frame = _blackwood_frame(40)
    table = tmp_path / "BL1_racing.csv"
    table.write_text("not,a,table\n", encoding="utf-8")
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda track: table)

    def broken(track, *, path=None):
        raise RuntimeError("unexpected trouble with the table")

    monkeypatch.setattr(loader, "load_track_geometry", broken)
    monkeypatch.setattr(loader, "_CACHE", {})

    assert loader.cached_track_geometry("BL1") is None
    lap = LapTelemetry.from_csv(write_capture(tmp_path / "x_lap01.csv", frame))
    assert len(lap.enriched) == 40 and "track_s_m" not in lap.enriched.columns
    assert lap.track_length_m is None


# ---------------------------------------------------------------------------
# Enriching on worker threads (OPT-11)
# ---------------------------------------------------------------------------


def test_enrichment_does_not_swap_the_process_wide_warning_filters(monkeypatch):
    """Laps are enriched two at a time on worker threads.

    ``warnings.catch_warnings()`` replaces the filter list of the whole
    process while its block runs and puts the old one back afterwards;
    with two threads inside such a block, one of them loses its filters
    half way (and warnings leak to the console). The enrichment must
    silence pandas' fragmentation warning without doing that.
    """
    import warnings

    from pandas.errors import PerformanceWarning

    from lfs_telemetry.telemetry import derived
    from lfs_telemetry.telemetry.car_calibration import CarSpec
    from tests.lap_builders import schema_frame

    inside: list[list] = []
    real = derived._add_ground_speed

    def spy(df):
        inside.append(warnings.filters)
        return real(df)

    monkeypatch.setattr(derived, "_add_ground_speed", spy)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        current = warnings.filters
        out = enrich_dataframe(schema_frame(n=60), CarSpec())

    assert inside and inside[0] is current, "the filter list was replaced during the enrichment"
    assert len(out.columns) > 150  # enough single-column inserts to make pandas complain
    assert not [w for w in caught if issubclass(w.category, PerformanceWarning)]
