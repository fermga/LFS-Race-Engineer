"""Match the live local driver's car to a Studio profile export."""

from __future__ import annotations

import math
import re
from typing import Any

from ..telemetry import observables


def local_driver(snap: dict[str, Any]) -> dict[str, Any] | None:
    """Require one unambiguous human driver before exposing private data."""
    if (
        snap.get("view_local_driver") is not True
        or snap.get("insim_connected") is not True
        or snap.get("capture_ended")
        or snap.get("spectator_replay")
    ):
        return None
    rows = snap.get("standings")
    if not isinstance(rows, list):
        return None
    viewed = [row for row in rows if isinstance(row, dict) and row.get("view")]
    if len(viewed) != 1:
        return None
    driver = viewed[0]
    plid = driver.get("plid")
    if (
        driver.get("view") is not True
        or driver.get("is_ai")
        or driver.get("retired")
        or type(plid) is not int
        or not 1 <= plid <= 255
        or sum(isinstance(row, dict) and row.get("plid") == plid for row in rows) != 1
    ):
        return None
    return driver


def exported_fuel(snap: dict[str, Any]) -> tuple[str, float] | None:
    """Return the current car ID and exported litres for explicit confirmation.

    The registry indexes profile exports by full car ID. A mod needs its six
    hex digits in the filename because a three-character label is ambiguous.
    LFS documents offset 272 as "fuel litres". Only the user can confirm
    that this number represents the whole tank for the current vehicle.
    """
    driver = local_driver(snap)
    if driver is None or driver.get("is_ai") is not False:
        return None
    car = snap.get("view_car_id")
    if not isinstance(car, str) or not car.isascii():
        return None
    car = car.upper()
    stock = car in observables.STOCK_KERB_MASS_KG
    if not stock and (car == "000000" or not re.fullmatch(r"[0-9A-F]{6}", car)):
        return None
    info = observables.load_car_info_bin_for(car)
    if info is None:
        return None
    # The registry prefers a filename over the short header. Reject a file
    # renamed for a different stock car, including one renamed for a mod.
    short = info.short_name
    if stock or short.upper() in observables.STOCK_KERB_MASS_KG:
        if short.upper() != car:
            return None
    elif not short.isascii() or not short.isprintable():
        # A packed SkinID uses the three little-endian bytes of IS_NPL.CName.
        # The file reader stops at the first zero byte.
        packed = bytes.fromhex(car)[::-1].split(b"\0", 1)[0]
        if short.encode("latin-1") != packed:
            return None
    litres = info.fuel_capacity_l
    if not math.isfinite(litres) or litres <= 0:
        return None
    return (car if stock else car.lower(), litres)
