"""CSV replay: persist live captures and replay them offline.

The CSV schema is kept stable so that captures from earlier runs remain
compatible with newer analyzer versions. One row per fused sample.

The schema additionally covers extended OutSim (per-wheel) and InSim
race-context columns; these are written empty when not available, and the
reader tolerates older CSVs that lack them.
"""

from __future__ import annotations

import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

from .csv_meta import SCHEMA_PREFIX, read_preamble
from .live import ContextSnapshot, TelemetrySample
from .protocol.packets import (
    WHEEL_ORDER,
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    OutSimWheel,
)

# Bumped whenever the canonical column set changes. Old readers ignore the
# preamble comment line; new readers can warn or migrate as needed.
SCHEMA_VERSION = "1.1"
_SCHEMA_HEADER = f"{SCHEMA_PREFIX}{SCHEMA_VERSION}"


# CORNERS used in the CSV column names: F[L/R] / R[L/R].
_WHEEL_FIELDS = (
    "susp_deflect_m",
    "vertical_load_n",
    "slip_ratio",
    "tan_slip_angle",
    "x_force_n",
    "y_force_n",
    "ang_vel_rads",
    "lean_rel_road_rad",
    "air_temp_c",
    "slip_fraction",
    "touching",
    "steer_rad",
)

_RACE_FIELDS = (
    "ctx_track",
    "ctx_weather",
    "ctx_wind",
    "ctx_view_plid",
    "ctx_view_car",
    "ctx_race_in_progress",
    "ctx_race_laps",
    "ctx_qual_minutes",
    "ctx_lfs_version",
    "ctx_view_lap_count",
    "ctx_view_last_lap_ms",
    "ctx_view_last_split1_ms",
    "ctx_view_last_split2_ms",
    "ctx_view_last_split3_ms",
    "ctx_view_last_hlv_code",
    "ctx_view_last_hlv_name",
    "ctx_view_last_hlv_speed_ms",
    "ctx_view_handicap_mass_kg",
    "ctx_view_handicap_t_res",
    "ctx_view_tyre_compounds",
    "ctx_obh_count",
    "ctx_pit_stop_count",
    "ctx_session_generation",
)

_OUTSIM2_FIELDS = (
    "current_lap_dist_m",
    "indexed_distance_m",
    "steer_torque_nm",
    "engine_ang_vel_rads",
    "max_torque_at_vel_nm",
    "input_throttle",
    "input_brake",
    "input_steer",
    "input_clutch",
    "input_handbrake",
)


def _wheel_columns() -> list[str]:
    cols: list[str] = []
    for c in WHEEL_ORDER:
        for f in _WHEEL_FIELDS:
            cols.append(f"wheel_{c}_{f}")
    return cols


_FIELDS = [
    "time_ms",
    # OutSim
    "ang_vel_x",
    "ang_vel_y",
    "ang_vel_z",
    "heading",
    "pitch",
    "roll",
    "accel_x",
    "accel_y",
    "accel_z",
    "vel_x",
    "vel_y",
    "vel_z",
    "pos_x",
    "pos_y",
    "pos_z",
    # OutGauge
    "car",
    "gear",
    "speed_ms",
    "rpm",
    "throttle",
    "brake",
    "clutch",
    "fuel",
    "eng_temp_c",
    "oil_temp_c",
    "oil_pressure_bar",
    "turbo_bar",
    "og_flags",
    "dash_lights",
    "show_lights",
    "og_player_id",
    # OutSimPack2 scalar extensions
    *_OUTSIM2_FIELDS,
    # OutSimPack2 per-wheel (4 × 12 = 48 columns)
    *_wheel_columns(),
    # InSim race context snapshot
    *_RACE_FIELDS,
]


class _Echo:
    """A "file" for :func:`csv.writer` that hands the text back instead."""

    @staticmethod
    def write(text: str) -> str:
        return text


