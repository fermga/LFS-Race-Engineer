"""Per-panel VR placement relative to the centre of the seated tracking space."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass

from ... import lfs_paths
from .openvr_overlay import OverlayPose

DISTANCE_RANGE = (0.40, 4.00)
HORIZONTAL_RANGE = (-75.0, 75.0)
VERTICAL_RANGE = (-60.0, 60.0)
WIDTH_RANGE = (0.05, 1.20)


@dataclass(frozen=True)
class Placement:
    """Radial distance, azimuth to the right, elevation up and physical width."""

    distance_m: float
    horizontal_deg: float
    vertical_deg: float
    width_m: float

    def __post_init__(self) -> None:
        for field, (low, high) in (
            ("distance_m", DISTANCE_RANGE),
            ("horizontal_deg", HORIZONTAL_RANGE),
            ("vertical_deg", VERTICAL_RANGE),
            ("width_m", WIDTH_RANGE),
        ):
            value = getattr(self, field)
            # The closed interval also excludes infinities and NaN.
            if (
                isinstance(value, bool)
                or not isinstance(value, int | float)
                or not low <= value <= high
            ):
                raise ValueError(f"{field} must be a number between {low} and {high}")


def _original_pose(mid: str) -> OverlayPose:
    # The mirror owns the original layout and uses pose_for when creating a panel.
    from .vr_mirror import _DEFAULT_POSES

    return _DEFAULT_POSES.get(mid, OverlayPose())


def default_placement(mid: str) -> Placement:
    """Express a panel's original Cartesian centre in the controls' units."""
    pose = _original_pose(mid)
    return Placement(
        distance_m=math.hypot(pose.x, pose.y, pose.z),
        horizontal_deg=math.degrees(math.atan2(pose.x, -pose.z)),
        vertical_deg=math.degrees(math.atan2(pose.y, math.hypot(pose.x, pose.z))),
        width_m=pose.width_m,
    )


def _key(mid: str) -> str:
    return f"overlay/{mid}/vr_placement"


def _override(mid: str) -> Placement | None:
    raw = lfs_paths.settings().value(_key(mid))
    if not isinstance(raw, str):
        return None
    try:
        return Placement(**json.loads(raw))
    except (TypeError, ValueError, RecursionError):
        return None


def load_placement(mid: str) -> Placement:
    """Return the current settings for the panel's controls."""
    return _override(mid) or default_placement(mid)


def save_placement(mid: str, placement: Placement | None) -> None:
    """Store all four values together or reset only this panel's VR placement."""
    settings = lfs_paths.settings()
    if placement is None:
        settings.remove(_key(mid))
    else:
        settings.setValue(_key(mid), json.dumps(asdict(placement), allow_nan=False))


def pose_for(mid: str) -> OverlayPose:
    """Keep the original pose exactly until a valid override is saved."""
    placement = _override(mid)
    if placement is None:
        return _original_pose(mid)
    azimuth = math.radians(placement.horizontal_deg)
    elevation = math.radians(placement.vertical_deg)
    horizontal_m = placement.distance_m * math.cos(elevation)
    return OverlayPose(
        x=horizontal_m * math.sin(azimuth),
        y=placement.distance_m * math.sin(elevation),
        z=-horizontal_m * math.cos(azimuth),
        width_m=placement.width_m,
        face_center=True,
    )
