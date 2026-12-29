"""Convert track map images to the format the application ships (WebP).

The per-environment top-down images under ``src/lfs_telemetry/data/tracks/`` are large
rasters, from 1536 to 4096 pixels a side. As PNG the nine take 124 MB; as WebP
at quality 75 they take 7 MB, and the heaviest, which a guest of Observer
over the Internet downloads, less than 2 MB. Qt decodes them with a plugin that
ships with PySide6. Pixel dimensions are preserved, so the track-map
calibration (1 m per pixel, centred) does not change.

LFS publishes them at ``https://www.lfs.net/track_maps/``, with the side in
pixels in the name: ``AS_2560.png``, ``AU_2560.png``, ``BL_2560.png``,
``FE_2048.png``, ``KY_3584.png``, ``LA_4096.png``, ``RO_1536.png``,
``SO_3584.png`` and ``WE_3072.png``.

Usage::

    python scripts/convert_track_images.py SOURCE [SOURCE ...] [--out DIR] [--quality N]

Each SOURCE is an image Qt can read (TIFF, PNG, JPEG...) with the name of its
environment, alone or with its size: ``KY.png`` and ``KY_3584.png`` are both
written as ``KY.webp`` in ``--out`` (default: ``src/lfs_telemetry/data/tracks``).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def convert(source: Path, out_dir: Path, quality: int) -> Path:
    from PySide6.QtGui import QImage

    image = QImage(str(source))
    if image.isNull():
        raise ValueError(f"cannot read {source}")
    target = out_dir / f"{source.stem.split('_')[0].upper()}.webp"
    if not image.save(str(target), "WEBP", quality):
        raise OSError(f"cannot write {target}")
    check = QImage(str(target))
    if check.isNull() or check.size() != image.size():
        raise OSError(f"{target} does not read back with the original size")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sources", nargs="+", type=Path)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "src" / "lfs_telemetry" / "data" / "tracks"
    )
    parser.add_argument("--quality", type=int, default=75)
    args = parser.parse_args(argv)

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication

    _app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    args.out.mkdir(parents=True, exist_ok=True)
    for source in args.sources:
        target = convert(source, args.out, args.quality)
        before = source.stat().st_size / 1e6
        after = target.stat().st_size / 1e6
        print(f"{source.name}: {before:.1f} MB -> {target.name}: {after:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
