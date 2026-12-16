"""``lfs-telemetry calibrate`` subcommand."""

from __future__ import annotations

import argparse
import asyncio
import sys

from ..telemetry.car_calibration import CarSpecStore, CarStoreUnreadableError, RestCalibrator
from ..telemetry.live import LiveTelemetry
from ..telemetry.observables import LAYER_DEFAULT, resolve_car_spec


def _explain_unreadable(store: CarSpecStore) -> None:
    print(
        f"[calibrate] {store.path} {store.error}.\n"
        "[calibrate] The file is left exactly as it is and nothing is written to "
        "it: repair it or move it away, then run the command again.",
        file=sys.stderr,
    )


def _show(store: CarSpecStore) -> int:
    """Print the cars of the store: what was measured and what is in use."""
    store.load()
    calibrations = store.all()
    cars = sorted(set(calibrations) | set(store.user_cars()))
    if not cars:
        print(f"[calibrate] store is empty: {store.path}")
        return 0
    print(f"[calibrate] {store.path}")
    for cid in cars:
        cal = calibrations.get(cid)
        if cal is not None and cal.has_rest_measurement:
            print(
                f"  {cid:6s} mass={cal.mass_kg:6.1f} kg  "
                f"front={cal.weight_dist_front * 100:5.1f}%  "
                f"left={cal.left_fraction * 100:5.1f}%  "
                f"(n={cal.sample_count})"
            )
        else:
            print(f"  {cid:6s} (not calibrated)")
        # Every value the analysis uses for this car and where it comes from.
        resolved = resolve_car_spec(cid, cars=store.view())
        for name, source in resolved.sources.items():
            if source == LAYER_DEFAULT:
                continue
            print(f"         {name} = {getattr(resolved.spec, name)}  [{source}]")
        generic = [name for name, source in resolved.sources.items() if source == LAYER_DEFAULT]
        if generic:
            print(f"         generic values: {', '.join(generic)}")
    return 0


async def _cmd_calibrate(args: argparse.Namespace) -> int:
    store = CarSpecStore(args.store)
    if store.error is not None:
        # Found before the user parks the car, not after.
        _explain_unreadable(store)
        return 1
    if args.show:
        return _show(store)

    print(
        "[calibrate] Park the car on a flat track surface, idle gear (or "
        "clutch in), no throttle/brake. The calibration takes ~1 second.",
        file=sys.stderr,
    )
    cal_engine = RestCalibrator()
    deadline = asyncio.get_running_loop().time() + args.timeout
    detected: list[str] = []
    last_diag_t = 0.0
    try:
        async with LiveTelemetry(
            args.outsim_port,
            args.outgauge_port,
            bind_host=getattr(args, "bind_host", None),
            outsim_opts=args.outsim_opts,
            insim_host=args.insim_host,
            insim_port=args.insim_port,
            insim_admin_password=args.insim_admin,
        ) as live:
            async for sample in live.samples():
                og = sample.outgauge
                car = (og.car if og else None) or "?"
                if car not in detected:
                    detected.append(car)
                    print(f"[calibrate] detected car id: {car}", file=sys.stderr)
                cal = cal_engine.feed(sample)
                if cal is not None:
                    measured = (
                        f"car={cal.car_id}  "
                        f"mass={cal.mass_kg:.1f} kg  "
                        f"front={cal.weight_dist_front * 100:.1f}%  "
                        f"left={cal.left_fraction * 100:.1f}%  "
                        f"(n={cal.sample_count})"
                    )
                    store.put(cal)
                    try:
                        store.save()
                    except CarStoreUnreadableError as exc:
                        print(f"[calibrate] measured  {measured}", file=sys.stderr)
                        print(f"[calibrate] NOT SAVED: {exc}.", file=sys.stderr)
                        return 1
                    print(f"[calibrate] OK  {measured}  -> {store.path}")
                    return 0
                now = asyncio.get_running_loop().time()
                if now - last_diag_t >= 2.0:
                    last_diag_t = now
                    reason = cal_engine.diagnose()
                    if reason:
                        print(f"[calibrate] waiting: {reason}", file=sys.stderr)
                if now >= deadline:
                    print(
                        "[calibrate] timeout — car never reached rest. "
                        "Make sure you are stationary on the track with "
                        "throttle and brake released.",
                        file=sys.stderr,
                    )
                    return 1
    except KeyboardInterrupt:
        print("[calibrate] stopped by user", file=sys.stderr)
        return 1
    return 1