class RowFormatter:
    """Turns samples into the lines of a telemetry CSV.

    One formatter serves one writer: it is not safe to share between
    threads. ``head`` is what a file starts with (the schema line and the
    column header); :meth:`line` gives the row of a sample, line ending
    included.
    """

    def __init__(self) -> None:
        self._writer = csv.writer(_Echo())
        self.head: str = _SCHEMA_HEADER + "\n" + self._writer.writerow(_FIELDS)

    def line(self, sample: TelemetrySample) -> str:
        """The CSV row of ``sample``; ``ValueError`` if it is not complete."""
        row = _sample_to_row(sample)
        return self._writer.writerow([row[name] for name in _FIELDS])


def write_csv_replay(path: str | Path, samples: Iterable[TelemetrySample]) -> int:
    """Write fused samples to ``path`` and return the row count.

    The first line is a ``# lfs-telemetry telemetry schema=<v>`` comment that
    :func:`csv.DictReader` and :func:`pandas.read_csv` (with the helper
    :func:`read_csv_dataframe` below) both skip transparently.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    formatter = RowFormatter()
    rows = 0
    with path.open("w", newline="", encoding="utf-8") as fp:
        fp.write(formatter.head)
        for sample in samples:
            if not sample.is_complete:
                continue
            fp.write(formatter.line(sample))
            rows += 1
    return rows


def read_csv_replay(path: str | Path) -> Iterator[TelemetrySample]:
    """Stream fused samples back from a previously captured CSV.

    Every column is restored, the race context included (as the
    ``context`` of each sample), so that writing the samples again gives
    the same rows. A last row cut short (a capture that was killed) is
    left out.
    """
    path = Path(path)
    with path.open("r", newline="", encoding="utf-8-sig") as fp:
        reader = csv.DictReader(_iter_no_preamble(fp))
        columns = len(reader.fieldnames or ())
        for row in reader:
            if None in row.values() or len(row) != columns:
                continue  # fewer cells than columns: a truncated row
            try:
                yield _row_to_sample(row)
            except ValueError:
                continue  # a number cut in the middle


def read_csv_dataframe(path: str | Path):
    """Load a captured CSV directly as a :class:`pandas.DataFrame`.

    Much faster than iterating :func:`read_csv_replay` when the consumer
    only needs a tabular view (plotting, MoTeC-style analyzers, ML).
    Pandas is imported lazily so the live capture path does not pay the
    cost.
    """
    import pandas as pd  # local import keeps the live path lightweight

    return pd.read_csv(path, comment="#", encoding="utf-8-sig")


def detect_schema_version(path: str | Path) -> str | None:
    """Return the schema version embedded in the CSV preamble, or ``None``
    if the file is not ours or predates schema versioning.
    """
    return read_preamble(path).schema_version


def _iter_no_preamble(fp):
    """Drop leading ``#``-prefixed lines so DictReader sees a normal CSV."""
    for line in fp:
        if not line.startswith("#"):
            yield line
            break
    yield from fp


def _sample_to_row(sample: TelemetrySample) -> dict[str, object]:
    os_pkt = sample.outsim
    og_pkt = sample.outgauge
    if os_pkt is None or og_pkt is None:
        raise ValueError("incomplete sample: outsim/outgauge are required to serialize a row")
    row: dict[str, object] = {
        "time_ms": sample.time_ms,
        "ang_vel_x": os_pkt.ang_vel[0],
        "ang_vel_y": os_pkt.ang_vel[1],
        "ang_vel_z": os_pkt.ang_vel[2],
        "heading": os_pkt.heading,
        "pitch": os_pkt.pitch,
        "roll": os_pkt.roll,
        "accel_x": os_pkt.accel[0],
        "accel_y": os_pkt.accel[1],
        "accel_z": os_pkt.accel[2],
        "vel_x": os_pkt.vel[0],
        "vel_y": os_pkt.vel[1],
        "vel_z": os_pkt.vel[2],
        "pos_x": os_pkt.pos[0],
        "pos_y": os_pkt.pos[1],
        "pos_z": os_pkt.pos[2],
        "car": og_pkt.car,
        "gear": og_pkt.gear,
        "speed_ms": og_pkt.speed_ms,
        "rpm": og_pkt.rpm,
        "throttle": og_pkt.throttle,
        "brake": og_pkt.brake,
        "clutch": og_pkt.clutch,
        "fuel": og_pkt.fuel,
        "eng_temp_c": og_pkt.eng_temp_c,
        "oil_temp_c": og_pkt.oil_temp_c,
        "oil_pressure_bar": og_pkt.oil_pressure_bar,
        "turbo_bar": og_pkt.turbo_bar,
        "og_flags": og_pkt.flags,
        "dash_lights": og_pkt.dash_lights,
        "show_lights": og_pkt.show_lights,
        "og_player_id": og_pkt.player_id,
    }
    # Pre-fill empty cells for the extended schema.
    for col in _OUTSIM2_FIELDS:
        row[col] = ""
    for col in _wheel_columns():
        row[col] = ""
    for col in _RACE_FIELDS:
        row[col] = ""
    if sample.outsim2 is not None:
        _fill_outsim2(row, sample.outsim2)
    context = sample.recorded_context
    if context is not None:
        _fill_race_context(row, context)
    return row


