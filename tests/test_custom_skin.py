"""A skin composed by the user is completed from a built-in one, without Qt."""

from __future__ import annotations

import colorsys
from dataclasses import fields

import pytest

from lfs_telemetry.appearance import (
    CUSTOM_COLOURS,
    CUSTOM_SKIN,
    DEFAULT_SKIN,
    SKINS,
    contrast,
    custom_skin,
    custom_values,
    dump_custom,
    parse_custom,
)

_OWN = {"key", "fonts", "menu_text"}


def _hue(colour: str) -> float:
    red, green, blue = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(red, green, blue)[0]


def test_untouched_custom_skin_has_the_colours_and_typefaces_of_its_design():
    for (key, light), skin in SKINS.items():
        colours, fonts = custom_values(skin)
        assert set(colours) == set(CUSTOM_COLOURS)
        made = custom_skin(key, colours, fonts)
        assert made.key == CUSTOM_SKIN and made.light == light
        for field in fields(skin):
            if field.name not in _OWN:
                assert getattr(made, field.name) == getattr(skin, field.name), (key, light, field)
        assert (made.title, made.figures, made.menu_ink) == (
            skin.title,
            skin.figures,
            skin.menu_ink,
        )
        assert parse_custom(dump_custom(key, colours, fonts)) == (key, colours, fonts)


def test_a_custom_skin_starts_with_a_menu_bar_that_can_be_read():
    """Light Emerald and Neon paint a dark bar and kept a white one: white text on it."""
    for (key, light), skin in SKINS.items():
        made = custom_skin(key, *custom_values(skin))
        assert contrast(made.menu_ink, made.menu) >= 7, (key, light)


def test_light_surfaces_on_a_dark_design_take_its_light_tones_and_stay_legible():
    colours, _ = custom_values(SKINS[DEFAULT_SKIN, False])
    colours.update(bg="#f4efe6", panel="#fffaf0", ink="#2b1d0e", soft="#6b5a45", accent="#b3541e")
    skin = custom_skin(DEFAULT_SKIN, colours, ("Georgia", "Verdana", "Consolas"))
    assert skin.light and (skin.title, skin.text, skin.figures) == (
        "Georgia",
        "Verdana",
        "Consolas",
    )
    assert skin.radius == SKINS[DEFAULT_SKIN, True].radius
    for foreground, background in (
        (skin.hit, skin.active),
        (skin.good, skin.panel),
        (skin.bad, skin.panel),
        (skin.good, skin.base),
        (skin.bad, skin.strip),
        (skin.warn, skin.panel),
        (skin.blue, skin.paper),
        (skin.lap, skin.paper),
    ):
        assert contrast(foreground, background) >= 4.5, (foreground, background)
    # Lines and raised surfaces sit between the chosen panel and text.
    assert contrast(skin.line, skin.panel) < contrast(skin.ink, skin.panel)
    assert contrast(skin.strip, skin.panel) < 1.5


def test_meaningful_colours_keep_their_hue_and_only_change_lightness():
    reference = SKINS[DEFAULT_SKIN, False]
    colours, fonts = custom_values(reference)
    colours.update(panel="#32405c", bg="#28344d")  # darker text would not read here
    skin = custom_skin(DEFAULT_SKIN, colours, fonts)
    for name in ("good", "bad", "warn"):
        assert contrast(getattr(skin, name), skin.panel) >= 4.5
        assert abs(_hue(getattr(skin, name)) - _hue(getattr(reference, name))) < 0.02


def test_selected_fills_follow_the_accent_and_keep_readable_text():
    reference = SKINS[DEFAULT_SKIN, False]
    colours, fonts = custom_values(reference)
    turned = (_hue(reference.accent) + 0.5) % 1.0
    red, green, blue = colorsys.hls_to_rgb(turned, 0.7, 0.9)
    colours["accent"] = "#" + "".join(f"{round(v * 255):02x}" for v in (red, green, blue))
    skin = custom_skin(DEFAULT_SKIN, colours, fonts)
    for name in ("active", "trim"):
        moved = (_hue(getattr(skin, name)) - _hue(getattr(reference, name))) % 1.0
        assert abs(moved - 0.5) < 0.03, name
    assert contrast(skin.hit, skin.active) >= 4.5


@pytest.mark.parametrize(
    "damage",
    [
        {"version": 2},
        {"colours": None},
        {"colours": {"bg": "red"}},
        {"colours": {"bg": "#12345"}},
        {"colours": {"accent": "#12345g"}},
        {"colours": {"ink": "#fff; background:url(x)"}},
        {"fonts": {"title": 'Arial"; color: red'}},
        {"fonts": {"figures": "x" * 65}},
        {"fonts": {"title": ""}},
        {"fonts": {"text": "</style>"}},
        {"fonts": {"title": "a\nb"}},
    ],
)
def test_only_plain_colours_and_typeface_names_are_read_back(damage):
    colours, fonts = custom_values(SKINS[DEFAULT_SKIN, False])
    document = dump_custom(DEFAULT_SKIN, colours, fonts)
    for key, value in damage.items():
        document[key] = {**document[key], **value} if isinstance(value, dict) else value
    with pytest.raises(ValueError):
        parse_custom(document)


def test_a_design_from_another_version_keeps_its_colours_on_the_default_one():
    colours, fonts = custom_values(SKINS["rally", True])
    document = dump_custom("not-yet-known", {**colours, "bg": "#ABCDEF"}, fonts)
    base, read, faces = parse_custom(document)
    assert base == DEFAULT_SKIN and read["bg"] == "#abcdef" and faces == fonts
    assert parse_custom({**document, "fonts": {**document["fonts"], "text": ""}})[2][1] == ""
    for junk in (None, [], "custom", {"version": 1}):
        with pytest.raises(ValueError):
            parse_custom(junk)
