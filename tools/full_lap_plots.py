"""Write a pack of plots for one lap of a capture.

Nine PNGs, all drawn from the enriched table of the lap:

* speed, pedals, steering, revs and gear along the lap,
* g-g diagram (car-frame lateral against longitudinal acceleration),
* friction-circle use per wheel,
* vertical load per wheel,
* load transfer, measured against the rigid-body estimate,
* yaw rate against the neutral-steer one, and the understeer index,
* tyre work per wheel,
* track map coloured by speed and by friction use,
* steering torque and force-feedback load.

Usage:
    python tools/full_lap_plots.py stint_lap01.csv reports/plots/

The horizontal axis is the position on the track ruler (the distance
driven, or the time, for captures that lack it). No window is opened.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import plot_axes as axes_of

_INK = "#191919"
_GREY = "#8c8c8c"
_BLUE = "#257de0"
_RED = "#ec4647"
_AQUA = "#00b894"


def _pyplot():
    """matplotlib.pyplot on the backend that only writes files."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _save(plt, fig, path: Path, written: list[Path]) -> None:
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    written.append(path)
    print(f"  · {path.name}")


def _has(df: pd.DataFrame, *columns: str) -> bool:
    return all(c in df.columns and df[c].notna().any() for c in columns)


def _wheel_lines(ax, x: np.ndarray, df: pd.DataFrame, template: str, transform=None) -> bool:
    """One line per wheel of the channel ``template`` (``{c}`` = wheel); False if none."""
    drawn = False
    for wheel in axes_of.WHEELS:
        column = template.format(c=wheel)
        if _has(df, column):
            values = df[column] if transform is None else transform(df[column])
            ax.plot(x, values, color=axes_of.WHEEL_COLORS[wheel], lw=0.8, label=wheel)
            drawn = True
    return drawn


def plot_inputs(plt, df, out: Path, name: str, written: list[Path]) -> None:
    lap = axes_of.lap_position(df)
    speed = axes_of.speed_kmh(df)
    fig, panels = plt.subplots(5, 1, figsize=(12, 11), sharex=True)
    panels[0].plot(lap.values, speed.values, color=_INK)
    panels[0].set_ylabel(speed.label)
    panels[1].plot(lap.values, df["throttle"], color=_AQUA, label="Throttle")
    panels[1].plot(lap.values, df["brake"], color=_RED, label="Brake")
    panels[1].set_ylabel("Pedals [0-1]")
    panels[1].legend(loc="upper right")
    if _has(df, "input_steer"):
        panels[2].plot(lap.values, np.degrees(df["input_steer"]), color=_BLUE)
    panels[2].set_ylabel("Steer at the wheels [°]\n(+ = left)")
    if _has(df, "rpm"):
        panels[3].plot(lap.values, df["rpm"], color=_GREY)
    panels[3].set_ylabel(axes_of.label("rpm"))
    if _has(df, "gear_lfs"):
        panels[4].step(lap.values, df["gear_lfs"].astype(float), color=_INK, where="post")
    panels[4].set_ylabel("Gear\n(0 = N, −1 = R)")
    panels[4].set_xlabel(lap.label)
    for ax in panels:
        ax.grid(alpha=0.25)
    fig.suptitle(f"{name}: driver inputs and speed", fontsize=13)
    _save(plt, fig, out / f"{name}_01_inputs.png", written)


def plot_gg(plt, df, out: Path, name: str, g: float, written: list[Path]) -> None:
    if not _has(df, "accel_lat_mps2", "accel_long_mps2"):
        return
    lateral, longitudinal = axes_of.g_g(df, g)
    speed = axes_of.speed_kmh(df)
    fig, ax = plt.subplots(figsize=(7.5, 7.5))
    points = ax.scatter(
        lateral.values, longitudinal.values, c=speed.values, s=5, lw=0, cmap="viridis"
    )
    reach = float(np.nanmax(np.abs(np.concatenate([lateral.values, longitudinal.values])))) * 1.05
    ax.set_xlim(-reach, reach)
    ax.set_ylim(-reach, reach)
    ax.axhline(0, color=_INK, lw=0.5)
    ax.axvline(0, color=_INK, lw=0.5)
    for radius in (0.5, 1.0, 1.5, 2.0):
        ax.add_artist(plt.Circle((0, 0), radius, fill=False, color=_GREY, ls="--", lw=0.5))
    ax.set_aspect("equal")
    ax.set_xlabel(lateral.label)
    ax.set_ylabel(longitudinal.label)
    ax.set_title(f"{name}: g-g diagram")
    fig.colorbar(points, ax=ax, label=speed.label, shrink=0.8)
    ax.grid(alpha=0.25)
    _save(plt, fig, out / f"{name}_02_gg.png", written)


