"""The numbers of a telemetry CSV: fewer digits, same values (OPT-06, OPT-07).

LFS sends 32-bit floats; they were written as 64-bit floats with 17
digits. Nine digits give the same 32-bit float back and a file a third
smaller. Reading skipped the preamble by treating ``#`` as a comment
character, which made pandas scan every cell: half of the reading time.
"""

from __future__ import annotations

import csv
import json
import struct

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.csv_meta import format_meta_line
from lfs_telemetry.telemetry.live import TelemetrySample
from lfs_telemetry.telemetry.protocol.packets import (
    WHEEL_ORDER,
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    OutSimWheel,
)
from lfs_telemetry.telemetry.replay import (
    SCHEMA_COLUMNS,
    SCHEMA_VERSION,
    TEXT_FIELDS,
    RowFormatter,
    read_csv_dataframe,
    read_csv_replay,
    write_csv_replay,
)
from tests._capture_sim import column, make_sample

_POSITIONS = ("pos_x", "pos_y", "pos_z")
_INTEGERS = {"time_ms", "gear", "og_flags", "dash_lights", "show_lights", "og_player_id"}


def _float32s(rng: np.random.Generator, n: int) -> list[float]:
    """Random 32-bit floats of every size, as Python floats."""
    bits = rng.integers(0, 2**32, size=n, dtype=np.uint64).astype(np.uint32)
    values = bits.view(np.float32)
    values = values[np.isfinite(values)]
    return [float(v) for v in values]


class _Values:
    """Hands out random wire values."""

    def __init__(self, seed: int) -> None:
        self.rng = np.random.default_rng(seed)
        self.pool = _float32s(self.rng, 4000)
        # Everyday magnitudes too: speeds, angles, forces.
        self.pool += [float(np.float32(x)) for x in self.rng.normal(0.0, 50.0, 2000)]
        self.pool += [float(np.float32(x)) for x in self.rng.uniform(-1.0, 1.0, 2000)]
        self.pool += [0.0, -0.0, 1.0, float(np.float32(0.1)), float(np.float32(1e-45))]

    def f(self) -> float:
        return self.pool[int(self.rng.integers(len(self.pool)))]

    def vec(self) -> tuple[float, float, float]:
        return (self.f(), self.f(), self.f())

    def pos(self) -> tuple[float, float, float]:
        ints = self.rng.integers(-(2**31), 2**31, size=3)
        return tuple(int(i) / 65536.0 for i in ints)  # type: ignore[return-value]

    def byte(self) -> int:
        return int(self.rng.integers(256))


def _random_sample(values: _Values, time_ms: int) -> TelemetrySample:
    outsim = OutSimPacket(
        time_ms=time_ms,
        ang_vel=values.vec(),
        heading=values.f(),
        pitch=values.f(),
        roll=values.f(),
        accel=values.vec(),
        vel=values.vec(),
        pos=values.pos(),
    )
    outgauge = OutGaugePacket(
        time_ms=time_ms,
        car="XFG",
        flags=values.byte(),
        gear=values.byte() % 8,
        player_id=values.byte(),
        speed_ms=values.f(),
        rpm=values.f(),
        turbo_bar=values.f(),
        eng_temp_c=values.f(),
        fuel=values.f(),
        oil_pressure_bar=values.f(),
        oil_temp_c=values.f(),
        dash_lights=values.byte(),
        show_lights=values.byte(),
        throttle=values.f(),
        brake=values.f(),
        clutch=values.f(),
        display1="",
        display2="",
    )
    wheels = [
        OutSimWheel(
            susp_deflect_m=values.f(),
            steer_rad=values.f(),
            x_force_n=values.f(),
            y_force_n=values.f(),
            vertical_load_n=values.f(),
            ang_vel_rads=values.f(),
            lean_rel_road_rad=values.f(),
            air_temp_c=values.byte(),
            slip_fraction_byte=values.byte(),
            touching=values.byte() % 2,
            slip_ratio=values.f(),
            tan_slip_angle=values.f(),
        )
        for _ in WHEEL_ORDER
    ]
    outsim2 = OutSimPack2(
        opts=0x1FF,
        time_ms=time_ms,
        throttle=values.f(),
        brake=values.f(),
        input_steer=values.f(),
        clutch=values.f(),
        handbrake=values.f(),
        engine_ang_vel_rads=values.f(),
        max_torque_at_vel_nm=values.f(),
        current_lap_dist_m=values.f(),
        indexed_distance_m=values.f(),
        wheels=wheels,
        steer_torque_nm=values.f(),
    )
    return TelemetrySample(time_ms=time_ms, outsim=outsim, outgauge=outgauge, outsim2=outsim2)


