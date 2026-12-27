"""Studio appearance, shared live colours and pyqtgraph defaults.

Centralized so widgets stay declarative. The accent palette is chosen so
adjacent traces are unambiguously distinguishable on a near-black canvas
(important when 6-8 channels overlap during compare).
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable, Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from weakref import WeakKeyDictionary

import pyqtgraph as pg
from PySide6.QtCore import QBuffer, QIODevice, QObject, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget
from shiboken6 import isValid

from .. import user_dirs
from ..appearance import CUSTOM_SKIN, custom_skin, dump_custom, parse_custom
from ..lfs_paths import settings, settings_bool
from ..telemetry.constants import WHEEL_ORDER_CANON
from ..telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX
from ..telemetry.map_style import MAP_RGBA, MAP_STYLE
from .skins import CLASSIC, DEFAULT_SKIN, SKIN_NAMES, SKINS, Skin, skin_colors

LOG = logging.getLogger(__name__)

# Qualitative palette tuned for dark backgrounds. The first 12 are the
# canonical MoTeC i2 / Tableau 10 hues with contrast-boosted variants.
TRACE_COLORS: tuple[str, ...] = (
    "#5dade2",  # cyan
    "#ec7063",  # red
    "#58d68d",  # green
    "#f5b041",  # amber
    "#bb8fce",  # violet
    "#f4d03f",  # yellow
    "#48c9b0",  # teal
    "#e59866",  # orange
    "#85c1e9",  # sky
    "#dc7633",  # rust
    "#a9dfbf",  # mint
    "#d2b4de",  # lavender
)

# Background / grid / axis pen.
BG_COLOR = "#101418"
PANEL_COLOR = "#161b21"
GRID_COLOR = "#262d36"
TEXT_COLOR = "#d8dde3"
MUTED_COLOR = "#5b6470"
CURSOR_COLOR = "#ffd166"

# Semantic status / overlay colours. Keep these here so widgets never
# hard-code raw hex/RGB. Shades match the dark palette above.
STATUS_ERROR_COLOR = "#c0392b"  # validation/error text
LED_IDLE_COLOR = "#5a5f66"  # grey LED (idle)
LED_OK_COLOR = "#3fbf5a"  # green LED (connected)
LED_WAITING_COLOR = "#e0a030"  # amber LED (something is missing: the text beside it says what)
LED_RECORDING_COLOR = "#e0433a"  # red LED (a capture is recording)

# The overlay (the windows drawn over the game). A colour means the same in
# every module, and in the race panel that shows the same data:
#
# * green: good, gaining, grip in hand;
# * yellow: caution, near the limit;
# * orange: past the limit;
# * red: far past it, losing, critical;
# * dark blue: the blue flag, and nothing else;
# * white and grey: neutral (a value, a caption, a car that is far away).
OVERLAY_GOOD = QColor(120, 230, 140)
OVERLAY_FASTEST = QColor("#d3a6ff")  # session record, as in Observer
OVERLAY_CAUTION = QColor(255, 220, 60)
OVERLAY_PAST = QColor(255, 150, 50)
OVERLAY_BAD = QColor(255, 80, 80)
# What a tyre does past its limit, in the overlay and in Observer. The whole tyre takes the
# colour, so none may pass for one of its levels: turquoise passed for green. Chosen with
# tools/colour_palette.py (tools/palettes/grip_layer.json).
TYRE_LOCK = QColor("#9c0a22")
TYRE_SPIN = QColor("#ffffff")
TYRE_SLIDE = QColor("#33bbfd")
OVERLAY_BLUE_FLAG = QColor(64, 120, 235)
OVERLAY_DRIVER = QColor(130, 216, 255)  # observed car, also highlighted in Observer
OVERLAY_TEXT = QColor(240, 240, 246)  # a value
OVERLAY_CAPTION = QColor(170, 172, 184)  # captions, units, notes
OVERLAY_ABSENT = QColor(128, 130, 142)  # the dashes of a value that is not there
OVERLAY_INK = QColor(18, 18, 22)  # text on a coloured fill, and the edge of text
OVERLAY_CARD = QColor(15, 15, 18)  # the background of every module
OVERLAY_BORDER = QColor(255, 255, 255, 48)  # its hairline, so that it reads on dark tarmac
OVERLAY_INSET = QColor(46, 47, 56)  # bar tracks, dial faces, lights that are off
OVERLAY_LINE = QColor(104, 106, 118)  # rings, ticks and axes of a dial
OVERLAY_METAL = QColor(214, 218, 226)  # the ring of a flag lamp or a dial, where the light falls
OVERLAY_NEEDLE = QColor(236, 52, 62)  # the needle of a dial, red as in the cars
OVERLAY_ROAD = QColor(93, 95, 105)  # the road under the drawn cars, and its two edges
OVERLAY_ROAD_EDGE = QColor(191, 195, 202)
OVERLAY_PIT_LANE = QColor(66, 68, 77)  # the way through the pits, beside that road
# Pilot lamps, besides those of the two flags. Chosen with tools/colour_palette.py
# (tools/palettes/lamps.json). The shift lights are in the order they light up on the wheel of a
# single-seater. Orange are the two at their end and the pit limiter, apart from the yellow flag.
SHIFT_LIGHTS = (QColor("#1fe07a"), QColor("#ff2f35"), QColor("#4f63ff"))
LAMP_ORANGE = QColor("#ff9000")
# The driver's controls, in the overlay and in Observer: how far each pedal goes, and the tape at
# the top of the steering wheel. Checked with tools/colour_palette.py (tools/palettes/pedals.json).
PEDAL_COLORS = {
    "clutch": QColor("#6f8dff"),
    "brake": QColor("#ff4a4f"),
    "throttle": QColor("#3fd873"),
}
WHEEL_MARK_COLOR = QColor("#ffdc3c")
# The theoretical line of the live map. Chosen with tools/colour_palette.py: apart from
# every arrow of that map, also for readers who confuse red and green, and clear of its road.
OVERLAY_GUIDE = QColor("#6de0fb")

MAP_ARROW_COLORS = {
    key: QColor(value) for key, value in {**MAP_ARROW_HEX, **MAP_PODIUM_HEX}.items()
}

PROXIMITY_RED = OVERLAY_BAD  # imminent collision
PROXIMITY_YELLOW = OVERLAY_CAUTION  # within yellow band
PROXIMITY_WHITE = QColor(230, 230, 230)  # within white band
COMPARE_OUTLINE_COLOR = "#ffffff"  # damper-histogram compare lap

# Classic palette exported for widgets that use the standalone Studio theme.
SECONDARY_TEXT_COLOR = "#9aa4b0"
TILE_COLOR = "#1c232c"
KPI_LEVEL_COLORS: dict[str, str] = {
    "good": "#3fbf5a",
    "warn": "#e0a030",
    "bad": "#e0433a",
}
FUEL_COLOR = "#ffa040"
# Sectors tab: one colour per sector (cycled beyond six).
SECTOR_COLORS: tuple[str, ...] = (
    "#4ea3ff",
    "#ffa040",
    "#7ed957",
    "#ff5d6c",
    "#c58bff",
    "#ffe066",
)
# ---------------------------------------------------------------------------
# Track map and elevation panel
# ---------------------------------------------------------------------------
#
# The map lies on an aerial picture, so everything drawn on it must read
# on dark grass and on grey tarmac alike: lines are light, and the painted
# line has a dark casing under it.

MAP_BACKGROUND_COLOR = str(MAP_STYLE["background"])
MAP_PICTURE_OPACITY = float(MAP_STYLE["pictureOpacity"])
MAP_TARMAC_COLOR = QColor(*MAP_RGBA["tarmac"])
MAP_EDGE_COLOR = QColor(*MAP_RGBA["edge"])
MAP_NEUTRAL_LAP_COLOR = QColor(205, 212, 220, 150)  # laps under the painted one
MAP_CASING_COLOR = QColor(8, 10, 12, 215)  # dark rim of the painted line
MAP_REFERENCE_LINE_COLOR = str(MAP_STYLE["line"])  # theoretical line of the track (dashed)
MAP_FINISH_COLOR = str(MAP_STYLE["finish"])
MAP_SECTOR_COLOR = str(MAP_STYLE["sector"])
MAP_LABEL_BG_COLOR = QColor(*MAP_RGBA["labelBackground"])
MAP_LABEL_BORDER_COLOR = QColor(*MAP_RGBA["labelBorder"])
MAP_LABEL_TEXT_COLOR = str(MAP_STYLE["labelText"])

# Colour scales of the painted line. Readable without telling red from
# green: the two poles differ in lightness too (checked with simulated
# deuteranopia and protanopia: every pair is more than 14 apart in OKLab
# x 100), and the middle is a neutral grey.
MAP_GAIN_COLOR = "#78e6b0"  # gaining time, throttle: light green
MAP_LEVEL_COLOR = "#9aa1ab"  # neither: neutral grey
MAP_LOSS_COLOR = "#d93a45"  # losing time, brake: darker red
# Speed: one hue, darker where slow and lighter where fast.
MAP_SPEED_COLORS: tuple[str, ...] = ("#2370cd", "#519ced", "#9dc8f7", "#f0f7ff")

# The four bands of a tyre, as the grip panel of the overlay paints them
# (``live_modules/tyre_risk.py`` has the same values): grip in hand, near
# the limit, past it, far past it.
TYRE_BAND_COLORS: tuple[QColor, ...] = (
    QColor(120, 230, 140),
    QColor(255, 220, 60),
    QColor(255, 150, 50),
    QColor(255, 80, 80),
)

ELEVATION_LINE_COLOR = "#d8dde3"  # the profile of the track
ELEVATION_FILL_COLOR = QColor(216, 221, 227, 34)  # soft fill under it
ELEVATION_TERRAIN_COLOR = QColor(140, 140, 140, 60)  # lowest to highest ground near the track
BLIND_CREST_COLOR = "#ffa040"  # triangles where the road ahead is hidden
BANKING_COLOR = QColor(120, 200, 255, 220)


def map_trace_color(index: int) -> str:
    """Return the trace color at ``index`` modulo the palette."""
    return TRACE_COLORS[index % len(TRACE_COLORS)]


def colour_ramp(stops: tuple[str, ...], count: int) -> list[QColor]:
    """``count`` colours from the first of ``stops`` to the last, in even steps.

    The colours of a scale that is quantised: the painted line of the map
    is drawn with one path per colour, not one per sample.
    """
    anchors = [QColor(stop) for stop in stops]
    if count <= 1 or len(anchors) == 1:
        return [QColor(anchors[0]) for _ in range(max(count, 1))]
    ramp = []
    for index in range(count):
        at = index / (count - 1) * (len(anchors) - 1)
        low = min(int(at), len(anchors) - 2)
        share = at - low
        a, b = anchors[low], anchors[low + 1]
        ramp.append(
            QColor(
                round(a.red() + (b.red() - a.red()) * share),
                round(a.green() + (b.green() - a.green()) * share),
                round(a.blue() + (b.blue() - a.blue()) * share),
            )
        )
    return ramp


# UI wheel order (driver's perspective, front row then rear row): the
# canonical order of ``telemetry.constants``. The LFS wire order is
# RL,RR,FL,FR (``WHEEL_ORDER`` there): always remap between the two
# explicitly; do not assume they are the same.
WHEEL_ORDER_UI: tuple[str, ...] = WHEEL_ORDER_CANON

# Stable per-wheel colours for the multi-line / histogram plots.
WHEEL_COLORS: dict[str, str] = {
    "FL": "#4ea3ff",  # blue
    "FR": "#ffa040",  # orange
    "RL": "#7ed957",  # green
    "RR": "#ff5d6c",  # red
}

# (corner, row, col) layout for 2×2 per-wheel grids (driver's view).
WHEEL_GRID_LAYOUT: tuple[tuple[str, int, int], ...] = (
    ("FL", 0, 0),
    ("FR", 0, 1),
    ("RL", 1, 0),
    ("RR", 1, 1),
)


# Studio opts in at window creation. Utility clients of create_app(), the
# live overlays and the map keep their separate, stable colour contracts.
_SKIN_KEY = "studio/skin"
_LIGHT_KEY = "studio/light"
_CUSTOM_KEY = "studio/custom_skin"
_current = CLASSIC
# The typeface Qt chose for the application, restored after a custom skin.
_own_family: str | None = None
_local_styles: WeakKeyDictionary[QWidget, str] = WeakKeyDictionary()
_TOKEN = re.compile(r"@([a-z_]+)")


class _Appearance(QObject):
    changed = Signal()


_appearance: _Appearance | None = None


def current_skin() -> Skin:
    return _current


def on_skin_change(slot: Callable[[], None]) -> None:
    """Connect a QObject's bound method. Qt disconnects it when destroyed."""
    global _appearance
    if _appearance is None:
        _appearance = _Appearance()
    _appearance.changed.connect(slot)


