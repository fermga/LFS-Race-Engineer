"""CSV replay: persist live captures and replay them offline.

The CSV schema is kept stable so that captures from earlier runs remain
compatible with newer analyzer versions. One row per fused sample.

The schema additionally covers extended OutSim (per-wheel) and InSim
race-context columns; these are written empty when not available, and the
reader tolerates older CSVs that lack them.

How numbers are written
-----------------------
LFS sends 32-bit floats and fixed-point integers. A row holds exactly that
information, in as few characters as it takes:

* **32-bit floats** (every physics, input, wheel and gauge value) are
  written with 9 significant digits (``%.9g``), which is enough to get the
  same 32-bit float back: ``numpy.float32(cell)`` is bit for bit the value
  LFS sent. Read as a 64-bit float, the cell is within 5e-9 (relative) of
  it. Files written before this used 17 digits and were half as big again.
  A whole number is written without a decimal point (``0``, ``50``).
* **Positions** (``pos_x``, ``pos_y``, ``pos_z``) are integers of 1/65536 m
  on the wire. They are written in metres with 6 decimals:
  ``round(cell * 65536)`` is the integer LFS sent, and the cell is within
  a micrometre of the position.
* **Slip fraction** (``wheel_*_slip_fraction``) is a byte on the wire,
  0..255. It is written as a fraction with 4 decimals:
  ``round(cell * 255)`` is the byte.
* Integers (times, gear, flags, lamps, temperatures of the tyre air,
  counts) and text are written as they are.

:func:`read_csv_replay` returns the exact values (it rounds each cell back
to what was on the wire); :func:`read_csv_dataframe` returns 64-bit floats
as parsed, in float columns also when every cell of the column is a whole
number. Both read files of either precision.
"""

from __future__ import annotations

import csv
import struct
from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

from .constants import FIXED_POINT_SCALE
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
#: The first line of every telemetry CSV: ``# lfs-telemetry telemetry schema=1.1``.
SCHEMA_HEADER = f"{SCHEMA_PREFIX}{SCHEMA_VERSION}"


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


#: The columns of a telemetry CSV, in the order they are written.
SCHEMA_COLUMNS: tuple[str, ...] = (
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
)


#: Columns that hold text. A reader must not turn them into numbers: a mod's
#: car id such as ``012345`` or ``12e345`` would come back as another id.
TEXT_FIELDS = (
    "car",
    "ctx_track",
    "ctx_view_car",
    "ctx_lfs_version",
    "ctx_view_last_hlv_name",
    "ctx_view_tyre_compounds",
)

#: Columns that hold whole numbers.
INTEGER_FIELDS = frozenset(
    {
        "time_ms",
        "gear",
        "og_flags",
        "dash_lights",
        "show_lights",
        "og_player_id",
        *(f"wheel_{c}_{f}" for c in WHEEL_ORDER for f in ("air_temp_c", "touching")),
        *(f for f in _RACE_FIELDS if f != "ctx_view_last_hlv_speed_ms"),
    }
    - set(TEXT_FIELDS)
)
#: Columns that hold decimal numbers: 32-bit floats and fixed-point values.
FLOAT_FIELDS = tuple(f for f in SCHEMA_COLUMNS if f not in INTEGER_FIELDS and f not in TEXT_FIELDS)

_LINE_END = "\r\n"  # what the csv module writes
# A 32-bit float in the fewest digits that give the same float back.
_G = "%.9g"
#: Decimals of a position in metres (1/65536 m on the wire).
POSITION_DECIMALS = 6
#: Decimals of a slip fraction (1/255 on the wire).
SLIP_FRACTION_DECIMALS = 4
_SLIP_TEXT = tuple(repr(round(byte / 255.0, SLIP_FRACTION_DECIMALS)) for byte in range(256))

# time_ms | 12 OutSim floats | pos x, y, z | car | gear | 10 OutGauge floats | 4 integers
_BASE_FORMAT = (
    "%d," + ",".join([_G] * 12) + ",%s,%s,%s,%s,%d," + ",".join([_G] * 10) + ",%d,%d,%d,%d"
)
# One wheel, in the order of _WHEEL_FIELDS: 8 floats, air temperature, slip
# fraction (text), touching, steer.
_WHEEL_FORMAT = ",".join([_G] * 8) + ",%d,%s,%d," + _G
_WHEELS_FORMAT = ",".join([_WHEEL_FORMAT] * len(WHEEL_ORDER))
_NO_WHEELS = "," * (len(WHEEL_ORDER) * len(_WHEEL_FIELDS) - 1)
_NO_OUTSIM2 = "," * (len(_OUTSIM2_FIELDS) - 1) + "," + _NO_WHEELS
_NO_CONTEXT = "," * (len(_RACE_FIELDS) - 1)
_FLOAT32 = struct.Struct("<f")


