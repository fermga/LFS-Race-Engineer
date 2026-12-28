"""Build manual connection instructions without accessing game files."""

from __future__ import annotations

from collections.abc import Mapping

from .telemetry.constants import OUTGAUGE_DEFAULT_PORT, OUTSIM_DEFAULT_PORT
from .telemetry.protocol.packets_outsim import OSO_ALL

# Required LFS cfg.txt key/value pairs (LFS keys are case-sensitive,
# space-separated). Values are the strings as they must appear on disk.
#
# NOTE: InSim has no cfg.txt key in LFS — it is started at runtime
# with ``/insim <port>`` in the LFS console or by launching with
# ``LFS.exe /insim=29999``. Writing an ``InSim Port`` entry makes LFS
# show a red "unknown setting" warning at the top of the screen.
REQUIRED_SETTINGS: dict[str, str] = {
    "OutSim Mode": "2",  # 0=off 1=driving 2=driving+replay
    "OutSim Opts": f"{OSO_ALL:x}",  # OutSimPack2 extended payload (all blocks)
    "OutSim Delay": "1",  # ~10 ms (LFS ticks at 100 Hz)
    "OutSim IP": "127.0.0.1",
    "OutSim Port": str(OUTSIM_DEFAULT_PORT),
    "OutSim ID": "0",
    "OutGauge Mode": "1",
    "OutGauge Delay": "1",
    "OutGauge IP": "127.0.0.1",
    "OutGauge Port": str(OUTGAUGE_DEFAULT_PORT),
    "OutGauge ID": "0",
}


def required_settings(overrides: Mapping[str, str] | None = None) -> dict[str, str]:
    """:data:`REQUIRED_SETTINGS` with caller overrides (ports, address)."""
    merged = dict(REQUIRED_SETTINGS)
    for key, value in (overrides or {}).items():
        if key not in REQUIRED_SETTINGS:
            raise KeyError(f"not a setting this module manages: {key!r}")
        merged[key] = str(value)
    return merged


def manual_instructions(overrides: Mapping[str, str] | None = None) -> str:
    """Return the copy/paste-ready snippet shown to users."""
    blocks: list[str] = []
    last_prefix: str | None = None
    for key, value in required_settings(overrides).items():
        prefix = key.split(" ", 1)[0]
        if last_prefix is not None and prefix != last_prefix:
            blocks.append("")
        blocks.append(f"{key} {value}")
        last_prefix = prefix
    return "\n".join(blocks)


def differing_settings(text: str, overrides: Mapping[str, str] | None = None) -> list[str] | None:
    """Compare copied lines with the local template, returning only known key names.

    None indicates unrelated clipboard contents. Order, whitespace and the
    case of hex digits are immaterial. Two entries for a key are ambiguous
    even when the last one has the expected value.
    """
    expected = required_settings(overrides)
    seen: set[str] = set()
    invalid: set[str] = set()
    for line in text.splitlines():
        fields = line.lstrip("\ufeff").split(maxsplit=2)
        if len(fields) < 2:
            continue
        key = " ".join(fields[:2])
        if key not in expected:
            continue
        if key in seen or len(fields) != 3 or fields[2].strip().lower() != expected[key]:
            invalid.add(key)
        seen.add(key)
    if not seen:
        return None
    return [key for key in expected if key not in seen or key in invalid]
