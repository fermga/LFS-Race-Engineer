"""``lfs-telemetry reslice`` subcommand."""

from __future__ import annotations

import argparse
import sys

from ..telemetry.lap_slicer import reslice_csv


def _cmd_reslice(args: argparse.Namespace) -> int:
    """Cut a session file into per-lap files, as the capture would have."""
    src = args.input
    if not src.exists():
        print(f"[reslice] {src} does not exist", file=sys.stderr)
        return 2
    out_dir = args.out_dir if args.out_dir is not None else src.parent
    stem = args.stem if args.stem else src.stem
    written = reslice_csv(
        src,
        out_dir=out_dir,
        stem=stem,
        suffix=args.suffix,
        session_tag=args.session_tag,
        include_out_lap=bool(getattr(args, "include_out_lap", False)),
    )
    if not written:
        print(
            "[reslice] no complete lap found (a lap runs from one finish crossing to the next).",
            file=sys.stderr,
        )
        return 1
    for path, lap, n in written:
        official = f" ({lap.lap_ms / 1000.0:.3f}s)" if lap.lap_ms else ""
        partial = "" if lap.complete else " [not a complete lap]"
        print(
            f"[reslice] wrote {n:5d} rows to {path}"
            f" [ruler={lap.distance_m:.1f}m, dur={lap.duration_s:.2f}s]{official}{partial}"
        )
    return 0
