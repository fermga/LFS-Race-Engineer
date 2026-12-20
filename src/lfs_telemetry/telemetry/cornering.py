"""How the tyres stand on the road in the corners, read from what LFS reports.

OutSim sends, for every wheel, how far it leans relative to the road
(``LeanRelToRoad``). On a straight that is the camber the car was set up
with; in a corner the body rolls and the tyre that carries the load leans
the other way. Where it ends up is what counts: a tyre that leans
outwards under load works on its outer edge.

:func:`loaded_lean` reads that for one axle from a lap: the lean of its
loaded tyre in the hard cornering, top outwards positive.

What it is worth was measured in LFS, not taken from a book: with the LFS
AI in an XFG at Blackwood, no wind, the front camber was moved alone
between -2.0 and -4.5 degrees. The loaded front tyre leaned from 3.5 down
to 1.0 degrees outwards, the lean following the camber degree for degree,
and every degree less was worth a tenth of a second a lap (99 s) and
0.65 % of lateral grip, in a straight line all the way to the end of the
range. The deceleration under braking did not change (0.914 to 0.915 g).
The rear tyres of that car, with their camber at the end of its range,
stand within a quarter of a degree of upright.

A second sweep, an FBM (a single-seater on slicks) at Blackwood, says
where the best is and whose tyres it is worth giving it to. Its front
tyres leaned 0.9 degrees outwards under load: brought upright they
gained 0.096 s a lap, and leaning 1.1 and 2.3 degrees inwards they lost
0.36 s and 1.25 s, with the top speed and the second lap of each run
falling too. Upright under load is the best that was found, and past it
is much worse than short of it. Its rear tyres leaned 1.0 degree
outwards: brought upright they showed more grip and the car lapped
0.064 s slower. That car understeers a little; grip given to the axle
that is not the one limiting the car does not make it faster. So the
camber of an axle is worth moving when that axle is the one that works
harder in the corners (``setup_advice`` reads that from the slip angles).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

_G = 9.80665
#: Cornering is hard from this share of the hardest lateral acceleration of the lap.
HARD_CORNER_SHARE = 0.8
#: The lap must corner at least this hard for its tyres to be read (g).
MIN_CORNER_G = 0.5
#: A tyre carries the corner when its load is over this multiple of its usual one.
LOADED_SHARE = 1.25
#: Samples a wheel needs under load to be believed.
MIN_SAMPLES = 20


def _column(frame: pd.DataFrame, name: str) -> np.ndarray | None:
    if name not in frame.columns:
        return None
    try:
        return frame[name].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError):
        return None


def loaded_lean(frame: pd.DataFrame, wheels: Sequence[str]) -> float | None:
    """Degrees the loaded tyre of an axle leans outwards on the road in the hard cornering.

    ``wheels`` are the two wheels of the axle, the left one first
    (``("FL", "FR")``). Each is read while it carries the corner, and the
    two are averaged: a lap that only turns one way is read from that
    side. Negative: the loaded tyre leans inwards. ``None`` when the lap
    does not say (no lean or load of the wheels, or no real cornering).
    """
    lateral = _column(frame, "accel_lat_mps2")
    if lateral is None or not np.isfinite(lateral).any():
        return None
    turning = np.abs(np.nan_to_num(lateral))
    hardest = float(np.percentile(turning, 98))
    if hardest < MIN_CORNER_G * _G:
        return None
    hard = turning >= HARD_CORNER_SHARE * hardest
    leans = []
    for outwards, wheel in zip((1.0, -1.0), wheels, strict=True):
        lean = _column(frame, f"wheel_{wheel}_lean_rel_road_rad")
        load = _column(frame, f"wheel_{wheel}_vertical_load_n")
        if lean is None or load is None or not np.isfinite(load).any():
            return None
        usual = float(np.nanmedian(load))
        loaded = hard & np.isfinite(lean) & np.isfinite(load) & (load > LOADED_SHARE * usual)
        if int(loaded.sum()) >= MIN_SAMPLES:
            # LFS gives the lean of a left wheel positive when its top goes outwards,
            # and that of a right wheel negative.
            leans.append(outwards * float(np.degrees(np.median(lean[loaded]))))
    return float(np.mean(leans)) if leans else None


__all__ = ["HARD_CORNER_SHARE", "LOADED_SHARE", "MIN_CORNER_G", "loaded_lean"]
