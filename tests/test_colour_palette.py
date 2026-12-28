"""The map arrow colours, measured with ``tools/colour_palette.py``.

Arrows are read at a glance and without a label. Two colours that share
a map have to stay apart, also for drivers who confuse red and green.
In a race the podium is drawn on every map, so its colours share one with
every position colour: the old bronze read as the orange of a car behind,
and the old gold as the yellow of a car ahead.
"""

from __future__ import annotations

import itertools
import json
import re

import pytest

from lfs_telemetry.app.observer_highlights import HIGHLIGHT_STYLE, PAIR_COLOURS
from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.appearance import SKINS
from lfs_telemetry.telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX
from lfs_telemetry.telemetry.map_style import MAP_RGBA, MAP_STYLE
from tests._shared import REPO, load_script

RECIPE = REPO / "tools" / "palettes" / "map_arrows.json"
# The colours the application shipped before the palette was measured.
BEFORE = {
    "lap_ahead": "#ffffc0",
    "ahead": "#e0e020",
    "own": "#20e020",
    "behind": "#ffa000",
    "lap_behind": "#d06000",
    "unknown": "#f0f0f6",
    "gold": "#ffda32",
    "silver": "#91cfff",
    "bronze": "#f38949",
    "A": "#6993ff",
    "B": "#ff51d4",
    "C": "#6de0ef",
    "D": "#d3baff",
}


@pytest.fixture(scope="module")
def tool():
    return load_script("tools/colour_palette.py")


@pytest.fixture(scope="module")
def recipe(tool):
    return tool.parse(json.loads(RECIPE.read_text(encoding="utf-8")))


def _in_use() -> dict[str, str]:
    return {**MAP_ARROW_HEX, **MAP_PODIUM_HEX, **PAIR_COLOURS}


def test_the_recipe_holds_the_colours_in_use_inside_their_ranges(tool, recipe):
    assert recipe.colours == _in_use()
    for name, box in recipe.ranges.items():
        assert tool.inside(recipe.colours[name], box), name
    # Only the white of an unranked car is not up for tuning.
    assert set(recipe.colours) - set(recipe.ranges) == {"unknown"}


def test_the_views_of_the_recipe_are_the_three_live_maps(recipe):
    driver, cards, podium = set(MAP_ARROW_HEX), set(PAIR_COLOURS), set(MAP_PODIUM_HEX)
    # The podium of a race is drawn on the driver's and the engineer's maps too.
    assert set(recipe.views["driver"]) == driver | podium
    assert set(recipe.views["engineer"]) == driver | podium | cards
    assert set(recipe.views["spectator"]) == podium | cards | {"unknown"}
    assert set(recipe.glance) == driver | podium
    assert recipe.apart == ()


def test_no_two_arrow_colours_read_alike(tool, recipe):
    totals = tool.score(recipe, _in_use())
    assert totals["views"] >= tool.NORMAL_FLOOR
    # Thirteen colours on one map leave no room for the comfortable distance.
    # The least that works holds, and the key and the standings name every car.
    assert totals["views_weak"] >= tool.WEAK_FLOOR
    assert totals["glance_weak"] >= tool.WEAK_FLOOR
    # The same measure rejects what was there before, pair by pair.
    before = tool.score(recipe, BEFORE)
    assert before["views"] < 5 and before["views_weak"] < 1
    assert tool.distance(BEFORE["silver"], BEFORE["C"]) < 7  # P2 against a card
    assert tool.distance(BEFORE["bronze"], BEFORE["behind"]) < 8  # P3 against a car behind
    assert tool.distance(BEFORE["gold"], BEFORE["ahead"]) < 5  # P1 against a car ahead
    assert tool.weak(BEFORE["own"], BEFORE["behind"]) < 3  # your car against the one behind


