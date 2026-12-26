"""Qt styles for Studio. The in-game displays and the map use their own artwork."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette

from ..appearance import RACE_DISPLAY
from .skins import Skin


def application_palette(s: Skin) -> QPalette:
    """Use Fusion roles as well as QSS so native children inherit the same tones."""
    palette = QPalette()
    role = QPalette.ColorRole
    for target, color in {
        role.Window: s.bg,
        role.WindowText: s.ink,
        role.Text: s.ink,
        role.Base: s.panel,
        role.AlternateBase: s.base,
        role.ToolTipBase: s.panel,
        role.ToolTipText: s.ink,
        role.Button: s.strip,
        role.ButtonText: s.ink,
        role.BrightText: s.bad,
        role.Highlight: s.active,
        role.HighlightedText: s.hit,
        role.Link: s.accent,
        role.LinkVisited: s.blue,
        role.PlaceholderText: s.soft,
        role.Light: s.line,
        role.Midlight: s.strip,
        role.Mid: s.line,
        role.Dark: s.rule,
        role.Shadow: s.grid,
    }.items():
        palette.setColor(target, QColor(color))
    for target in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, target, QColor(s.soft))
    return palette


def gradient(left: str, right: str, *, vertical: bool = False) -> str:
    end = "x2:0, y2:1" if vertical else "x2:1, y2:0"
    return f"qlineargradient(x1:0,y1:0,{end},stop:0 {left},stop:1 {right})"


def _menu_fill(s: Skin) -> str:
    if s.key == "engineer":
        return gradient("#091623", "#173652")
    if s.key == "cesav":
        return gradient("#393a3e", "#161618", vertical=True)
    if s.key == "rally":
        return "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0b255c,stop:0.42 #0b255c,stop:0.421 #1143a6,stop:0.60 #1143a6,stop:0.601 #0b3485)"
    if s.key == "neon":
        return (
            "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #15122d,stop:0.52 #382060,stop:1 #191335)"
        )
    if s.key == "emerald":
        return gradient("#0a2922", "#124838")
    if s.key == "carbon":
        return gradient("#151618", "#2b2c2e", vertical=True)
    return s.menu


def tile_sheet(s: Skin) -> str:
    """Style all metric cards once, including cards on inactive analysis tabs."""
    fill = s.tile
    border = ""
    if s.key in {"aurora", "engineer", "neon", "carbon", "cesav"}:
        fill = gradient(s.strip, s.tile, vertical=True)
    if s.key in {"nineties", "rally", "single"}:
        border = f"border-left: 4px solid {s.trim};"
    elif s.key in {"emerald", "voltage"}:
        border = f"border-top: 3px solid {s.trim};"
    elif s.key == "blueprint":
        border = f"border-bottom: 2px solid {s.accent};"
    return f"""
    #kpiTile {{background: {fill}; border: 1px solid {s.line}; border-radius: {s.radius}px; {border}}}
    QLabel#kpiCaption {{color: {s.soft}; font-size: 9pt; font-weight: 600;}}
    QLabel#kpiNote {{color: {s.soft}; font-size: 9pt;}}
    """


def studio_sheet(s: Skin, icons: str, arrows: str = "") -> str:
    """Rebuild the common rules once per explicit appearance change."""
    r, cr = s.radius, s.corner
    pill = 16 if s.key == "aurora" else cr
    selected = s.active
    selected_ink = s.hit
    tab_line = s.trim
    if s.key in ("graphite", "emerald", "blueprint", "neon"):
        selected, selected_ink = s.panel, s.accent
    elif s.key == "voltage":
        selected, selected_ink = "#0d0f13", s.trim
    elif s.key == "aurora":
        selected, selected_ink = ("#d7f0ed", s.accent) if s.light else ("#153537", s.accent)
    heading = s.accent if s.key == "lfs" else s.ink
    # The race lettering is narrow: a larger one takes the space of the others.
    tab_size, heading_size = ("font-size:10.5pt;", 11.5) if s.title == RACE_DISPLAY else ("", 10)
    tab_font = "font-style: italic;" if s.key == "nineties" else ""
    top_line = (
        s.trim
        if s.key not in {"aurora", "neon"}
        else gradient("#3adcc5" if s.key == "aurora" else "#ff8edb", "#a996ff")
    )
    top_size = 3 if s.key in {"aurora", "single", "nineties", "neon", "rally"} else 1
    if s.key == "engineer":
        top_size = 3
        top_line = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #51b8ff,stop:0.333 #51b8ff,stop:0.334 #84d9ff,stop:0.666 #84d9ff,stop:0.667 #dcf4ff)"
    if s.key == "cesav":
        top_size = 4
        top_line = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #ad0c18,stop:0.65 #f42133,stop:0.651 #ffb719,stop:0.79 #ffb719,stop:0.791 #f42133,stop:1 #ad0c18)"
    if s.key == "lfs":
        top_size = 3
        top_line = "qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #26b8eb,stop:0.4 #26b8eb,stop:0.401 #f3c51b,stop:1 #f3c51b)"
    top_fill = s.panel
    if s.key == "aurora" and not s.light:
        top_fill = s.menu
    elif s.key == "carbon":
        top_fill = gradient(s.strip, s.panel, vertical=True)
    tab_radius = 14 if s.key == "aurora" else min(r, 5)
    tab_border = 1 if s.key in {"aurora", "blueprint", "carbon"} else 0
    tab_bottom = 1 if s.key == "aurora" else 3
    return f"""