def _float_columns() -> list[str]:
    return [
        name
        for name in SCHEMA_COLUMNS
        if not name.startswith("ctx_")
        and name not in TEXT_FIELDS
        and name not in _INTEGERS
        and name not in _POSITIONS
        and not name.endswith(("_air_temp_c", "_touching", "_slip_fraction"))
    ]


def _bits(values) -> np.ndarray:
    return np.asarray(values, dtype=np.float32).view(np.uint32)


@pytest.fixture
def random_file(tmp_path):
    values = _Values(seed=20260705)
    samples = [_random_sample(values, 1000 + 10 * i) for i in range(400)]
    path = tmp_path / "random.csv"
    assert write_csv_replay(path, samples) == 400
    return path, samples


def test_every_float_comes_back_as_the_same_32_bit_float(random_file):
    path, samples = random_file
    frame = read_csv_dataframe(path)

    again = list(read_csv_replay(path))

    floats = _float_columns()
    assert len(floats) == 68
    wrote = pd.DataFrame(
        [dict(zip(SCHEMA_COLUMNS, _cells(sample), strict=True)) for sample in samples]
    )
    for name in floats:
        original = [float(cell) for cell in wrote[name]]
        assert (_bits(frame[name]) == _bits(original)).all(), name
    # The object reader gives back the very samples.
    for before, after in zip(samples, again, strict=True):
        assert after.outsim == before.outsim
        assert after.outsim2 == OutSimPack2(
            opts=0,
            time_ms=before.time_ms,
            **{
                field: getattr(before.outsim2, field)
                for field in (
                    "throttle",
                    "brake",
                    "input_steer",
                    "clutch",
                    "handbrake",
                    "engine_ang_vel_rads",
                    "max_torque_at_vel_nm",
                    "current_lap_dist_m",
                    "indexed_distance_m",
                    "wheels",
                    "steer_torque_nm",
                )
            },
        )
        assert after.outgauge == before.outgauge


def _cells(sample: TelemetrySample) -> list[str]:
    return next(csv.reader([RowFormatter().line(sample)]))


def test_the_written_float_is_the_wire_value_not_an_approximation(random_file):
    """Checked against the packets, not against what the writer wrote."""
    path, samples = random_file
    frame = read_csv_dataframe(path)

    assert (_bits(frame["vel_y"]) == _bits([s.outsim.vel[1] for s in samples])).all()
    assert (_bits(frame["rpm"]) == _bits([s.outgauge.rpm for s in samples])).all()
    loads = [s.outsim2.wheels[2].vertical_load_n for s in samples]
    assert (_bits(frame["wheel_FL_vertical_load_n"]) == _bits(loads)).all()
    as_double = frame["wheel_FL_vertical_load_n"].to_numpy()
    assert np.allclose(as_double, loads, rtol=5e-9, atol=0.0)


def test_positions_and_slip_fractions_give_back_the_wire_integers(random_file):
    path, samples = random_file
    frame = read_csv_dataframe(path)

    for axis, name in enumerate(_POSITIONS):
        sent = [round(s.outsim.pos[axis] * 65536) for s in samples]
        assert np.rint(frame[name].to_numpy() * 65536).astype(np.int64).tolist() == sent
        assert np.abs(frame[name] - [s.outsim.pos[axis] for s in samples]).max() < 1e-6
    for index, corner in enumerate(WHEEL_ORDER):
        sent = [s.outsim2.wheels[index].slip_fraction_byte for s in samples]
        cells = frame[f"wheel_{corner}_slip_fraction"].to_numpy()
        assert np.rint(cells * 255).astype(int).tolist() == sent


