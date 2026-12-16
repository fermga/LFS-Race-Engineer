"""Top-down picture of an LFS environment for the Studio track-map dock.

Each LFS *environment* (BL, AS, KY ...) has one square picture,
``assets/tracks/<ENV>.webp``: a top view of the whole environment, shared
by every configuration of it (BL1, BL2R, AS3 ...). The pictures carry no
georeferencing, so where they lie in LFS world coordinates had to be
measured.

Placement of the bundled pictures (measured)
--------------------------------------------
For each of the eight pictures, the paths of every configuration of the
environment (the PTH files of an LFS 0.8 install) were registered against
the picture: scale and offset were left free and chosen to put the path
nodes on asphalt-coloured pixels and the points just outside the track
limits on anything else. All eight converge on the same placement:

* 1 pixel per metre (0.995 to 1.004 across the eight);
* the world origin at the centre of the picture (within 1.5 pixels);
* north (+Y) up, so the first row of the picture is the northern edge.

A 2560 x 2560 picture therefore covers ``x`` and ``y`` from -1280 m to
+1280 m. That is :data:`DEFAULT_CALIBRATION`, and what the bundled
``config/track_overlays.json`` states for each environment.

Every configuration of the eight environments lies inside its picture
except **KY8**, which sits west of the rest of Kyoto and reaches
``x = -1428 m``: about a third of it is beyond the edge of the picture and
is drawn on the plain background. Layout Square (LA) has no picture.

Calibration
-----------
:class:`OverlayCalibration` says where a picture lies: metres per pixel and
the world position of its centre. The values come from, in this order,

1. the bundled ``config/track_overlays.json`` (the measured placement);
2. the user's ``track_overlays.json`` in the data folder, written by the
   dock's "Calibrate map" dialog, which overrides it per environment (for
   a picture the user replaced with another one, for example).
"""

from __future__ import annotations

import json
import logging
import math
import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from ... import user_dirs
from ...app_paths import candidate_search_roots

_LOG = logging.getLogger(__name__)

OVERLAY_CONFIG_FILENAME = "track_overlays.json"


# ---------------------------------------------------------------------------
# Calibration model
# ---------------------------------------------------------------------------


@dataclass(slots=True, frozen=True)
class OverlayCalibration:
    """Where the picture of one environment lies in world coordinates.

    Attributes
    ----------
    scale:
        Metres per pixel. 1.0 for the bundled pictures.
    dx_m, dy_m:
        World position of the centre of the picture, in metres (positive
        moves the picture east / north). ``0, 0`` for the bundled pictures.
    flip_y:
        ``True`` (the bundled pictures, and any ordinary picture): the
        first row of the picture is its northern edge. ``False`` for a
        picture stored bottom row first.
    """

    scale: float = 1.0
    dx_m: float = 0.0
    dy_m: float = 0.0
    flip_y: bool = True


#: The measured placement of every bundled picture (see the module docstring).
DEFAULT_CALIBRATION = OverlayCalibration()


# ---------------------------------------------------------------------------
# Filesystem discovery
# ---------------------------------------------------------------------------


def track_to_environment(track: str) -> str | None:
    """Return the 2-letter environment code (BL, AS, …) for a track id.

    LFS uses a fixed naming convention: the first two upper-case
    letters of a track code identify the environment. ``"BL2R"`` →
    ``"BL"``, ``"AS3"`` → ``"AS"``. Returns ``None`` when the input
    does not match the convention.
    """
    if not track:
        return None
    code = "".join(ch for ch in track[:2].upper() if ch.isalpha())
    return code if len(code) == 2 else None


def _dedup(paths: list[Path]) -> list[Path]:
    """Drop repeated folders, keeping the first of each."""
    seen: set[Path] = set()
    out: list[Path] = []
    for p in paths:
        rp = p.resolve() if p.exists() else p
        if rp in seen:
            continue
        seen.add(rp)
        out.append(p)
    return out