def _resolve(template: str) -> str:
    return _TOKEN.sub(lambda m: str(getattr(_current, m[1])), template)


def set_style(widget: QWidget, template: str) -> None:
    """Bind local QSS containing @ink, @panel, etc. to the active palette."""
    _local_styles[widget] = template
    widget.setStyleSheet(_resolve(template))


def install_studio_skin() -> None:
    """Load Studio preferences once. Do not recolour other Qt entry points."""
    if _current is not CLASSIC:
        return
    preferences = settings()
    key = str(preferences.value(_SKIN_KEY, DEFAULT_SKIN))
    light = settings_bool(preferences.value(_LIGHT_KEY, False), False)
    saved = saved_custom_skin() if key == CUSTOM_SKIN else None
    if saved:
        _apply_skin(custom_skin(*saved))
    else:
        _apply_skin(SKINS.get((key, light), SKINS[DEFAULT_SKIN, light]))


def saved_custom_skin() -> tuple[str, dict[str, str], tuple[str, str, str]] | None:
    """The base design, colours and typefaces the user last kept, if still readable."""
    try:
        return parse_custom(json.loads(str(settings().value(_CUSTOM_KEY, ""))))
    except ValueError:
        return None


def set_custom_skin(base: str, colours: Mapping[str, str], fonts: Sequence[str]) -> None:
    """Apply the user's own colours and typefaces and remember them."""
    skin = custom_skin(base, colours, fonts)
    if skin != _current:
        _apply_skin(skin)
    preferences = settings()
    preferences.setValue(_SKIN_KEY, CUSTOM_SKIN)
    # An older Studio, or an unreadable entry, falls back to a built-in skin.
    preferences.setValue(_LIGHT_KEY, skin.light)
    preferences.setValue(_CUSTOM_KEY, json.dumps(dump_custom(base, colours, fonts)))
    preferences.sync()


