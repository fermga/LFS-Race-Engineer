"""Write a report of every channel of one lap of a capture.

Reads the lap with the package, enriches it and writes a Markdown report
and a JSON file next to it: a summary of the lap, then one table per
channel group with the range of every channel, first the columns the
capture has and then the ones the enrichment adds. Useful to see at a
glance which channels a capture carries and whether their values make
sense.

Usage:
    python tools/full_lap_report.py stint_lap01.csv reports/

Which columns a capture has is taken from the package's schema and the
groups from its channel registry, so the report follows them when they
change.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lfs_telemetry.telemetry import LapTelemetry, channels_by_group
from lfs_telemetry.telemetry.lap_position import lap_axis_from_frame
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER_CANON

# The columns of a capture file. ``replay`` has no public name for the
# list yet; it is what its writer puts in a file.
from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS as SCHEMA_COLUMNS


def _stats(series: pd.Series) -> dict:
    """Count and range of the numbers in ``series`` (``{"n": 0}`` when it has none)."""
    if series.dtype == bool:
        series = series.astype(int)
    values = pd.to_numeric(series, errors="coerce").dropna().astype(float)
    if values.empty:
        return {"n": 0}
    return {
        "n": int(values.size),
        "min": float(values.min()),
        "max": float(values.max()),
        "mean": float(values.mean()),
        "std": float(values.std(ddof=0)),
        "p05": float(values.quantile(0.05)),
        "p50": float(values.quantile(0.50)),
        "p95": float(values.quantile(0.95)),
    }


def _row(info, series: pd.Series, stats: dict) -> str:
    head = f"| `{info.column}` | {info.label} | {info.units or ''} "
    if stats["n"] == 0:
        # Text channels (car, track...) and empty ones: say what is there.
        seen = [str(v) for v in series.dropna().unique()[:3]]
        return head + f"| {int(series.notna().sum())} | {', '.join(seen) or '(empty)'} |||||"
    return head + (
        f"| {stats['n']} | {stats['min']:.4g} | {stats['max']:.4g} "
        f"| {stats['mean']:.4g} | {stats['std']:.4g} | {stats['p05']:.4g} | {stats['p95']:.4g} |"
    )


def _tables(df: pd.DataFrame, columns: list[str], stats_out: dict) -> list[str]:
    """One table per channel group for ``columns`` of ``df``."""
    lines: list[str] = []
    for group, infos in channels_by_group(columns).items():
        lines += [
            f"### {group}",
            "",
            "| channel | name | unit | n | min | max | mean | std | p05 | p95 |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for info in infos:
            stats = _stats(df[info.column])
            stats_out[info.column] = stats
            lines.append(_row(info, df[info.column], stats))
        lines.append("")
    return lines


def build_report(csv: Path) -> tuple[str, dict]:
    """The Markdown text and the JSON data of the report of the lap in ``csv``."""
    lap = LapTelemetry.from_csv(csv)
    raw, rich, spec = lap.raw, lap.enriched, lap.car
    if raw.empty:
        raise ValueError("the file has no samples")
    summary = lap.summary

    time_ms = raw["time_ms"].to_numpy(dtype=float)
    step_s = float(np.median(np.diff(time_ms))) / 1000.0 if len(raw) > 1 else float("nan")
    track_length = lap_axis_from_frame(raw).track_length_m
    speed_column = "ground_speed_ms" if "ground_speed_ms" in rich.columns else "speed_ms"
    speed = pd.to_numeric(rich[speed_column], errors="coerce")

    # ``lap.raw`` holds the columns that have data: a column without a
    # single value is a channel the capture does not have. What the file
    # itself declares is its header.
    header = list(pd.read_csv(csv, comment="#", nrows=0, encoding="utf-8-sig").columns)
    schema = [c for c in SCHEMA_COLUMNS if c in header]
    with_data = [c for c in schema if c in raw.columns]
    other = [c for c in header if c not in SCHEMA_COLUMNS]
    derived = [c for c in rich.columns if c not in raw.columns]
    friction = {
        w: _stats(rich[f"friction_use_{w}"])
        for w in WHEEL_ORDER_CANON
        if f"friction_use_{w}" in rich.columns
    }

    def number(value: float | None, fmt: str) -> str:
        return "—" if value is None or not np.isfinite(value) else format(value, fmt)

    lines = [
        f"# Lap report: `{csv.name}`",
        "",
        "## Summary",
        "",
        "| | |",
        "|---|---|",
        f"| Car | `{summary.get('car')}`: {spec.mass_kg:g} kg, wheelbase {spec.wheelbase_m:g} m, "
        f"{spec.driven}, tyre grip {spec.mu_lat:g} lateral / {spec.mu_long:g} longitudinal |",
        f"| Track | `{summary.get('track', '—')}` |",
        f"| Samples | {len(raw):,} at {number(1.0 / step_s if step_s > 0 else None, '.0f')} Hz |",
        f"| Time covered | {number(summary.get('lap_time_s'), '.3f')} s |",
        f"| Distance driven | {number(summary.get('distance_m'), '.1f')} m |",
        f"| Track ruler length | {number(track_length, '.1f')} m |",
        f"| Speed over the ground | mean {number(speed.mean() * 3.6, '.1f')} km/h, "
        f"top {number(speed.max() * 3.6, '.1f')} km/h |",
        f"| Peak longitudinal acceleration | {number(summary.get('peak_long_g'), '.2f')} g "
        "(car frame) |",
        f"| Peak lateral acceleration | {number(summary.get('peak_lat_g'), '.2f')} g (car frame) |",
        f"| Capture columns | {len(schema)} of the {len(SCHEMA_COLUMNS)} in the schema, "
        f"{len(with_data)} with data"
        + (f"; {len(other)} not in the schema" if other else "")
        + " |",
        f"| Derived columns | {len(derived)} |",
        "",
    ]
    if friction:
        lines += [
            "### Friction use per wheel",
            "",
            "| wheel | peak | mean |",
            "|---|---:|---:|",
            *(
                f"| {w} | {number(s.get('max'), '.3f')} | {number(s.get('mean'), '.3f')} |"
                for w, s in friction.items()
            ),
            "",
        ]

    channel_stats: dict[str, dict] = {}
    lines += ["## Channels of the capture", ""]
    lines += _tables(rich, list(raw.columns), channel_stats)
    lines += ["## Channels added by the enrichment", ""]
    lines += _tables(rich, derived, channel_stats)

    data = {
        "source_csv": csv.name,
        "car": summary.get("car"),
        "track": summary.get("track"),
        "rows": len(raw),
        "duration_s": summary.get("lap_time_s"),
        "sample_hz": 1.0 / step_s if step_s > 0 else None,
        "distance_driven_m": summary.get("distance_m"),
        "track_length_m": track_length,
        "mean_speed_ms": float(speed.mean()),
        "top_speed_ms": float(speed.max()),
        "peak_long_g": summary.get("peak_long_g"),
        "peak_lat_g": summary.get("peak_lat_g"),
        "schema_columns": len(SCHEMA_COLUMNS),
        "capture_columns": len(schema),
        "capture_columns_with_data": len(with_data),
        "columns_not_in_schema": other,
        "derived_columns": len(derived),
        "peak_friction_use": {w: s.get("max") for w, s in friction.items()},
        "channel_stats": channel_stats,
    }
    return "\n".join(lines) + "\n", data


def _json_safe(value):
    """NaN and infinities are not JSON: write them as null."""
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("csv", type=Path, help="lap file of a capture")
    ap.add_argument("out_dir", type=Path, help="folder the report is written to")
    args = ap.parse_args(argv)
    try:
        text, data = build_report(args.csv)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        report = args.out_dir / f"{args.csv.stem}_full_report.md"
        sidecar = args.out_dir / f"{args.csv.stem}_full_report.json"
        report.write_text(text, encoding="utf-8", newline="\n")
        sidecar.write_text(
            json.dumps(_json_safe(data), indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: cannot report on {args.csv}: {exc}", file=sys.stderr)
        return 1
    print(f"Report: {report}")
    print(f"Data:   {sidecar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