def candidate_overlay_dirs() -> list[Path]:
    """Search dirs for the per-environment ``<ENV>.webp`` pictures.

    Built on :func:`lfs_telemetry.app_paths.candidate_search_roots`, like
    every other bundled resource.
    """
    cands: list[Path] = []
    for root in candidate_search_roots():
        cands.append(root / "assets" / "tracks")
        cands.append(root / "tracks")
    return _dedup(cands)


#: Image formats accepted for ``<ENV>.<ext>``, in order of preference.
#: The bundled images are WebP; the others let a user drop in their own.
OVERLAY_IMAGE_EXTENSIONS = (".webp", ".jpg", ".jpeg", ".png", ".tif", ".tiff")


def find_overlay_image(env: str) -> Path | None:
    """Locate the top-down image ``<ENV>.webp`` (or another supported
    format) under any candidate dir."""
    if not env:
        return None
    env_u = env.upper()
    for base in candidate_overlay_dirs():
        for ext in OVERLAY_IMAGE_EXTENSIONS:
            candidate = base / f"{env_u}{ext}"
            if candidate.exists():
                return candidate
    return None


def candidate_overlay_config_dirs() -> list[Path]:
    """Search dirs for the bundled calibration JSON."""
    return _dedup([root / "config" for root in candidate_search_roots()])


def user_overlay_config_path() -> Path:
    """User-writable per-environment overlay calibration JSON."""
    return user_dirs.overlay_config_path()


# ---------------------------------------------------------------------------
# Reading and writing the calibration files
# ---------------------------------------------------------------------------


class OverlayConfigError(OSError):
    """A calibration file exists but cannot be used; it is left as it is.

    Raised for anything that keeps the file from being read as a JSON
    object: it cannot be opened, it is not text in an encoding JSON allows,
    it is not valid JSON, or its top level is not an object.
    """


def _load_json_object(path: Path) -> dict[str, Any]:
    """The JSON object stored in ``path``; :class:`OverlayConfigError` otherwise.

    The file is decoded from its bytes: UTF-8 (with or without a byte-order
    mark), UTF-16 and UTF-32 are all valid JSON and all recognised, so a
    file saved from Notepad as "Unicode" reads like any other.
    """
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise OverlayConfigError(f"{path} cannot be read: {exc}") from exc
    try:
        raw = json.loads(data)
    except (ValueError, RecursionError) as exc:
        # ValueError covers both a decoding error and malformed JSON.
        raise OverlayConfigError(f"{path} is not a readable JSON file: {exc}") from exc
    if not isinstance(raw, dict):
        raise OverlayConfigError(
            f"{path} holds a JSON {type(raw).__name__}, not an object of environments"
        )
    return raw


#: Calibration fields a file may set, and the type each must have.
_NUMBER_FIELDS = ("scale", "dx_m", "dy_m")
_FLAG_FIELDS = ("flip_y",)
#: Number fields that only make sense above zero.
_POSITIVE_FIELDS = ("scale",)


def _calibration_from_entry(env: str, entry: object, source: Path) -> OverlayCalibration | None:
    """One environment's calibration from its JSON value.

    A field of the wrong type or with an impossible value (a scale that is
    a string, ``null``, zero, negative or not finite ...) is reported and
    left at its default; the other fields of the entry are kept. Fields
    this version does not know (``fill_fraction`` and ``rotate_deg`` of
    files written by 0.5.x) are ignored. Returns ``None`` when the entry is
    not an object at all.
    """
    if not isinstance(entry, dict):
        _LOG.warning("overlay config %s: entry %r is not an object; ignored", source, env)
        return None
    kwargs: dict[str, Any] = {}
    for name in _NUMBER_FIELDS:
        if name not in entry:
            continue
        value = entry[name]
        usable = (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and (value > 0 or name not in _POSITIVE_FIELDS)
        )
        if usable:
            kwargs[name] = float(value)
        else:
            _LOG.warning(
                "overlay config %s: %s.%s = %r is not a usable number; default kept",
                source,
                env,
                name,
                value,
            )
    for name in _FLAG_FIELDS:
        if name not in entry:
            continue
        value = entry[name]
        if isinstance(value, bool):
            kwargs[name] = value
        else:
            _LOG.warning(
                "overlay config %s: %s.%s = %r is not true or false; default kept",
                source,
                env,
                name,
                value,
            )
    return replace(DEFAULT_CALIBRATION, **kwargs)


