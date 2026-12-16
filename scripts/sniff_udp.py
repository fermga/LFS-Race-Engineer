"""UDP sniffer for OutSim and OutGauge, independent of the capture pipeline.

Counts the datagrams that arrive on the two ports and their sizes, which
tells a wrong ``cfg.txt`` (nothing arrives, or the wrong size) from a
problem further up. Uses nothing from the package.

Run with LFS already sending:
    python scripts/sniff_udp.py
    python scripts/sniff_udp.py --duration 5

It prints a line per second until Ctrl-C, or for ``--duration`` seconds.
Expected sizes: OutSim 64 or 68 bytes (basic) or 280 (``OutSim Opts 1ff``);
OutGauge 92 or 96.
"""

from __future__ import annotations

import argparse
import select
import socket
import sys
import time

OUTSIM_PORT = 30000
OUTGAUGE_PORT = 30001


def open_udp(port: int, host: str = "0.0.0.0") -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    sock.bind((host, port))
    return sock


def summary(seen: dict[str, dict]) -> str:
    return " | ".join(
        f"{name}: {info['count']:5d} pkts sizes={sorted(info['sizes'])}"
        for name, info in seen.items()
    )


def sniff(
    sockets: dict[str, socket.socket], *, duration_s: float | None = None, report=print
) -> dict[str, dict]:
    """Count what arrives on ``sockets`` (name -> bound socket) and report every second.

    Runs for ``duration_s`` seconds, or until Ctrl-C when it is ``None``.
    Returns ``{name: {"count": packets, "sizes": set of sizes}}``.
    """
    names = {sock: name for name, sock in sockets.items()}
    seen: dict[str, dict] = {name: {"count": 0, "sizes": set()} for name in sockets}
    started = reported = time.monotonic()
    try:
        while True:
            now = time.monotonic()
            if duration_s is not None and now - started >= duration_s:
                break
            wait = 0.5 if duration_s is None else min(0.5, duration_s - (now - started))
            ready, _, _ = select.select(list(sockets.values()), [], [], max(wait, 0.0))
            for sock in ready:
                data, _addr = sock.recvfrom(4096)
                seen[names[sock]]["count"] += 1
                seen[names[sock]]["sizes"].add(len(data))
            now = time.monotonic()
            if now - reported >= 1.0:
                reported = now
                report(f"[{now - started:5.1f}s] {summary(seen)}")
    except KeyboardInterrupt:
        pass
    return seen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--outsim-port", type=int, default=OUTSIM_PORT)
    ap.add_argument("--outgauge-port", type=int, default=OUTGAUGE_PORT)
    ap.add_argument("--bind", default="0.0.0.0", help="address to listen on")
    ap.add_argument("--duration", type=float, default=None, help="stop after S seconds")
    args = ap.parse_args(argv)
    sockets: dict[str, socket.socket] = {}
    try:
        sockets["OutSim"] = open_udp(args.outsim_port, args.bind)
        sockets["OutGauge"] = open_udp(args.outgauge_port, args.bind)
        print(
            f"Listening on UDP {args.outsim_port} (OutSim) and {args.outgauge_port} (OutGauge). "
            "Ctrl-C to stop."
        )
        seen = sniff(sockets, duration_s=args.duration)
    except OSError as exc:  # a port is in use (is a capture running?)
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        for sock in sockets.values():
            sock.close()
    print(f"total   {summary(seen)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
