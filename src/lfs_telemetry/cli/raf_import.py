"""``lfs-telemetry raf-import`` subcommand."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def _raf_inspect(src: Path, n: int) -> int:
    """Diagnostic dump of a RAF file: header, what was detected, first blocks.

    For RAFs whose decoded telemetry looks wrong. Prints the raw bytes of
    the start of each block next to the values read from them, so an
    offset mismatch against the official format shows at a glance.
    """
    from ..telemetry.raf import raf_table, read_raf

    raf = read_raf(src)
    head = raf.header
    table = raf_table(raf)
    print("[raf-inspect] header:")
    print(f"  raf_version        = {head.raf_version}")
    print(f"  update_interval_ms = {head.update_interval_ms}")
    print(f"  header_size        = {head.header_size}")
    print(f"  block_size         = {head.block_size}")
    print(f"  wheel_block_size   = {head.wheel_block_size}")
    print(f"  wheel_block_offset = {head.wheel_block_offset}")
    print(f"  num_blocks         = {head.num_blocks}")
    print(f"  short_track        = {head.short_track_name!r}")
    print(f"  track_ruler_len_m  = {head.track_ruler_length_m:.2f}")
    print(f"  splits_ms          = {head.splits_ms[: head.num_splits]}")
    print(f"  mass_kg            = {head.mass_kg:.1f}")
    print("[raf-inspect] detected:")
    print(f"  blocks read        = {raf.num_blocks}")
    print(f"  block interval     = {raf.block_interval_ms:g} ms (from {raf.time_base})")
    print(f"  duration           = {raf.duration_ms / 1000.0:.3f} s")
    print(f"  complete lap       = {raf.complete}")
    print(f"  ruler covered      = {raf.covered_m:.2f} m")
    print(f"  wheel force layout = {raf.wheel_layout}")
    print(f"  wheels (file slot) = {raf.wheel_slots}")
    for message in raf.warnings:
        print(f"  warning            : {message}")
    if len(table):
        for column in ("indexed_distance_m", "current_lap_dist_m", "speed_ms"):
            values = table[column]
            print(
                f"  {column:18s} : min={values.min():.2f} max={values.max():.2f} "
                f"first={values.iloc[0]:.2f} last={values.iloc[-1]:.2f}"
            )
    raw = src.read_bytes()
    print(f"\n[raf-inspect] first {n} block(s) — raw + decoded:")
    for i in range(min(n, len(table))):
        off = head.header_size + i * head.block_size
        block = raw[off : off + head.block_size]
        r = table.iloc[i]
        print(f"\n  --- block {i} @ file offset {off} ---")
        print(f"  raw[0:32]  = {block[:32].hex(' ')}")
        print(f"  raw[32:64] = {block[32:64].hex(' ')}")
        print(
            f"  throttle={r['throttle']:.3f} brake={r['brake']:.3f} "
            f"clutch={r['clutch']:.3f} handbrake={r['input_handbrake']:.3f}"
        )
        print(
            f"  steer={r['input_steer']:.3f}rad gear={r['gear']} "
            f"speed={r['speed_ms']:.3f}m/s rpm={r['rpm']:.0f}"
        )
        print(
            f"  world accel x/y/z = {r['accel_x']:.2f} {r['accel_y']:.2f} {r['accel_z']:.2f} m/s²"
        )
        print(f"  pos x/y/z   = {r['pos_x']:.2f} {r['pos_y']:.2f} {r['pos_z']:.2f} m")
        print(f"  heading={r['heading']:.3f}rad pitch={r['pitch']:.3f} roll={r['roll']:.3f}")
        print(
            f"  index_dist={r['indexed_distance_m']:.2f}m lap_dist={r['current_lap_dist_m']:.2f}m"
        )
    return 0


def _cmd_raf_import(args: argparse.Namespace) -> int:
    """Convert an LFS RAF replay-analyser file into a lap CSV."""
    from ..telemetry.raf import DEFAULT_SAMPLE_RATE_HZ, import_raf, parse_raf_header

    # What the reader has to say about a file is printed by this command,
    # once and in its own format; without a handler of its own the logger
    # would also send it to stderr through logging's last-resort handler.
    logging.getLogger("lfs_telemetry.telemetry.raf").addHandler(logging.NullHandler())

    src: Path = args.input
    if not src.exists():
        print(f"[raf-import] {src} does not exist", file=sys.stderr)
        return 2
    try:
        with src.open("rb") as fp:
            head = parse_raf_header(fp.read(1024))
    except (OSError, ValueError) as exc:
        print(f"[raf-import] {src}: {exc}", file=sys.stderr)
        return 2
    lap_time = head.lap_time_ms
    lap_text = f"lap {lap_time / 1000.0:.3f} s" if lap_time else "no lap time"
    print(
        f"[raf-import] {src.name}: player={head.player!r} "
        f"car={head.car!r} track={head.short_track_name or head.track!r} "
        f"({head.num_blocks} data blocks, {lap_text})",
    )
    try:
        if args.inspect:
            return _raf_inspect(src, args.inspect)
        result = import_raf(
            src,
            out_dir=args.out_dir,
            sample_rate_hz=None if args.full_rate else DEFAULT_SAMPLE_RATE_HZ,
            skip_incomplete=not args.keep_outlap,
            min_samples=args.min_samples,
        )
    except (OSError, ValueError) as exc:
        print(f"[raf-import] failed: {exc}", file=sys.stderr)
        return 1
    for message in result.warnings:
        print(f"[raf-import] warning: {message}", file=sys.stderr)
    if not result.paths:
        hint = "" if args.keep_outlap else " (use --keep-outlap to convert an unfinished lap)"
        print(f"[raf-import] nothing written: {result.skipped}{hint}.", file=sys.stderr)
        return 1
    kind = "complete lap" if result.complete else "unfinished lap"
    rate = 1000.0 / result.sample_interval_ms
    for p in result.paths:
        print(f"[raf-import] wrote {p} ({result.samples} samples at {rate:g} Hz, {kind})")
    return 0