QMainWindow, QDialog {{ background-color: {s.bg}; }}
QMenuBar {{
    background: {_menu_fill(s)}; color:{s.menu_ink}; border-bottom: {top_size}px solid {top_line};
    padding: 2px 0px; spacing: 2px;
}}
QMenuBar::item {{ background:transparent; color:{s.menu_ink}; padding:7px 10px; border-radius:4px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{background:{s.active};color:{s.hit};}}
QMenu {{ background:{s.panel}; color:{s.ink}; padding:4px; border:1px solid {s.line}; }}
QMenu::item {{padding:6px 26px; border-radius:3px;}}
QMenu::item:selected {{background:{s.active}; color:{s.hit};}}
QMenu::separator {{height:1px; margin:4px 6px;background:{s.line};}}
QMenu::item:disabled {{color:{s.soft};}}
QToolTip {{background:{s.panel};color:{s.ink};border:1px solid {s.line};padding:4px;}}
QDockWidget {{
    color:{s.ink};
{icons}}}
QDockWidget::title {{
    background:{s.strip}; color:{s.ink}; text-align:left; font-weight:600;
    padding:7px 10px; border-bottom:1px solid {s.line};
}}
QDockWidget::close-button, QDockWidget::float-button {{
    background:transparent; padding:0; border:1px solid transparent; border-radius:3px;
}}
QDockWidget::close-button:hover, QDockWidget::float-button:hover {{background:{s.line};}}
QSplitter::handle, QMainWindow::separator {{background:{s.rule};width:4px;height:4px;}}
QSplitter::handle:hover, QMainWindow::separator:hover {{background:{s.trim};}}
QHeaderView::section {{
    background:{s.strip}; color:{s.soft}; padding:4px 7px;
    border:none; border-right:1px solid {s.line}; font-weight:600;
}}
QTableView, QTreeView, QListView {{
    background:{s.panel}; alternate-background-color:{s.base};
    selection-background-color:{s.active}; selection-color:{s.hit}; gridline-color:{s.rule};
    border:1px solid {s.line}; border-radius:{min(cr, 5)}px;
}}
QStatusBar {{background:{s.strip};color:{s.ink};}}
QToolBar {{background:{top_fill}; border:0; border-bottom:1px solid {s.line}; spacing:4px; padding:4px;}}
QPushButton, QToolButton {{
    background:{s.strip};color:{s.ink}; border:1px solid {s.line};
    border-radius:{cr}px; padding:4px 10px;
}}
QPushButton:hover, QToolButton:hover {{background:{s.base}; border-color:{s.accent};}}
QPushButton:pressed, QToolButton:pressed, QPushButton:checked, QToolButton:checked {{
    color:{s.hit};background:{s.active};border-color:{s.active};
}}
QPushButton:disabled, QToolButton:disabled {{background:{s.panel};color:{s.soft};border-color:{s.rule};}}
QPushButton:focus, QToolButton:focus, QComboBox:focus, QLineEdit:focus {{border-color:{s.accent};}}
QLineEdit, QComboBox, QAbstractSpinBox {{
    background:{s.panel}; color:{s.ink}; border:1px solid {s.line};
    border-radius:{min(cr, 7)}px; padding:3px 6px;
}}
QLineEdit:disabled,QComboBox:disabled,QAbstractSpinBox:disabled {{color:{s.soft};background:{s.base};}}
{arrows}
QCheckBox::indicator:unchecked, QGroupBox::indicator:unchecked, QAbstractItemView::indicator:unchecked {{
    background:{s.panel}; border:1px solid {s.soft}; border-radius:3px;
}}
QCheckBox::indicator:unchecked:disabled, QGroupBox::indicator:unchecked:disabled {{border-color:{s.line};}}
QTabBar::tab {{
    color:{s.soft};background:{s.bg};padding:6px 9px;border-bottom:2px solid {s.rule};
}}
QTabBar::tab:hover {{background:{s.strip};color:{s.ink};}}
QTabBar::tab:selected {{color:{selected_ink};background:{selected};border-bottom:2px solid {tab_line};}}
QTabBar#analysisTabs::tab {{
    font-family:"{s.title}";{tab_size}font-weight:600;{tab_font}
    padding:7px 8px; border:0; border-bottom:3px solid transparent;
}}
QTabBar#analysisTabs::tab:selected {{
    color:{selected_ink}; background:{selected};border:{tab_border}px solid {tab_line};
    border-bottom:{tab_bottom}px solid {tab_line};border-radius:{tab_radius}px;
}}
QWidget#studioNavigation QPushButton {{
    padding:8px 11px; font-family:"{s.title}"; {tab_size}font-weight:600;
    border-radius:{pill}px;{tab_font}
}}
QWidget#studioNavigation QPushButton[secondary="true"]:!checked {{
    background:transparent; color:{s.soft}; border-color:transparent;
    padding:8px 5px; font-weight:400;
}}
QWidget#studioNavigation QPushButton:checked {{background:{s.active};color:{s.hit};border-color:{s.active};}}
QFrame#questionSection {{ background:{s.panel}; border:1px solid {s.line};border-radius:{r}px; }}
{tile_sheet(s)}
QLabel#sectionHeading {{font-family:"{s.title}";font-size:{heading_size}pt;font-weight:650;color:{heading};{tab_font}}}
QScrollBar:vertical, QScrollBar:horizontal {{background:{s.panel}; border:0;}}
QScrollBar:vertical {{ width:10px; }}
QScrollBar:horizontal {{ height:10px; }}
QScrollBar::handle {{background:{s.line}; border-radius:4px; min-height:24px;min-width:24px;}}
QScrollBar::handle:hover {{background:{s.soft};}}
QScrollBar::add-line, QScrollBar::sub-line {{background:none;height:0;width:0;}}
"""
