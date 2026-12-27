"""The theoretical line of the maps: smooth, and with a whole car on the road."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.track import loader
from lfs_telemetry.telemetry.track.loader import cached_theoretical_line, cached_track_geometry
from lfs_telemetry.telemetry.track.smooth_line import EDGE_MARGIN_M, smoothest_line

_CATALOGUE = Path(__file__).resolve().parents[2] / "src/lfs_telemetry/data/racing_lines"


def _ring(inner: float, outer: float, nodes: int = 90) -> tuple[np.ndarray, np.ndarray]:
    """Left and right edges of a round track driven anticlockwise."""
    angle = np.arange(nodes) * 2 * math.pi / nodes
    unit = np.column_stack((np.cos(angle), np.sin(angle)))
    return inner * unit, outer * unit


def _bean(nodes: int = 160) -> tuple[np.ndarray, np.ndarray]:
    """A closed track with bends both ways, straights and a road 9 to 15 m wide."""
    angle = np.arange(nodes) * 2 * math.pi / nodes
    radius = 150 + 45 * np.sin(2 * angle) + 28 * np.cos(3 * angle)
    middle = radius[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))
    ahead = np.roll(middle, -1, axis=0) - np.roll(middle, 1, axis=0)
    ahead /= np.hypot(*ahead.T)[:, None]
    right = np.column_stack((ahead[:, 1], -ahead[:, 0]))
    half = (6 + 1.5 * np.sin(5 * angle))[:, None]
    return middle - half * right, middle + half * right


def _to_polyline(points: np.ndarray, line: np.ndarray, window: float = 1.0) -> np.ndarray:
    """Distance from each point to an open polyline.

    Both follow the same road from the same place. ``window`` is the part of
    the lap to look at around each point, so that a bridge or the road next
    door does not count.
    """
    start, step = line[:-1], np.diff(line, axis=0)
    square = np.maximum((step**2).sum(axis=1), 1e-12)
    place = np.linspace(0, len(start), len(points))
    out = []
    for i in range(0, len(points), 100):
        reach = np.arange(len(start))
        if window < 1:
            first, last = place[i], place[min(i + 100, len(points)) - 1]
            beyond = window * len(start) + 1
            reach = np.arange(int(first - beyond), int(last + beyond)) % len(start)
        away = points[i : i + 100, None] - start[reach]
        along = np.clip((away * step[reach]).sum(axis=2) / square[reach], 0, 1)
        gap = away - along[..., None] * step[reach]
        out.append(np.sqrt((gap**2).sum(axis=2)).min(axis=1))
    return np.concatenate(out)


def _round(line: np.ndarray) -> np.ndarray:
    return np.vstack((line, line[:1]))


def _every_metre(line: np.ndarray) -> np.ndarray:
    along = np.append(0.0, np.cumsum(np.hypot(*np.diff(line, axis=0).T)))
    where = np.linspace(0, along[-1], int(along[-1]) + 1)
    return np.column_stack([np.interp(where, along, line[:, k]) for k in (0, 1)])


def _kinks_deg(closed_line: np.ndarray) -> np.ndarray:
    step = np.diff(np.vstack((closed_line, closed_line[1:2])), axis=0)
    cross = step[:-1, 0] * step[1:, 1] - step[:-1, 1] * step[1:, 0]
    return np.degrees(np.abs(np.arctan2(cross, (step[:-1] * step[1:]).sum(axis=1))))


def test_a_round_track_is_driven_along_its_outside():
    """The widest circle bends the least: a known answer, all round the lap."""
    line = smoothest_line(*_ring(40.0, 52.0), closed=True)
    np.testing.assert_allclose(np.hypot(*line.T), 52.0 - EDGE_MARGIN_M, atol=0.1)


def test_a_straight_keeps_to_the_middle_and_reaches_both_ends():
    x = np.arange(0.0, 100.0, 10.0)
    left = np.column_stack((x, np.full_like(x, 6.0)))
    right = np.column_stack((x, np.full_like(x, -6.0)))
    line = smoothest_line(left, right, closed=False)
    np.testing.assert_allclose(line[:, 1], 0.0, atol=1e-6)
    np.testing.assert_allclose(line[[0, -1], 0], (0.0, 90.0), atol=1e-6)
    assert (np.diff(line[:, 0]) > 0).all()


def test_a_corner_goes_from_the_outside_to_the_inside_and_back():
    """A left-hand corner of 30 m between two straights, on a road 12 m wide."""
    turn = np.linspace(0, math.pi / 2, 16)
    arc = np.column_stack((30 * np.sin(turn), 30 - 30 * np.cos(turn)))
    entry = np.column_stack((np.arange(-120.0, 0.0, 8.0), np.zeros(15)))
    leave = np.column_stack((np.full(15, 30.0), np.arange(38.0, 158.0, 8.0)))
    middle = np.vstack((entry, arc, leave))
    heading = np.concatenate((np.zeros(15), turn, np.full(15, math.pi / 2)))
    to_left = 6 * np.column_stack((-np.sin(heading), np.cos(heading)))
    line = _every_metre(smoothest_line(middle + to_left, middle - to_left, closed=False))
    inside = _to_polyline(line, middle + to_left)
    apex = int(inside.argmin())
    # The car brushes the inside in the middle of the corner...
    assert inside[apex] == pytest.approx(EDGE_MARGIN_M, abs=0.05)
    assert line[apex] == pytest.approx((30 * math.sin(math.pi / 4), 30 - 30 / math.sqrt(2)), abs=6)
    # ...and is on the other side of the road before and after it.
    assert inside[:apex].max() > 10.5 and inside[apex:].max() > 10.5
    # So its tightest point is a third wider than the 30 m of the middle.
    bend = np.radians(_kinks_deg(line)[4:-4])
    assert 1 / np.convolve(bend, np.ones(9) / 9, "valid").max() > 39


def test_the_lap_has_no_seam_and_no_favourite_direction():
    left, right = _bean()
    line = _round(smoothest_line(left, right, closed=True))
    # The same circuit with its finish line somewhere else.
    moved = smoothest_line(np.roll(left, 61, axis=0), np.roll(right, 61, axis=0), closed=True)
    assert _to_polyline(moved, line).max() < 0.15
    # And driven the other way round, as the reversed layouts are.
    back = smoothest_line(right[::-1], left[::-1], closed=True)
    assert _to_polyline(back, line).max() < 0.15
    assert _kinks_deg(line).max() < 5


def test_the_line_bends_less_than_any_other_way_round():
    """Against the middle of the road, both edges and small changes of its own."""
    left, right = _bean()
    line = _round(smoothest_line(left, right, closed=True))

    def bending(points: np.ndarray) -> float:
        even = _every_metre(points)[::4]
        kinks = np.radians(_kinks_deg(_round(even[:-1])))
        return float((kinks**2).sum())

    least = bending(line)
    for share in (0.1, 0.5, 0.9):
        assert bending(_round(left + share * (right - left))) > 1.4 * least


def test_a_road_with_no_room_is_followed_along_its_middle():
    left, right = _ring(50.0, 51.5)
    line = smoothest_line(left, right, closed=True)
    np.testing.assert_allclose(np.hypot(*line.T), 50.75, atol=0.05)


@pytest.mark.skipif(not _CATALOGUE.is_dir(), reason="track catalogue not installed")
def test_a_whole_car_fits_on_the_road_all_round_every_bundled_circuit():
    """It used to hug the kerb, 33 cm from it, with corners of up to 53 degrees."""
    summary = pd.read_csv(_CATALOGUE / "_racing_summary.csv")
    circuits = summary[(summary.status == "ok") & summary.closed]
    checked = 0
    for name in circuits.variant:
        if name.endswith("R") and name not in ("BL1R", "KY4R"):
            continue  # the same road the other way
        geometry = cached_track_geometry(name)
        line, edges = geometry.theoretical_line(), geometry.drive_edges()
        assert (line[0] == line[-1]).all(), name
        # Also between two points of the line, against the edges as they are drawn.
        points = _every_metre(line)
        for side in (0, 1):
            assert _to_polyline(points, _round(edges[:, side]), 0.04).min() > 0.9, name
        assert _kinks_deg(line).max() < 21, name
        checked += 1
    assert checked > 40


def test_the_line_of_a_circuit_is_worked_out_once_and_cannot_be_changed(monkeypatch):
    line = cached_theoretical_line("BL1")
    np.testing.assert_array_equal(line, cached_track_geometry("BL1").theoretical_line())
    assert cached_theoretical_line("bl1") is line
    with pytest.raises(ValueError, match="read-only"):
        line[0] = 0.0
    # Another table of the same circuit has its own.
    monkeypatch.setattr(loader, "_CACHE", {})
    assert cached_theoretical_line("BL1") is not line


@pytest.mark.parametrize("track", ["AU1", "NOPE"])
def test_an_open_area_has_no_line_to_follow(track):
    assert cached_theoretical_line(track) is None