def test_a_lapping_car_is_not_taken_for_your_own(tool):
    # A pale green there sat 16.5 from the driver's green and read as the same colour.
    assert tool.distance(MAP_ARROW_HEX["own"], MAP_ARROW_HEX["lap_ahead"]) > 20
    assert tool.distance(MAP_ARROW_HEX["own"], MAP_ARROW_HEX["ahead"]) > 20
    # The driver's green moves a little, to stay clear of gold for those who confuse
    # red and green. The white of the other cars does not move.
    assert tool.distance(MAP_ARROW_HEX["own"], BEFORE["own"]) < 8
    assert tool.weak(MAP_ARROW_HEX["own"], MAP_PODIUM_HEX["gold"]) >= tool.WEAK_FLOOR
    assert tool.weak(BEFORE["own"], MAP_PODIUM_HEX["gold"]) < tool.WEAK_FLOOR
    assert MAP_ARROW_HEX["unknown"] == BEFORE["unknown"]


def test_every_arrow_shows_on_the_road_of_the_map(tool, recipe):
    background = [int(str(MAP_STYLE["background"])[i : i + 2], 16) for i in (1, 3, 5)]
    *wash, alpha = MAP_RGBA["tarmac"]
    road = "#" + "".join(
        f"{round(under + (over - under) * alpha / 255):02x}"
        for under, over in zip(background, wash, strict=True)
    )
    assert recipe.surface == road
    assert recipe.floor == 3.5
    for name, colour in _in_use().items():
        assert tool.contrast(colour, road) >= recipe.floor, name


def test_card_letters_stay_readable_on_their_badge_and_on_dark_panels(tool):
    found = re.search(r"--pair-ink: (#[0-9a-f]{6});", HIGHLIGHT_STYLE)
    assert found
    panels = {key: skin.panel for (key, light), skin in SKINS.items() if not light}
    assert len(panels) == 13
    for side, colour in PAIR_COLOURS.items():
        assert tool.contrast(colour, found.group(1)) >= 4.5, side
        # The letters are also written on the panels of the dark skins. Darker
        # blues and fuchsias separate better on the map and fall to 3:1 there.
        for key, panel in panels.items():
            now, before = tool.contrast(colour, panel), tool.contrast(BEFORE[side], panel)
            assert now >= 4.5 or now >= 0.9 * before, (side, key)


def test_the_theoretical_line_of_the_overlay_map_reads_apart_from_every_arrow(tool):
    """A line among arrows: no arrow may be taken for a piece of it, by anyone."""
    from lfs_telemetry.studio.theme import OVERLAY_GUIDE, OVERLAY_LINE

    line, road = OVERLAY_GUIDE.name(), OVERLAY_LINE.name()
    arrows = {**MAP_ARROW_HEX, **MAP_PODIUM_HEX}
    assert min(tool.distance(line, colour) for colour in arrows.values()) >= tool.NORMAL_FLOOR
    assert min(tool.weak(line, colour) for colour in arrows.values()) >= tool.WEAK_TARGET
    assert tool.contrast(line, road) >= 3.5
    # White, the line of the Analysis map, is the arrow of a car of unknown gap here.
    assert tool.distance("#ffffff", MAP_ARROW_HEX["unknown"]) < 5


def test_the_page_takes_the_podium_from_the_shared_table():
    assert f"...{json.dumps(MAP_PODIUM_HEX)}}};" in PAGE
    assert not re.search(r'(gold|silver|bronze):\s*"#', PAGE)
    assert "__MAP_PODIUM_HEX__" not in PAGE


def test_known_distances(tool):
    assert tool.distance("#000000", "#ffffff") == pytest.approx(100.0, abs=0.01)
    assert tool.distance("#3366cc", "#3366cc") == 0.0
    assert tool.contrast("#000000", "#ffffff") == pytest.approx(21.0)
    # Red and green of the same lightness: far apart, yet one colour to a deuteranope.
    assert tool.distance("#c8553d", "#5a8f3c") > 20
    assert tool.weak("#c8553d", "#5a8f3c") < tool.WEAK_FLOOR
    lightness, chroma, hue = tool.lch("#20e020")
    assert tool.from_lch(lightness, chroma, hue) == "#20e020"
    assert tool.from_lch(0.9, 0.4, 30.0) is None  # no screen shows it
    # A hue range may pass 360: this one runs from 350 round to 40.
    box = ((0.7, 0.9), (0.05, 0.2), (350.0, 400.0))
    assert tool.inside(tool.from_lch(0.75, 0.10, 20.0), box)
    assert tool.inside(tool.from_lch(0.75, 0.10, 355.0), box)
    assert not tool.inside(tool.from_lch(0.75, 0.10, 60.0), box)
    assert not tool.inside(tool.from_lch(0.75, 0.10, 345.0), box)