def plot_friction(plt, df, out: Path, name: str, written: list[Path]) -> None:
    lap = axes_of.lap_position(df)
    fig, ax = plt.subplots(figsize=(12, 5))
    if not _wheel_lines(ax, lap.values, df, "friction_use_{c}", lambda s: s.clip(upper=2.0)):
        plt.close(fig)
        return
    ax.axhline(1.0, color=_INK, lw=0.6, ls="--", label="grip of the car spec")
    ax.set_ylim(0, 2.0)
    ax.set_xlabel(lap.label)
    ax.set_ylabel("Share of the friction ellipse in use")
    ax.set_title(f"{name}: friction use per wheel (cut at 2)")
    ax.legend(loc="upper right", ncol=5)
    ax.grid(alpha=0.25)
    _save(plt, fig, out / f"{name}_03_friction.png", written)


def plot_loads(plt, df, out: Path, name: str, written: list[Path]) -> None:
    lap = axes_of.lap_position(df)
    fig, ax = plt.subplots(figsize=(12, 5))
    if not _wheel_lines(ax, lap.values, df, "wheel_{c}_vertical_load_n"):
        plt.close(fig)
        return
    ax.set_xlabel(lap.label)
    ax.set_ylabel(axes_of.wheel_label("vertical_load_n"))
    ax.set_title(f"{name}: vertical load per wheel")
    ax.legend(loc="upper right", ncol=4)
    ax.grid(alpha=0.25)
    _save(plt, fig, out / f"{name}_04_loads.png", written)


def plot_transfer(plt, df, out: Path, name: str, written: list[Path]) -> None:
    pairs = (
        ("long", "Front → rear [N]\n(+ accelerating, − braking)", "m·a_long·h / wheelbase"),
        ("lat", "Right → left [N]\n(+ in right-handers)", "m·a_lat·h / track"),
    )
    if not all(
        _has(df, f"transfer_{k}_n_real", f"transfer_{k}_n_theoretical") for k, _, _ in pairs
    ):
        return
    lap = axes_of.lap_position(df)
    fig, panels = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for ax, (kind, text, formula) in zip(panels, pairs, strict=True):
        rigid = df[f"transfer_{kind}_n_theoretical"]
        ax.plot(lap.values, rigid, color=_GREY, label=f"rigid body ({formula})")
        ax.plot(lap.values, df[f"transfer_{kind}_n_real"], color=_BLUE, lw=0.9, label="wheel loads")
        ax.set_ylabel(text)
        ax.legend(loc="upper right")
        ax.grid(alpha=0.25)
    panels[1].set_xlabel(lap.label)
    fig.suptitle(f"{name}: load transfer, measured against the rigid-body estimate")
    _save(plt, fig, out / f"{name}_05_load_transfer.png", written)


def plot_yaw(plt, df, out: Path, name: str, written: list[Path]) -> None:
    if not _has(df, "yaw_rate_rads", "yaw_rate_theoretical_rads", "understeer_index"):
        return
    lap = axes_of.lap_position(df)
    fig, panels = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    neutral = np.degrees(df["yaw_rate_theoretical_rads"])
    panels[0].plot(lap.values, neutral, color=_GREY, label="neutral steer (v·tan δ / wheelbase)")
    panels[0].plot(lap.values, np.degrees(df["yaw_rate_rads"]), color=_BLUE, label="measured")
    panels[0].set_ylabel("Yaw rate [°/s]\n(+ = turning left)")
    panels[0].legend(loc="upper right")
    panels[1].plot(lap.values, df["understeer_index"], color=_BLUE)
    panels[1].axhline(0, color=_INK, lw=0.5)
    panels[1].set_ylabel("Understeer index\n(+ understeer, − oversteer)")
    panels[1].set_xlabel(lap.label)
    for ax in panels:
        ax.grid(alpha=0.25)
    fig.suptitle(f"{name}: yaw rate against the neutral-steer yaw rate")
    _save(plt, fig, out / f"{name}_06_yaw.png", written)


