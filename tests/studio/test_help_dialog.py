"""The channel guide shows every registry text whole, in the UI language (CON-11).

Registry text went into the page unescaped, so Qt's rich-text parser took
"<0.05 ∧ brake<0.05 ∧ ground speed>" for a tag and dropped it; the rows
were English in the Spanish interface; and the hand-written paragraphs
still described the physics as it was before it was corrected.
"""

from __future__ import annotations

import html
import re
from functools import partial

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QTextDocument

from lfs_telemetry.lfs_config import REQUIRED_SETTINGS
from lfs_telemetry.studio.i18n import AVAILABLE_LANGS, tr
from lfs_telemetry.studio.models import ChannelTreeModel
from lfs_telemetry.studio.widgets.help_dialog import (
    _KEY_CHANNELS,
    HelpDialog,
    build_help_html,
)
from lfs_telemetry.telemetry.channels import (
    CHANNELS,
    channel_info,
    channels_by_group,
    group_help,
)
from tests.studio._workbook_fixtures import dispose

LANGUAGES = AVAILABLE_LANGS


def _flat(text: str) -> str:
    """Text with every run of white space (line breaks, no-break spaces) as one space."""
    return " ".join(text.replace(" ", " ").split())


def _rendered(html_text: str) -> str:
    """What Qt's rich-text engine shows for ``html_text``, as flat plain text."""
    document = QTextDocument()
    document.setHtml(html_text)
    return _flat(document.toPlainText())


@pytest.fixture(scope="module")
def pages(qapp):
    """The guide in each language, as the browser shows it."""
    return {lang: _rendered(build_help_html(lang)) for lang in LANGUAGES}


def _listed_channels():
    return [info for infos in channels_by_group().values() for info in infos]


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_registry_row_appears_whole(pages, language):
    page = pages[language]
    listed = _listed_channels()
    assert len(listed) > 150, "the whole registry, not a sample"
    for info in listed:
        text = info.localized(translate=partial(tr, language=language), language=language)
        assert text.description and text.interpretation, info.column
        for piece in (text.label, info.column, text.units, text.description, text.interpretation):
            assert _flat(piece) in page, (language, info.column, piece)


def test_text_with_angle_brackets_is_not_swallowed(pages):
    # The fragments the old page lost: Qt read "<0.05 ... >" as a tag.
    assert "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s" in pages["en"]
    assert "Damper velocity (>0 bump, <0 rebound)" in pages["en"]
    spanish = channel_info("coasting").localized(language="es").description
    assert "<" in spanish and spanish in pages["es"]


def test_the_rows_are_in_the_language_of_the_page(pages):
    brake_en = channel_info("brake").localized(language="en")
    brake_es = channel_info("brake").localized(language="es")
    assert brake_en.interpretation != brake_es.interpretation
    assert _flat(brake_es.interpretation) in pages["es"]
    assert _flat(brake_es.interpretation) not in pages["en"]
    assert _flat(brake_en.interpretation) in pages["en"]
    assert _flat(brake_en.interpretation) not in pages["es"]


def test_the_guide_lists_the_groups_as_the_panel_of_channels_does(qapp):
    """Each had an order of its own, and they had come apart."""
    model = ChannelTreeModel()
    panel = [model.item(row).text() for row in range(model.rowCount())]
    assert len(panel) > 8
    titles = re.findall(r"<h3>(.*?)</h3>", build_help_html())
    guide = [html.unescape(title) for title in titles]
    assert [title for title in guide if title in panel] == panel


@pytest.mark.parametrize("language", LANGUAGES)
def test_group_introductions_are_the_registry_ones(pages, language):
    groups = channels_by_group()
    assert {"Driver", "Chassis", "Suspension", "Tyre", "Derived", "Lap"} <= set(groups)
    for group in groups:
        intro = group_help(group, language)
        assert intro, group
        assert _flat(intro) in pages[language], (language, group)
    assert group_help("Chassis", "en") != group_help("Chassis", "es")
    assert group_help("no such group") == ""


@pytest.mark.parametrize("language", LANGUAGES)
def test_key_channels_are_explained_with_the_registry_text(pages, language):
    page = pages[language]
    assert set(_KEY_CHANNELS) <= set(CHANNELS)
    for column in _KEY_CHANNELS:
        text = channel_info(column).localized(
            translate=partial(tr, language=language), language=language
        )
        # Once in the list of key channels, once in the table of its group.
        assert page.count(_flat(text.interpretation)) >= 2, (language, column)
    # A per-wheel channel stands for its four wheels.
    assert "friction_use_<wheel>" in page and "wheel_<wheel>_slip_ratio" in page