def own_family() -> str:
    """The typeface Qt chose for the application, whatever a custom skin shows now."""
    app = QApplication.instance()
    return _own_family or (app.font().family() if isinstance(app, QApplication) else "")


def preview_skin(skin: Skin) -> None:
    """Show a skin without remembering it. The caller restores the previous one."""
    if skin != _current:
        _apply_skin(skin)


def set_skin(key: str, light: bool) -> None:
    """Switch in place. No workspace, window or capture is recreated."""
    skin = SKINS[key, light]
    if skin is _current:
        return
    _apply_skin(skin)
    preferences = settings()
    preferences.setValue(_SKIN_KEY, key)
    preferences.setValue(_LIGHT_KEY, light)
    preferences.sync()


def _apply_skin(skin: Skin) -> None:
    global _current, _own_family
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        raise RuntimeError("Studio needs a QApplication")
    _current = skin
    if _own_family is None:
        _own_family = app.font().family()
    family = skin.text or _own_family
    if app.font().family() != family:
        font = QFont(app.font())
        font.setFamily(family)
        app.setFont(font)
    configure_pyqtgraph()
    if skin is CLASSIC:
        apply_dark_palette(app)
    else:
        from .studio_styles import application_palette, studio_sheet

        app.setPalette(application_palette(skin))
        app.setStyleSheet(studio_sheet(skin, *_studio_icons(user_dirs.data_dir(), skin.light)))
    for widget, template in list(_local_styles.items()):
        if isValid(widget):
            widget.setStyleSheet(_resolve(template))
    if _appearance is not None:
        _appearance.changed.emit()