def _text_cell(value: object) -> str:
    """A text cell, quoted if it holds a comma, a quote or a line break."""
    text = "" if value is None else str(value)
    if any(ch in text for ch in ',"\r\n'):
        return '"' + text.replace('"', '""') + '"'
    return text


def _float_cell(value: float | None) -> str:
    return "" if value is None else _G % value


def _int_cell(value: int | None) -> str:
    return "" if value is None else str(int(value))


def _position_cell(metres: float) -> str:
    return repr(round(metres, POSITION_DECIMALS))


def _slip_cell(wheel: OutSimWheel) -> str:
    byte = wheel.slip_fraction_byte
    if 0 <= byte <= 255:
        return _SLIP_TEXT[byte]
    return repr(round(wheel.slip_fraction, SLIP_FRACTION_DECIMALS))


def _base_text(sample: TelemetrySample) -> str:
    """The OutSim and OutGauge cells of a row."""
    os_pkt = sample.outsim
    og_pkt = sample.outgauge
    if os_pkt is None or og_pkt is None:
        raise ValueError("incomplete sample: outsim/outgauge are required to serialize a row")
    return _BASE_FORMAT % (
        sample.time_ms,
        *os_pkt.ang_vel,
        os_pkt.heading,
        os_pkt.pitch,
        os_pkt.roll,
        *os_pkt.accel,
        *os_pkt.vel,
        _position_cell(os_pkt.pos[0]),
        _position_cell(os_pkt.pos[1]),
        _position_cell(os_pkt.pos[2]),
        _text_cell(og_pkt.car),
        og_pkt.gear,
        og_pkt.speed_ms,
        og_pkt.rpm,
        og_pkt.throttle,
        og_pkt.brake,
        og_pkt.clutch,
        og_pkt.fuel,
        og_pkt.eng_temp_c,
        og_pkt.oil_temp_c,
        og_pkt.oil_pressure_bar,
        og_pkt.turbo_bar,
        og_pkt.flags,
        og_pkt.dash_lights,
        og_pkt.show_lights,
        og_pkt.player_id,
    )


def _wheels_text(wheels: list[OutSimWheel] | None) -> str:
    if wheels is None or len(wheels) != len(WHEEL_ORDER):
        return _NO_WHEELS
    values: list[object] = []
    for w in wheels:
        values += (
            w.susp_deflect_m,
            w.vertical_load_n,
            w.slip_ratio,
            w.tan_slip_angle,
            w.x_force_n,
            w.y_force_n,
            w.ang_vel_rads,
            w.lean_rel_road_rad,
            w.air_temp_c,
            _slip_cell(w),
            w.touching,
            w.steer_rad,
        )
    return _WHEELS_FORMAT % tuple(values)


def _outsim2_text(pkt2: OutSimPack2 | None) -> str:
    """The cells of the extended OutSim packet (in the order of ``SCHEMA_COLUMNS``)."""
    if pkt2 is None:
        return _NO_OUTSIM2
    scalars = (
        pkt2.current_lap_dist_m,
        pkt2.indexed_distance_m,
        pkt2.steer_torque_nm,
        pkt2.engine_ang_vel_rads,
        pkt2.max_torque_at_vel_nm,
        pkt2.throttle,
        pkt2.brake,
        pkt2.input_steer,
        pkt2.clutch,
        pkt2.handbrake,
    )
    return ",".join([_float_cell(v) for v in scalars]) + "," + _wheels_text(pkt2.wheels)


def _context_text(ctx: ContextSnapshot | None) -> str:
    """The ``ctx_*`` cells (in the order of ``_RACE_FIELDS``)."""
    if ctx is None:
        return _NO_CONTEXT
    split1, split2, split3 = ctx.view_last_split_ms
    tyres = ctx.view_tyre_compounds
    return ",".join(
        (
            _text_cell(ctx.track),
            _int_cell(ctx.weather),
            _int_cell(ctx.wind),
            _int_cell(ctx.view_plid),
            _text_cell(ctx.view_car),
            _int_cell(ctx.race_in_progress),
            _int_cell(ctx.race_laps),
            _int_cell(ctx.qual_minutes),
            _text_cell(ctx.lfs_version),
            _int_cell(ctx.view_lap_count),
            _int_cell(ctx.view_last_lap_ms),
            _int_cell(split1),
            _int_cell(split2),
            _int_cell(split3),
            _int_cell(ctx.view_last_hlv_code),
            _text_cell(ctx.view_last_hlv_name),
            _float_cell(ctx.view_last_hlv_speed_ms),
            _int_cell(ctx.view_handicap_mass_kg),
            _int_cell(ctx.view_handicap_t_res),
            _text_cell("|".join(str(t) for t in tyres) if tyres is not None else ""),
            _int_cell(ctx.view_obh_count),
            _int_cell(ctx.view_pit_stop_count),
            _int_cell(ctx.session_generation),
        )
    )


