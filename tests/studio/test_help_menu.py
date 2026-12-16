"""The user manual is reachable from the Help menu (RED-02)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QTextBrowser

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets.manual_dialog import ManualDialog


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_help_menu_offers_the_user_manual(qapp, tmp_path: Path):
    win = MainWindow(tmp_path)
    try:
        texts = [
            action.text()
            for top in win.menuBar().actions()
            if top.menu() is not None
            for action in top.menu().actions()
        ]
        assert tr("User manual…") in texts
    finally:
        win.close()


def test_manual_dialog_shows_the_bundled_manual(qapp):
    dlg = ManualDialog()
    try:
        browser = dlg.findChild(QTextBrowser)
        assert browser is not None
        assert len(browser.toPlainText()) > 1000, "the manual text was not found or is empty"
    finally:
        dlg.close()


def test_nothing_shipped_imports_the_experimental_package():
    """Shipped code must not depend on lfs_telemetry.experimental."""
    import ast

    import lfs_telemetry

    root = Path(lfs_telemetry.__file__).parent
    offenders: list[str] = []
    for path in root.rglob("*.py"):
        if "experimental" in path.relative_to(root).parts:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                names.append(node.module)
                names += [f"{node.module}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            if any("experimental" in n.split(".") for n in names):
                offenders.append(f"{path.relative_to(root)}:{node.lineno}")
    assert offenders == []
