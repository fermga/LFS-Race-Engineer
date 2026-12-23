"""VR panel geometry and settings work without a headset or SteamVR."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, replace

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry import lfs_paths
from lfs_telemetry.studio.vr.openvr_overlay import OverlayPose
from lfs_telemetry.studio.vr.placement import (
    Placement,
    default_placement,
    load_placement,
    pose_for,
    save_placement,
)
from lfs_telemetry.studio.vr.vr_mirror import _DEFAULT_POSES


def _xyz(pose: OverlayPose) -> tuple[float, float, float]:
    return pose.x, pose.y, pose.z


def test_original_poses_are_exact_and_the_controls_recover_every_panel_centre():
    for mid, original in {**_DEFAULT_POSES, "unknown": OverlayPose()}.items():
        assert pose_for(mid) == original
        default = default_placement(mid)
        assert load_placement(mid) == default
        assert default.distance_m == pytest.approx(math.hypot(*_xyz(original)))
        assert default.width_m == original.width_m
        save_placement(mid, default)
        assert _xyz(pose_for(mid)) == pytest.approx(_xyz(original))


def test_distance_scales_the_centre_along_the_same_ray_without_changing_width():
    placement = Placement(2.0, 45.0, 30.0, 0.3)
    save_placement("grip", placement)
    pose = pose_for("grip")
    right = math.sqrt(1.5)
    assert _xyz(pose) == pytest.approx((right, 1.0, -right))
    assert pose.face_center
    save_placement("grip", replace(placement, distance_m=4.0))
    farther = pose_for("grip")
    assert _xyz(farther) == pytest.approx(tuple(2 * value for value in _xyz(pose)))
    assert farther.width_m == pose.width_m == placement.width_m


def test_reset_affects_only_one_panel_and_preserves_desktop_settings():
    left = Placement(0.40, -75.0, -60.0, 0.05)
    right = Placement(4.0, 75.0, 60.0, 1.20)
    save_placement("speed", left)
    save_placement("gear", right)
    lfs_paths.settings().setValue("overlay/speed/opacity", 0.75)
    assert load_placement("speed") == left
    assert pose_for("speed").x < 0 and pose_for("speed").y < 0

    save_placement("speed", None)
    assert not lfs_paths.settings().contains("overlay/speed/vr_placement")
    assert load_placement("speed") == default_placement("speed")
    assert pose_for("speed") == _DEFAULT_POSES["speed"]
    assert load_placement("gear") == right
    assert float(lfs_paths.settings().value("overlay/speed/opacity")) == 0.75


@pytest.mark.parametrize(
    ("field", "bad"),
    [
        ("distance_m", 0.39),
        ("distance_m", 4.01),
        ("horizontal_deg", -75.1),
        ("horizontal_deg", 75.1),
        ("vertical_deg", -60.1),
        ("vertical_deg", 60.1),
        ("width_m", 0.049),
        ("width_m", 1.21),
        ("width_m", True),
        ("horizontal_deg", False),
        ("distance_m", "2"),
        ("horizontal_deg", None),
        ("vertical_deg", math.nan),
        ("distance_m", math.inf),
    ],
)
def test_invalid_values_reject_the_whole_override(field, bad):
    fields = asdict(Placement(2.0, 35.0, 20.0, 0.35))
    fields[field] = bad
    with pytest.raises(ValueError, match=field):
        Placement(**fields)
    lfs_paths.settings().setValue("overlay/gear/vr_placement", json.dumps(fields))
    assert load_placement("gear") == default_placement("gear")
    assert pose_for("gear") == _DEFAULT_POSES["gear"]


@pytest.mark.parametrize("broken", ["{", "[]", '{"distance_m": 2}', "null", True])
def test_corrupt_setting_replaces_a_previous_override_without_a_stale_pose(broken):
    save_placement("flags", Placement(1.5, 0, 0, 0.4))
    assert _xyz(pose_for("flags")) == (0.0, 0.0, -1.5)
    lfs_paths.settings().setValue("overlay/flags/vr_placement", broken)
    assert load_placement("flags") == default_placement("flags")
    assert pose_for("flags") == _DEFAULT_POSES["flags"]