_LIGHT_TRACES = (
    "#065a98",
    "#af332a",
    "#147046",
    "#925100",
    "#76409b",
    "#736000",
    "#0c6c66",
    "#963e17",
    "#1a6383",
    "#934924",
    "#4b6a20",
    "#914271",
)


def trace_color(index: int) -> str:
    """Readable traces for analysis and legends; the map uses its own set."""
    if _current is CLASSIC:
        return map_trace_color(index)
    slot = index % len(TRACE_COLORS)
    if slot == 0:
        return _current.blue
    if slot == 1:
        return _current.lap
    return (_LIGHT_TRACES if _current.light else TRACE_COLORS)[slot]


def wheel_color(wheel: str) -> str:
    if _current.light:
        return {"FL": "#095d9e", "FR": "#904d00", "RL": "#35731a", "RR": "#b02a39"}[wheel]
    return WHEEL_COLORS[wheel]


def configure_pyqtgraph() -> None:
    """Apply global pyqtgraph defaults. Idempotent."""
    pg.setConfigOptions(
        background=_current.paper,
        foreground=_current.ink,
        antialias=True,
        useOpenGL=False,  # Qt's 2D backend is enough: plots thin their traces to the screen
        enableExperimental=False,
        crashWarning=True,
    )


def apply_dark_palette(app: QApplication) -> None:
    """Apply a dark Fusion palette consistent with the chart canvas."""
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG_COLOR))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(TEXT_COLOR))
    palette.setColor(QPalette.ColorRole.Base, QColor(PANEL_COLOR))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#1a2028"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(PANEL_COLOR))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(TEXT_COLOR))
    palette.setColor(QPalette.ColorRole.Text, QColor(TEXT_COLOR))
    palette.setColor(QPalette.ColorRole.Button, QColor("#1c232c"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(TEXT_COLOR))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ff5252"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#3a86ff"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#5dade2"))
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor(MUTED_COLOR)
    )
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(MUTED_COLOR))
    palette.setColor(
        QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor(MUTED_COLOR)
    )
    app.setPalette(palette)
    app.setStyleSheet(style_sheet())


