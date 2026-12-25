"""Analysis headings compare the same point in two laps in the units on screen."""

from __future__ import annotations

import html
import re

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.charts.lap_arrays import LapArrayCache
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets._analysis_values import LapReading
from lfs_telemetry.studio.widgets._format import EMDASH
from tests.studio._workbook_fixtures import make_lap


def _at(**samples):
    lap = make_lap(n=3, length_m=100, columns=[], extra=samples)
    return LapReading(LapArrayCache(), lap, "distance", 50)


def _text(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]*>", "", markup)).split())


def _ref(value: str) -> str:
    return tr("ref {value}").format(value=value)


def test_single_channel_change_uses_displayed_precision_and_units():
    current = _at(speed_ms=[0, 20, 0], throttle=0.0954, brake=0.12301)
    reference = _at(speed_ms=21, throttle=0.0896, brake=0.12302)
    speed = _text(current.section(["speed_ms"], reference))
    assert speed == f"72.0 km/h {_ref('75.6 km/h')} Δ −3.6 km/h"
    pedal = _text(current.section(["throttle"], reference))
    assert pedal == f"9.5 % {_ref('9.0 %')} Δ +0.5 {tr('pp')}"
    assert "Δ" not in current.section(["brake"], reference)
    assert current.section(["speed_ms"], None) == "72.0 km/h"


def test_discrete_and_missing_values_have_no_signed_difference():
    current = _at(gear_lfs=2, wheel_FL_lockup=1, brake=np.nan)
    reference = _at(gear_lfs=0, wheel_FL_lockup=0, brake=0.5)
    assert _text(current.section(["gear_lfs"], reference)) == f"2 {_ref('N')}"
    flag = _text(current.section(["wheel_FL_lockup"], reference))
    assert flag == f"{tr('Yes')} {_ref(tr('No'))}"
    assert _text(current.section(["brake"], reference)) == f"{EMDASH} {_ref('50.0 %')}"
    assert _text(reference.section(["brake"], current)) == f"50.0 % {_ref(EMDASH)}"


def test_wheel_pairs_keep_column_order_and_show_each_unit_once():
    current = _at(wheel_RR_susp_deflect_m=0.037, wheel_FL_susp_deflect_m=0.058)
    reference = _at(wheel_RR_susp_deflect_m=0.041)
    columns = ["wheel_RR_susp_deflect_m", "wheel_FL_susp_deflect_m"]
    paired = _text(current.section(columns, reference))
    assert paired == f"■ RR 37.0 {_ref('41.0')} mm ■ FL 58.0 {_ref(EMDASH)} mm"
    assert _text(current.section(columns, None)) == "■ RR 37.0 mm ■ FL 58.0 mm"


def test_mixed_channels_keep_each_comparison_next_to_its_sensor():
    current = _at(throttle=0.75, rpm=7200)
    reference = _at(throttle=0.5, rpm=6500)
    text = _text(current.section(["throttle", "rpm"], reference))
    assert text.index(f"75.0 {_ref('50.0')} %") < text.index(f"7200 {_ref('6500')} rpm")
