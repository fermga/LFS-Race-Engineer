"""MoTeC-style view of one lap of a capture: traces, g-g diagram and map.

Usage:
    python scripts/motec_view.py stint_lap01.csv                      # three windows
    python scripts/motec_view.py stint_lap01.csv --output out/lap01 --no-show

``--output out/lap01`` writes ``out/lap01_lap.png``, ``out/lap01_gg.png``
and ``out/lap01_map.png``; with ``--no-show`` no window is opened and no
display is needed.

The lap is read with the package (the file's comment lines are skipped)
and plotted from its enriched table: accelerations are the car-frame
ones (the capture's ``accel_x`` / ``accel_y`` are world axes), the speed
is the speed over the ground and the gear is the one on the dashboard.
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

FIGURES = ("lap", "gg", "map")


def _pyplot(*, windows: bool):
    """matplotlib.pyplot, on a backend that needs no display unless ``windows``."""
    import matplotlib

    if not windows:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _wheel_panel(ax, t: np.ndarray, df: pd.DataFrame, column: str, scale: float = 1.0) -> None:
    """One line per wheel of ``column`` (a name with ``{c}`` for the wheel)."""
    for wheel in axes_of.WHEELS:
        name = column.format(c=wheel)
        if name in df.columns:
            ax.plot(t, df[name] * scale, color=axes_of.WHEEL_COLORS[wheel], lw=0.8, label=wheel)
    ax.legend(loc="upper left", fontsize=8, ncol=4)


def plot_lap(plt, df: pd.DataFrame, title: str):
    """Nine traces against time, one quantity per panel."""
    time = axes_of.elapsed_s(df)
    t = time.values
    speed = axes_of.speed_kmh(df)
    lateral, longitudinal = axes_of.g_g(df)
    fig, panels = plt.subplots(
        9,
        1,
        figsize=(14, 18),
        sharex=True,
        gridspec_kw={"hspace": 0.18, "height_ratios": [2, 1, 1.4, 1.4, 1, 1.4, 1.4, 1.4, 1.4]},
    )
    fig.suptitle(title, fontsize=13, y=0.985)
    fig.subplots_adjust(top=0.96)

    panels[0].plot(t, speed.values, color="#191919", lw=1.2)
    panels[0].set_ylabel(speed.label)

    panels[1].plot(t, df["rpm"], color="#666666", lw=0.9)
    panels[1].set_ylabel(axes_of.label("rpm"))

    ax = panels[2]
    ax.fill_between(t, 0, df["throttle"] * 100, color="#00b894", alpha=0.6, lw=0, label="Throttle")
    ax.fill_between(t, 0, -df["brake"] * 100, color="#ec4647", alpha=0.6, lw=0, label="Brake")
    ax.plot(t, df["clutch"] * 100, color="#257de0", lw=0.9, label="Clutch")
    ax.set_ylabel("Pedals [%]\n(brake downwards)")
    ax.set_ylim(-105, 105)
    ax.legend(loc="upper left", fontsize=8, ncol=3)

    panels[3].plot(t, np.degrees(df["input_steer"]), color="#6a4ce2", lw=1.0)
    panels[3].set_ylabel("Steer at the wheels [°]\n(+ = left)")

    gear = df["gear_lfs"].astype(float)
    panels[4].plot(t, gear, drawstyle="steps-post", color="#191919", lw=1.0)
    panels[4].set_ylabel("Gear\n(0 = N, −1 = R)")
    if gear.notna().any():
        panels[4].set_yticks(range(int(gear.min()), int(gear.max()) + 1))

    ax = panels[5]
    ax.plot(t, longitudinal.values, color="#ec4647", lw=0.9, label="Longitudinal (+ forwards)")
    ax.plot(t, lateral.values, color="#257de0", lw=0.9, label="Lateral (+ right)")
    ax.set_ylabel("Acceleration [g]\n(car frame)")
    ax.legend(loc="upper left", fontsize=8, ncol=2)

    _wheel_panel(panels[6], t, df, "wheel_{c}_susp_deflect_m", 1000.0)
    panels[6].set_ylabel("Susp. travel [mm]")
    _wheel_panel(panels[7], t, df, "wheel_{c}_vertical_load_n")
    panels[7].set_ylabel(axes_of.wheel_label("vertical_load_n"))
    for wheel in axes_of.WHEELS:
        slip = df[f"wheel_{wheel}_slip_ratio"].abs() + df[f"wheel_{wheel}_tan_slip_angle"].abs()
        panels[8].plot(t, slip, color=axes_of.WHEEL_COLORS[wheel], lw=0.8, label=wheel)
    panels[8].legend(loc="upper left", fontsize=8, ncol=4)
    panels[8].set_ylabel("Slip\n|ratio| + |tan α|")
    panels[8].set_xlabel(time.label)

    for ax in panels:
        ax.grid(alpha=0.25)
    for ax in (panels[2], panels[3], panels[5]):  # where zero means something
        ax.axhline(0, color="#191919", lw=0.4)
    fig.align_ylabels(panels)
    return fig


def plot_gg(plt, df: pd.DataFrame, title: str):
    """g-g diagram: lateral against longitudinal acceleration, in the car frame."""
    lateral, longitudinal = axes_of.g_g(df)
    speed = axes_of.speed_kmh(df)
    fig, ax = plt.subplots(figsize=(7.5, 7))
    points = ax.scatter(
        lateral.values, longitudinal.values, c=speed.values, cmap="viridis", s=5, lw=0
    )
    fig.colorbar(points, ax=ax).set_label(speed.label)
    turn = np.linspace(0, 2 * np.pi, 200)
    for radius in (0.5, 1.0, 1.5):
        ax.plot(radius * np.cos(turn), radius * np.sin(turn), color="#9c9c9c", lw=0.6, ls="--")
        ax.text(radius * 0.71, radius * 0.71, f"{radius} g", fontsize=8, color="#666666")
    ax.axhline(0, color="#191919", lw=0.4)
    ax.axvline(0, color="#191919", lw=0.4)
    ax.set_xlabel(lateral.label)
    ax.set_ylabel(longitudinal.label)
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    both = np.abs(np.concatenate([lateral.values, longitudinal.values]))
    reach = max(2.0, float(np.ceil(np.nanmax(both)))) if np.isfinite(both).any() else 2.0
    ax.set_xlim(-reach, reach)
    ax.set_ylim(-reach, reach)
    ax.grid(alpha=0.25)
    return fig


def plot_track_map(plt, df: pd.DataFrame, title: str):
    """Where the car went, seen from above (north up), coloured by speed."""
    speed = axes_of.speed_kmh(df)
    fig, ax = plt.subplots(figsize=(9, 7))
    points = ax.scatter(df["pos_x"], df["pos_y"], c=speed.values, cmap="viridis", s=3, lw=0)
    fig.colorbar(points, ax=ax).set_label(speed.label)
    ax.set_aspect("equal")
    ax.set_xlabel("World X [m]  (east)")
    ax.set_ylabel("World Y [m]  (north)")
    ax.set_title(title, fontsize=10)
    ax.grid(alpha=0.25)
    return fig


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("csv", type=Path, help="lap file of a capture")
    ap.add_argument(
        "--output",
        "--save",
        dest="output",
        type=Path,
        default=None,
        help="write <OUTPUT>_lap.png, <OUTPUT>_gg.png and <OUTPUT>_map.png",
    )
    ap.add_argument("--no-show", action="store_true", help="do not open windows")
    args = ap.parse_args(argv)

    try:
        df = LapTelemetry.from_csv(args.csv).enriched
        if df.empty:
            raise ValueError("the file has no samples")
        time = axes_of.elapsed_s(df).values
        plt = _pyplot(windows=not args.no_show)
        name = args.csv.name
        figures = (
            plot_lap(plt, df, f"{name}: {len(df)} samples, {time[-1]:.3f} s"),
            plot_gg(plt, df, f"g-g diagram\n{name}"),
            plot_track_map(plt, df, f"Track map\n{name}"),
        )
    except (OSError, KeyError, ValueError) as exc:
        print(f"error: cannot plot {args.csv}: {exc}", file=sys.stderr)
        return 1

    if args.output is not None:
        base = args.output.with_suffix("") if args.output.suffix.lower() == ".png" else args.output
        base.parent.mkdir(parents=True, exist_ok=True)
        for fig, kind in zip(figures, FIGURES, strict=True):
            target = base.with_name(f"{base.name}_{kind}.png")
            fig.savefig(target, dpi=130, bbox_inches="tight")
            print(f"wrote {target}")
    if not args.no_show:
        plt.show()
    for fig in figures:
        plt.close(fig)
    return 0


if __name__ == "__main__":
    sys.exit(main())
