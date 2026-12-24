"""One local, short-lived InSim connection for a permitted next-stop plan."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from ..telemetry.protocol.insim import InSimClient, InSimError
from .observer_pit_plan import is_pit_line


def send_plan(
    lines: tuple[str, ...],
    *,
    port: int,
    plid: int,
    track: str,
    mode: str,
    is_current: Callable[[], bool],
    car: str | None = None,
    on_reply: Callable[[tuple[str, ...]], None] | None = None,
) -> bool:
    """Run on the request thread. Never queue a plan for a later connection.

    The optional callback receives one entry per line in the original order,
    e.g. "fuel 23" or "fpressure_l 1.37 bar". Missing echoes remain blank.
    """
    if (
        type(lines) is not tuple
        or not 1 <= len(lines) <= 32
        or any(type(line) is not str or not is_pit_line(line) for line in lines)
    ):
        return False
    try:
        return asyncio.run(
            InSimClient.send_pit_plan(
                lines,
                port=port,
                plid=plid,
                track=track,
                mode=mode,
                car=car,
                is_current=is_current,
                on_reply=on_reply,
            )
        )
    except (InSimError, OSError, EOFError):
        return False
