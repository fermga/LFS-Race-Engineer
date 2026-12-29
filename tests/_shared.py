"""Small things that files of tests about different parts need alike."""

from __future__ import annotations

import importlib.util
import socket
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

REPO = Path(__file__).resolve().parents[1]

#: The bundled picture of each environment: its side in pixels, which are metres of ground.
TRACK_PICTURES = {
    "AS": 2560,
    "AU": 2560,
    "BL": 2560,
    "FE": 2048,
    "KY": 3584,
    "LA": 4096,
    "RO": 1536,
    "SO": 3584,
    "WE": 3072,
}


def free_ports(count: int, kind: int = socket.SOCK_DGRAM) -> list[int]:
    """Different ports of *kind* (UDP or TCP) that nobody listens on right now, on this machine.

    All of them are held until the last one is chosen: two that are asked
    for one after the other can be the same.
    """
    holders = [socket.socket(socket.AF_INET, kind) for _ in range(count)]
    try:
        for holder in holders:
            holder.bind(("127.0.0.1", 0))
        return [int(holder.getsockname()[1]) for holder in holders]
    finally:
        for holder in holders:
            holder.close()


def free_port(kind: int = socket.SOCK_DGRAM) -> int:
    """One of :func:`free_ports`."""
    return free_ports(1, kind)[0]


def load_script(relative: str) -> ModuleType:
    """Import a script of the repository by its path, as ``python <path>`` would.

    Every call loads it anew. It stays in ``sys.modules`` under a name of its
    own: a dataclass looks its module up there.
    """
    path = REPO / relative
    spec = importlib.util.spec_from_file_location(f"{path.stem}_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def wait_until(condition: Callable[[], object], timeout_s: float, what: str) -> None:
    """Wait for something that another thread or process does."""
    deadline = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {what}")
        time.sleep(0.02)
