"""Where the bundled track pictures lie in world coordinates (ERR-29).

The pictures ``data/tracks/<ENV>.webp`` carry no georeferencing. Their
placement was measured against the track paths and is stated in
``config/track_overlays.json``; these tests check that statement against
the pictures themselves, with nothing but files of the repository: the
bundled racing-line tables give the track, the colour of the pixels says
where the asphalt is.
"""

from __future__ import annotations

from functools import cache, lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.track import overlay
from lfs_telemetry.telemetry.track.overlay import (
    DEFAULT_CALIBRATION,
    OverlayCalibration,
    OverlayExtent,
    compute_overlay_extent_for_image,
    load_bundled_calibrations,
)
from tests._shared import REPO, TRACK_PICTURES

RACING_LINES = REPO / "src" / "lfs_telemetry" / "data" / "racing_lines"
ENVIRONMENTS = tuple(TRACK_PICTURES)


def _tables(env: str) -> list[Path]:
    return sorted(RACING_LINES.glob(f"{env}*_racing.csv"))


@cache
def _bundled() -> dict[str, OverlayCalibration]:
    return load_bundled_calibrations(
        REPO / "src" / "lfs_telemetry" / "data" / "config" / overlay.OVERLAY_CONFIG_FILENAME
    )


def _extent(env: str, **changes) -> OverlayExtent:
    cal = _bundled()[env]
    if changes:
        from dataclasses import replace

        cal = replace(
            cal,
            scale=cal.scale * changes.get("scale", 1.0),
            dx_m=cal.dx_m + changes.get("dx_m", 0.0),
            dy_m=cal.dy_m + changes.get("dy_m", 0.0),
            flip_y=changes.get("flip_y", cal.flip_y),
        )
    return compute_overlay_extent_for_image((TRACK_PICTURES[env],) * 2, cal)


# ---------------------------------------------------------------------------
# The calibration that ships
# ---------------------------------------------------------------------------


def test_every_picture_has_a_bundled_calibration():
    bundled = _bundled()
    assert set(bundled) == set(ENVIRONMENTS)
    for env in ENVIRONMENTS:
        assert overlay.find_overlay_image(env) is not None


def test_bundled_calibration_is_the_measured_one_metre_per_pixel_placement():
    for env, cal in _bundled().items():
        assert cal == DEFAULT_CALIBRATION, env
        extent, half = _extent(env), TRACK_PICTURES[env] / 2
        assert (extent.x0_m, extent.y0_m, extent.x1_m, extent.y1_m) == (-half, -half, half, half)
        assert extent.flip_y is True


def test_extent_follows_the_calibration():
    cal = OverlayCalibration(scale=2.0, dx_m=100.0, dy_m=-50.0, flip_y=False)
    extent = compute_overlay_extent_for_image((1000, 500), cal)
    assert (extent.x0_m, extent.x1_m) == (-900.0, 1100.0)
    assert (extent.y0_m, extent.y1_m) == (-550.0, 450.0)
    assert extent.flip_y is False
    # Pixel (0, 0) is the corner at the lowest x; without the flip it is
    # also the lowest y, with it the highest.
    col, row = extent.world_to_pixel([-900.0, 1100.0], [-550.0, 450.0], (1000, 500))
    np.testing.assert_allclose(col, [0.0, 1000.0])
    np.testing.assert_allclose(row, [0.0, 500.0])
    flipped = compute_overlay_extent_for_image((1000, 500), OverlayCalibration(scale=2.0))
    col, row = flipped.world_to_pixel([-1000.0, 0.0, 1000.0], [500.0, 0.0, -500.0], (1000, 500))
    np.testing.assert_allclose(col, [0.0, 500.0, 1000.0])
    np.testing.assert_allclose(row, [0.0, 250.0, 500.0])
    assert flipped.contains([0.0, 1000.0, 1000.1], [0.0, -500.0, 0.0]).tolist() == [
        True,
        True,
        False,
    ]


def test_calibration_does_not_come_from_the_working_directory_only(monkeypatch, tmp_path):
    """Started from another folder, the bundled files are still found."""
    monkeypatch.chdir(tmp_path)
    assert overlay.find_overlay_image("BL") is not None
    assert set(load_bundled_calibrations()) == set(ENVIRONMENTS)


# ---------------------------------------------------------------------------
# Every track falls on its picture
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("env", ENVIRONMENTS)
def test_every_track_of_the_environment_lies_inside_its_picture(env):
    extent = _extent(env)
    tables = _tables(env)
    assert tables, f"no racing-line table for {env}"
    for csv in tables:
        track = csv.stem.replace("_racing", "")
        df = pd.read_csv(csv, usecols=["x_center_m", "y_center_m", "x_line_m", "y_line_m"])
        if df.empty:
            continue
        inside_centre = extent.contains(df["x_center_m"], df["y_center_m"])
        inside_line = extent.contains(df["x_line_m"], df["y_line_m"])
        assert inside_centre.all(), f"{track}: path leaves the picture"
        assert inside_line.all(), f"{track}: reference line leaves the picture"


