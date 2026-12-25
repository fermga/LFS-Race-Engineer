"""Translations must cover the whole registry without changing the saved schema."""

from __future__ import annotations

import html

import pytest

from lfs_telemetry.telemetry.channel_interpretations import channel_catalogue
from lfs_telemetry.telemetry.channels import CHANNELS, group_help, localized_group
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
from lfs_telemetry.telemetry.tyre_state import (
    LOCK_MIN_SPEED_MS,
    SATURATED_SLIP_FRACTION,
    SLIDE_MIN_SPEED_MS,
)


@pytest.mark.parametrize("language", ["fr", "de", "it", "pt", "ru", "zh", "tr"])
def test_channel_catalogues_cover_the_same_explanations_and_focus_notes(language):
    other = channel_catalogue("es")
    current = channel_catalogue(language)
    assert other and current
    for group in {info.group for info in CHANNELS.values()}:
        assert group_help(group, language) == current.explanations.groups[group]
        assert group_help(group, language) != group_help(group, "en")
    assert group_help("Custom group", language) == ""
    for field in ("labels", "groups", "descriptions", "headings"):
        assert getattr(current, field).keys() == getattr(other, field).keys()
    for field in ("explanations", "focus"):
        source, translated = getattr(other, field), getattr(current, field)
        assert translated.columns.keys() == source.columns.keys()
        assert translated.groups.keys() == source.groups.keys()
        assert list(dict(translated.suffixes)) == list(dict(source.suffixes))
        assert list(dict(translated.prefixes)) == list(dict(source.prefixes))


@pytest.mark.parametrize("language", ["fr", "de", "it", "pt", "ru", "zh", "tr"])
def test_every_channel_has_localized_text_with_original_units_and_wheel_codes(language):
    catalogue = channel_catalogue(language)
    assert catalogue
    for code, info in CHANNELS.items():
        text = info.localized(language=language)
        english = info.localized(language="en")
        assert text.units == info.units, code
        assert text.group == localized_group(info.group, language) == catalogue.groups[info.group]
        assert text.description == catalogue.descriptions[info.description], code
        base, _, corner = info.label.rpartition(" ")
        if corner in WHEEL_ORDER:
            assert text.label == f"{catalogue.labels[base]} {corner}", code
        else:
            assert text.label == catalogue.labels[info.label], code
        tooltip = info.tooltip_html(language=language)
        assert f"<code>{code}</code>" in tooltip
        for heading in catalogue.headings.values():
            assert f"<u>{heading}</u>" in tooltip, code
        for field in ("interpretation", "engineer_focus", "driver_focus"):
            value = getattr(text, field)
            assert value and value != getattr(english, field), code
            assert html.escape(value, quote=False) in tooltip
    engine = CHANNELS["engine_ang_vel_rads"].localized(language=language)
    wheel = CHANNELS["wheel_FL_ang_vel_rads"].localized(language=language)
    assert engine.interpretation == catalogue.explanations.columns["engine_ang_vel_rads"]
    assert wheel.interpretation != engine.interpretation


@pytest.mark.parametrize("language, travel", [("fr", "Débattement"), ("de", "Federweg")])
def test_localized_channel_overrides_and_fallbacks(language, travel):
    channel = CHANNELS["wheel_FR_susp_deflect_m"]
    assert channel.localized(language=language.upper()).label == f"{travel} FR"
    overrides = {"Susp. travel": "Travel", "Suspension": "Susp.", "How to read it": "Help"}

    def translate(key):
        return overrides.get(key, key)

    text = channel.localized(language=language, translate=translate)
    assert text.label == "Travel FR"
    assert text.group == "Susp."
    assert "<u>Help</u>" in channel.tooltip_html(language=language, translate=translate)
    assert localized_group("Custom group", language) == "Custom group"
    assert localized_group("Tyre", "unknown") == "Tyre"
    assert channel.localized(language="unknown") == channel.localized()


@pytest.mark.parametrize("language", ["en", "es", "fr", "de", "it", "pt", "ru", "zh", "tr"])
def test_tyre_event_help_matches_the_detector(language):
    for wheel in WHEEL_ORDER:
        notes = {
            event: CHANNELS[f"wheel_{wheel}_{event}"].localized(language=language).interpretation
            for event in ("lockup", "wheelspin", "sliding")
        }
        assert len(set(notes.values())) == 3
        share = f"{SATURATED_SLIP_FRACTION * 100:g}"
        # Turkish writes the percent mark first: %95.
        percent = f"%{share}" if language == "tr" else f"{share} %"
        assert all(percent in note for note in notes.values())
        kmh, ms = ("км/ч", "м/с") if language == "ru" else ("km/h", "m/s")
        assert f"{LOCK_MIN_SPEED_MS * 3.6:g} {kmh}" in notes["lockup"]
        assert f"{SLIDE_MIN_SPEED_MS:g} {ms}" in notes["sliding"]