def _read_calibrations_from(
    path: Path,
) -> dict[str, OverlayCalibration]:
    """Parse one calibration JSON file. Never raises.

    A file that cannot be read contributes nothing (the reason goes to the
    log) and is not modified; inside a readable file every entry and every
    field is checked on its own, see :func:`_calibration_from_entry`. A
    top-level key that starts with an underscore is a note for whoever
    reads the file and is skipped.
    """
    try:
        raw = _load_json_object(path)
    except OverlayConfigError as exc:
        _LOG.warning("overlay calibration ignored: %s", exc)
        return {}
    out: dict[str, OverlayCalibration] = {}
    for key, value in raw.items():
        if str(key).startswith("_"):
            continue
        env = str(key).upper()
        calibration = _calibration_from_entry(env, value, path)
        if calibration is not None:
            out[env] = calibration
    return out


def load_bundled_calibrations(path: Path | None = None) -> dict[str, OverlayCalibration]:
    """The calibration shipped with the application, per environment.

    Read from the first ``config/track_overlays.json`` found under
    :func:`candidate_overlay_config_dirs` (or from ``path``). Never raises;
    an environment the file does not list is at
    :data:`DEFAULT_CALIBRATION`.
    """
    candidates: list[Path]
    if path is not None:
        candidates = [path]
    else:
        candidates = [d / OVERLAY_CONFIG_FILENAME for d in candidate_overlay_config_dirs()]
    for cand in candidates:
        if cand.exists():
            return _read_calibrations_from(cand)
    return {}


def load_overlay_calibrations(
    path: Path | None = None,
) -> dict[str, OverlayCalibration]:
    """Load per-environment calibrations.

    Resolution order (each later step overrides earlier ones):

    1. The bundled calibration, :func:`load_bundled_calibrations` (or the
       explicit ``path`` argument when provided).
    2. The user-scoped override at :func:`user_overlay_config_path`,
       which is where the Track-map dock's "Calibrate map" dialog
       saves interactive nudges.

    Missing files, unreadable files (any encoding or content problem) and
    malformed entries are tolerated: this function never raises, and the
    caller falls back to :data:`DEFAULT_CALIBRATION` for unknown envs. An
    unreadable user file is reported in the log and left untouched.
    """
    merged = load_bundled_calibrations(path)

    # User override (only when no explicit path was forced).
    if path is None:
        user = user_overlay_config_path()
        if user.exists():
            merged.update(_read_calibrations_from(user))

    return merged