class RowFormatter:
    """Turns samples into the lines of a telemetry CSV.

    ``schema_line`` and ``header_line`` are what a file starts with;
    :meth:`line` gives the row of a sample, line ending included.
    The numbers are written as the module docstring says. The cells of the
    race context are made once per context snapshot, not once per row (the
    listener hands the same snapshot to consecutive samples), so a
    formatter should serve one stream of samples.
    """

    def __init__(self) -> None:
        #: First line of a file, and its column header (line breaks included).
        self.schema_line: str = SCHEMA_HEADER + "\n"
        self.header_line: str = ",".join(SCHEMA_COLUMNS) + _LINE_END
        self._context: ContextSnapshot | None = None
        self._context_text = _NO_CONTEXT

    def line(self, sample: TelemetrySample) -> str:
        """The CSV row of ``sample``; ``ValueError`` if it is not complete."""
        context = sample.recorded_context
        if context is not self._context:
            self._context = context
            self._context_text = _context_text(context)
        return (
            _base_text(sample)
            + ","
            + _outsim2_text(sample.outsim2)
            + ","
            + self._context_text
            + _LINE_END
        )


def write_csv_replay(
    path: str | Path,
    samples: Iterable[TelemetrySample],
    *,
    meta: Mapping[str, Any] | None = None,
) -> int:
    """Write fused samples to ``path`` and return the row count.

    The file starts with the schema line and a ``# meta`` line
    (:mod:`lfs_telemetry.telemetry.csv_meta`), which every reader of this
    module skips. The meta line always says ``samples``, ``car``,
    ``track``, ``duration_s`` and ``created_utc``; ``meta`` adds what only
    the caller knows (``kind``, ``lap_index``, ``lap_time_ms``,
    ``complete``...) and wins over those.
    """
    from .lap_files import StreamedCsv, span_seconds, utc_now_text

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    formatter = RowFormatter()
    given = dict(meta or {})
    out = StreamedCsv(path, formatter.schema_line, formatter.header_line, given)
    car: str | None = None
    track: str | None = None
    first_ms: int | None = None
    last_ms: int | None = None
    try:
        for sample in samples:
            if not sample.is_complete:
                continue
            out.write(formatter.line(sample))
            if first_ms is None:
                first_ms = sample.time_ms
            last_ms = sample.time_ms
            if car is None and sample.outgauge is not None:
                car = sample.outgauge.car or None
            if track is None:
                context = sample.recorded_context
                track = (context.track or None) if context is not None else None
    finally:
        facts = {
            "samples": out.rows,
            "car": car,
            "track": track,
            "duration_s": span_seconds(first_ms, last_ms),
            "created_utc": utc_now_text(),
        }
        out.close({**facts, **given})
    return out.rows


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


def _scan_file(path: Path) -> tuple[int, list[str], bool]:
    """Look at the start and the end of a telemetry CSV.

    Returns the number of ``#`` lines before the column header, the names
    in the header, and whether the file ends in the middle of a row (its
    last byte is not a line break: the capture was killed while writing).
    """
    preamble = 0
    header = ""
    with path.open("r", newline="", encoding="utf-8-sig") as fp:
        for line in fp:
            if line.startswith("#"):
                preamble += 1
                continue
            header = line
            break
    columns = next(csv.reader([header]), []) if header.strip() else []
    with path.open("rb") as raw:
        raw.seek(0, 2)
        size = raw.tell()
        cut_short = False
        if size:
            raw.seek(size - 1)
            cut_short = raw.read(1) not in (b"\n", b"\r")
    return preamble, columns, cut_short


