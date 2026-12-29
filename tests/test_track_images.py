"""The bundled track map images (OPT-02)."""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.track import overlay
from tests._shared import REPO, TRACK_PICTURES, load_script

ASSETS = REPO / "src" / "lfs_telemetry" / "data" / "tracks"


@pytest.mark.parametrize(("env", "side"), TRACK_PICTURES.items())
def test_every_environment_has_a_webp_image_qt_can_decode(env, side):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QImage

    path = overlay.find_overlay_image(env)
    assert path is not None, f"no image found for {env}"
    assert path.suffix == ".webp"
    image = QImage(str(path))
    assert not image.isNull(), "the WebP image plugin could not decode it"
    # The map calibration assumes these exact dimensions (1 m per pixel).
    assert (image.width(), image.height()) == (side, side)


def test_bundled_images_are_small():
    """A guest of Observer over the Internet downloads the one of the session."""
    sizes = {path.stem: path.stat().st_size for path in ASSETS.iterdir()}
    assert sorted(sizes) == sorted(TRACK_PICTURES), "sources must not come into the tree"
    assert max(sizes.values()) < 2 * 1024 * 1024
    assert sum(sizes.values()) < 12 * 1024 * 1024


def test_a_picture_is_converted_under_the_name_of_its_environment(tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QColor, QImage

    picture = QImage(64, 64, QImage.Format.Format_RGB32)
    picture.fill(QColor("#557744"))
    sources = [tmp_path / "ky_64.png", tmp_path / "BL.png"]
    assert all(picture.save(str(source)) for source in sources)
    script = load_script("scripts/convert_track_images.py")
    written = [script.convert(source, tmp_path, 75) for source in sources]
    assert [path.name for path in written] == ["KY.webp", "BL.webp"]
    assert all(QImage(str(path)).size() == picture.size() for path in written)


def test_a_users_own_image_in_another_format_is_still_found(tmp_path, monkeypatch):
    (tmp_path / "ZZ.png").write_bytes(b"not really a png")
    monkeypatch.setattr(overlay, "candidate_overlay_dirs", lambda: [tmp_path])
    assert overlay.find_overlay_image("zz") == tmp_path / "ZZ.png"
    # WebP wins when both exist.
    (tmp_path / "ZZ.webp").write_bytes(b"x")
    assert overlay.find_overlay_image("ZZ") == tmp_path / "ZZ.webp"
    assert overlay.find_overlay_image("") is None
