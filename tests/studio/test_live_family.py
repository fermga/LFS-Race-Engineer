"""The overlay modules are one family.

They were written at different times and each had its own look: its own
sizes of type, its own greys, its own reds. The driver reads them at
150 km/h in a quarter of a second, so what a size, a colour or a dash
means has to be the same in all of them. What is pinned here:

* every colour comes from ``theme.py``, where each has one meaning;
* one typeface, with a stopwatch for times and a few counts, and one scale: a module
  is the same picture at any size, and none can be dragged so small that it cannot be read;
* the opacity the user sets fades the card and not the numbers;
* a module that has never been on screen gets a place of its own;
* the bars say with their fill what their number says.

The values themselves (digits, units) are in ``test_live_values.py``.
"""

from __future__ import annotations

import itertools
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QFontInfo, QFontMetricsF, QImage

from lfs_telemetry.appearance import RACE_CLOCK, RACE_DISPLAY
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets import _format as fmt
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import _base, _layout
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from tests.studio._live_fixtures import dispose, real_snapshot, show

MODULE_IDS = [mid for mid, _label, _factory in _MODULES]
SOURCES = Path(_base.__file__).parent


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def source(qapp):
    return LiveDataSource()


def _make(module_id: str, source: LiveDataSource):
    factory = next(f for mid, _label, f in _MODULES if mid == module_id)
    return factory(source, 0.85)