def read_csv_dataframe(path: str | Path, *, only: Collection[str] | None = None):
    """Load a captured CSV directly as a :class:`pandas.DataFrame`.

    ``only`` names the columns to read, of those the file has; the whole table
    without it.

    Much faster than iterating :func:`read_csv_replay` when the consumer
    only needs a tabular view (plotting, MoTeC-style analyzers, ML).
    Pandas is imported lazily so the live capture path does not pay the
    cost.

    The preamble lines are counted and skipped by number. Asking pandas to
    skip "comment" lines instead made it look for ``#`` in every cell of
    the file, which took as long again as parsing it, and cut any text
    cell that held a ``#``. The text columns (:data:`TEXT_FIELDS`) are read
    as text whatever they hold and the decimal columns
    (:data:`FLOAT_FIELDS`) as 64-bit floats; the rest get the type pandas
    infers. A last row that was cut short is left out.
    """
    import pandas as pd  # local import keeps the live path lightweight

    path = Path(path)
    preamble, columns, cut_short = _scan_file(path)
    options: dict[str, object] = {
        "skiprows": preamble,
        "dtype": {name: str for name in TEXT_FIELDS if name in columns},
    }
    if only is not None:
        options["usecols"] = [name for name in columns if name in only]
    if cut_short:
        import io

        data = path.read_bytes()
        source: object = io.BytesIO(data[: data.rfind(b"\n") + 1])
    else:
        source = path
    frame = pd.read_csv(source, encoding="utf-8-sig", **options)
    # A float column whose cells are all whole numbers ("0", "50") is
    # inferred as integers: give it the type the column has.
    for name in FLOAT_FIELDS:
        if name in frame.columns and pd.api.types.is_integer_dtype(frame[name].dtype):
            frame[name] = frame[name].astype("float64")
    return frame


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


def _sample_to_row(sample: TelemetrySample) -> dict[str, str]:
    """The cells of the row of ``sample`` by column name, as written."""
    line = RowFormatter().line(sample)
    return dict(zip(SCHEMA_COLUMNS, next(csv.reader([line])), strict=True))


def _wire_float(value: float) -> float:
    """The 32-bit float nearest to ``value``: what LFS sent for this cell."""
    try:
        return _FLOAT32.unpack(_FLOAT32.pack(value))[0]
    except OverflowError:  # beyond the range of a 32-bit float
        return value


def _wire_position(metres: float) -> float:
    """The position LFS sent: a whole number of 1/65536 m."""
    return round(metres * FIXED_POINT_SCALE) / FIXED_POINT_SCALE


def _row_to_sample(row: dict[str, str]) -> TelemetrySample:
    """Rebuild the sample a row was written from.

    Only ``time_ms`` is required. An empty cell of a physics column reads
    as 0 (files converted from other formats leave some empty). Each value
    is rounded back to what was on the wire, a 32-bit float or a
    fixed-point integer, so the sample is the one that was captured
    whatever the number of digits in the file.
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
        pos=(
            _wire_position(_fnum(row.get("pos_x"))),
            _wire_position(_fnum(row.get("pos_y"))),
            _wire_position(_fnum(row.get("pos_z"))),
        ),
    )
    og_pkt = OutGaugePacket(
        time_ms=t,
        car=row.get("car") or "",
        flags=int(_fnum(row.get("og_flags"))),
        gear=int(_fnum(row.get("gear"))),
        player_id=int(_fnum(row.get("og_player_id"))),
        speed_ms=_fcell(row, "speed_ms"),
        rpm=_fcell(row, "rpm"),
        turbo_bar=_fcell(row, "turbo_bar"),
        eng_temp_c=_fcell(row, "eng_temp_c"),
        fuel=_fcell(row, "fuel"),
        oil_pressure_bar=_fcell(row, "oil_pressure_bar"),
        oil_temp_c=_fcell(row, "oil_temp_c"),
        dash_lights=int(_fnum(row.get("dash_lights"))),
        show_lights=int(_fnum(row.get("show_lights"))),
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
            air_temp_c=int(_fnum(row.get(f"wheel_{c}_air_temp_c"))),
            slip_fraction_byte=round(_fnum(row.get(f"wheel_{c}_slip_fraction")) * 255.0),
            touching=int(_fnum(row.get(f"wheel_{c}_touching"))),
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
    """A 32-bit float cell; 0 when the column is missing or the cell empty."""
    return _wire_float(_fnum(row.get(name)))


def _opt_float(row: dict[str, str], name: str) -> float | None:
    value = row.get(name)
    return _wire_float(float(value)) if value not in (None, "") else None


def _opt_int(row: dict[str, str], name: str) -> int | None:
    value = row.get(name)
    return int(float(value)) if value not in (None, "") else None
