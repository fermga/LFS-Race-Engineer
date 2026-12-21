"""How a set of channels is named on screen (``studio.charts.names``)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.charts.names import (
    channels_summary,
    family_label,
    short_label,
    shown_unit,
    wheel_of,
    wheels_of,
)
from lfs_telemetry.studio.i18n import channel_label, tr

SLIP = [f"wheel_{wheel}_slip_ratio" for wheel in ("FL", "FR", "RL", "RR")]


def test_the_wheel_of_a_column():
    assert wheel_of("wheel_FL_slip_ratio") == "FL"
    assert wheel_of("friction_use_RR") == "RR"
    assert wheel_of("throttle") is None
    assert wheel_of("ctx_FLAGS") is None, "letters inside a word are not a wheel"


def test_four_wheels_of_one_quantity_are_a_family():
    assert wheels_of(SLIP) == ["FL", "FR", "RL", "RR"]
    assert wheels_of(SLIP[:1]) is None, "one channel is named in full"
    assert wheels_of([SLIP[0], "wheel_FR_vertical_load_n"]) is None, "two quantities"
    assert wheels_of([SLIP[0], SLIP[0]]) is None
    assert wheels_of(["throttle", "brake"]) is None


def test_the_family_is_named_once_without_a_wheel():
    name = family_label(SLIP)
    assert name and not any(wheel in name.split() for wheel in ("FL", "FR", "RL", "RR"))
    assert channel_label(SLIP[0]).startswith(name)
    assert family_label(["throttle", "brake"]) == ""


def test_a_channel_is_called_by_its_wheel_only_inside_its_family():
    assert short_label(SLIP[2], SLIP) == "RL"
    assert short_label(SLIP[2], [SLIP[2], "throttle"]) == channel_label(SLIP[2])
    assert short_label("throttle", ["throttle"]) == channel_label("throttle")


def test_the_unit_shown_when_the_channels_share_one():
    assert shown_unit(SLIP) == "%"
    assert shown_unit(["speed_ms"]) == "km/h"
    assert shown_unit(["speed_ms", "throttle"]) == ""
    assert shown_unit([]) == ""


def test_the_header_line_of_a_panel_never_shows_a_column_id():
    assert channels_summary([]) == tr("(no channels)")
    assert channels_summary(SLIP) == f"{family_label(SLIP)} · FL FR RL RR"
    assert channels_summary(["throttle", "brake"]) == (
        f"{channel_label('throttle')}, {channel_label('brake')}"
    )
    many = ["throttle", "brake", "clutch", "speed_ms", "rpm"]
    line = channels_summary(many)
    assert line.startswith(channel_label("throttle")) and "2" in line
    for column in many:
        assert column not in line or column == channel_label(column)
