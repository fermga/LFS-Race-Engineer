"""Self-contained examples for the layer picker. Never attached to a capture."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ....telemetry.line_share import LineShare
from ..live_data_source import LiveDataSource

# AS5, in race order. Path node, world X/Y in metres and nose angle in radians.
_MAP_GRID = (
    (892, -604.1, -652.0, -0.274),
    (788, -901.7, -1051.8, 1.754),
    (714, -217.0, -820.0, 2.744),
    (591, 380.7, -367.1, 0.721),
    (479, 783.5, -903.3, 0.496),
    (356, 866.7, -503.5, -1.633),
    (264, 9.7, -48.2, -1.799),
    (166, -353.1, -116.3, -3.126),
    (85, -97.7, 639.3, 3.044),
    (21, -330.3, 937.4, -0.488),
    (956, -603.4, -14.5, -0.011),
    (699, -168.5, -654.6, 2.966),
)

# BL1. The lapped car is closer than either direct rival.
# Race position, driver, lap, path node and world coordinates.
_TRAFFIC_DRIVERS = (
    (1, "Kite", 9, 373, -45.8, 198.4),
    (3, "Vidal", 9, 372, -48.4, 188.6),
    (4, "Nova", 9, 369, -54.7, 159.3),
    (5, "Arno", 9, 364, -61.6, 111.4),
    (6, "Vega", 9, 360, -63.3, 74.2),
    (7, "Costa", 9, 367, -58.1, 139.9),
    (16, "Milo", 8, 370, -52.8, 169.0),
)


# BL1, on the way into a bend: the line is 2.4 m to the right of the car.
_LINE_POSE = {"x": 426.04, "y": -740.32, "heading_rad": 2.8498}


# Whole laps, in seconds, of the observed car and of the ones ahead and behind it.
_PACE = {
    2: (78.9, 78.4, 78.1, 77.9, 77.7, 77.8, 77.8, 78.0, 78.2, 78.4),
    1: (78.7, 78.3, 78.2, 78.1, 78.0, 78.1, 78.0, 78.1, 78.0, 78.1),
    3: (79.3, 78.9, 78.6, 78.3, 78.0, 77.9, 77.7, 77.8, 77.7, 77.8),
}


# The grip each tyre kept in hand over those laps, per cent: the front ones
# give way first. And how warm the air inside them ran, lap after lap.
_GRIP = {
    "FL": (64, 63, 63, 62, 61, 60, 59, 57, 56, 54),
    "FR": (62, 62, 61, 60, 59, 58, 57, 56, 54, 53),
    "RL": (71, 71, 70, 70, 70, 69, 69, 68, 68, 67),
    "RR": (70, 69, 69, 69, 68, 68, 67, 67, 66, 66),
}
_AIR = {"FL": 58.0, "FR": 56.0, "RL": 47.0, "RR": 46.0}


class _ExampleShare(LineShare):
    """The figures of the picture, which has no lap behind it."""

    def update(self, snap: Mapping[str, Any]) -> None:
        """Nothing is driven in a picture."""

    def shares(self) -> tuple[int, int]:
        return 66, 64


class ExampleSource(LiveDataSource):
    """A single frame, without a path, viewers or polling."""

    def __init__(self, layer: str) -> None:
        super().__init__()
        if layer in ("track_map", "race_circle"):
            self.feed(
                {
                    "track": "AS5",
                    "session_mode": "race",
                    "num_sectors": 4,
                    "split_nodes": [93, 308, 641],
                    "standings": [
                        {
                            "pos": pos,
                            "plid": pos,
                            "view": pos == 7,
                            "lap": 10 if pos <= 4 else 7 if pos == 12 else 9,
                            "laps_vs_view": 1 if pos <= 4 else -1 if pos == 12 else 0,
                            "is_ai": pos in (2, 8),
                            "node": node,
                            "x": x,
                            "y": y,
                            "heading_rad": angle,
                            "in_pit": pos == 11,
                        }
                        for pos, (node, x, y, angle) in enumerate(_MAP_GRID, 1)
                    ],
                }
            )
            return
        if layer == "theoretical_line":
            self.line_share = _ExampleShare()
            self.feed({"track": "BL1", "standings": [{"view": True, **_LINE_POSE}]})
            return
        if layer == "track_traffic":
            self.feed(
                {
                    "track": "BL1",
                    "session_mode": "race",
                    "standings": [
                        {
                            "pos": pos,
                            "plid": pos,
                            "name": name,
                            "view": pos == 4,
                            "lap": lap,
                            "laps_vs_view": lap - 9,
                            "node": node,
                            "x": x,
                            "y": y,
                        }
                        for pos, name, lap, node, x, y in _TRAFFIC_DRIVERS
                    ],
                }
            )
            return
        self.feed(
            {
                "session_mode": "race",
                "race_laps_total": 13,
                "view_position": 2,
                "view_lap": 5,
                "view_speed_kmh": 78.4 if layer == "pit_limiter" else 148.0,
                "view_gear": 4,
                # Every shift light on: the picture is there to show them all.
                "view_rpm": 7640 if layer == "rpm" else 7460,
                "view_throttle": 0.35,
                "view_brake": 0.82,
                "view_clutch": 0.0,
                "view_steer_deg": 6.4,
                "view_fuel_pct": 32,
                "view_pit_limiter": True,
                "view_accel_lat_ms2": 8.6,
                "view_accel_lon_ms2": -4.7,
                "current_lap_ms": 48431,
                "best_lap_ms": 78121,
                "last_lap_ms": 78364,
                "delta_vs_best_ms": -342,
                "speed_delta_kmh_vs_best": 4.2,
                "fuel_laps_remaining": 9.5,
                "fuel_margin_laps": 1.5,
                "tyre_trend": {
                    "laps": [
                        {
                            "lap": lap,
                            "grip_pct": {corner: grips[n] for corner, grips in _GRIP.items()},
                            "sectors_c": [
                                {corner: air + 0.9 * n + 0.6 * s for corner, air in _AIR.items()}
                                for s in range(3)
                            ],
                        }
                        for n, lap in enumerate(range(3, 13))
                    ]
                },
                "traffic": {
                    "num_cars": 3,
                    "ahead_pos": 1,
                    "ahead_gap_s": 0.6,
                    "ahead_gap_m": 25,
                    "ahead_plid": 1,
                    "behind_pos": 3,
                    "behind_gap_s": 1.2,
                    "behind_gap_m": 5.4 if layer == "radar" else 49,
                    "behind_plid": 3,
                    "blue_flag": layer == "flags",
                    # Both lit: the picture is there to show the two colours.
                    "yellow_flag": layer == "flags",
                },
                "standings": [
                    {
                        "pos": i,
                        "plid": i,
                        "view": i == 2,
                        "in_pit": layer == "pit_limiter" and i == 2,
                        "name": f"AI {i}",
                        "lap": 6,
                        "last_lap_ms": 77964 + i * 200,
                        "best_lap_ms": 77721 + i * 200,
                        "recent_laps": [
                            [lap, round(1000 * seconds)] for lap, seconds in enumerate(_PACE[i], 3)
                        ],
                        "gap_to_leader_s": gap,
                        "interval_s": interval,
                        "speed_kmh": 150 - i,
                    }
                    for i, gap, interval in (
                        (1, 0.0, 0.0),
                        (2, 0.6, 0.6),
                        (3, 1.8, 1.2),
                    )
                ]
                # One beside the observed car, and one it is about to lap.
                + (
                    [{"pos": 4, "plid": 4}, {"pos": 5, "plid": 5, "laps_vs_view": -1}]
                    if layer == "radar"
                    else []
                ),
                "cars": [
                    {"x": -2.8, "y": -0.4, "d": 2.83, "h": 6, "plid": 4},
                    {"x": 1.2, "y": 5.9, "d": 6.02, "h": 18, "plid": 5},
                    {"x": 3.1, "y": -5.4, "d": 6.23, "h": -12, "plid": 3},
                ],
                "tyres": [
                    {
                        "corner": corner,
                        "touching": True,
                        "load_n": 2500.0,
                        "slip_frac": slip,
                        "slip_ratio": ratio,
                        "tan_slip": lateral,
                        "slip_frac_peak": slip,
                    }
                    for corner, slip, ratio, lateral in (
                        ("FL", 1.0, -0.95, 0.02),
                        ("FR", 0.84, 0.02, 0.04),
                        ("RL", 0.40, 0.01, 0.04),
                        ("RR", 1.0, 0.42, 0.35),
                    )
                ],
            }
        )