# ---------------------------------------------------------------------------
# Dock title-bar buttons and the arrows of fields
# ---------------------------------------------------------------------------
#
# The close and float glyphs Qt draws on a dock title bar are dark grey:
# on this theme they cannot be seen (which is why they used to be blanked
# out altogether, leaving two invisible buttons). A style sheet takes an
# icon only from a file, so light glyphs are drawn once into the user's
# cache folder and the style sheet points at them. A number or a list whose
# border comes from a style sheet needs its arrows from a file too.

# Drawn at twice the 16 px they are shown at, for high-DPI screens.
_DOCK_ICON_PX = 32
DOCK_ICON_NAMES: tuple[str, ...] = ("close", "float", "up", "down")


def _draw_dock_icon(name: str, light: bool = False) -> QImage:
    """The ``close`` cross, the ``float`` pair of windows or an arrow, in the text colour."""
    image = QImage(_DOCK_ICON_PX, _DOCK_ICON_PX, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor("#243349" if light else TEXT_COLOR))
    pen.setWidthF(3.0)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    if name == "close":
        painter.drawLine(QPointF(9.0, 9.0), QPointF(23.0, 23.0))
        painter.drawLine(QPointF(23.0, 9.0), QPointF(9.0, 23.0))
    elif name in ("up", "down"):
        ends, tip = (20.0, 12.0) if name == "up" else (12.0, 20.0)
        painter.drawPolyline([QPointF(8.0, ends), QPointF(16.0, tip), QPointF(24.0, ends)])
    else:
        # A window in front of another one: "take this panel out".
        painter.drawRect(QRectF(13.0, 7.0, 12.0, 12.0))
        painter.fillRect(QRectF(7.0, 13.0, 12.0, 12.0), QColor("#eaf1f5" if light else "#1c232c"))
        painter.drawRect(QRectF(7.0, 13.0, 12.0, 12.0))
    painter.end()
    return image


def _png_bytes(image: QImage) -> bytes:
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    # PySide6's stubs declare the format as bytes, but the call only takes a
    # str at run time ("called with wrong argument values" for b"PNG").
    image.save(buffer, "PNG")  # type: ignore[call-overload]
    return bytes(buffer.data().data())


def dock_icon_files(light: bool = False) -> dict[str, Path]:
    """Write the icons of :data:`DOCK_ICON_NAMES` and return ``{name: file}``.

    The files live in ``<cache>/theme`` and are rewritten only when their
    content changes. Needs a ``QGuiApplication``. Returns an empty dict
    when the folder cannot be written: the style's own icons are used
    then.
    """
    try:
        folder = user_dirs.cache_dir() / "theme"
        folder.mkdir(parents=True, exist_ok=True)
        files: dict[str, Path] = {}
        for name in DOCK_ICON_NAMES:
            data = _png_bytes(_draw_dock_icon(name, light))
            path = folder / (f"dock-{name}-light.png" if light else f"dock-{name}.png")
            if not path.is_file() or path.read_bytes() != data:
                path.write_bytes(data)
            files[name] = path
    except OSError:
        LOG.warning("the icons of the theme could not be written", exc_info=True)
        return {}
    return files