def test_tuning_moves_a_colour_away_from_its_neighbours(tool):
    spec = tool.parse(
        {
            "surface": "#101418",
            "colours": {
                "grass": "#20e020",
                "sand": "#e0e020",
                "mark": {"colour": "#80e020", "range": [[0.6, 0.9], [0.1, 0.25], [0, 360]]},
            },
            "views": {"map": ["grass", "sand", "mark"]},
            "glance": ["grass", "sand", "mark"],
        }
    )
    start = tool.score(spec, spec.colours)
    tuned = tool.tune(spec, seed=5, rounds=400, restarts=2)
    assert tuned == tool.tune(spec, seed=5, rounds=400, restarts=2)
    assert tuned["grass"] == "#20e020" and tuned["sand"] == "#e0e020"
    assert tool.inside(tuned["mark"], spec.ranges["mark"])
    assert tool.contrast(tuned["mark"], spec.surface) >= spec.floor
    result = tool.score(spec, tuned)
    # Sand and grass cannot move, so the view keeps their distance and the mark leaves both.
    assert start["views"] < 9 and result["views"] == pytest.approx(
        tool.distance("#20e020", "#e0e020")
    )
    assert min(tool.distance(tuned["mark"], tuned[n]) for n in ("grass", "sand")) > 30


def test_the_tool_reports_on_the_palette_of_the_map(tool, capsys):
    assert tool.main([str(RECIPE)]) == 0
    out = capsys.readouterr()
    assert out.err == ""
    assert "Closest pair in a view: 15.8" in out.out
    assert "kept apart across views" not in out.out  # the podium shares every map
    assert "colour-blind readers: 6.0" in out.out
    for name, colour in _in_use().items():
        assert re.search(rf"^  {name} +{colour} ", out.out, flags=re.MULTILINE), name


def test_the_tool_tunes_a_file_and_prints_the_colours(tool, tmp_path, capsys):
    palette = tmp_path / "pair.json"
    palette.write_text(
        json.dumps(
            {
                "surface": "#000000",
                "colours": {
                    "one": "#ffffff",
                    "other": {"range": [[0.5, 0.9], [0.0, 0.2], [0, 360]]},
                },
                "views": {"all": ["one", "other"]},
            }
        ),
        encoding="utf-8",
    )
    assert tool.main([str(palette)]) == 1
    assert "pass --tune to choose these colours: other" in capsys.readouterr().err
    assert tool.main([str(palette), "--tune", "--rounds", "200"]) == 0
    out = capsys.readouterr().out
    tuned = json.loads(out[out.index("Tuned colours:") + len("Tuned colours:") :])
    assert set(tuned) == {"other"} and re.fullmatch(r"#[0-9a-f]{6}", tuned["other"])


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("{", "cannot use"),
        ('{"views": {}}', "needs a 'colours' table"),
        ('{"colours": {"a": "#12345"}, "views": {"v": ["a"]}}', "must be a colour such as"),
        ('{"colours": {"a": "#123456"}}', "at least one list under 'views'"),
        ('{"colours": {"a": "#123456"}, "views": {"v": ["b"]}}', "must list colours of the file"),
        ('{"colours": {"a": {"colour": "#123456"}}, "views": {"v": ["a"]}}', "needs a 'range'"),
        (
            '{"colours": {"a": {"range": [[0.9, 0.1], [0, 0.1], [0, 9]]}}, "views": {"v": ["a"]}}',
            "starts above its end",
        ),
        ('{"colours": {"a": {"range": [1, 2]}}, "views": {"v": ["a"]}}', "three pairs of numbers"),
        (
            '{"colours": {"a": "#123456"}, "views": {"v": ["a"]}, "apart": [["a"]]}',
            "must be a pair",
        ),
    ],
)
def test_a_palette_file_that_cannot_be_used_is_reported(tool, tmp_path, capsys, content, message):
    palette = tmp_path / "broken.json"
    palette.write_text(content, encoding="utf-8")
    assert tool.main([str(palette)]) == 1
    captured = capsys.readouterr()
    assert captured.out == "" and message in captured.err


