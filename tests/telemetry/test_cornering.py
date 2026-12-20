"""How the tyres stand on the road in the corners (``telemetry.cornering``)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import cornering as c

G = 9.80665
N = 1000


def frame(
    *,
    left_deg: float = 2.0,
    right_deg: float = -2.0,
    right_hander: tuple[int, int] | None = (200, 400),
    left_hander: tuple[int, int] | None = (600, 800),
    lateral_g: float = 1.1,
) -> pd.DataFrame:
    """A lap with a right-hander and a left-hander: the outer front wheel carries each.

    ``left_deg`` and ``right_deg`` are what LFS reports of each front
    wheel while it carries its corner; on the straights they stand with
    three degrees of negative camber.
    """
    lateral = np.zeros(N)
    load = {"FL": np.full(N, 3000.0), "FR": np.full(N, 3000.0)}
    lean = {"FL": np.full(N, -3.0), "FR": np.full(N, 3.0)}
    for span, outer, inner, sign, loaded in (
        (right_hander, "FL", "FR", 1.0, left_deg),
        (left_hander, "FR", "FL", -1.0, right_deg),
    ):
        if span is None:
            continue
        rows = slice(*span)
        lateral[rows] = sign * lateral_g * G
        load[outer][rows], load[inner][rows] = 4800.0, 1200.0
        lean[outer][rows] = loaded
    return pd.DataFrame(
        {
            "accel_lat_mps2": lateral,
            "wheel_FL_vertical_load_n": load["FL"],
            "wheel_FR_vertical_load_n": load["FR"],
            "wheel_FL_lean_rel_road_rad": np.radians(lean["FL"]),
            "wheel_FR_lean_rel_road_rad": np.radians(lean["FR"]),
        }
    )


def test_the_lean_of_the_loaded_tyre_is_read_top_outwards_positive():
    # LFS gives the lean of a left wheel positive when its top goes outwards, and that of a
    # right wheel negative: both of these lean two degrees outwards under load.
    assert c.loaded_lean(frame(), ("FL", "FR")) == pytest.approx(2.0)
    # A tyre that still leans inwards under load reads negative.
    assert c.loaded_lean(frame(left_deg=-1.0, right_deg=1.0), ("FL", "FR")) == pytest.approx(-1.0)
    # The two sides are averaged.
    assert c.loaded_lean(frame(left_deg=3.0, right_deg=-1.0), ("FL", "FR")) == pytest.approx(2.0)


def test_a_lap_that_turns_one_way_is_read_from_that_side():
    only_right = frame(left_deg=2.5, left_hander=None)
    assert c.loaded_lean(only_right, ("FL", "FR")) == pytest.approx(2.5)


def test_what_the_tyre_does_on_the_straight_is_not_its_lean_under_load():
    # Three degrees of negative camber on the straights, upright in the corners.
    assert c.loaded_lean(frame(left_deg=0.0, right_deg=0.0), ("FL", "FR")) == pytest.approx(0.0)


def test_laps_that_do_not_say_have_no_lean():
    assert c.loaded_lean(frame(lateral_g=0.3), ("FL", "FR")) is None, "no real cornering"
    assert c.loaded_lean(frame(right_hander=None, left_hander=None), ("FL", "FR")) is None
    bare = frame().drop(columns=["wheel_FL_lean_rel_road_rad"])
    assert c.loaded_lean(bare, ("FL", "FR")) is None
    assert c.loaded_lean(frame().drop(columns=["accel_lat_mps2"]), ("FL", "FR")) is None
    assert c.loaded_lean(frame(), ("RL", "RR")) is None, "wheels the lap does not carry"