def _fill_outsim2(row: dict[str, object], pkt2: OutSimPack2) -> None:
    if pkt2.current_lap_dist_m is not None:
        row["current_lap_dist_m"] = pkt2.current_lap_dist_m
    if pkt2.indexed_distance_m is not None:
        row["indexed_distance_m"] = pkt2.indexed_distance_m
    if pkt2.steer_torque_nm is not None:
        row["steer_torque_nm"] = pkt2.steer_torque_nm
    if pkt2.engine_ang_vel_rads is not None:
        row["engine_ang_vel_rads"] = pkt2.engine_ang_vel_rads
    if pkt2.max_torque_at_vel_nm is not None:
        row["max_torque_at_vel_nm"] = pkt2.max_torque_at_vel_nm
    if pkt2.throttle is not None:
        row["input_throttle"] = pkt2.throttle
        row["input_brake"] = pkt2.brake
        row["input_steer"] = pkt2.input_steer
        row["input_clutch"] = pkt2.clutch
        row["input_handbrake"] = pkt2.handbrake
    if pkt2.wheels is not None and len(pkt2.wheels) == 4:
        for c, w in zip(WHEEL_ORDER, pkt2.wheels, strict=True):
            prefix = f"wheel_{c}_"
            row[prefix + "susp_deflect_m"] = w.susp_deflect_m
            row[prefix + "vertical_load_n"] = w.vertical_load_n
            row[prefix + "slip_ratio"] = w.slip_ratio
            row[prefix + "tan_slip_angle"] = w.tan_slip_angle
            row[prefix + "x_force_n"] = w.x_force_n
            row[prefix + "y_force_n"] = w.y_force_n
            row[prefix + "ang_vel_rads"] = w.ang_vel_rads
            row[prefix + "lean_rel_road_rad"] = w.lean_rel_road_rad
            row[prefix + "air_temp_c"] = w.air_temp_c
            row[prefix + "slip_fraction"] = w.slip_fraction
            row[prefix + "touching"] = w.touching
            row[prefix + "steer_rad"] = w.steer_rad


def _cell(value: object) -> object:
    """A CSV cell: empty for a value that is not known."""
    return "" if value is None else value


def _fill_race_context(row: dict[str, object], ctx: ContextSnapshot) -> None:
    """Fill the ``ctx_*`` columns from the context of the sample."""
    row["ctx_track"] = ctx.track or ""
    row["ctx_weather"] = _cell(ctx.weather)
    row["ctx_wind"] = _cell(ctx.wind)
    row["ctx_view_plid"] = _cell(ctx.view_plid)
    row["ctx_view_car"] = ctx.view_car or ""
    row["ctx_race_in_progress"] = _cell(ctx.race_in_progress)
    row["ctx_race_laps"] = _cell(ctx.race_laps)
    row["ctx_qual_minutes"] = _cell(ctx.qual_minutes)
    row["ctx_lfs_version"] = ctx.lfs_version or ""
    row["ctx_view_lap_count"] = ctx.view_lap_count
    row["ctx_view_last_lap_ms"] = _cell(ctx.view_last_lap_ms)
    split1, split2, split3 = ctx.view_last_split_ms
    row["ctx_view_last_split1_ms"] = _cell(split1)
    row["ctx_view_last_split2_ms"] = _cell(split2)
    row["ctx_view_last_split3_ms"] = _cell(split3)
    row["ctx_view_last_hlv_code"] = _cell(ctx.view_last_hlv_code)
    row["ctx_view_last_hlv_name"] = ctx.view_last_hlv_name or ""
    row["ctx_view_last_hlv_speed_ms"] = _cell(ctx.view_last_hlv_speed_ms)
    row["ctx_view_handicap_mass_kg"] = _cell(ctx.view_handicap_mass_kg)
    row["ctx_view_handicap_t_res"] = _cell(ctx.view_handicap_t_res)
    tyres = ctx.view_tyre_compounds
    row["ctx_view_tyre_compounds"] = "|".join(str(t) for t in tyres) if tyres is not None else ""
    row["ctx_obh_count"] = ctx.view_obh_count
    row["ctx_pit_stop_count"] = ctx.view_pit_stop_count
    row["ctx_session_generation"] = ctx.session_generation