def test_a_missing_palette_file_is_reported(tool, tmp_path, capsys):
    assert tool.main([str(tmp_path / "nowhere.json")]) == 1
    assert "error: cannot use" in capsys.readouterr().err


def test_a_lit_tyre_is_not_taken_for_a_full_or_an_empty_one(tool):
    """The whole tyre takes the colour of its sign, beside three others that show a level."""
    from lfs_telemetry.studio import theme
    from lfs_telemetry.studio.widgets.live_modules import tyre_risk

    recipe = tool.parse(json.loads((RECIPE.parent / "grip_layer.json").read_text(encoding="utf-8")))
    levels = {"good": "GOOD", "near": "CAUTION", "past": "PAST", "far": "BAD", "absent": "ABSENT"}
    in_use = {name: getattr(theme, f"OVERLAY_{key}").name() for name, key in levels.items()}
    in_use |= {
        name: colour.name()
        for name, colour in zip(tyre_risk.LIGHTS, tyre_risk.LIGHT_COLORS, strict=True)
    }
    assert recipe.colours == in_use
    assert recipe.surface == theme.OVERLAY_INK.name()
    for name, box in recipe.ranges.items():
        assert tool.inside(recipe.colours[name], box), name
    signs = [in_use[name] for name in tyre_risk.LIGHTS]
    assert min(tool.contrast(sign, recipe.surface) for sign in signs) >= recipe.floor
    totals = tool.score(recipe, in_use)
    assert round(totals["views"], 1) >= tool.NORMAL_FLOOR
    assert totals["views_weak"] >= tool.WEAK_FLOOR
    # Turquoise, the slide when it was a small lamp, passed for a tyre full of grip.
    assert tool.distance("#00edda", in_use["good"]) < 10
    # The red of a lock-up is a dark one. An empty tyre has its outline in the bright red.
    assert tool.distance(in_use["lock"], in_use["far"]) > 20


def test_no_two_pilot_lamps_are_taken_for_each_other(tool):
    """The orange of the pit limiter beside the yellow flag, and of the last shift lights."""
    from lfs_telemetry.studio import theme

    recipe = tool.parse(json.loads((RECIPE.parent / "lamps.json").read_text(encoding="utf-8")))
    in_use = dict(zip(("green", "red", "blue"), theme.SHIFT_LIGHTS, strict=True))
    in_use |= {
        "orange": theme.LAMP_ORANGE,
        "blue_flag": theme.OVERLAY_BLUE_FLAG,
        "yellow_flag": theme.OVERLAY_CAUTION,
    }
    assert recipe.colours == {name: colour.name() for name, colour in in_use.items()}
    assert recipe.surface == theme.OVERLAY_INK.name()
    assert set(recipe.views["signals"]) == {"blue_flag", "yellow_flag", "orange"}
    assert set(recipe.views["shift_lights"]) == {"green", "red", "blue", "orange"}
    for name, box in recipe.ranges.items():
        assert tool.inside(recipe.colours[name], box), name
    assert min(tool.contrast(lamp, recipe.surface) for lamp in recipe.colours.values()) >= (
        recipe.floor
    )
    totals = tool.score(recipe, recipe.colours)
    assert round(totals["views"], 1) >= tool.NORMAL_FLOOR
    assert round(totals["views_weak"], 1) >= tool.WEAK_TARGET


