"""Filtering and assigning the channels of one workbook card."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets.workbook_tab import _ComponentEditorDialog
from lfs_telemetry.studio.workbooks import MAX_CHANNELS_PER_COMPONENT, Component


@pytest.fixture
def editor():
    app = create_app([])
    comp = Component(type="graph", title="Driver", channels=["rpm", "brake", "absent"])
    columns = ["brake", "rpm", "speed_ms", "input_steer", "accel_lat_mps2"]
    dialog = _ComponentEditorDialog(comp, columns)
    dialog.show()
    app.processEvents()
    yield dialog
    dialog.reject()
    dialog.deleteLater()
    app.processEvents()


def _shown(view):
    return [
        item.data(Qt.ItemDataRole.UserRole)
        for i in range(view.count())
        if not (item := view.item(i)).isHidden()
    ]


def test_filter_matches_names_codes_and_both_units_without_mutating_the_card(editor):
    rows = editor._channels_list
    assert "[km/h]" in rows.item(3).text()
    for query in ("speed_ms", "SPEED KM/H", "m/s speed", "  spÉéd  "):
        editor._search.setText(query)
        assert _shown(rows) == ["speed_ms"]
    rows.item(3).setCheckState(Qt.CheckState.Checked)
    editor._selected_only.setChecked(True)
    editor._search.clear()
    assert _shown(rows) == ["rpm", "brake", "absent", "speed_ms"]
    rows.item(3).setCheckState(Qt.CheckState.Unchecked)
    assert _shown(rows) == editor.channels == ["rpm", "brake", "absent"]
    editor._search.setText("not-a-channel")
    assert editor._empty.isVisible() and not rows.isVisible()
    assert editor.channels == editor._original.channels == ["rpm", "brake", "absent"]


def test_xy_search_assigns_one_axis_at_a_time_and_keeps_graph_checks(editor):
    editor._selected_only.setChecked(True)
    editor._type_combo.setCurrentIndex(editor._type_combo.findData("xy"))
    editor._search.setText("m/s2 accel")
    assert _shown(editor._xy_list) == ["accel_lat_mps2"]
    assert editor.channels == ["rpm", "brake"]
    editor._assign_y.click()
    editor._search.setText("STEER")
    editor._assign_x.click()
    editor._search.setText("not-a-channel")
    assert not editor._assign_x.isEnabled() and not editor._assign_y.isEnabled()
    assert editor.channels == ["input_steer", "accel_lat_mps2"]
    assert editor.options["x"] == "input_steer"
    assert editor.options["y"] == "accel_lat_mps2"
    editor._search.clear()
    editor._type_combo.setCurrentIndex(editor._type_combo.findData("bar"))
    assert editor._selected_only.isChecked()
    assert _shown(editor._channels_list) == editor.channels == ["rpm", "brake", "absent"]


def test_limit_counts_hidden_channels_and_recovers_after_unchecking(editor):
    cols = [f"number_{n}" for n in range(MAX_CHANNELS_PER_COMPONENT + 1)]
    dialog = _ComponentEditorDialog(Component(type="bar", title="Loads", channels=[]), cols)
    dialog._search.setText("number_0")
    for row in range(len(cols)):
        dialog._channels_list.item(row).setCheckState(Qt.CheckState.Checked)
    assert not dialog._ok.isEnabled()
    dialog._channels_list.item(0).setCheckState(Qt.CheckState.Unchecked)
    assert dialog._ok.isEnabled()
    assert dialog.channels == cols[1:]