def _row_to_sample(row: dict[str, str]) -> TelemetrySample:
    """Rebuild the sample a row was written from.

    Only ``time_ms`` is required. An empty cell of a physics column reads
    as 0 (files converted from other formats leave some empty).
    """
    t = int(_fnum(row["time_ms"]))
    os_pkt = OutSimPacket(
        time_ms=t,
        ang_vel=(_fcell(row, "ang_vel_x"), _fcell(row, "ang_vel_y"), _fcell(row, "ang_vel_z")),
        heading=_fcell(row, "heading"),
        pitch=_fcell(row, "pitch"),
        roll=_fcell(row, "roll"),
        accel=(_fcell(row, "accel_x"), _fcell(row, "accel_y"), _fcell(row, "accel_z")),
        vel=(_fcell(row, "vel_x"), _fcell(row, "vel_y"), _fcell(row, "vel_z")),
        pos=(_fcell(row, "pos_x"), _fcell(row, "pos_y"), _fcell(row, "pos_z")),
    )
    og_pkt = OutGaugePacket(
        time_ms=t,
        car=row.get("car") or "",
        flags=int(_fcell(row, "og_flags")),
        gear=int(_fcell(row, "gear")),
        player_id=int(_fcell(row, "og_player_id")),
        speed_ms=_fcell(row, "speed_ms"),
        rpm=_fcell(row, "rpm"),
        turbo_bar=_fcell(row, "turbo_bar"),
        eng_temp_c=_fcell(row, "eng_temp_c"),
        fuel=_fcell(row, "fuel"),
        oil_pressure_bar=_fcell(row, "oil_pressure_bar"),
        oil_temp_c=_fcell(row, "oil_temp_c"),
        dash_lights=int(_fcell(row, "dash_lights")),
        show_lights=int(_fcell(row, "show_lights")),
        throttle=_fcell(row, "throttle"),
        brake=_fcell(row, "brake"),
        clutch=_fcell(row, "clutch"),
        display1="",
        display2="",
    )
    return TelemetrySample(
        time_ms=t,
        outsim=os_pkt,
        outgauge=og_pkt,
        outsim2=_row_to_outsim2(row, t),
        context=_row_to_context(row),
    )


def _row_to_wheels(row: dict[str, str]) -> list[OutSimWheel] | None:
    """The four wheels of a row, or ``None`` when it has no wheel data."""
    if not row.get(f"wheel_{WHEEL_ORDER[0]}_vertical_load_n"):
        return None
    return [
        OutSimWheel(
            susp_deflect_m=_fcell(row, f"wheel_{c}_susp_deflect_m"),
            steer_rad=_fcell(row, f"wheel_{c}_steer_rad"),
            x_force_n=_fcell(row, f"wheel_{c}_x_force_n"),
            y_force_n=_fcell(row, f"wheel_{c}_y_force_n"),
            vertical_load_n=_fcell(row, f"wheel_{c}_vertical_load_n"),
            ang_vel_rads=_fcell(row, f"wheel_{c}_ang_vel_rads"),
            lean_rel_road_rad=_fcell(row, f"wheel_{c}_lean_rel_road_rad"),
            air_temp_c=int(_fcell(row, f"wheel_{c}_air_temp_c")),
            slip_fraction_byte=round(_fcell(row, f"wheel_{c}_slip_fraction") * 255.0),
            touching=int(_fcell(row, f"wheel_{c}_touching")),
            slip_ratio=_fcell(row, f"wheel_{c}_slip_ratio"),
            tan_slip_angle=_fcell(row, f"wheel_{c}_tan_slip_angle"),
        )
        for c in WHEEL_ORDER
    ]