@pytest.mark.parametrize(
    ("language", "expected", "retired"),
    [
        (
            "en",
            ("Choose laps", "Telemetry channels", "Observer"),
            ("Race dashboard", "Telemetry tab"),
        ),
        (
            "es",
            ("Elegir vueltas", "Canales de telemetría", "Observador"),
            ("Panel de carrera", "Pestaña Telemetría"),
        ),
        (
            "fr",
            ("Choisir les tours", "Canaux de télémétrie", "Observateur"),
            ("Choose laps", "Elegir vueltas"),
        ),
        (
            "de",
            ("Runden wählen", "Telemetriekanäle", "Beobachter"),
            ("Choose laps", "Elegir vueltas"),
        ),
        (
            "it",
            ("Scegli giri", "Canali di telemetria", "Osservatore"),
            ("Choose laps", "Elegir vueltas"),
        ),
        (
            "pt",
            ("Escolher voltas", "Canais de telemetria", "Observador"),
            ("Choose laps", "Elegir vueltas"),
        ),
        (
            "ru",
            ("Выбрать круги", "Каналы телеметрии", "Наблюдатель"),
            ("Choose laps", "Elegir vueltas"),
        ),
        ("zh", ("选择圈次", "遥测通道", "观察台"), ("Choose laps", "Elegir vueltas")),
        ("tr", ("Tur seç", "Telemetri kanalları", "Gözlemci"), ("Choose laps", "Elegir vueltas")),
    ],
)
def test_guide_uses_the_current_workspaces(pages, language, expected, retired):
    assert all(text in pages[language] for text in expected)
    assert not any(text in pages[language] for text in retired)
    assert ("Strg+L" if language == "de" else "Ctrl+L") in pages[language]


def test_no_formula_from_before_the_physics_fixes_is_left():
    for language in LANGUAGES:
        raw = build_help_html(language)
        # World-frame components presented as longitudinal / lateral g.
        assert "accel_x vs accel_y" not in raw
        for stale in ("a_x", "a_y", "m·a_x", "m·a_y"):
            assert stale not in raw, (language, stale)
        # The split of the damper histogram is not 50 mm/s.
        assert "50 mm/s" not in raw
    english = build_help_html("en")
    # The page says what the registry says about the corrected channels.
    assert "accel_long_mps2" in english and "accel_lat_mps2" in english
    assert "atan2(v_lat, v_long)" in english
    assert "(yaw_theoretical − yaw_measured) / |yaw_theoretical|" in english
    assert "m · a_long · h_cg / wheelbase" in english
    assert "99.5th percentile" in english


@pytest.mark.parametrize("language", LANGUAGES)
def test_guide_uses_studio_labels_for_live_data_and_replays(pages, language):
    page = pages[language]
    label = partial(tr, language=language)
    configure = label("Configure LFS…")
    assert f"→ {configure}" not in page
    assert f"{configure} → {label('Capture settings…')}" in page
    for step in (
        "Automatic",
        "Choose LFS folder…",
        "Apply changes",
        "Start LFS with InSim",
        "Manual",
    ):
        assert label(step) in page
    launcher = ("Observer", "Spectator", "Launch LFS for spectating")
    assert " → ".join(map(label, launcher)) in page
    for option in ("Show pedals in LFS", "Hide chase mirror", "Race engineer"):
        assert label(option) in page


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_paragraph_of_the_guide_ends_its_sentence(qapp, language):
    """The last one of "Where the data comes from" had no full stop in four languages."""
    paragraphs = re.findall(r"<p>(.*?)</p>", build_help_html(language), flags=re.DOTALL)
    assert len(paragraphs) >= 15
    ends = (".", "。", ":", "：", "?", "？", "!", "！", ")", "）")
    texts = [_flat(re.sub(r"<[^>]+>", "", paragraph)) for paragraph in paragraphs]

    assert [text[-60:] for text in texts if text and not text.endswith(ends)] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_cfg_lines_match_the_connection_dialog(pages, language):
    page = pages[language]
    for key, value in REQUIRED_SETTINGS.items():
        assert f"{key} {value}" in page
    assert "/insim 29999" in page
    assert "InSim Port" not in page, "InSim has no cfg.txt entry"


def test_the_tooltips_keep_their_angle_brackets_too(qapp):
    for column in ("coasting", "wheel_RR_susp_speed_mps"):
        info = channel_info(column)
        for language in LANGUAGES:
            text = info.localized(translate=partial(tr, language=language), language=language)
            shown = _rendered(
                info.tooltip_html(translate=partial(tr, language=language), language=language)
            )
            assert ("<" in text.description) or (">" in text.description), column
            assert _flat(text.description) in shown, (column, language)
            assert _flat(text.interpretation) in shown
            assert _flat(text.engineer_focus) in shown and _flat(text.driver_focus) in shown


def test_the_colours_of_a_skin_go_into_the_style_sheet_in_one_pass():
    """Text of #333333 was written and then taken for the line colour: "#778899333"."""
    from types import SimpleNamespace

    from lfs_telemetry.studio.widgets.help_dialog import _document_css

    css = _document_css(SimpleNamespace(ink="#333333", accent="#d8d8d8", line="#778899"))

    assert "h3 { margin-top: 12px; color: #333333; }" in css
    assert "border-bottom: 1px solid #778899;" in css
    assert "code, pre { color: #d8d8d8; }" in css


def test_the_dialog_shows_the_page_with_its_style_sheet(qapp):
    dialog = HelpDialog()
    try:
        shown = _flat(dialog._browser.toPlainText())
        assert shown == _rendered(build_help_html())
        assert "throttle<" in shown
        css = dialog._browser.document().defaultStyleSheet()
        assert "padding" in css and "border-collapse" in css
    finally:
        dispose(dialog)