def test_the_three_pedals_are_told_apart(tool):
    """Side by side in the overlay and in Observer, each one full up to where it is pressed."""
    from lfs_telemetry.studio import theme

    recipe = tool.parse(json.loads((RECIPE.parent / "pedals.json").read_text(encoding="utf-8")))
    assert recipe.colours == {name: colour.name() for name, colour in theme.PEDAL_COLORS.items()}
    assert recipe.surface == theme.OVERLAY_INSET.name()
    assert set(recipe.views["pedals"]) == set(theme.PEDAL_COLORS)
    totals = tool.score(recipe, recipe.colours)
    assert totals["views"] >= tool.NORMAL_FLOOR and totals["views_weak"] >= tool.WEAK_TARGET
    assert totals["contrast"] >= recipe.floor


def test_the_mean_of_the_tyres_reads_apart_from_each_of_them(tool):
    """The picture of the grip: the mean is the line to look at, over the four tyres."""
    from lfs_telemetry.telemetry.constants import WHEEL_DARK_COLORS
    from lfs_telemetry.telemetry.tyre_trend import MEAN, MEAN_COLOUR, TREND_COLOURS

    recipe = tool.parse(json.loads((RECIPE.parent / "tyre_trend.json").read_text(encoding="utf-8")))
    in_use = {name if name != MEAN else "mean": colour for name, colour in TREND_COLOURS.items()}
    assert recipe.colours == in_use and in_use["mean"] == MEAN_COLOUR
    tyres = [name for name in in_use if name != "mean"]
    assert tyres == list(WHEEL_DARK_COLORS)
    for name, box in recipe.ranges.items():
        assert tool.inside(recipe.colours[name], box), name
    # A view is the mean beside one tyre: the pair nobody must take for each other.
    assert sorted(recipe.pairs()) == sorted(tuple(sorted((tyre, "mean"))) for tyre in tyres)
    totals = tool.score(recipe, in_use)
    assert round(totals["views"], 1) >= 25.0 > tool.NORMAL_FLOOR
    assert round(totals["views_weak"], 1) >= 20.0 > tool.WEAK_TARGET
    assert totals["contrast"] >= recipe.floor
    # With every colour, the four tyres read apart from each other too.
    assert sorted(map(sorted, recipe.apart)) == sorted(
        sorted(pair) for pair in itertools.combinations(tyres, 2)
    )
    assert round(totals["apart"], 1) >= tool.NORMAL_FLOOR
    for tyre in tyres:
        # A tyre has the hue of its wheel in the charts of Studio, four fifths of its
        # lightness and as much of its colour as fits: it is darker, not greyer.
        own, studio = tool.lch(in_use[tyre]), tool.lch(WHEEL_DARK_COLORS[tyre])
        assert own[0] == pytest.approx(0.8 * studio[0], abs=0.004), tyre
        assert abs(own[2] - studio[2]) < 1.0, tyre
        assert 0.93 * studio[1] <= own[1] <= studio[1] + 0.002, tyre
        assert tool.luminance(in_use[tyre]) < 0.5 * tool.luminance(MEAN_COLOUR), tyre
    # Mixed with the dark ground instead, the orange and the red came too close.
    mixed = {"FR": "#bc7733", "RR": "#bc4753"}
    assert tool.distance(mixed["FR"], mixed["RR"]) < tool.NORMAL_FLOOR
    # Those who confuse red and green take two of the tyres for each other, as in Studio,
    # where the colours come from: each tyre is named beside the picture, with its figure.
    between = list(itertools.combinations((in_use[tyre] for tyre in tyres), 2))
    assert min(tool.weak(one, other) for one, other in between) < tool.WEAK_FLOOR
    assert tool.weak(WHEEL_DARK_COLORS["FR"], WHEEL_DARK_COLORS["RL"]) < tool.WEAK_FLOOR


def test_observer_lights_the_same_colours_as_the_overlay():
    from lfs_telemetry.studio.widgets.live_modules import tyre_risk

    for sign, colour in zip(tyre_risk.LIGHTS, tyre_risk.LIGHT_COLORS, strict=True):
        assert f".lamp .{sign} {{ stop-color: {colour.name()}; }}" in PAGE
