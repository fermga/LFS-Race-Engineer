"""The project's own typefaces, and what each skin writes with them.

``tools/race_fonts.py`` draws both files. The overlay always uses them
(``test_live_family.py``). In Studio and the Observer they come with the
LFS skin, and the other skins keep the letters they had.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QRawFont
from PySide6.QtWidgets import QWidget

from lfs_telemetry.app.observer_appearance import OBSERVER_STYLE, custom_appearance, custom_style
from lfs_telemetry.app_paths import data_dir
from lfs_telemetry.appearance import RACE_CLOCK, RACE_DISPLAY, SKINS, custom_skin, custom_values
from lfs_telemetry.studio import i18n, theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import _type
from lfs_telemetry.studio.widgets._channel_readout import ChannelReadout
from lfs_telemetry.studio.widgets._section_marker import SectionMarker
from lfs_telemetry.studio.widgets._tiles import KpiTile
from lfs_telemetry.studio.widgets.sectors_tab import _digits_font
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock
from tests.studio._dock_fixtures import StubLoader
from tests.studio._workbook_fixtures import dispose

#: What the race letters leave to the system font, besides Chinese: a cross,
#: a raised e and the slip angle, none of them on the overlay.
_LEFT_OUT = set("✖ᵉα")


@pytest.fixture(scope="module", autouse=True)
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def wear(monkeypatch):
    """Change the skin for the widgets a test builds, not for the whole application."""

    def change(key: str) -> None:
        monkeypatch.setattr(theme, "_current", SKINS[key, False])

    change("engineer")
    return change


def test_the_bundled_typefaces_are_on_offer_from_the_start():
    """Style sheets, rich text and the custom skin editor ask for them by name."""
    offered = set(QFontDatabase.families())
    assert offered >= {"Oxanium", RACE_DISPLAY, RACE_CLOCK}
    for name in ("Oxanium", RACE_DISPLAY, RACE_CLOCK):
        assert _type.installed_family(name) == name


@pytest.mark.parametrize("language", ["en", "es", "fr", "de", "it", "pt", "ru", "tr"])
def test_the_race_letters_can_write_the_whole_interface(language):
    """A missing letter would show in another typeface in the middle of a word."""
    texts = (
        i18n._ES
        if language == "en"
        else {text: i18n.tr(text, language=language) for text in i18n._ES}
    )
    font = QRawFont(str(data_dir() / "fonts" / "RaceEngineerDisplay.ttf"), 20)
    assert font.isValid()
    used = {c for text in (texts if language == "en" else texts.values()) for c in text}
    missing = {c for c in used if c.isprintable() and not font.supportsCharacter(ord(c))}
    assert missing <= _LEFT_OUT, sorted(missing - _LEFT_OUT)


def test_a_running_time_never_changes_width():
    clock = QFontMetricsF(QFont(RACE_CLOCK, 20))
    for shape in ("0:00.000", "+0.000", "-0.000", "−0.000"):
        widths = {
            round(clock.horizontalAdvance(shape.replace("0", digit)), 2) for digit in "0123456789"
        }
        assert len(widths) == 1, shape
    # Gaining and losing time, or having no time yet, keep the column still.
    assert len({round(clock.horizontalAdvance(c), 2) for c in "8+-−–—"}) == 1


def test_only_the_lfs_skin_changes_its_letters():
    for skin in SKINS.values():
        if skin.key == "lfs":
            assert (skin.title, skin.figures) == (RACE_DISPLAY, RACE_DISPLAY)
            assert (skin.digits, skin.clock) == (RACE_DISPLAY, RACE_CLOCK)
        else:
            assert RACE_DISPLAY not in {skin.title, skin.text, skin.figures}
            assert (skin.digits, skin.clock) == ("Oxanium", "Oxanium")
    assert OBSERVER_STYLE.count(f'--clock-font:"{RACE_CLOCK}"') == 2, "dark and light"


def test_a_custom_skin_with_the_race_letters_gets_the_stopwatch_too():
    colours, _ = custom_values(SKINS["rally", False])
    race = custom_skin("rally", colours, ("Arial", "", RACE_DISPLAY))
    assert (race.digits, race.clock) == (RACE_DISPLAY, RACE_CLOCK)
    assert f"--clock-font:'{RACE_CLOCK}',var(--figure-font)" in custom_style(
        custom_appearance(race)
    )
    plain = custom_skin("lfs", custom_values(SKINS["lfs", False])[0], (RACE_DISPLAY, "", "Arial"))
    assert (plain.digits, plain.clock) == ("Oxanium", "Oxanium")
    assert "--clock-font" not in custom_style(custom_appearance(plain))


def test_tiles_and_tables_follow_the_letters_of_the_skin(wear):
    page = QWidget()
    lap, best = KpiTile("Lap", page, key="lap"), KpiTile("Top speed", page, key="speed")
    readout = ChannelReadout(page)
    try:
        for key, clock, digits in (
            ("lfs", RACE_CLOCK, RACE_DISPLAY),
            ("engineer", "Oxanium", "Oxanium"),
            ("lfs", RACE_CLOCK, RACE_DISPLAY),
        ):
            wear(key)
            for widget in (lap, best, readout):
                widget._apply_skin()
            assert f'font-family: "{clock}"' in lap._value.styleSheet()
            assert f'font-family: "{digits}"' in best._value.styleSheet()
            assert readout._digits.family() == digits
            assert _digits_font(QFont()).family() == digits
    finally:
        dispose(page)


def test_the_map_clock_keeps_its_room_when_the_skin_changes_its_letters(wear):
    wear("lfs")
    dock = TrackMapDock(StubLoader(), SignalBus())
    try:
        assert f"'{RACE_CLOCK}'" in dock._time_label.styleSheet()
        for key in ("engineer", "lfs"):
            wear(key)
            dock._time_label.setStyleSheet(theme._resolve(theme._local_styles[dock._time_label]))
            dock._fit_times()
            metrics = dock._time_label.fontMetrics()
            assert dock._time_label.minimumWidth() == metrics.horizontalAdvance("00:00.000")
    finally:
        dispose(dock)


def test_the_headings_of_the_lfs_skin_carry_a_chequered_flag(wear):
    wear("lfs")
    page = QWidget()
    marker = SectionMarker(1, page)
    try:
        marker.resize(marker.width(), 15)
        image = marker.grab().toImage()
        ratio = image.devicePixelRatio()
        ink = SKINS["lfs", False].ink

        def square(row: int, column: int) -> str:
            # The flag leans half a pixel for each pixel of height.
            y = row * 5 + 2.5
            x = 7.5 - y / 2 + (column + 0.5) * 3.75
            return image.pixelColor(int(x * ratio), int(y * ratio)).name()

        for row in range(3):
            for column in range(4):
                assert (square(row, column) == ink) == ((row + column) % 2 == 0), (row, column)
    finally:
        dispose(page)
