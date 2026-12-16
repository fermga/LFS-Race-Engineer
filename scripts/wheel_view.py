"""Per-wheel view of one lap of a capture: tyres, suspension and load.

Three figures:
  - eight traces per wheel against time (load, suspension travel, slip
    ratio, slip angle, force along and across the tyre, wheel speed, tyre
    air temperature);
  - the friction circle of each wheel (force across / along the tyre
    over the load it carries);
  - where the load is: front, left and diagonal share over time.

Usage:
    python scripts/wheel_view.py stint_lap01.csv                      # three windows
    python scripts/wheel_view.py stint_lap01.csv --output out/lap01 --no-show

``--output out/lap01`` writes ``out/lap01_wheels.png``,
``out/lap01_friction.png`` and ``out/lap01_balance.png``.

The forces are the tyre's own, from the enriched table. The capture's
``x_force_n`` / ``y_force_n`` are in car axes (X to the right, Y
forwards), which on a steered wheel are neither along nor across it.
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

FIGURES = ("wheels", "friction", "balance")

#: (channel suffix after ``wheel_<c>_``, what to add to its registry label)
PANELS = (
    ("vertical_load_n", ""),
    ("susp_deflect_m", ""),
    ("slip_ratio", "\n(+ = driving)"),
    ("tan_slip_angle", "\n(+ = force to the right)"),
    ("tyre_long_force_n", "\n(+ = driving)"),
    ("tyre_lat_force_n", "\n(+ = to the right)"),
    ("ang_vel_rads", ""),
    ("air_temp_c", ""),
)


def _pyplot(*, windows: bool):
    """matplotlib.pyplot, on a backend that needs no display unless ``windows``."""
    import matplotlib

    if not windows:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def rolling_radius_m(df: pd.DataFrame) -> float | None:
    """Rolling radius the wheels show: ground speed over wheel speed.

    The median over the samples where the car moves and the wheel is not
    driven or braked hard; ``None`` when the lap has none.
    """
    if "ground_speed_ms" not in df.columns:
        return None
    speed = df["ground_speed_ms"].to_numpy(dtype=float)
    ratios = []
    for wheel in axes_of.WHEELS:
        turning = df[f"wheel_{wheel}_ang_vel_rads"].to_numpy(dtype=float)
        slip = df[f"wheel_{wheel}_slip_ratio"].to_numpy(dtype=float)
        rolling = (speed > 5.0) & (turning > 1.0) & (np.abs(slip) < 0.02)
        ratios.append(speed[rolling] / turning[rolling])
    ratios = np.concatenate(ratios)
    return float(np.median(ratios)) if ratios.size else None


def plot_wheels(plt, df: pd.DataFrame, title: str):
    time = axes_of.elapsed_s(df)
    fig, panels = plt.subplots(8, 1, figsize=(14, 18), sharex=True, gridspec_kw={"hspace": 0.2})
    fig.suptitle(title, fontsize=13, y=0.985)
    fig.subplots_adjust(top=0.96)
    for ax, (suffix, note) in zip(panels, PANELS, strict=True):
        for wheel in axes_of.WHEELS:
            ax.plot(
                time.values,
                df[f"wheel_{wheel}_{suffix}"].to_numpy(dtype=float),
                color=axes_of.WHEEL_COLORS[wheel],
                lw=0.8,
                label=wheel,
            )
        ax.set_ylabel(axes_of.wheel_label(suffix) + note)
        ax.grid(alpha=0.25)
    # What the wheels would turn at without slip: a wheel well below the
    # line is locking, one well above it is spinning.
    radius = rolling_radius_m(df)
    speed_panel = panels[6]
    if radius is not None:
        speed_panel.plot(
            time.values,
            df["ground_speed_ms"] / radius,
            color="#191919",
            lw=0.7,
            ls="--",
            label=f"ground speed / {radius:.3f} m",
        )
    panels[0].legend(loc="upper left", fontsize=8, ncol=4)
    speed_panel.legend(loc="upper left", fontsize=8, ncol=5)
    panels[-1].set_xlabel(time.label)
    fig.align_ylabels(panels)
    return fig


def plot_friction_circles(plt, df: pd.DataFrame, title: str):
    time = axes_of.elapsed_s(df)
    fig, grid = plt.subplots(2, 2, figsize=(11, 11))
    fig.suptitle(title, fontsize=13)
    turn = np.linspace(0, 2 * np.pi, 200)
    points = None
    for wheel, ax in zip(axes_of.WHEELS, grid.flat, strict=True):  # FL FR / RL RR
        lateral, longitudinal = axes_of.tyre_grip_use(df, wheel)
        points = ax.scatter(
            lateral.values, longitudinal.values, c=time.values, cmap="viridis", s=4, lw=0
        )
        for radius in (0.5, 1.0, 1.5):
            ax.plot(radius * np.cos(turn), radius * np.sin(turn), color="#9c9c9c", lw=0.5, ls="--")
        ax.axhline(0, color="#191919", lw=0.3)
        ax.axvline(0, color="#191919", lw=0.3)
        ax.set_aspect("equal")
        ax.set_xlim(-2, 2)
        ax.set_ylim(-2, 2)
        ax.set_xlabel(lateral.label, fontsize=9)
        ax.set_ylabel(longitudinal.label, fontsize=9)
        ax.set_title(wheel, fontweight="bold")
        ax.grid(alpha=0.25)
    fig.colorbar(points, ax=grid, shrink=0.6, pad=0.02).set_label(time.label)
    return fig


def plot_load_balance(plt, df: pd.DataFrame, title: str):
    time = axes_of.elapsed_s(df)
    shares = (
        ("load_front_frac", "Front wheels [%]"),
        ("load_left_frac", "Left wheels [%]"),
        ("load_diag_fl_rr_frac", "FL + RR diagonal [%]"),
    )
    fig, panels = plt.subplots(3, 1, figsize=(14, 9), sharex=True)
    fig.suptitle(title, fontsize=13)
    for ax, (column, text) in zip(panels, shares, strict=True):
        ax.plot(time.values, df[column] * 100.0, color="#257de0", lw=0.9)
        ax.axhline(50, color="#191919", lw=0.4, ls="--")
        ax.set_ylabel(text)
        ax.grid(alpha=0.25)
    panels[-1].set_xlabel(time.label)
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
        help="write <OUTPUT>_wheels.png, <OUTPUT>_friction.png and <OUTPUT>_balance.png",
    )
    ap.add_argument("--no-show", action="store_true", help="do not open windows")
    args = ap.parse_args(argv)

    try:
        df = LapTelemetry.from_csv(args.csv).enriched
        if df.empty:
            raise ValueError("the file has no samples")
        plt = _pyplot(windows=not args.no_show)
        name = args.csv.name
        figures = (
            plot_wheels(plt, df, f"{name}: wheels"),
            plot_friction_circles(plt, df, f"{name}: friction circle of each wheel"),
            plot_load_balance(plt, df, f"{name}: share of the load"),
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