def save_user_overlay_calibration(
    env: str,
    calibration: OverlayCalibration,
) -> Path:
    """Persist *calibration* for *env* to :func:`user_overlay_config_path`.

    Read-modify-write: the other environments, and anything else the file
    holds, are written back as they were. Returns the path written to.

    Raises :class:`OSError` on I/O errors. In particular, when the file
    exists but cannot be read (:class:`OverlayConfigError`, an ``OSError``)
    nothing is written: replacing it would throw away calibrations the
    user may still be able to recover by fixing the file.
    """
    env_u = str(env).upper()
    path = user_overlay_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    raw: dict[str, Any] = {}
    if path.exists():
        raw = _load_json_object(path)
    # The same environment may be stored under another capitalisation.
    previous: object = None
    for key in [k for k in raw if str(k).upper() == env_u]:
        previous = raw.pop(key)
    entry: dict[str, Any] = dict(previous) if isinstance(previous, dict) else {}
    entry.update(
        {
            "scale": float(calibration.scale),
            "dx_m": float(calibration.dx_m),
            "dy_m": float(calibration.dy_m),
            "flip_y": bool(calibration.flip_y),
        }
    )
    raw[env_u] = entry
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(raw, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(tmp, path)
    return path


# ---------------------------------------------------------------------------
# Placement
# ---------------------------------------------------------------------------


@dataclass(slots=True, frozen=True)
class OverlayExtent:
    """World-coord placement of an overlay image.

    The image occupies the rectangle
    ``[x0, x0 + width] × [y0, y0 + height]`` in LFS world metres. With
    ``flip_y`` its first row is the top (northern) edge of the rectangle,
    otherwise the bottom one.
    """

    x0_m: float
    y0_m: float
    width_m: float
    height_m: float
    flip_y: bool

    @property
    def x1_m(self) -> float:
        return self.x0_m + self.width_m

    @property
    def y1_m(self) -> float:
        return self.y0_m + self.height_m

    def contains(self, x: Any, y: Any) -> np.ndarray:
        """Mask of the world points ``(x, y)`` that fall on the image."""
        xs = np.asarray(x, dtype=float)
        ys = np.asarray(y, dtype=float)
        return (xs >= self.x0_m) & (xs <= self.x1_m) & (ys >= self.y0_m) & (ys <= self.y1_m)

    def world_to_pixel(
        self, x: Any, y: Any, image_size_px: tuple[int, int]
    ) -> tuple[np.ndarray, np.ndarray]:
        """Pixel coordinates ``(column, row)`` of the world points ``(x, y)``.

        ``(0, 0)`` is the top-left corner of the first pixel; a point on the
        image gives ``0 <= column <= width`` and ``0 <= row <= height``.
        """
        width_px, height_px = image_size_px
        col = (np.asarray(x, dtype=float) - self.x0_m) * (width_px / self.width_m)
        up = (np.asarray(y, dtype=float) - self.y0_m) * (height_px / self.height_m)
        row = height_px - up if self.flip_y else up
        return col, row


def compute_overlay_extent_for_image(
    image_size_px: tuple[int, int],
    calibration: OverlayCalibration | None = None,
) -> OverlayExtent:
    """World rectangle of a picture of ``image_size_px`` (width, height).

    The rectangle is ``scale`` metres per pixel across, centred on
    ``(dx_m, dy_m)``. With the default calibration that is 1 metre per
    pixel centred on the world origin, the measured placement of the
    bundled pictures: a ``W × H`` picture occupies
    ``[-W/2, W/2] × [-H/2, H/2]`` metres.
    """
    cal = calibration or DEFAULT_CALIBRATION
    width_px, height_px = image_size_px
    # A degenerate image still gets a rectangle, so the caller can draw
    # something rather than fail.
    width_px = max(1, int(width_px))
    height_px = max(1, int(height_px))
    scale = float(cal.scale) if cal.scale > 0 else 1.0
    width_m = float(width_px) * scale
    height_m = float(height_px) * scale
    x0 = -width_m / 2.0 + float(cal.dx_m)
    y0 = -height_m / 2.0 + float(cal.dy_m)
    return OverlayExtent(
        x0_m=x0,
        y0_m=y0,
        width_m=width_m,
        height_m=height_m,
        flip_y=bool(cal.flip_y),
    )


__all__ = [
    "DEFAULT_CALIBRATION",
    "OVERLAY_CONFIG_FILENAME",
    "OVERLAY_IMAGE_EXTENSIONS",
    "OverlayCalibration",
    "OverlayConfigError",
    "OverlayExtent",
    "candidate_overlay_config_dirs",
    "candidate_overlay_dirs",
    "compute_overlay_extent_for_image",
    "find_overlay_image",
    "load_bundled_calibrations",
    "load_overlay_calibrations",
    "save_user_overlay_calibration",
    "track_to_environment",
    "user_overlay_config_path",
]
