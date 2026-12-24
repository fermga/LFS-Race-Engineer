"""Translate a confirmed next-stop form into individual local F12 commands."""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

_COMPOUNDS = {"r1", "r2", "r3", "r4", "normal", "super", "hybrid", "knobbly"}
_AXLE = ("ftyre", "rtyre", "fwing", "rwing")
_WHEEL = ("fpressure", "rpressure", "fcamber", "rcamber")
_SIDES = tuple(f"{base}_{side}" for base in _WHEEL for side in ("l", "r"))
_BAR_PER_UNIT = {"bar": Decimal(1), "kpa": Decimal("0.01"), "psi": Decimal("0.06894757293168")}
# Establish symmetry before individual changes, and compounds before pressures.
_ORDER = ("fuel", "tyres", "repair", "symmetric", *_AXLE, *_WHEEL, *_SIDES)


def _valid(key: str, value: str) -> bool:
    if key in ("repair", "symmetric"):
        return value in ("yes", "no")
    if key == "tyres" and value in ("always", "never"):
        return True
    if key in ("fuel", "tyres"):
        return bool(re.fullmatch(r"[0-9]{1,3}", value)) and (
            0 <= int(value) <= 100 if key == "fuel" else 0 < int(value) < 100
        )
    if key in ("ftyre", "rtyre"):
        return value in _COMPOUNDS
    # These are input limits. LFS enforces the vehicle's actual range and
    # returns its own result, which may be different even for a valid choice.
    if key in ("fwing", "rwing"):
        return bool(re.fullmatch(r"-?[0-9]{1,3}", value)) and abs(int(value)) <= 180
    if key not in _WHEEL and key not in _SIDES:
        return False
    if "camber" in key:
        return bool(re.fullmatch(r"-?[0-9](?:\.[0-9])?", value)) and abs(float(value)) <= 4.5
    return bool(re.fullmatch(r"[0-9]{1,2}(?:\.[0-9]{1,2})?", value)) and float(value) > 0


def is_pit_line(line: str) -> bool:
    if line == "/pitins cancel":
        return True
    words = line.split(" ")
    return len(words) == 3 and words[0] == "/pitins" and _valid(words[1], words[2])


def plan_lines(fields: dict[str, object]) -> tuple[str, ...]:
    """Accept only explicit replacements. Omitted settings belong to the driver."""
    if fields == {"cancel": "yes"}:
        return ("/pitins cancel",)
    if not fields or any(not isinstance(v, str) or not _valid(k, v) for k, v in fields.items()):
        return ()
    if (fields.keys() & set(_SIDES) and fields.get("symmetric") != "no") or (
        fields.keys() & set(_WHEEL) and fields.get("symmetric") != "yes"
    ):
        return ()
    return tuple(f"/pitins {key} {fields[key]}" for key in _ORDER if key in fields)


def accepted_values(lines: tuple[str, ...], replies: tuple[str, ...]) -> dict[str, str]:
    """Only return matching F12 settings, never arbitrary game or chat text."""
    values = {}
    for command, reply in zip(lines, replies, strict=False):
        key, _, value = reply.partition(" ")
        if command.split(" ")[1] != key or not value:
            continue
        if key == "tyres":
            value = {"0": "always", "100": "never"}.get(value, value)
        if "pressure" in key and " " in value:
            # The wire reader accepts several pressure units. Compare the
            # receipt at the same precision as the engineer's input in bar.
            number, _, unit = value.partition(" ")
            if unit not in _BAR_PER_UNIT or not re.fullmatch(
                r"[0-9]{1,3}(?:\.[0-9]{1,3})?", number
            ):
                continue
            bar = Decimal(number) * _BAR_PER_UNIT[unit]
            rounded = str(bar.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if _valid(key, rounded):
                values[key] = f"{rounded} bar"
        elif _valid(key, value):
            values[key] = value
    return values