def plot_tyre_work(plt, df, out: Path, name: str, written: list[Path]) -> None:
    lap = axes_of.lap_position(df)
    fig, ax = plt.subplots(figsize=(12, 5))
    smooth = lambda s: s.rolling(20, min_periods=1).mean()  # noqa: E731
    if not _wheel_lines(ax, lap.values, df, "tyre_work_w_{c}", smooth):
        plt.close(fig)
        return
    ax.set_xlabel(lap.label)
    ax.set_ylabel("Tyre work [W]  (mean of 20 samples)")
    ax.set_title(f"{name}: power each tyre turns into heat")
    ax.legend(loc="upper right", ncol=4)
    ax.grid(alpha=0.25)
    _save(plt, fig, out / f"{name}_07_tyre_work.png", written)


def plot_map(plt, df, out: Path, name: str, written: list[Path]) -> None:
    if not _has(df, "pos_x", "pos_y"):
        return
    speed = axes_of.speed_kmh(df)
    use = [f"friction_use_{w}" for w in axes_of.WHEELS if _has(df, f"friction_use_{w}")]
    fig, panels = plt.subplots(1, 2 if use else 1, figsize=(15 if use else 8, 7), squeeze=False)
    maps = [(speed.values, speed.label, {})]
    if use:
        worst = df[use].max(axis=1).clip(upper=1.5)
        maps.append((worst, "Friction use of the busiest wheel", {"vmin": 0, "vmax": 1.5}))
    for ax, (values, text, limits) in zip(panels[0], maps, strict=True):
        points = ax.scatter(df["pos_x"], df["pos_y"], c=values, s=3, lw=0, cmap="viridis", **limits)
        ax.set_aspect("equal")
        ax.set_xlabel("World X [m]  (east)")
        ax.set_ylabel("World Y [m]  (north)")
        ax.grid(alpha=0.25)
        fig.colorbar(points, ax=ax, shrink=0.8, label=text)
    fig.suptitle(f"{name}: track map")
    _save(plt, fig, out / f"{name}_08_map.png", written)


def plot_steering_ffb(plt, df, out: Path, name: str, written: list[Path]) -> None:
    if not _has(df, "steer_torque_nm", "ffb_load_ratio"):
        return
    lap = axes_of.lap_position(df)
    fig, panels = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
    panels[0].plot(lap.values, df["steer_torque_nm"], color=_BLUE, lw=0.8)
    panels[0].axhline(0, color=_INK, lw=0.4)
    panels[0].set_ylabel(axes_of.label("steer_torque_nm"))
    # A ratio to a reference torque, not a percentage: 1 = the reference.
    panels[1].plot(lap.values, df["ffb_load_ratio"].clip(upper=1.5), color=_BLUE, lw=0.8)
    panels[1].axhline(1.0, color=_INK, lw=0.5, ls="--")
    panels[1].set_ylabel("FFB load [ratio]\n(1 = reference torque)")
    panels[1].set_xlabel(lap.label)
    for ax in panels:
        ax.grid(alpha=0.25)
    fig.suptitle(f"{name}: steering torque and force-feedback load")
    _save(plt, fig, out / f"{name}_09_steering_ffb.png", written)


def write_plots(csv: Path, out: Path) -> list[Path]:
    """Write the plot pack of the lap in ``csv`` to ``out``; returns the files."""
    lap = LapTelemetry.from_csv(csv)
    df = lap.enriched
    if df.empty:
        raise ValueError("the file has no samples")
    out.mkdir(parents=True, exist_ok=True)
    plt = _pyplot()
    name = csv.stem
    written: list[Path] = []
    print(f"Plots of {csv.name} -> {out}")
    plot_inputs(plt, df, out, name, written)
    plot_gg(plt, df, out, name, lap.car.g, written)
    plot_friction(plt, df, out, name, written)
    plot_loads(plt, df, out, name, written)
    plot_transfer(plt, df, out, name, written)
    plot_yaw(plt, df, out, name, written)
    plot_tyre_work(plt, df, out, name, written)
    plot_map(plt, df, out, name, written)
    plot_steering_ffb(plt, df, out, name, written)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("csv", type=Path, help="lap file of a capture")
    ap.add_argument("out_dir", type=Path, help="folder the PNGs are written to")
    args = ap.parse_args(argv)
    try:
        write_plots(args.csv, args.out_dir)
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: cannot plot {args.csv}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