def _qss_url(path: Path) -> str | None:
    """``path`` as a style-sheet ``url("...")``, or ``None`` if it cannot be quoted."""
    text = path.as_posix()
    if any(ch in text for ch in '"\\\n'):
        return None
    return f'url("{text}")'


@lru_cache(maxsize=2)
def _studio_icons(profile: Path, light: bool) -> tuple[str, str]:
    """Keep the two icon sets separate for each active Studio profile."""
    return _icons_qss(light), _arrows_qss(light)


def _icons_qss(light: bool = False) -> str:
    files = dock_icon_files(light)
    urls = {name: _qss_url(path) for name, path in files.items()}
    close, floating = urls.get("close"), urls.get("float")
    if not close or not floating:
        return ""
    return _DOCK_ICON_RULES.format(close=close, floating=floating)


def _arrows_qss(light: bool) -> str:
    files = dock_icon_files(light)
    up, down = (_qss_url(files[name]) if name in files else None for name in ("up", "down"))
    if not up or not down:
        return ""
    return _ARROW_RULES.replace("{up}", up).replace("{down}", down)


def dark_list_arrow() -> str:
    """The rule that keeps the arrow of a ``QComboBox`` in sight if it is dark in every skin."""
    down = dock_icon_files().get("down")
    url = _qss_url(down) if down else None
    return f"QComboBox::down-arrow {{ image: {url}; }}" if url else ""


def style_sheet() -> str:
    """The original Fusion theme used by stand-alone Qt tools."""
    return _QSS.replace(_DOCK_ICON_RULES, _icons_qss())


# Touch-up specific widgets (dock title bars, splitter handles, scroll
# bars) so the whole window feels like one product, not "Qt with a dark
# palette". Kept short on purpose — every selector that grows here makes
# theming harder when we add new widgets later.
# The two icon lines of the QDockWidget rule; ``style_sheet`` fills in the
# files or drops the lines.
_DOCK_ICON_RULES = """    titlebar-close-icon: {close};
    titlebar-normal-icon: {floating};
"""

_ARROW_RULES = """
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button, QComboBox::drop-down {
    subcontrol-origin: border; width: 18px; border: 0; background: transparent;
}
QAbstractSpinBox::up-button { subcontrol-position: top right; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; }
QComboBox::drop-down { subcontrol-position: center right; }
QAbstractSpinBox::up-arrow, QAbstractSpinBox::down-arrow, QComboBox::down-arrow {
    width: 10px; height: 10px;
}
QAbstractSpinBox::up-arrow { image: {up}; }
QAbstractSpinBox::down-arrow, QComboBox::down-arrow { image: {down}; }
"""

_QSS = (
    """
QMainWindow, QDialog { background-color: #101418; }
QDockWidget {
    color: #d8dde3;
"""
    + _DOCK_ICON_RULES
    + """}
QDockWidget::title {
    background: #1c232c;
    padding: 6px 10px;
    border-bottom: 1px solid #262d36;
    text-align: left;
    font-weight: 600;
}
QDockWidget::close-button, QDockWidget::float-button {
    border: 1px solid transparent;
    border-radius: 3px;
    background: transparent;
    padding: 0px;
}
QDockWidget::close-button:hover, QDockWidget::float-button:hover {
    background: #2c3542;
    border-color: #3a4453;
}
QSplitter::handle { background: #262d36; }
QSplitter::handle:horizontal { width: 4px; }
QSplitter::handle:vertical { height: 4px; }
QHeaderView::section {
    background: #1c232c;
    color: #d8dde3;
    padding: 4px 8px;
    border: none;
    border-right: 1px solid #262d36;
}
QTableView, QTreeView, QListView {
    background: #161b21;
    alternate-background-color: #1a2028;
    selection-background-color: #2a4365;
    selection-color: #ffffff;
    gridline-color: #262d36;
}
QStatusBar { background: #1c232c; color: #d8dde3; }
QToolBar { background: #1c232c; border: none; spacing: 4px; padding: 4px; }
QPushButton, QToolButton {
    background: #232b35; color: #d8dde3;
    border: 1px solid #2e3744; border-radius: 3px;
    padding: 4px 10px;
}
QPushButton:hover, QToolButton:hover { background: #2c3542; }
QPushButton:pressed, QToolButton:pressed { background: #1a2028; }
QLineEdit, QComboBox {
    background: #161b21; color: #d8dde3;
    border: 1px solid #2e3744; border-radius: 3px;
    padding: 3px 6px;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background: #161b21; border: none;
}
QScrollBar:vertical { width: 10px; }
QScrollBar:horizontal { height: 10px; }
QScrollBar::handle {
    background: #2e3744; border-radius: 4px; min-height: 24px; min-width: 24px;
}
QScrollBar::handle:hover { background: #3a4453; }
QScrollBar::add-line, QScrollBar::sub-line {
    background: none; height: 0; width: 0;
}
"""
)


