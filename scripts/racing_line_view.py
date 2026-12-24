"""Generate the racing-line tables (and optional renders) of LFS tracks.

Usage:
    python scripts/racing_line_view.py BL1
    python scripts/racing_line_view.py --all --no-png
    python scripts/racing_line_view.py FE2 --mu-lat 1.4 --mu-long 1.2

Outputs (under <out_dir>/):
    <NAME>_racing.csv      — per-node table (see
                              ``lfs_telemetry.telemetry.track.loader``):
                                s_m, x_center_m, y_center_m, z_center_m,
                                x_line_m, y_line_m, offset_m,
                                heading_rad, curvature_1_per_m, radius_m,
                                slope_pct, width_m,
                                drive_left_m, drive_right_m,
                                limit_left_m, limit_right_m,
                                segment_id, segment_kind,
                                v_target_ms, v_target_kmh,
                                pth_node, lap_length_m.
                              Rows follow the lap from the finish line;
                              pth_node is the raw PTH node id of each
                              row and lateral values are + to the right.
    <NAME>_racing.png      — track edges, PTH line and reference line
                              coloured by target speed (km/h), plus a
                              v(s) sub-plot. Skipped with --no-png; the
                              renders are not kept in the repository.
    _racing_summary.csv    — one row per variant. ``--all`` rewrites it;
                              a single-variant run updates its row.
    _pit_paths.json        — open pit guides in metres, when available.
    _manifest.json         — where the files came from: generator commit,
                              LFS version, PTH version/revision, KNW car
                              and file versions, grip values, date, and
                              the line source of every track.

The tables depend on the LFS install they are generated from (the PTH
revision and the ``.knw`` AI files); the manifest records what was used.

NOTE
----
The PTH line is the nominal line of the LFS AI. The reference line is the
AI line of one car read from its ``.knw`` file when there is one
(``knw:<CAR>``), otherwise a heuristic outside-apex-outside path through
each bend (``heuristic``). The target speed is a friction-only upper
bound, not a lap simulation.
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lfs_telemetry.telemetry.track.knw import (
    DEFAULT_KNW_DIR,
)
from lfs_telemetry.telemetry.track.knw import (
    load_for as load_knw_for,
)
from lfs_telemetry.telemetry.track.loader import build_racing_table
from lfs_telemetry.telemetry.track.pin import (
    PinInfo,
)
from lfs_telemetry.telemetry.track.pin import (
    load_all as load_all_pins,
)
from lfs_telemetry.telemetry.track.pth import (
    DEFAULT_SMX_DIR,
    compute_profile,
    list_path_files,
    parse_pth,
)
from lfs_telemetry.telemetry.track.racing_line import (
    compute_edges,
    compute_geometric_line,
    compute_knw_line,
    compute_target_speed,
)
from lfs_telemetry.telemetry.track.segments import segment_track

REPO_ROOT = Path(__file__).resolve().parents[1]
# Nine significant digits in the tables. That is what a 32-bit float needs
# to survive the round trip (the path nodes LFS stores are 32-bit), it is
# a hundredth of a millimetre on a coordinate, and it keeps the committed
# files identical when the last bits of a computation change with the
# numpy version or the platform. Full 17-digit output made the files 40 %
# larger and different on every such change.
FLOAT_FORMAT = "%.9g"

# The tables are package data: the application reads them from here.
DEFAULT_OUT_DIR = (
    Path(__file__).resolve().parents[1] / "src" / "lfs_telemetry" / "data" / "racing_lines"
)

SUMMARY_NAME = "_racing_summary.csv"
MANIFEST_NAME = "_manifest.json"
MANIFEST_FORMAT = 1

#: Column order of the summary. The integer ones are written as integers
#: on every row (-1 = not applicable), so they read back as integers.
SUMMARY_COLUMNS = (
    "variant",
    "env",
    "status",
    "line_source",
    "closed",
    "n_nodes",
    "n_pit_nodes",
    "finish_node",
    "n_segments",
    "length_m",
    "climb_m",
    "elev_min_m",
    "elev_max_m",
    "min_radius_m",
    "max_slope_pct",
    "mean_width_m",
    "mean_drive_left_m",
    "mean_drive_right_m",
    "mean_limit_left_m",
    "mean_limit_right_m",
    "v_min_kmh",
    "v_max_kmh",
    "env_x_min_m",
    "env_x_max_m",
    "env_y_min_m",
    "env_y_max_m",
    "env_layout_count",
)
SUMMARY_INT_COLUMNS = ("n_nodes", "n_pit_nodes", "finish_node", "n_segments", "env_layout_count")


def line_label(line_used: str) -> str:
    """How a line source is named in titles (``knw:FBM`` is not "heuristic")."""
    if line_used.startswith("knw:"):
        return f"AI line of {line_used[4:]} (.knw)"
    return "heuristic line"


def _coloured_polyline(
    xy: np.ndarray,
    values: np.ndarray,
    *,
    cmap="viridis",
    lw: float = 2.5,
    vmin: float | None = None,
    vmax: float | None = None,
):
    from matplotlib.collections import LineCollection

    pts = xy.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    lc = LineCollection(segs, cmap=cmap, linewidth=lw)
    lc.set_array((values[:-1] + values[1:]) / 2.0)
    if vmin is not None:
        lc.set_clim(vmin=vmin)
    if vmax is not None:
        lc.set_clim(vmax=vmax)
    return lc


def render(
    profile,
    segments,
    line,
    v_target_ms,
    name: str,
    out_path: Path,
    *,
    line_used: str = "heuristic",
) -> None:
    # matplotlib is only needed for the renders: importing it here keeps
    # the table generation (and its tests) free of it.
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    left, right = compute_edges(profile)
    v_kmh = v_target_ms * 3.6
    label = line_label(line_used)

    fig = plt.figure(figsize=(13, 9))
    gs = fig.add_gridspec(2, 1, height_ratios=[3, 1], hspace=0.28)
    ax_map = fig.add_subplot(gs[0])
    ax_v = fig.add_subplot(gs[1])

    # --- Track edges + PTH line ----------------------------------------
    ax_map.plot(left[:, 0], left[:, 1], color="#777", lw=0.7, label="drive limits")
    ax_map.plot(right[:, 0], right[:, 1], color="#777", lw=0.7)
    ax_map.plot(
        profile.pos[:, 0], profile.pos[:, 1], color="#bbb", lw=0.6, ls=":", label="PTH line"
    )

    # --- Reference line coloured by target speed -------------------------
    lc = _coloured_polyline(
        line.line_xy,
        v_kmh,
        cmap="viridis",
        lw=3.0,
        vmin=float(np.min(v_kmh)),
        vmax=float(np.max(v_kmh)),
    )
    ax_map.add_collection(lc)
    cbar = fig.colorbar(lc, ax=ax_map, fraction=0.035, pad=0.02)
    cbar.set_label("target speed (km/h)")

    # --- Mark the middle node of every bend --------------------------------
    for seg in segments:
        if seg.kind == "straight":
            continue
        mid = seg.middle_node
        ax_map.plot(
            line.line_xy[mid, 0],
            line.line_xy[mid, 1],
            "o",
            color="red",
            ms=5,
            mec="black",
            mew=0.5,
            zorder=5,
        )

    ax_map.set_aspect("equal", "datalim")
    ax_map.set_title(
        f"{name} — {label} "
        f"({len(segments)} segments, "
        f"target speed {v_kmh.min():.0f}-{v_kmh.max():.0f} km/h)"
    )
    ax_map.set_xlabel("X (m)")
    ax_map.set_ylabel("Y (m)")
    ax_map.legend(loc="best", fontsize=8)
    ax_map.grid(alpha=0.3)

    # --- Speed vs distance --------------------------------------------
    ax_v.plot(profile.s, v_kmh, color="#1f77b4", lw=1.4)
    ax_v.fill_between(profile.s, 0, v_kmh, color="#1f77b4", alpha=0.18)
    # mark turn segments as shaded background
    for seg in segments:
        if seg.kind == "straight":
            continue
        colour = "#ffd6d6" if seg.kind == "right" else "#d6e8ff"
        if seg.wraps:  # a bend across the finish line: one band at each end
            ax_v.axvspan(seg.s_start_m, profile.s[-1], color=colour, alpha=0.4)
            ax_v.axvspan(profile.s[0], seg.s_end_m, color=colour, alpha=0.4)
        else:
            ax_v.axvspan(seg.s_start_m, seg.s_end_m, color=colour, alpha=0.4)
    ax_v.set_xlabel("distance from the finish line (m)")
    ax_v.set_ylabel("v_target (km/h)")
    ax_v.set_xlim(profile.s[0], profile.s[-1])
    ax_v.set_ylim(0, v_kmh.max() * 1.05)
    ax_v.grid(alpha=0.3)
    ax_v.set_title("blue band = left turn  •  red band = right turn")

    fig.suptitle(
        f"{name}: reference line and friction-limited target speed (upper bound)",
        fontsize=13,
        y=0.995,
    )
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def _base_row(name: str, track, pin: PinInfo | None) -> dict:
    """The part of a summary row that does not need a profile."""
    row = {
        "variant": name,
        "env": name[:2],
        "status": "empty",
        "line_source": "",
        "closed": False,
        "n_nodes": 0,
        "n_pit_nodes": int(track.num_pit0_nodes + track.num_pit1_nodes),
        "pit_paths": [
            track.pos[part, :2].round(2).tolist()
            for part in (track.pit0_slice, track.pit1_slice)
            if part.stop - part.start >= 2
        ],
        "finish_node": -1 if track.finish_line_node is None else int(track.finish_line_node),
        "n_segments": 0,
        "env_layout_count": -1,
        # Map checkpoints and provenance, stored in the manifest only.
        "split_nodes": list(track.split_nodes),
        "pth_version": int(track.version),
        "pth_revision": int(track.revision),
        "pth_mini_rev": int(track.mini_rev),
    }
    if pin is not None:
        row.update(
            {
                "env_x_min_m": pin.x_min_m,
                "env_x_max_m": pin.x_max_m,
                "env_y_min_m": pin.y_min_m,
                "env_y_max_m": pin.y_max_m,
                "env_layout_count": int(pin.layout_count),
            }
        )
    return row


def process_one(
    pth_file: Path,
    out_dir: Path,
    *,
    mu_lat: float,
    mu_long: float,
    v_cap_ms: float,
    straight_radius: float,
    min_segment_m: float,
    edge_margin_m: float,
    mu_lat_aero_k: float = 0.0,
    pin: PinInfo | None = None,
    line_source: str = "auto",
    knw_car: str = "FBM",
    knw_dir: Path = DEFAULT_KNW_DIR,
    render_png: bool = True,
) -> dict:
    name = pth_file.stem.upper()
    track = parse_pth(pth_file)
    profile = compute_profile(track)
    row = _base_row(name, track, pin)
    if profile.s.size < 4:
        return row

    segments = segment_track(
        profile, straight_radius_m=straight_radius, min_segment_m=min_segment_m
    )

    # Canonical source: .knw AI knowledge file for ``knw_car`` if present;
    # otherwise the heuristic outside-apex-outside line.
    line_used = "heuristic"
    line = None
    if line_source in ("auto", "knw"):
        knw_info = load_knw_for(name, knw_car, knw_dir=knw_dir)
        if knw_info is None:
            if line_source == "knw":
                row["status"] = f"no-knw-for-{knw_car}"
                return row
        else:
            try:
                line = compute_knw_line(profile, knw_info, edge_margin_m=edge_margin_m)
                line_used = f"knw:{knw_car}"
                row["knw_version"] = f"0x{knw_info.version:04X}"
            except ValueError as exc:
                # The .knw was not made for this path (node counts differ).
                if line_source == "knw":
                    row["status"] = f"knw-mismatch-{knw_car}"
                    return row
                print(f"[warn] {name}: {exc}; using the heuristic line", file=sys.stderr)
    if line is None:
        line = compute_geometric_line(profile, segments, edge_margin_m=edge_margin_m)
    v_target = compute_target_speed(
        profile, mu_lat=mu_lat, mu_long=mu_long, v_cap_ms=v_cap_ms, mu_lat_aero_k=mu_lat_aero_k
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    if render_png:
        render(
            profile,
            segments,
            line,
            v_target,
            name,
            out_dir / f"{name}_racing.png",
            line_used=line_used,
        )

    # One row per main-path node, from the finish line; ``pth_node`` is
    # the raw PTH node id of the row (what InSim calls Node).
    # LF line endings whatever the platform, like the rest of the repository.
    build_racing_table(profile, segments, line, v_target).to_csv(
        out_dir / f"{name}_racing.csv",
        index=False,
        lineterminator="\n",
        float_format=FLOAT_FORMAT,
    )

    z_min, z_max = profile.elevation_range_m
    row.update(
        {
            "status": "ok",
            "line_source": line_used,
            "closed": bool(profile.closed),
            "n_nodes": int(profile.s.size),
            "n_segments": len(segments),
            "length_m": float(profile.lap_length_m),
            "climb_m": float(profile.total_climb_m),
            "elev_min_m": float(z_min),
            "elev_max_m": float(z_max),
            "min_radius_m": float(np.min(profile.radius_m)),
            "max_slope_pct": float(np.max(np.abs(profile.slope_pct))),
            "mean_width_m": float(np.mean(profile.width)),
            "mean_drive_left_m": float(np.mean(profile.drive_left_m)),
            "mean_drive_right_m": float(np.mean(profile.drive_right_m)),
            "mean_limit_left_m": float(np.mean(profile.limit_left_m)),
            "mean_limit_right_m": float(np.mean(profile.limit_right_m)),
            "v_min_kmh": float(np.min(v_target) * 3.6),
            "v_max_kmh": float(np.max(v_target) * 3.6),
        }
    )
    return row


# ---------------------------------------------------------------------------
# Summary and manifest
# ---------------------------------------------------------------------------


def summary_frame(rows: list[dict]) -> pd.DataFrame:
    """Summary rows as a frame with the fixed column order and integer columns."""
    frame = pd.DataFrame(rows).reindex(columns=list(SUMMARY_COLUMNS))
    for col in SUMMARY_INT_COLUMNS:
        frame[col] = pd.to_numeric(frame[col], errors="coerce").fillna(-1).astype(np.int64)
    frame["closed"] = frame["closed"].eq(True)  # a missing value is "not closed"
    for col in ("line_source", "status", "env"):
        frame[col] = frame[col].fillna("")
    return frame.sort_values("variant", kind="stable").reset_index(drop=True)


def write_summary(out_dir: Path, rows: list[dict], *, replace_all: bool) -> Path:
    """Write the summary; a partial run only replaces the rows it produced."""
    out_csv = out_dir / SUMMARY_NAME
    frame = summary_frame(rows)
    if not replace_all and out_csv.exists():
        old = pd.read_csv(out_csv, keep_default_na=False, na_values=[""])
        kept = old[~old["variant"].isin(frame["variant"])]
        frame = summary_frame([*kept.to_dict("records"), *frame.to_dict("records")])
    out_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_csv, index=False, lineterminator="\n", float_format=FLOAT_FORMAT)
    return out_csv


def generator_commit() -> dict:
    """Commit of the repository this script runs from, and whether it is clean."""

    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", "-C", str(REPO_ROOT), *args],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    commit = git("rev-parse", "HEAD")
    # Only the code that makes the tables counts, not the tables themselves.
    status = git("status", "--porcelain", "--", "src", "scripts")
    return {
        "commit": commit or "unknown",
        "dirty": bool(status) if status is not None else None,
    }


def write_pit_paths(out_dir: Path, rows: list[dict], *, replace_all: bool) -> None:
    """Write map-only guides separately from the racing line and lap distance."""
    path = out_dir / "_pit_paths.json"
    data = {}
    if path.exists() and not replace_all:
        data = json.loads(path.read_text(encoding="utf-8"))
    for row in rows:
        key = row["variant"]
        data.pop(key, None)
        if row.get("status") == "ok" and row.get("pit_paths"):
            data[key] = {
                "n_nodes": row["n_nodes"],
                "finish_node": row["finish_node"],
                "paths": row["pit_paths"],
            }
    if data or path.exists():
        lines = [
            json.dumps(k) + ":" + json.dumps(data[k], separators=(",", ":")) for k in sorted(data)
        ]
        path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8", newline="\n")


def write_manifest(
    out_dir: Path,
    rows: list[dict],
    *,
    parameters: dict,
    replace_all: bool,
    lfs_version: str | None = None,
    now: datetime.datetime | None = None,
) -> Path:
    """Record where the tables in ``out_dir`` came from."""
    out_json = out_dir / MANIFEST_NAME
    stamp = (now or datetime.datetime.now(datetime.UTC)).strftime("%Y-%m-%dT%H:%M:%SZ")
    generator = {"script": "scripts/racing_line_view.py", **generator_commit()}

    def track_entry(row: dict) -> dict:
        return {
            "status": row.get("status", ""),
            "line_source": row.get("line_source", ""),
            "closed": bool(row.get("closed", False)),
            "n_nodes": int(row.get("n_nodes", 0)),
            "finish_node": row.get("finish_node", -1),
            "split_nodes": row.get("split_nodes", []),
            "pth_version": row.get("pth_version"),
            "pth_revision": row.get("pth_revision"),
            "pth_mini_rev": row.get("pth_mini_rev"),
            **({"knw_version": row["knw_version"]} if row.get("knw_version") else {}),
        }

    tracks = {row["variant"]: track_entry(row) for row in rows}
    manifest: dict | None = None
    if not replace_all and out_json.exists():
        try:
            manifest = json.loads(out_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = None
    if manifest is not None and isinstance(manifest.get("tracks"), dict):
        # A partial run: keep the description of the full run and say, per
        # track, what was regenerated since and how.
        for name, entry in tracks.items():
            manifest["tracks"][name] = {
                **entry,
                "regenerated": {
                    "generated_utc": stamp,
                    "generator": generator,
                    "lfs_version": lfs_version,
                    "parameters": parameters,
                },
            }
    else:
        revisions = sorted(
            {
                (r["pth_version"], r["pth_revision"], r["pth_mini_rev"])
                for r in rows
                if r.get("pth_revision") is not None
            }
        )
        knw_versions: dict[str, int] = {}
        for r in rows:
            if r.get("knw_version"):
                knw_versions[r["knw_version"]] = knw_versions.get(r["knw_version"], 0) + 1
        knw_versions = dict(sorted(knw_versions.items()))
        manifest = {
            "format": MANIFEST_FORMAT,
            "generator": generator,
            "generated_utc": stamp,
            "source": {
                "lfs_version": lfs_version,
                "pth_files": len(rows),
                "pth_version_revision_minirev": [list(r) for r in revisions],
                "knw_car": parameters.get("knw_car"),
                "knw_lines": sum(
                    1 for r in rows if str(r.get("line_source", "")).startswith("knw:")
                ),
                "knw_file_versions": knw_versions,
                "heuristic_lines": sum(1 for r in rows if r.get("line_source") == "heuristic"),
            },
            "parameters": parameters,
            "tracks": tracks,
        }
    manifest["tracks"] = dict(sorted(manifest["tracks"].items()))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return out_json


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("track", nargs="?", default=None, help="LFS variant (e.g. BL1) or .pth file")
    ap.add_argument("--all", action="store_true", help="process every PTH in --smx-dir")
    ap.add_argument("--smx-dir", type=Path, default=DEFAULT_SMX_DIR)
    ap.add_argument("--lfs-version", help="source version to record in the manifest, if known")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument(
        "--no-png",
        action="store_true",
        help="write only the tables, the summary and the manifest (no matplotlib needed)",
    )
    ap.add_argument(
        "--mu-lat",
        type=float,
        default=1.4,
        help="lateral grip coefficient (default 1.4 ~ formula car)",
    )
    ap.add_argument(
        "--mu-long", type=float, default=1.2, help="longitudinal grip coefficient (default 1.2)"
    )
    ap.add_argument(
        "--v-cap-kmh",
        type=float,
        default=288.0,
        help="hard top-speed cap in km/h (default 288 = 80 m/s)",
    )
    ap.add_argument(
        "--car",
        default=None,
        help="LFS car short name or mod id; if given, μ_lat/μ_long "
        "are the ones the application uses for that car (the "
        "built-in table, your cars.json in the data folder, a "
        "calibration), overriding --mu-lat/--mu-long unless those "
        "flags are explicitly set.",
    )
    ap.add_argument("--straight-radius", type=float, default=250.0)
    ap.add_argument("--min-segment-m", type=float, default=25.0)
    ap.add_argument("--edge-margin-m", type=float, default=0.4)
    ap.add_argument(
        "--line-source",
        choices=["auto", "knw", "heuristic"],
        default="auto",
        help="auto = .knw if present else heuristic (default); "
        "knw = require .knw; heuristic = never use .knw.",
    )
    ap.add_argument(
        "--knw-car",
        default="FBM",
        help="car whose .knw AI line is used (default FBM; a layout "
        "without a .knw for it falls back to the heuristic line).",
    )
    ap.add_argument("--knw-dir", type=Path, default=DEFAULT_KNW_DIR)
    args = ap.parse_args(argv)

    if not args.track and not args.all:
        ap.error("provide a track name or --all")

    # If --car is given, override μ from the calibration store / bundled
    # table unless the user *explicitly* passed --mu-lat / --mu-long.
    explicit = {a.split("=")[0] for a in (argv if argv is not None else sys.argv[1:])}
    aero_k = 0.0
    if args.car:
        from lfs_telemetry.telemetry.car_calibration import CarSpecStore

        spec = CarSpecStore().spec_for(args.car)
        if "--mu-lat" not in explicit:
            args.mu_lat = spec.mu_lat
        if "--mu-long" not in explicit:
            args.mu_long = spec.mu_long
        aero_k = spec.mu_lat_aero_k
        aero_note = f" + {aero_k:.2e}·v²" if aero_k > 0 else ""
        print(
            f"[racing_line] car={args.car.upper()} -> μ_lat={args.mu_lat:.2f}"
            f"{aero_note} μ_long={args.mu_long:.2f}",
            file=sys.stderr,
        )

    files: list[Path]
    if args.all:
        files = list_path_files(args.smx_dir)
    else:
        p = Path(args.track)
        if p.suffix.lower() == ".pth" and p.exists():
            files = [p]
        else:
            files = [args.smx_dir / f"{args.track.upper()}.pth"]

    # Pre-load PIN files so each variant can be tagged with its env bbox.
    pins = load_all_pins(args.smx_dir)

    summary_rows = []
    for pth in files:
        if not pth.exists():
            print(f"[skip] {pth} not found", file=sys.stderr)
            continue
        env = pth.stem[:2].upper()
        try:
            row = process_one(
                pth,
                args.out,
                mu_lat=args.mu_lat,
                mu_long=args.mu_long,
                v_cap_ms=args.v_cap_kmh / 3.6,
                straight_radius=args.straight_radius,
                min_segment_m=args.min_segment_m,
                edge_margin_m=args.edge_margin_m,
                mu_lat_aero_k=aero_k,
                pin=pins.get(env),
                line_source=args.line_source,
                knw_car=args.knw_car,
                knw_dir=args.knw_dir,
                render_png=not args.no_png,
            )
        except Exception as exc:
            print(f"[error] {pth.stem}: {exc}", file=sys.stderr)
            traceback.print_exc()
            continue
        print(
            f"  {row['variant']:<6} {row.get('status', '?'):<6} "
            f"src={row.get('line_source') or '-':<10} "
            f"v={row.get('v_min_kmh', 0):.0f}-{row.get('v_max_kmh', 0):.0f} km/h"
            f"   segs={row.get('n_segments', '-')}",
            file=sys.stderr,
        )
        summary_rows.append(row)

    if summary_rows:
        parameters = {
            "mu_lat": float(args.mu_lat),
            "mu_long": float(args.mu_long),
            "mu_lat_aero_k": float(aero_k),
            "v_cap_kmh": float(args.v_cap_kmh),
            "car": args.car.upper() if args.car else None,
            "straight_radius_m": float(args.straight_radius),
            "min_segment_m": float(args.min_segment_m),
            "edge_margin_m": float(args.edge_margin_m),
            "line_source": args.line_source,
            "knw_car": args.knw_car.upper(),
        }
        out_csv = write_summary(args.out, summary_rows, replace_all=args.all)
        write_pit_paths(args.out, summary_rows, replace_all=args.all)
        out_json = write_manifest(
            args.out,
            summary_rows,
            parameters=parameters,
            replace_all=args.all,
            lfs_version=args.lfs_version,
        )
        print(f"[summary] wrote {out_csv} and {out_json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