def _on_screen(win) -> QImage:
    img = QImage(win.width(), win.height(), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    win.render(img)
    return img


def _in_pit_lane(**changes) -> dict:
    snap = real_snapshot(**changes)
    next(row for row in snap["standings"] if row["view"])["in_pit"] = True
    return snap


# ---------------------------------------------------------------------------
# Colour
# ---------------------------------------------------------------------------


def test_no_module_has_a_colour_of_its_own():
    """Every colour is a named one of ``theme.py``: a literal is a second meaning."""
    literal = re.compile(r"QColor\(\s*\d|QColor\(\s*[\"']#|Qt\.GlobalColor\.")
    found = [
        f"{path.name}:{number}: {line.strip()}"
        for path in sorted(SOURCES.glob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if literal.search(line)
    ]
    assert not found, "colour literals in the overlay modules:\n" + "\n".join(found)


def test_levels_are_the_colours_of_the_theme():
    assert _base.level_color(None) == theme.OVERLAY_TEXT
    assert _base.level_color(fmt.LEVEL_OK) == theme.OVERLAY_TEXT
    assert _base.level_color(fmt.LEVEL_LOW) == theme.OVERLAY_CAUTION
    assert _base.level_color(fmt.LEVEL_CRITICAL) == theme.OVERLAY_BAD
    # The radar warns with the same yellow and red.
    assert theme.PROXIMITY_YELLOW == theme.OVERLAY_CAUTION
    assert theme.PROXIMITY_RED == theme.OVERLAY_BAD
    # Four levels and the flag: five different colours.
    levels = (
        theme.OVERLAY_GOOD,
        theme.OVERLAY_CAUTION,
        theme.OVERLAY_PAST,
        theme.OVERLAY_BAD,
        theme.OVERLAY_BLUE_FLAG,
    )
    assert len({c.rgb() for c in levels}) == len(levels)


def test_the_race_panel_uses_the_colours_of_the_overlay():
    from lfs_telemetry.studio.widgets import race_dashboard_dock as dock

    assert QColor(dock._GOOD) == theme.OVERLAY_GOOD
    assert QColor(dock._WARN) == theme.OVERLAY_CAUTION
    assert QColor(dock._BAD) == theme.OVERLAY_BAD
    # Fuel: yellow when low, red when critical, and no colour while it is
    # fine, as in the fuel windows (the panel used to show it in green).
    assert dock._level_colour(fmt.LEVEL_OK) == dock._level_colour(None) == dock._NEUTRAL
    assert dock._level_colour(fmt.LEVEL_LOW) == dock._WARN
    assert dock._level_colour(fmt.LEVEL_CRITICAL) == dock._BAD


# ---------------------------------------------------------------------------
# Type, scale and sizes
# ---------------------------------------------------------------------------


def test_modules_use_the_shared_fonts():
    """Keep family names in the shared helpers."""
    family = re.compile(r"QFont\(\s*[\"']")
    found = [
        f"{path.name}:{number}: {line.strip()}"
        for path in sorted(SOURCES.glob("*.py"))
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if family.search(line)
    ]
    assert not found, "fonts named in individual modules:\n" + "\n".join(found)


@pytest.mark.parametrize("clock", [False, True])
def test_the_letters_are_ours_and_their_digits_share_one_width(qapp, source, clock):
    win = _make("speed", source)
    try:
        font = win._font(_base.VALUE_PT, clock=clock)
        assert QFontInfo(font).family() == (RACE_CLOCK if clock else RACE_DISPLAY)
        metrics = QFontMetricsF(font)
        assert len({metrics.horizontalAdvance(digit) for digit in "0123456789"}) == 1
    finally:
        win.deleteLater()


def test_a_long_text_is_narrowed_and_keeps_its_height(qapp, source):
    win = _make("speed", source)
    try:
        font = win._font(_base.VALUE_PT)
        metrics = QFontMetricsF(font)
        wide = metrics.horizontalAdvance("88:88")
        assert _base.fit_width(font, "88:88", wide) == font
        fitted = _base.fit_width(font, "88:88", wide * 0.7)
        assert fitted.pointSizeF() == font.pointSizeF()
        assert QFontMetricsF(fitted).horizontalAdvance("88:88") <= wide * 0.72
        assert QFontMetricsF(fitted).capHeight() == metrics.capHeight()
    finally:
        win.deleteLater()


def test_without_its_files_the_overlay_writes_with_the_font_of_studio(
    qapp, source, tmp_path, monkeypatch
):
    from lfs_telemetry.studio.widgets import _type

    win = _make("speed", source)
    monkeypatch.setattr(_type, "data_dir", lambda: tmp_path)
    _type.installed_family.cache_clear()
    try:
        families = win._font(_base.VALUE_PT, clock=True).families()
        assert set(families) == {_type.FONT_FAMILY}
    finally:
        _type.installed_family.cache_clear()
        win.deleteLater()


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_every_text_is_in_the_race_letters_or_in_the_clock(qapp, source, monkeypatch, scale):
    # Metres, percentages and the rest of the figures are in the race letters.
    stopwatch = {
        "session_info": {"0:23.298", "1:46.582"},
        "gap_ahead": {"6.5"},
        "fuel_laps": {"38.3", "+0.9"},
        "rpm_dial": {"4100"},
        "speed_dial": {"148"},
    }
    drawn = set()
    draw = _base._LiveModuleWindow._draw_text

    def observe(self, p, rect, flags, text, font, colour):
        drawn.add((text, font.family()))
        draw(self, p, rect, flags, text, font, colour)

    monkeypatch.setattr(_base._LiveModuleWindow, "_draw_text", observe)
    source.feed(
        real_snapshot(
            view_speed_kmh=148.0, view_speed_ms=148 / 3.6, view_gear=5, fuel_margin_laps=0.9
        )
    )
    for module_id in MODULE_IDS:
        win = _make(module_id, source)
        try:
            win.resize(round(win.width() * scale), round(win.height() * scale))
            for render in (_on_screen, lambda widget: widget.render_to_image()):
                drawn.clear()
                assert not render(win).isNull()
                clocks = {text for text, family in drawn if family == RACE_CLOCK}
                assert clocks == stopwatch.get(module_id, set()), module_id
                assert {family for _text, family in drawn} <= {RACE_DISPLAY, RACE_CLOCK}
        finally:
            win.deleteLater()


@pytest.mark.parametrize("module_id", MODULE_IDS)
def test_a_module_is_the_same_picture_at_any_size(qapp, source, module_id):
    win = _make(module_id, source)
    try:
        width, height = win.width(), win.height()
        assert win._unit() == pytest.approx(1.0), "the default size is the size of the design"
        win.resize(width * 2, height * 2)
        assert win._unit() == pytest.approx(2.0)
        assert win._font(_base.CAPTION_PT).pointSizeF() == pytest.approx(2 * _base.CAPTION_PT)
        # Stretched one way only it keeps its proportions.
        win.resize(width * 3, height)
        assert win._unit() == pytest.approx(1.0)
        assert not _on_screen(win).isNull()
    finally:
        win.deleteLater()


@pytest.mark.parametrize("module_id", MODULE_IDS)
def test_no_module_can_be_made_too_small_to_read(qapp, source, module_id):
    """Every module could be dragged down to 60 x 40, where all of them were clipped."""
    win = _make(module_id, source)
    try:
        width, height = win.width(), win.height()
        win.resize(10, 10)
        assert (win.width(), win.height()) == (win.minimumWidth(), win.minimumHeight())
        assert win.width() >= 60 and win.height() >= 50
        assert win.width() < width and win.height() < height
        assert win._unit() >= 0.55, "what is drawn is never under half its designed size"
        source.feed(real_snapshot())
        assert not win.render_to_image().isNull()
    finally:
        win.deleteLater()


def test_value_windows_share_one_height():
    """Side by side they line up: one height for every window with one value or a bar."""
    heights = {
        cls.__name__: cls(LiveDataSource()).height()
        for cls in (
            lm.SpeedWindow,
            lm.FuelPctWindow,
            lm.FuelLapsRemainingWindow,
            lm.GapAheadWindow,
            lm.GapBehindWindow,
            lm.DeltaBarWindow,
            lm.SpeedDeltaBarWindow,
            lm.RpmWindow,
            lm.FlagsWindow,
        )
    }
    assert set(heights.values()) == {84}, heights


# ---------------------------------------------------------------------------
# Opacity: the card fades, the numbers do not
# ---------------------------------------------------------------------------


def test_opacity_fades_the_card_and_not_what_is_drawn_on_it(qapp, source):
    """At 20 % the whole window was at 20 %, the lamp (or the number) with it."""
    win = show(lm.FlagsWindow(source))
    try:
        snap = real_snapshot()
        snap["traffic"]["blue_flag"] = True
        source.feed(snap)
        card = (win.width() // 2, 3)  # the backing between the two lamps
        lamp = (win.width() // 4, win.height() * 2 // 3)  # solid blue, under the shine

        win.set_opacity_pct(100)
        solid = _on_screen(win)
        assert solid.pixelColor(*card).alpha() > 240
        assert solid.pixelColor(*lamp).rgb() == theme.OVERLAY_BLUE_FLAG.rgb()

        win.set_opacity_pct(20)
        faded = _on_screen(win)
        assert win.windowOpacity() == 1.0, "the window itself is never faded"
        assert win.current_opacity_pct() == 20
        assert 30 < faded.pixelColor(*card).alpha() < 70
        assert faded.pixelColor(*lamp).alpha() == 255, "the lamp is as solid as before"
        assert faded.pixelColor(*lamp).rgb() == theme.OVERLAY_BLUE_FLAG.rgb()
        assert win._edged(), "and the texts get a dark edge"
        win.set_opacity_pct(0)
        clear = _on_screen(win)
        assert clear.pixelColor(*card).alpha() == 0
        assert clear.pixelColor(card[0], 0).alpha() == 0, "no frame around a transparent card"
        assert clear.pixelColor(*lamp) == solid.pixelColor(*lamp)
        assert win._edged()
        win.set_opacity_pct(85)
        assert not win._edged()
    finally:
        dispose(win)


@pytest.mark.parametrize(("module_id", "pct"), [("gear", 0), ("speed_dial", 85)])
def test_the_resize_corner_can_be_grabbed_where_there_is_no_card(source, module_id, pct):
    """Windows gives the clicks on a clear pixel to the game."""
    win = show(_make(module_id, source))
    try:
        source.feed(real_snapshot())
        win.set_opacity_pct(pct)
        size = _base.RESIZE_GRIP_PX
        inner = (win.width() - size, win.height() - size)  # clear of the three strokes
        assert _on_screen(win).pixelColor(*inner).alpha() > 0
        assert _on_screen(win).pixelColor(inner[0] - 1, inner[1] - 1).alpha() == 0
        win.set_locked(True)
        assert _on_screen(win).pixelColor(*inner).alpha() == 0
    finally:
        dispose(win)


@pytest.mark.parametrize("pct", [0, 1, 30])
def test_opacity_is_remembered_and_does_not_reach_vr(qapp, source, pct):
    win = show(lm.GearWindow(source))
    try:
        source.feed(real_snapshot())
        before = win.render_to_image()
        revision = win.content_revision
        win.set_opacity_pct(pct)
        assert win.content_revision > revision, "the picture on screen changed"
        assert win.render_to_image() == before, "the picture for VR did not"
    finally:
        dispose(win)
    again = lm.GearWindow(LiveDataSource())
    try:
        assert again.current_opacity_pct() == pct
    finally:
        again.deleteLater()


# ---------------------------------------------------------------------------
# First place on the screen
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def default_sizes(qapp):
    sizes = {}
    for mid in MODULE_IDS:
        win = _make(mid, LiveDataSource())
        sizes[mid] = (win.width(), win.height())
        win.deleteLater()
    return sizes


@pytest.mark.parametrize(
    "screen",
    [
        QRect(0, 0, 1600, 900),
        QRect(0, 0, 1920, 1032),  # 1080p less the task bar
        QRect(0, 0, 1920, 1080),
        QRect(0, 0, 2560, 1440),
        QRect(0, 0, 3440, 1440),
        QRect(1920, 0, 3840, 2160),  # a second screen to the right
    ],
)
def test_first_layout_piles_nothing_up(default_sizes, screen):
    """Fifteen modules ticked for the first time were fifteen windows in one corner."""
    places = {mid: _layout.first_geometry(mid, size, screen) for mid, size in default_sizes.items()}
    for mid, place in places.items():
        assert screen.contains(place), f"{mid} is not inside the screen: {place}"
    for (a, place_a), (b, place_b) in itertools.combinations(places.items(), 2):
        assert not place_a.intersects(place_b), f"{a} and {b} overlap on {screen}"
    # The road ahead and the mirror stay free: nothing in the middle of the
    # screen, from under the mirror down to where the dashboard begins.
    middle = QRect(
        screen.left() + screen.width() // 3,
        screen.top() + round(screen.height() * 0.3),
        screen.width() // 3,
        round(screen.height() * 0.3),
    )
    mirror = QRect(0, 0, screen.width() // 4, 130)
    mirror.moveCenter(screen.center())
    mirror.moveTop(screen.top())
    for mid, place in places.items():
        assert not place.intersects(middle), f"{mid} covers the middle of the screen"
        assert not place.intersects(mirror), f"{mid} covers the mirror"


@pytest.mark.parametrize("screen", [QRect(0, 0, 1280, 720), QRect(0, 0, 1366, 768)])
def test_first_layout_stays_inside_a_small_screen(default_sizes, screen):
    places = [_layout.first_geometry(mid, size, screen) for mid, size in default_sizes.items()]
    assert all(screen.contains(place) for place in places)
    assert len({(place.x(), place.y()) for place in places}) == len(places), "no two on one spot"


@pytest.mark.parametrize(
    "screen",
    [
        QRect(0, 0, 1280, 680),  # 720p less the task bar
        QRect(-1366, 0, 1366, 768),
        QRect(0, 0, 1536, 824),
        QRect(0, 0, 1600, 900),
        QRect(0, 0, 1920, 1032),
    ],
)
def test_track_map_keeps_clear_of_the_road_and_growing_standings(default_sizes, screen):
    places = {mid: _layout.first_geometry(mid, size, screen) for mid, size in default_sizes.items()}
    track_map = places.pop("track_map")
    assert screen.contains(track_map)
    third = screen.width() // 3
    assert track_map.right() < screen.left() + third or track_map.left() > screen.right() - third
    places["session_info"].setHeight(720)
    for mid, place in places.items():
        assert not track_map.intersects(place), mid


@pytest.mark.parametrize("width", [1280, 1366, 1536])
def test_new_map_avoids_restored_070_timing_layers(default_sizes, width):
    screen = QRect(-width, 0, width, 720)
    initial = _layout.first_geometry("track_map", default_sizes["track_map"], screen)
    # The original timing layers were side by side even below 1600 logical pixels.
    gaps = [QRect(-width + x, 140, 190, 84) for x in (24, 226)]
    assert initial.contains(gaps[0])
    traffic = _layout.first_geometry("track_traffic", default_sizes["track_traffic"], screen)
    taken = [*gaps, QRect(-width + 24, 236, 400, 460), traffic]
    slot = _layout.clear_map_slot(screen, initial, 146, taken)
    assert screen.contains(slot) and slot.width() >= 146
    assert slot.left() > screen.right() - width // 3
    assert slot.height() == round(slot.width() * 228 / 244)
    assert all(not slot.intersects(other) for other in taken)
    assert _layout.clear_map_slot(screen, initial, 146, [traffic]) == initial


@pytest.mark.parametrize("height", [680, 720, 768, 900])
def test_seven_traffic_rows_leave_room_for_the_radar(default_sizes, height):
    screen = QRect(0, 0, 1280, height)
    column = [
        _layout.first_geometry(mid, default_sizes[mid], screen)
        for mid in ("flags", "pit_limiter", "track_traffic", "radar")
    ]
    for upper, lower in itertools.pairwise(column):
        assert lower.top() - upper.bottom() - 1 >= _layout.GAP


@pytest.mark.parametrize("module_id", ["speed", "track_map"])
def test_a_new_module_takes_its_place_and_a_moved_one_keeps_its_own(qapp, source, module_id):
    screen = qapp.primaryScreen().availableGeometry()
    panel = show(_make(module_id, source))
    gear = show(lm.GearWindow(source))
    try:
        for win in (panel, gear):
            first = _layout.first_geometry(win.MODULE_ID, (win.width(), win.height()), screen)
            assert (win.x(), win.y()) == (first.x(), first.y())
        assert panel.pos() != gear.pos()
        panel.move(33, 44)
    finally:
        dispose(panel, gear)
    assert settings().value(f"overlay/{module_id}/geometry") is not None
    again = _make(module_id, LiveDataSource())
    try:
        assert (again.x(), again.y()) == (33, 44), "where the user left it, not the first place"
    finally:
        again.deleteLater()


@pytest.mark.parametrize("full_grid", [False, True])
def test_the_default_sizes_still_fit_the_places_of_the_vr_mirror(default_sizes, full_grid):
    """In the headset each module has a place and a width; its height follows
    from the shape of its window. No two panels may overlap with the shapes
    the modules have now, including a full-height session table."""
    from lfs_telemetry.studio.vr.vr_mirror import _DEFAULT_POSES

    assert set(_DEFAULT_POSES) == set(default_sizes)
    panels = {}
    for mid, pose in _DEFAULT_POSES.items():
        width, height = default_sizes[mid]
        if full_grid and mid == "session_info":
            height = lm.SessionInfoWindow._DETAILED_MAX_H
        half_w = pose.width_m / 2.0
        half_h = pose.width_m * height / width / 2.0
        panels[mid] = (pose.x - half_w, pose.y - half_h, pose.x + half_w, pose.y + half_h)
    for (a, (ax0, ay0, ax1, ay1)), (b, (bx0, by0, bx1, by1)) in itertools.combinations(
        panels.items(), 2
    ):
        apart = max(ax0, bx0) >= min(ax1, bx1) or max(ay0, by0) >= min(ay1, by1)
        assert apart, f"{a} and {b} overlap in the headset"
    # A full field can grow the session list in either vertical direction.
    assert panels["track_map"][0] > panels["session_info"][2]


# ---------------------------------------------------------------------------
# Bars and dials say one thing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ms", "text", "gain", "side", "over"),
    [
        (-360, "\u22120.360", True, -1, False),  # ahead: green, to the left
        (1200, "+1.200", False, 1, False),
        (3400, "+3.400", False, 1, True),  # beyond the 2 s of the bar: an arrowhead
        (-20, "\u22120.020", True, -1, False),
        (0, "+0.000", None, 0, False),
    ],
)
def test_delta_bar_and_its_number_agree(source, ms, text, gain, side, over):
    win = show(lm.DeltaBarWindow(source))
    try:
        source.feed(real_snapshot(delta_vs_best_ms=ms))
        readout, is_gain, frac, is_over = win._build_view()
        assert (readout, is_gain, is_over) == (text, gain, over)
        assert (frac > 0) - (frac < 0) == side
        assert abs(frac) <= 1.0
        assert win._scale_end() == "2"
        win.set_full_scale_ms(1500)
        assert win._scale_end() == "1.5", "the ends of the bar are written on it"
    finally:
        dispose(win)


def test_speed_delta_is_in_whole_km_h(source):
    win = show(lm.SpeedDeltaBarWindow(source))
    try:
        source.feed(real_snapshot(speed_delta_kmh_vs_best=3.2))
        assert win._build_view() == ("+3", True, 0.16, False)
        source.feed(real_snapshot(speed_delta_kmh_vs_best=None))
        assert win._build_view() == (fmt.NO_VALUE, None, 0.0, False)
    finally:
        dispose(win)


def test_rpm_bar_is_coloured_by_place_not_by_how_full_it_is(source):
    """At idle the short bar ended in red: one gradient was stretched over the fill."""
    win = show(lm.RpmWindow(source))
    try:
        source.feed(real_snapshot(view_rpm=900.0))
        assert win._build_view() == ("900", 900 / 8000, "8000")
        bar = win._bar_rect()
        img = _on_screen(win)
        y = round(bar.center().y())
        tip = img.pixelColor(round(bar.left() + bar.width() * 900 / 8000) - 3, y)
        assert (tip.red(), tip.green(), tip.blue()) == (
            theme.OVERLAY_GOOD.red(),
            theme.OVERLAY_GOOD.green(),
            theme.OVERLAY_GOOD.blue(),
        ), "the tip of a bar at idle is green"

        source.feed(real_snapshot(view_rpm=7950.0))
        img = _on_screen(win)
        near_the_end = img.pixelColor(round(bar.right()) - 5, y)
        assert near_the_end.red() > 200 and near_the_end.green() < 120, "red at the red line"
        low = img.pixelColor(round(bar.left()) + 10, y)
        assert low.green() > low.red(), "and still green where it starts"
    finally:
        dispose(win)


@pytest.mark.parametrize("scale", [0.6, 1, 2])
def test_shift_light_uses_the_same_thresholds_as_the_bar(source, scale):
    win = show(lm.RpmWindow(source))
    try:
        win.resize(round(260 * scale), round(84 * scale))
        for rpm, colour in (
            (6719, None),
            (6720, theme.OVERLAY_CAUTION),
            (7599, theme.OVERLAY_CAUTION),
            (7600, theme.OVERLAY_BAD),
        ):
            source.feed(real_snapshot(view_rpm=rpm))
            pixel = _on_screen(win).pixelColor(round(220 * scale), round(19 * scale))
            if colour is not None:
                assert pixel == colour
            else:
                assert pixel not in (theme.OVERLAY_CAUTION, theme.OVERLAY_BAD)
    finally:
        dispose(win)


def test_pit_limiter_says_nothing_of_the_speed_out_on_the_track(source):
    """It showed "+102.6" in red down every straight."""
    win = show(lm.PitLimiterWindow(source))
    try:
        source.feed(real_snapshot(view_speed_kmh=182.6))
        assert win._build_view() == (False, 0, "80", "", fmt.NO_VALUE, None)

        # In the pit lane, limiter off: the speed against the limit, and its warning.
        source.feed(_in_pit_lane(view_speed_kmh=86.3))
        active, _phase, limit, speed, delta, level = win._build_view()
        assert (active, limit, speed, delta, level) == (False, "80", "86 / 80", "+6.3", 1)

        # Limiter on (wherever the game says the car is): the same, and the band.
        source.feed(real_snapshot(view_speed_kmh=79.6, view_pit_limiter=True))
        active, _phase, limit, speed, delta, level = win._build_view()
        assert (active, speed, delta, level) == (True, "80 / 80", "\u22120.4", 0)
        source.feed(real_snapshot(view_speed_kmh=60.0, view_pit_limiter=True))
        assert win._build_view()[4:] == ("\u221220.0", -1)
    finally:
        dispose(win)


def test_session_rows_have_a_text_per_column(qapp):
    from lfs_telemetry.studio.widgets.live_modules.session import build_session_view

    snap = real_snapshot()
    snap["standings"][1].update(pit_stops=2)
    snap["standings"][2].update(in_pit=True, pit_stops=1)
    snap["standings"][3].update(laps_down=1)
    view = build_session_view(snap)
    leader, second, third, fourth = view.rows[:4]
    assert (leader.pos, leader.name, leader.lap, leader.time) == ("1", "AI 1", "3", "1:41.259")
    assert (leader.gap, leader.interval, leader.pit) == ("", "", "")
    assert (second.gap, second.interval, second.pit) == ("+0.7", "+0.7", "2")
    assert third.pit == "1", "Only the completed stops count, even in the pit lane."
    assert fourth.gap == "+1L"
    assert view.rows[-1].gap == "+8.4" and view.rows[-1].is_view
    assert (view.ahead, view.behind) == ("6.5 s", fmt.NO_VALUE)
    assert (view.delta, view.delta_gain) == ("+2.749", False)

    practice = build_session_view(real_snapshot(session_mode="practice"))
    assert not practice.is_race
    assert practice.rows[0].lap == "" and practice.rows[0].time == "1:41.259"