__all__ = [
    "BANKING_COLOR",
    "BG_COLOR",
    "BLIND_CREST_COLOR",
    "COMPARE_OUTLINE_COLOR",
    "CURSOR_COLOR",
    "ELEVATION_FILL_COLOR",
    "ELEVATION_LINE_COLOR",
    "ELEVATION_TERRAIN_COLOR",
    "GRID_COLOR",
    "LAMP_ORANGE",
    "LED_IDLE_COLOR",
    "LED_OK_COLOR",
    "LED_RECORDING_COLOR",
    "LED_WAITING_COLOR",
    "MAP_ARROW_COLORS",
    "MAP_BACKGROUND_COLOR",
    "MAP_CASING_COLOR",
    "MAP_EDGE_COLOR",
    "MAP_FINISH_COLOR",
    "MAP_GAIN_COLOR",
    "MAP_LABEL_BG_COLOR",
    "MAP_LABEL_BORDER_COLOR",
    "MAP_LABEL_TEXT_COLOR",
    "MAP_LEVEL_COLOR",
    "MAP_LOSS_COLOR",
    "MAP_NEUTRAL_LAP_COLOR",
    "MAP_PICTURE_OPACITY",
    "MAP_REFERENCE_LINE_COLOR",
    "MAP_SECTOR_COLOR",
    "MAP_SPEED_COLORS",
    "MAP_TARMAC_COLOR",
    "MUTED_COLOR",
    "OVERLAY_ABSENT",
    "OVERLAY_BAD",
    "OVERLAY_BLUE_FLAG",
    "OVERLAY_BORDER",
    "OVERLAY_CAPTION",
    "OVERLAY_CARD",
    "OVERLAY_CAUTION",
    "OVERLAY_FASTEST",
    "OVERLAY_GOOD",
    "OVERLAY_GUIDE",
    "OVERLAY_INK",
    "OVERLAY_INSET",
    "OVERLAY_LINE",
    "OVERLAY_METAL",
    "OVERLAY_NEEDLE",
    "OVERLAY_PAST",
    "OVERLAY_PIT_LANE",
    "OVERLAY_ROAD",
    "OVERLAY_ROAD_EDGE",
    "OVERLAY_TEXT",
    "PANEL_COLOR",
    "PEDAL_COLORS",
    "PROXIMITY_RED",
    "PROXIMITY_WHITE",
    "PROXIMITY_YELLOW",
    "SHIFT_LIGHTS",
    "SKIN_NAMES",
    "STATUS_ERROR_COLOR",
    "TEXT_COLOR",
    "TRACE_COLORS",
    "TYRE_BAND_COLORS",
    "TYRE_LOCK",
    "TYRE_SLIDE",
    "TYRE_SPIN",
    "WHEEL_MARK_COLOR",
    "Skin",
    "apply_dark_palette",
    "colour_ramp",
    "configure_pyqtgraph",
    "current_skin",
    "dark_list_arrow",
    "dock_icon_files",
    "install_studio_skin",
    "map_trace_color",
    "on_skin_change",
    "own_family",
    "preview_skin",
    "saved_custom_skin",
    "set_custom_skin",
    "set_skin",
    "set_style",
    "skin_colors",
    "style_sheet",
    "trace_color",
    "wheel_color",
]