# ---------------------------------------------------------------------------
# The placement agrees with what the pictures show
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)  # 50 MB the largest
def _pixels(env: str) -> np.ndarray:
    """The picture, as rows of (red, green, blue)."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QImage

    path = overlay.find_overlay_image(env)
    assert path is not None
    image = QImage(str(path)).convertToFormat(QImage.Format.Format_RGB888)
    assert not image.isNull()
    width, height, stride = image.width(), image.height(), image.bytesPerLine()
    rows = np.frombuffer(bytes(image.constBits()), dtype=np.uint8).reshape(height, stride)
    return rows[:, : width * 3].reshape(height, width, 3)


@cache
def _track_points(env: str) -> tuple[np.ndarray, np.ndarray]:
    """Path nodes of the environment and points 5 m outside its outer limits."""
    centre: list[np.ndarray] = []
    flank: list[np.ndarray] = []
    columns = ["x_center_m", "y_center_m", "heading_rad", "limit_left_m", "limit_right_m"]
    for csv in _tables(env):
        df = pd.read_csv(csv, usecols=columns)
        if df.empty:
            continue
        xy = df[["x_center_m", "y_center_m"]].to_numpy(dtype=float)
        heading = df["heading_rad"].to_numpy(dtype=float)  # atan2(dir_y, dir_x)
        right = np.column_stack([np.sin(heading), -np.cos(heading)])
        centre.append(xy)
        flank.append(xy + right * (df["limit_left_m"].to_numpy(dtype=float)[:, None] - 5.0))
        flank.append(xy + right * (df["limit_right_m"].to_numpy(dtype=float)[:, None] + 5.0))
    return np.vstack(centre), np.vstack(flank)


def _colours(env: str, extent: OverlayExtent, points: np.ndarray) -> np.ndarray:
    """The pixel under each world point that falls on the picture."""
    pixels, side = _pixels(env), TRACK_PICTURES[env]
    col, row = extent.world_to_pixel(points[:, 0], points[:, 1], (side, side))
    on_image = (col >= 0) & (col < side) & (row >= 0) & (row < side)
    return pixels[row[on_image].astype(int), col[on_image].astype(int)].astype(np.int16)


@cache
def _usual_colour(env: str) -> np.ndarray:
    """The one most path nodes have. The asphalt of Rockingham is brown, not grey."""
    return np.median(_colours(env, _extent(env), _track_points(env)[0]), axis=0)


def _asphalt_share(env: str, extent: OverlayExtent, points: np.ndarray) -> float:
    """How many points are on asphalt: grey, neither dark nor white, or near its usual colour."""
    colours = _colours(env, extent, points)
    if not len(colours):
        return 0.0
    brightness = colours.mean(axis=1)
    grey = (np.ptp(colours, axis=1) < 12) & (brightness > 70) & (brightness < 190)
    usual = np.abs(colours - _usual_colour(env)).max(axis=1) <= 20
    return float((grey | usual).mean())


def _agreement(env: str, **changes) -> float:
    """Share of path nodes on asphalt minus share of flank points on asphalt."""
    centre, flank = _track_points(env)
    extent = _extent(env, **changes)
    return _asphalt_share(env, extent, centre) - _asphalt_share(env, extent, flank)


WRONG_PLACEMENTS = {
    "3 % smaller": {"scale": 0.97},
    "3 % larger": {"scale": 1.03},
    "15 m east": {"dx_m": 15.0},
    "15 m west": {"dx_m": -15.0},
    "15 m north": {"dy_m": 15.0},
    "15 m south": {"dy_m": -15.0},
    "upside down": {"flip_y": False},
}
#: Its paths are three straight strips 50 m wide, which slide along themselves.
WRONG_AT_AUTOCROSS = {
    "60 m east": {"dx_m": 60.0},
    "60 m west": {"dx_m": -60.0},
    "upside down": {"flip_y": False},
}


@pytest.mark.parametrize("env", [env for env in ENVIRONMENTS if env != "LA"])
def test_track_paths_fall_on_the_asphalt_of_the_picture(env):
    """With the bundled calibration the paths are on the road, the flanks are not.

    Measured values of the agreement: 0.46 (Kyoto, with asphalt all round) to
    0.85 (Rockingham). Any of the wrong placements drops it; for the seven
    circuits, to less than four fifths of it.
    """
    centre, flank = _track_points(env)
    on_road = _asphalt_share(env, _extent(env), centre)
    assert on_road > 0.7, f"{env}: only {on_road:.0%} of the path nodes are on asphalt"
    measured = on_road - _asphalt_share(env, _extent(env), flank)
    assert measured > 0.4
    autocross = env == "AU"
    for name, changes in (WRONG_AT_AUTOCROSS if autocross else WRONG_PLACEMENTS).items():
        wrong = _agreement(env, **changes) / measured
        assert wrong < (0.9 if autocross else 0.8), (
            f"{env}: {name} fits nearly as well ({wrong:.2f})"
        )


def test_the_grid_of_layout_square_has_a_line_every_kilometre_from_the_origin():
    """It is asphalt all over and its paths are straight, but the lines painted on it are known."""
    ground, half = _pixels("LA").mean(axis=2), TRACK_PICTURES["LA"] // 2
    for across in (ground.mean(axis=0), ground.mean(axis=1)):
        darkness = -np.convolve(across, np.ones(9) / 9, "same")
        for metres in (-1000, 0, 1000):
            near = darkness[half + metres - 60 : half + metres + 60]
            assert near.max() - np.median(near) > 20, metres
            assert abs(int(near.argmax()) - 60) <= 3, metres
