"""The bundled track map images (OPT-02)."""

from __future__ import annotations

from pathlib import Path

import pytest

from lfs_telemetry.telemetry.track import overlay

ASSETS = Path(__file__).resolve().parents[1] / "src" / "lfs_telemetry" / "data" / "tracks"
ENVIRONMENTS = ("AS", "AU", "BL", "FE", "KY", "RO", "SO", "WE")


@pytest.mark.parametrize("env", ENVIRONMENTS)
def test_every_environment_has_a_webp_image_qt_can_decode(env):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QImage

    path = overlay.find_overlay_image(env)
    assert path is not None, f"no image found for {env}"
    assert path.suffix == ".webp"
    image = QImage(str(path))
    assert not image.isNull(), "the WebP image plugin could not decode it"
    # The map calibration assumes these exact dimensions (1 m per pixel).
    assert (image.width(), image.height()) == (2560, 2560)


def test_bundled_images_are_small():
    total = sum(p.stat().st_size for p in ASSETS.glob("*.webp"))
    assert 0 < total < 12 * 1024 * 1024
    assert not list(ASSETS.glob("*.tif")), "TIFF sources must not come back into the tree"


def test_a_users_own_image_in_another_format_is_still_found(tmp_path, monkeypatch):
    (tmp_path / "ZZ.png").write_bytes(b"not really a png")
    monkeypatch.setattr(overlay, "candidate_overlay_dirs", lambda: [tmp_path])
    assert overlay.find_overlay_image("zz") == tmp_path / "ZZ.png"
    # WebP wins when both exist.
    (tmp_path / "ZZ.webp").write_bytes(b"x")
    assert overlay.find_overlay_image("ZZ") == tmp_path / "ZZ.webp"
    assert overlay.find_overlay_image("") is None
