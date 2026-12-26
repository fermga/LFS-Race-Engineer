"""Visual invariants shared by all Studio skins."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QCheckBox, QComboBox, QSpinBox, QTreeWidget, QTreeWidgetItem, QWidget

from lfs_telemetry.appearance import (
    CUSTOM_SKIN,
    contrast,
    custom_skin,
    custom_values,
    dump_custom,
)
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.skins import CLASSIC, DEFAULT_SKIN, SKIN_NAMES, SKINS
from lfs_telemetry.studio.widgets.camera_panel import StudioCamera
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock
from tests.studio._dock_fixtures import StubLoader, deliver, make_lap, make_track
from tests.studio._workbook_fixtures import dispose


def test_theme_catalogue_has_paired_modes_and_legible_values():
    assert set(SKINS) == {(key, light) for key in SKIN_NAMES for light in (True, False)}

    def luminance(rgb: str) -> float:
        values = [int(rgb[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        return 0.05 + sum(
            factor * (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4)
            for x, factor in zip(values, (0.2126, 0.7152, 0.0722), strict=True)
        )

    for pair, skin in SKINS.items():
        assert pair == (skin.key, skin.light)
        for foreground, background in (
            (skin.ink, skin.bg),
            (skin.soft, skin.strip),
            (skin.soft, skin.bg),
            (skin.hit, skin.active),
            (skin.accent, skin.panel),
            (skin.good, skin.panel),
            (skin.bad, skin.panel),
            (skin.good, skin.base),
            (skin.bad, skin.base),
            (skin.good, skin.strip),
            (skin.bad, skin.strip),
            (skin.warn, skin.panel),
            (skin.blue, skin.paper),
            (skin.lap, skin.paper),
        ):
            ratio = luminance(foreground) / luminance(background)
            assert max(ratio, 1 / ratio) >= 4.5, (pair, foreground, background)


def test_the_text_colour_of_active_buttons_is_only_used_on_their_background():
    """``@hit`` is made for ``@active``: on a panel of a dark skin it cannot be read."""
    package = Path(theme.__file__).parent
    for path in package.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for rule in re.split("[{}]", node.value):
                    assert "@hit" not in rule or "@active" in rule, f"{path.name}: {rule.strip()}"


def _in_a_fresh_process(check: str, *arguments: str) -> None:
    """Run ``check`` of this module with a QApplication of its own.

    A change of skin restyles every window the tests before it left alive:
    for the whole catalogue, many minutes at the end of a complete run.
    """
    root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["PYTHONPATH"] = os.pathsep.join([str(root / "src"), env.get("PYTHONPATH", "")]).rstrip(
        os.pathsep
    )
    done = subprocess.run(
        [sys.executable, "-m", "tests.studio.test_studio_skins", check, *arguments],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert done.returncode == 0, done.stderr


def _stands_out(widget: QWidget, area: QRect, ground: str) -> bool:
    """Whether something in ``area`` of ``widget`` can be told from ``ground``."""
    picture = widget.grab(area).toImage()
    return any(
        contrast(picture.pixelColor(x, y).name(), ground) >= 3
        for x in range(picture.width())
        for y in range(picture.height())
    )


def test_an_empty_check_box_can_be_seen_in_every_skin():
    """Qt outlines it in a darker tone of the window, which a dark skin hides."""
    _in_a_fresh_process("_look_at_empty_boxes")


def _look_at_empty_boxes() -> None:
    create_app([])
    box = QCheckBox()
    tree = QTreeWidget()
    tree.setHeaderHidden(True)
    row = QTreeWidgetItem([""])
    row.setCheckState(0, Qt.CheckState.Unchecked)
    tree.addTopLevelItem(row)

    for (key, light), skin in SKINS.items():
        theme.set_skin(key, light)
        assert _stands_out(box, box.rect(), skin.bg), (key, light)
        assert _stands_out(tree.viewport(), tree.visualItemRect(row), skin.panel), (key, light)
    dispose(box)
    dispose(tree)


def test_numbers_and_lists_show_their_arrows_in_every_skin():
    """A style sheet that gives a field its border takes away the arrows of Qt."""
    _in_a_fresh_process("_look_at_arrows")


def _look_at_arrows() -> None:
    create_app([])
    number, choice = QSpinBox(), QComboBox()
    camera = StudioCamera()
    drivers = camera.findChild(QComboBox)

    def inside(field: QWidget, top: float, bottom: float) -> QRect:
        """The part of ``field`` for an arrow, without its border."""
        height = field.height()
        return QRect(
            field.width() - 17, int(height * top) + 3, 14, int(height * (bottom - top)) - 6
        )

    camera.resize(320, 240)
    camera.grab()  # lays its fields out
    for field in (number, choice):
        field.resize(120, 30)

    for (key, light), skin in SKINS.items():
        theme.set_skin(key, light)
        assert _stands_out(number, inside(number, 0, 0.5), skin.panel), (key, light)
        assert _stands_out(number, inside(number, 0.5, 1), skin.panel), (key, light)
        assert _stands_out(choice, inside(choice, 0, 1), skin.panel), (key, light)
        assert _stands_out(drivers, inside(drivers, 0, 1), "#10161e"), (key, light)
    for widget in (number, choice, camera):
        dispose(widget)


def test_unknown_skin_falls_back_without_resetting_light_mode(monkeypatch):
    installed = []
    monkeypatch.setattr(theme, "_current", CLASSIC)
    monkeypatch.setattr(theme, "_apply_skin", installed.append)
    prefs = settings()
    prefs.setValue("studio/skin", "removed-skin")
    prefs.setValue(theme._LIGHT_KEY, True)
    prefs.sync()
    theme.install_studio_skin()
    assert installed == [SKINS[DEFAULT_SKIN, True]]


def test_saved_custom_skin_is_restored_and_an_unreadable_one_keeps_the_mode(monkeypatch):
    installed = []
    monkeypatch.setattr(theme, "_current", CLASSIC)
    monkeypatch.setattr(theme, "_apply_skin", installed.append)
    colours, fonts = custom_values(SKINS["neon", True])
    prefs = settings()
    try:
        prefs.setValue("studio/skin", CUSTOM_SKIN)
        prefs.setValue(theme._LIGHT_KEY, True)
        prefs.setValue(theme._CUSTOM_KEY, json.dumps(dump_custom("neon", colours, fonts)))
        prefs.sync()
        theme.install_studio_skin()
        prefs.setValue(theme._CUSTOM_KEY, "{not json")
        prefs.sync()
        theme.install_studio_skin()
    finally:
        prefs.remove(theme._CUSTOM_KEY)
    assert installed == [custom_skin("neon", colours, fonts), SKINS[DEFAULT_SKIN, True]]


def test_changing_skin_does_not_tint_or_zoom_the_track_map(tmp_path):
    _in_a_fresh_process("_compare_maps", str(tmp_path))


def _compare_maps(folder: str) -> None:
    app = create_app([])
    track = make_track(Path(folder), "RO1")
    laps = [make_lap(track), make_lap(track, "lap02.csv", speed_ms=35)]
    bus, loader = SignalBus(), StubLoader()
    dock = TrackMapDock(loader, bus)
    try:
        dock._plot.setFixedSize(360, 340)
        dock.show()
        deliver(bus, loader, laps)
        dock.wait_until_idle()
        app.processEvents()
        assert dock._outline.isVisible() and len(dock._lines) == 2

        def pixels():
            app.processEvents()
            image = dock._plot.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
            assert not image.isNull()
            return bytes(image.constBits())

        original = pixels()
        for pair, skin in SKINS.items():
            theme._apply_skin(skin)
            assert pixels() == original, pair
    finally:
        dispose(dock)


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