def _without_created(path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[1].startswith("# meta ")
    meta = json.loads(lines[1][len("# meta ") :])
    assert meta.pop("created_utc")
    return [lines[0], json.dumps(meta, sort_keys=True), *lines[2:]]


def test_writing_what_was_read_gives_the_same_file(random_file, tmp_path):
    path, _samples = random_file

    again = tmp_path / "again.csv"
    write_csv_replay(again, read_csv_replay(path))

    # Everything but the time of writing in the "# meta" line.
    assert _without_created(again) == _without_created(path)


def test_a_row_is_a_third_shorter_than_with_17_digits():
    values = _Values(seed=7)
    new = old = 0
    for i in range(200):
        sample = _random_sample(values, i)
        for name, cell in zip(SCHEMA_COLUMNS, _cells(sample), strict=True):
            new += len(cell) + 1
            is_float = name in _float_columns() or name in _POSITIONS
            old += (len(repr(float(np.float32(float(cell))))) if is_float else len(cell)) + 1

    assert new < 0.75 * old


def test_cells_are_as_short_as_they_can_be(tmp_path):
    sample = make_sample(1234, ruler_m=250.0)
    sample.outsim.pos = (1.5, -2.0, 123456 / 65536)

    cells = dict(zip(SCHEMA_COLUMNS, _cells(sample), strict=True))

    assert cells["time_ms"] == "1234"
    assert cells["vel_y"] == "50" and cells["accel_z"] == "9.75"
    assert (cells["pos_x"], cells["pos_y"], cells["pos_z"]) == ("1.5", "-2.0", "1.883789")
    assert cells["wheel_RL_slip_fraction"] == "0.0392"  # the byte 10
    assert cells["indexed_distance_m"] == "250"
    assert cells["wheel_RL_lean_rel_road_rad"] == "-0.0199999996"  # float32(-0.02)
    assert cells["gear"] == "3" and cells["wheel_RL_touching"] == "1"


def test_not_a_number_and_infinity_survive(tmp_path):
    sample = make_sample(0)
    sample.outsim.vel = (float("nan"), float("inf"), float("-inf"))
    path = tmp_path / "odd.csv"
    write_csv_replay(path, [sample])

    frame = read_csv_dataframe(path)
    (back,) = read_csv_replay(path)

    assert np.isnan(frame["vel_x"][0])
    assert frame["vel_y"][0] == np.inf and frame["vel_z"][0] == -np.inf
    assert np.isnan(back.outsim.vel[0]) and back.outsim.vel[1:] == (np.inf, -np.inf)


def test_the_schema_version_is_unchanged():
    assert SCHEMA_VERSION == "1.1"


# ---------------------------------------------------------------------------
# Files written before
# ---------------------------------------------------------------------------


def _old_style_file(path, samples: list[TelemetrySample]) -> None:
    """Write ``samples`` the way the previous version did: 17 digits."""
    with path.open("w", newline="", encoding="utf-8") as fp:
        fp.write("# lfs-telemetry telemetry schema=1.1\n")
        writer = csv.writer(fp)
        writer.writerow(SCHEMA_COLUMNS)
        for sample in samples:
            row = []
            for name, cell in zip(SCHEMA_COLUMNS, _cells(sample), strict=True):
                if name in _POSITIONS:
                    row.append(repr(sample.outsim.pos[_POSITIONS.index(name)]))
                elif name.endswith("_slip_fraction"):
                    wheel = sample.outsim2.wheels[WHEEL_ORDER.index(name.split("_")[1])]
                    row.append(repr(wheel.slip_fraction))
                elif name in _float_columns() and cell:
                    row.append(repr(struct.unpack("<f", struct.pack("<f", float(cell)))[0]))
                else:
                    row.append(cell)
            writer.writerow(row)


def test_old_files_read_the_same_as_new_ones(tmp_path, random_file):
    new_path, samples = random_file
    old_path = tmp_path / "old.csv"
    _old_style_file(old_path, samples)
    assert old_path.stat().st_size > 1.3 * new_path.stat().st_size

    old = read_csv_dataframe(old_path)
    new = read_csv_dataframe(new_path)

    assert list(old.columns) == list(new.columns)
    for name in _float_columns():
        assert (_bits(old[name]) == _bits(new[name])).all(), name
    # The object reader gives the same samples from either file.
    assert list(read_csv_replay(old_path)) == list(read_csv_replay(new_path))


# ---------------------------------------------------------------------------
# Reading (OPT-07)
# ---------------------------------------------------------------------------


def _write(path, text: str) -> None:
    path.write_bytes(text.encode("utf-8"))


def test_a_hash_in_a_text_cell_does_not_cut_the_row(tmp_path):
    path = tmp_path / "hash.csv"
    _write(
        path,
        "# lfs-telemetry telemetry schema=1.1\n"
        "time_ms,car,speed_ms,ctx_track\n"
        "0,AB#1,10.5,BL1\n"
        "10,#XYZ,11.5,BL#2\n",
    )

    frame = read_csv_dataframe(path)

    assert frame["car"].tolist() == ["AB#1", "#XYZ"]
    assert frame["speed_ms"].tolist() == [10.5, 11.5]
    assert frame["ctx_track"].tolist() == ["BL1", "BL#2"]


def test_car_ids_that_look_like_numbers_stay_text(tmp_path):
    """A mod's id is six hexadecimal digits: ``012345``, ``12e345``..."""
    path = tmp_path / "mods.csv"
    _write(path, "time_ms,car,ctx_view_car\n0,012345,12e345\n10,012345,12e345\n")

    frame = read_csv_dataframe(path)

    assert frame["car"].tolist() == ["012345", "012345"]
    assert frame["ctx_view_car"].tolist() == ["12e345", "12e345"]
    assert pd.api.types.is_integer_dtype(frame["time_ms"])


def test_text_columns_are_text_even_when_empty(tmp_path):
    path = tmp_path / "plain.csv"
    write_csv_replay(path, [make_sample(0), make_sample(10)])  # no InSim: ctx_* empty

    frame = read_csv_dataframe(path)

    assert frame["ctx_track"].isna().all()
    assert not pd.api.types.is_numeric_dtype(frame["ctx_track"])
    assert frame["car"].tolist() == ["XFG", "XFG"]
    assert pd.api.types.is_integer_dtype(frame["gear"])


def test_a_float_column_of_whole_numbers_is_still_a_float_column(tmp_path):
    """50 m/s is written as ``50``; the column must not turn into integers."""
    path = tmp_path / "whole.csv"
    write_csv_replay(path, [make_sample(0), make_sample(10)])
    assert column(path, "vel_y") == ["50", "50"] and column(path, "brake") == ["0", "0"]

    frame = read_csv_dataframe(path)

    for name in ("vel_y", "brake", "pos_z", "wheel_RL_vertical_load_n", "indexed_distance_m"):
        assert frame[name].dtype == np.float64, name
    assert pd.api.types.is_integer_dtype(frame["wheel_RL_touching"])
    assert pd.api.types.is_integer_dtype(frame["time_ms"])


@pytest.mark.parametrize(
    "preamble",
    [
        "",
        "# lfs-telemetry telemetry schema=1.1\n",
        "# lfs-telemetry telemetry schema=1.1\n" + format_meta_line({"kind": "lap"}) + "\n",
        "\ufeff# lfs-telemetry telemetry schema=1.1\n",
        "# one\n# two\n# three\n",
    ],
)
def test_any_number_of_preamble_lines_is_skipped(tmp_path, preamble):
    path = tmp_path / "pre.csv"
    _write(path, preamble + "time_ms,speed_ms\r\n0,1.5\r\n10,2.5\r\n")

    frame = read_csv_dataframe(path)

    assert list(frame.columns) == ["time_ms", "speed_ms"]
    assert frame["speed_ms"].tolist() == [1.5, 2.5]


@pytest.mark.parametrize("tail", ["20,3", "20,-", "20,3.5e", "2"])
def test_a_last_row_cut_short_is_left_out(tmp_path, tail):
    path = tmp_path / "cut.csv"
    _write(path, "# lfs-telemetry telemetry schema=1.1\ntime_ms,speed_ms\n0,1.5\n10,2.5\n" + tail)

    frame = read_csv_dataframe(path)

    assert frame["time_ms"].tolist() == [0, 10]
    assert frame["speed_ms"].tolist() == [1.5, 2.5]


def test_an_empty_capture_reads_as_an_empty_table(tmp_path):
    path = tmp_path / "empty.csv"
    write_csv_replay(path, [])

    frame = read_csv_dataframe(path)

    assert list(frame.columns) == list(SCHEMA_COLUMNS) and len(frame) == 0


def test_a_text_cell_with_a_comma_or_a_quote_is_quoted(tmp_path):
    sample = make_sample(0)
    sample.outgauge.car = 'A,"B'
    path = tmp_path / "quoted.csv"
    write_csv_replay(path, [sample])

    assert column(path, "car") == ['A,"B']
    assert read_csv_dataframe(path)["car"].tolist() == ['A,"B']
    assert next(read_csv_replay(path)).outgauge.car == 'A,"B'


# ---------------------------------------------------------------------------
# The real lap
# ---------------------------------------------------------------------------


def test_the_real_lap_is_a_third_smaller_and_reads_the_same(tmp_path):
    from tests.synth import real_lap_csv

    original = real_lap_csv()  # written with 17 digits

    compact = tmp_path / "compact.csv"
    rows = write_csv_replay(compact, read_csv_replay(original))

    assert rows == 10637
    assert compact.stat().st_size < 0.70 * original.stat().st_size
    old = read_csv_dataframe(original)
    new = read_csv_dataframe(compact)
    assert list(new.columns)[:112] == list(old.columns)
    for name in old.columns:
        if name in TEXT_FIELDS or old[name].isna().all():
            continue
        if pd.api.types.is_integer_dtype(old[name]):
            assert old[name].tolist() == new[name].tolist(), name
        elif name in _POSITIONS:
            assert (np.rint(old[name] * 65536) == np.rint(new[name] * 65536)).all(), name
        elif name.endswith("_slip_fraction"):
            assert (np.rint(old[name] * 255) == np.rint(new[name] * 255)).all(), name
        else:
            assert (_bits(old[name]) == _bits(new[name])).all(), name
    assert old["car"].tolist() == new["car"].tolist()


def test_the_schema_has_public_names_and_the_private_ones_still_work():
    """Other modules imported ``_FIELDS`` and ``_SCHEMA_HEADER``, private names."""
    from lfs_telemetry.telemetry import replay

    assert f"# lfs-telemetry telemetry schema={SCHEMA_VERSION}" == replay.SCHEMA_HEADER
    assert isinstance(replay.SCHEMA_COLUMNS, tuple)
    assert replay.SCHEMA_COLUMNS[0] == "time_ms" and len(set(replay.SCHEMA_COLUMNS)) == len(
        replay.SCHEMA_COLUMNS
    )
    formatter = RowFormatter()
    assert formatter.schema_line == replay.SCHEMA_HEADER + "\n"
    assert formatter.header_line.strip().split(",") == list(replay.SCHEMA_COLUMNS)
    # The old names, for the code that has not been switched yet.
    assert replay._SCHEMA_HEADER == replay.SCHEMA_HEADER
    assert list(replay.SCHEMA_COLUMNS) == replay._FIELDS
