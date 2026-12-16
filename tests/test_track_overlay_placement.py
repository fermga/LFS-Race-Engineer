"""Where the bundled track pictures lie in world coordinates (ERR-29).

The pictures ``assets/tracks/<ENV>.webp`` carry no georeferencing. Their
placement was measured against the track paths and is stated in
``config/track_overlays.json``; these tests check that statement against
the pictures themselves, with nothing but files of the repository: the
bundled racing-line tables give the track, the colour of the pixels says
where the asphalt is.
"""

from __future__ import annotations

from functools import cache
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

REPO = Path(__file__).resolve().parents[1]
RACING_LINES = REPO / "src" / "lfs_telemetry" / "data" / "racing_lines"
ENVIRONMENTS = ("AS", "AU", "BL", "FE", "KY", "RO", "SO", "WE")
IMAGE_SIZE = (2560, 2560)

#: The one configuration that does not fit in its picture: it lies west of
#: the rest of Kyoto and the picture ends at x = -1280 m.
OUTSIDE_ITS_PICTURE = {"KY8", "KY8R"}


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
    return compute_overlay_extent_for_image(IMAGE_SIZE, cal)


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
        extent = compute_overlay_extent_for_image(IMAGE_SIZE, cal)
        assert (extent.x0_m, extent.y0_m, extent.x1_m, extent.y1_m) == (
            -1280.0,
            -1280.0,
            1280.0,
            1280.0,
        )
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
        if track in OUTSIDE_ITS_PICTURE:
            continue
        assert inside_centre.all(), f"{track}: path leaves the picture"
        assert inside_line.all(), f"{track}: reference line leaves the picture"


@pytest.mark.parametrize("track", sorted(OUTSIDE_ITS_PICTURE))
def test_ky8_is_the_known_exception(track):
    """KY8 reaches x = -1428 m; the Kyoto picture ends at -1280 m.

    The picture is placed correctly (the next test checks it against the
    rest of Kyoto): it simply does not show that corner of the environment.
    If this fails because KY8 now fits, the picture was replaced by a wider
    one: update the calibration and drop the exception.
    """
    csv = RACING_LINES / f"{track}_racing.csv"
    if not csv.exists():
        pytest.skip(f"{csv.name} is not bundled")
    df = pd.read_csv(csv, usecols=["x_center_m", "y_center_m"])
    inside = _extent("KY").contains(df["x_center_m"], df["y_center_m"])
    assert 0.5 < inside.mean() < 0.8
    assert df["x_center_m"].min() < -1400.0
    assert not _extent("KY").contains(df["x_center_m"].min(), df["y_center_m"].iloc[0])


# ---------------------------------------------------------------------------
# The placement agrees with what the pictures show
# ---------------------------------------------------------------------------


@cache
def _asphalt_mask(env: str) -> np.ndarray:
    """Pixels that look like asphalt: grey, neither dark nor white."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QImage

    path = overlay.find_overlay_image(env)
    assert path is not None
    image = QImage(str(path)).convertToFormat(QImage.Format.Format_RGB888)
    assert not image.isNull()
    width, height, stride = image.width(), image.height(), image.bytesPerLine()
    assert (width, height) == IMAGE_SIZE
    rows = np.frombuffer(bytes(image.constBits()), dtype=np.uint8).reshape(height, stride)
    rgb = rows[:, : width * 3].reshape(height, width, 3).astype(np.int16)
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    brightness = rgb.mean(axis=2)
    return (chroma < 12) & (brightness > 70) & (brightness < 190)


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


def _asphalt_share(env: str, extent: OverlayExtent, points: np.ndarray) -> float:
    mask = _asphalt_mask(env)
    col, row = extent.world_to_pixel(points[:, 0], points[:, 1], IMAGE_SIZE)
    on_image = (col >= 0) & (col < IMAGE_SIZE[0]) & (row >= 0) & (row < IMAGE_SIZE[1])
    if not on_image.any():
        return 0.0
    return float(mask[row[on_image].astype(int), col[on_image].astype(int)].mean())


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


@pytest.mark.parametrize("env", ENVIRONMENTS)
def test_track_paths_fall_on_the_asphalt_of_the_picture(env):
    """With the bundled calibration the paths are on the road, the flanks are not.

    Measured values of the agreement: 0.46 (Autocross, three straight
    strips) to 0.82 (Rockingham). Any of the wrong placements below drops
    it; for the seven circuits, to less than four fifths of it.
    """
    centre, flank = _track_points(env)
    extent = _extent(env)
    on_road = _asphalt_share(env, extent, centre)
    beside_it = _asphalt_share(env, extent, flank)
    assert on_road > 0.45, f"{env}: only {on_road:.0%} of the path nodes are on asphalt"
    assert beside_it < 0.2, f"{env}: {beside_it:.0%} of the flank points are on asphalt"
    measured = on_road - beside_it
    assert measured > 0.4
    for name, changes in WRONG_PLACEMENTS.items():
        wrong = _agreement(env, **changes)
        assert wrong < measured, f"{env}: the picture fits better {name} ({wrong:.3f})"
        if env != "AU":  # straight strips slide along themselves
            assert wrong < 0.8 * measured, f"{env}: {name} fits nearly as well ({wrong:.3f})"
