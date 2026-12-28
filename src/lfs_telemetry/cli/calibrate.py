"""``lfs-telemetry calibrate`` subcommand.

Exit code 0 when the car was measured and saved (or the store shown), 2
for OutSim flags nothing can be measured with, 1 otherwise: the time limit
passed (``--timeout``, which holds whether or not telemetry arrives), the
store cannot be read or written, a port is taken, InSim refused the
connection. Ctrl+C interrupts it (130).
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from ..telemetry.car_calibration import CarSpecStore, CarStoreUnreadableError, RestCalibrator
from ..telemetry.live import LiveTelemetry
from ..telemetry.observables import LAYER_DEFAULT, resolve_car_spec
from ..telemetry.protocol.insim import InSimError
from ._common import EXIT_FAILED, EXIT_OK, EXIT_USAGE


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
        return EXIT_OK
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
    return EXIT_OK


async def _cmd_calibrate(args: argparse.Namespace) -> int:
    store = CarSpecStore(args.store)
    if store.error is not None:
        # Found before the user parks the car, not after.
        _explain_unreadable(store)
        return EXIT_FAILED
    if args.show:
        return _show(store)

    try:
        live = _listener(args)
    except ValueError as exc:
        # Flags nothing can be measured with: said before the user parks.
        print(f"[calibrate] {exc}", file=sys.stderr)
        return EXIT_USAGE
    print(
        "[calibrate] Park the car on a flat track surface, idle gear (or "
        "clutch in), no throttle/brake. The calibration takes ~1 second.",
        file=sys.stderr,
    )
    progress = _Progress()
    try:
        # The limit holds whether or not telemetry arrives: it used to be
        # looked at when a sample came, so without LFS it never fired.
        async with asyncio.timeout(args.timeout if args.timeout > 0 else None) as limit:
            return await _measure(live, store, progress)
    except TimeoutError:
        if not limit.expired():
            raise
        if progress.samples == 0:
            print(
                f"[calibrate] timeout — no telemetry received in {args.timeout:g} s. Is LFS "
                f"running with the car on track, and sending OutSim to port "
                f"{args.outsim_port} and OutGauge to port {args.outgauge_port}?",
                file=sys.stderr,
            )
        else:
            print(
                "[calibrate] timeout — car never reached rest. "
                "Make sure you are stationary on the track with "
                "throttle and brake released.",
                file=sys.stderr,
            )
        return EXIT_FAILED
    except ValueError as exc:
        # A copy of the telemetry sent to one of this command's own ports.
        print(f"[calibrate] {exc}", file=sys.stderr)
        return EXIT_FAILED
    except (OSError, InSimError) as exc:
        # A UDP port that is taken, InSim refusing the connection.
        print(f"[calibrate] {type(exc).__name__}: {exc}", file=sys.stderr)
        return EXIT_FAILED


def _listener(args: argparse.Namespace) -> LiveTelemetry:
    """The telemetry the options ask for; ``ValueError`` when they cannot work."""
    return LiveTelemetry(
        args.outsim_port,
        args.outgauge_port,
        bind_host=getattr(args, "bind_host", None),
        outsim_opts=args.outsim_opts,
        insim_host=args.insim_host,
        insim_port=args.insim_port,
        insim_admin_password=args.insim_admin,
        forward_outsim=getattr(args, "forward_outsim", None) or (),
        forward_outgauge=getattr(args, "forward_outgauge", None) or (),
    )


class _Progress:
    """What the measurement has seen so far (read when it times out)."""

    def __init__(self) -> None:
        self.samples = 0


async def _measure(live: LiveTelemetry, store: CarSpecStore, progress: _Progress) -> int:
    """Take samples until the car has been at rest long enough; save the result."""
    cal_engine = RestCalibrator()
    detected: list[str] = []
    last_diag_t = 0.0
    async with live:
        async for sample in live.samples():
            progress.samples += 1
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
                    return EXIT_FAILED
                print(f"[calibrate] OK  {measured}  -> {store.path}")
                return EXIT_OK
            now = asyncio.get_running_loop().time()
            if now - last_diag_t >= 2.0:
                last_diag_t = now
                reason = cal_engine.diagnose()
                if reason:
                    print(f"[calibrate] waiting: {reason}", file=sys.stderr)
    return EXIT_FAILED