def _row_to_outsim2(row: dict[str, str], time_ms: int) -> OutSimPack2 | None:
    """Reconstruct an :class:`OutSimPack2` from a CSV row, or ``None``.

    Each part of the extended packet is restored on its own: a file can
    have the lap distances without the wheels, or the reverse.
    """
    wheels = _row_to_wheels(row)
    scalars = {name: _opt_float(row, name) for name in _OUTSIM2_FIELDS}
    if wheels is None and all(value is None for value in scalars.values()):
        return None
    return OutSimPack2(
        opts=0,
        time_ms=time_ms,
        wheels=wheels,
        current_lap_dist_m=scalars["current_lap_dist_m"],
        indexed_distance_m=scalars["indexed_distance_m"],
        steer_torque_nm=scalars["steer_torque_nm"],
        engine_ang_vel_rads=scalars["engine_ang_vel_rads"],
        max_torque_at_vel_nm=scalars["max_torque_at_vel_nm"],
        throttle=scalars["input_throttle"],
        brake=scalars["input_brake"],
        input_steer=scalars["input_steer"],
        clutch=scalars["input_clutch"],
        handbrake=scalars["input_handbrake"],
    )


def _row_to_context(row: dict[str, str]) -> ContextSnapshot | None:
    """The race context recorded in a row, or ``None`` for a capture without InSim."""
    if not any(row.get(name) for name in _RACE_FIELDS):
        return None
    tyres = row.get("ctx_view_tyre_compounds") or ""
    return ContextSnapshot(
        session_generation=_opt_int(row, "ctx_session_generation") or 0,
        connected=True,
        track=row.get("ctx_track") or None,
        weather=_opt_int(row, "ctx_weather"),
        wind=_opt_int(row, "ctx_wind"),
        race_in_progress=_opt_int(row, "ctx_race_in_progress"),
        race_laps=_opt_int(row, "ctx_race_laps"),
        qual_minutes=_opt_int(row, "ctx_qual_minutes"),
        lfs_version=row.get("ctx_lfs_version") or None,
        view_plid=_opt_int(row, "ctx_view_plid"),
        view_car=row.get("ctx_view_car") or None,
        view_lap_count=_opt_int(row, "ctx_view_lap_count") or 0,
        view_last_lap_ms=_opt_int(row, "ctx_view_last_lap_ms"),
        view_last_split_ms=(
            _opt_int(row, "ctx_view_last_split1_ms"),
            _opt_int(row, "ctx_view_last_split2_ms"),
            _opt_int(row, "ctx_view_last_split3_ms"),
        ),
        view_last_hlv_code=_opt_int(row, "ctx_view_last_hlv_code"),
        view_last_hlv_speed_ms=_opt_float(row, "ctx_view_last_hlv_speed_ms"),
        view_handicap_mass_kg=_opt_int(row, "ctx_view_handicap_mass_kg"),
        view_handicap_t_res=_opt_int(row, "ctx_view_handicap_t_res"),
        view_tyre_compounds=tuple(int(t) for t in tyres.split("|")) if tyres else None,
        view_obh_count=_opt_int(row, "ctx_obh_count") or 0,
        view_pit_stop_count=_opt_int(row, "ctx_pit_stop_count") or 0,
    )


def _fnum(value: object) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)  # type: ignore[arg-type]


def _fcell(row: dict[str, str], name: str) -> float:
    """A cell as a number; 0 when the column is missing or the cell empty."""
    return _fnum(row.get(name))


def _opt_float(row: dict[str, str], name: str) -> float | None:
    value = row.get(name)
    return float(value) if value not in (None, "") else None


def _opt_int(row: dict[str, str], name: str) -> int | None:
    value = row.get(name)
    return int(float(value)) if value not in (None, "") else None
