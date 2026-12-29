"""The Spanish interface is complete, and stays complete (MEJ-06).

Studio is translated with a Python table (``studio/i18n.py``) that maps
each English text of the code to its Spanish one. Nothing fails at run
time when the two drift apart: a text missing from the table, or one
that never goes through ``tr()``, simply shows in English. These tests
read the source instead, so they need neither a display nor a given
system language:

* every text passed to ``tr()`` or ``tr_noop()`` has a Spanish entry;
* no text reaches a widget without going through ``tr()``;
* no Spanish entry is left behind by code that no longer uses it;
* the two Spanish tables (interface and channels) use one vocabulary.

The few tests at the end install the translators on a real (off-screen)
application and force the language they check.
"""

from __future__ import annotations

import ast
import re
import string
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

import lfs_telemetry
import lfs_telemetry.studio as studio_package
from lfs_telemetry.studio import i18n
from lfs_telemetry.studio.i18n import _ES
from lfs_telemetry.telemetry import channel_interpretations, i18n_es
from lfs_telemetry.telemetry.channels import CHANNELS

STUDIO = Path(studio_package.__file__).parent
PACKAGE = Path(lfs_telemetry.__file__).parent

# ---------------------------------------------------------------------------
# What the scanner looks at
# ---------------------------------------------------------------------------

#: Calls that translate their literal argument on the spot.
_TRANSLATING = {"tr"}
#: Calls that only mark a literal: it is translated where it is shown
#: (class attributes and module tables exist before the application).
_MARKING = {"tr_noop"}

#: ``tr(variable)`` calls: where each one's texts are marked.
_DYNAMIC_TR = {
    ("widgets/assistant_bubble.py", "tr(_ABOUT[key])"): "_ABOUT, tr_noop",
    ("widgets/assistant_bubble.py", "tr(_TROUBLE[kind])"): "_TROUBLE, tr_noop",
    ("widgets/assistant_bubble.py", "tr(says)"): "_QUESTIONS, tr_noop",
    ("widgets/assistant_bubble.py", "tr(asks)"): "_QUESTIONS, tr_noop",
    ("widgets/observer_tab.py", "tr(BACKGROUND_SOUND)"): "BACKGROUND_SOUND, tr_noop",
    ("widgets/custom_skin_dialog.py", "tr(name)"): "SKIN_NAMES in skins.py, tr_noop",
    ("widgets/live_tab.py", "tr(labels[mid])"): "_MODULES, tr_noop",
    ("widgets/live_tab.py", "tr(label)"): "VR placement uses the same _MODULES, tr_noop",
    ("widgets/live_tab.py", "tr(title)"): "_GROUPS, tr_noop",
    ("widgets/live_tab.py", "tr(_DESCRIPTIONS[mid])"): "_DESCRIPTIONS, tr_noop",
    ("widgets/live_modules/_base.py", "tr(self.LABEL)"): "LABEL of each module, tr_noop",
    ("widgets/live_modules/gaps.py", "tr(self.LABEL)"): "LABEL of each module, tr_noop",
    ("widgets/live_modules/track_traffic.py", "tr(_NOTES[found.note])"): "_NOTES, tr_noop",
    ("widgets/live_modules/race_circle.py", "tr(_NOTES[view.note])"): "_NOTES, tr_noop",
    ("widgets/live_modules/session.py", "tr(_MODE_LABELS.get(mode, 'PRACTICE'))"): (
        "_MODE_LABELS, tr_noop"
    ),
    (
        "widgets/live_modules/session.py",
        "tr(_RECORD_LABELS.get(mode, _RECORD_LABELS['practice']))",
    ): "_RECORD_LABELS, tr_noop",
    ("widgets/race_dashboard_dock.py", "tr(mode)"): (
        "_avg_modes, _SESSION_COLOURS and the default session mode, tr_noop"
    ),
    ("widgets/center_tabs.py", "tr(spec.title)"): "PageSpec.title in question_pages.py, tr_noop",
    ("widgets/question_page.py", "tr(tile.title)"): "Tile.title in question_pages.py, tr_noop",
    ("widgets/question_page.py", "tr(group.title)"): "ChartGroup.title, tr_noop",
    ("widgets/question_page.py", "tr(section.title)"): (
        "Section.title in question_pages.py, tr_noop"
    ),
    ("widgets/question_page.py", "tr(section.how)"): "Section.how in question_pages.py, tr_noop",
    ("widgets/corner_table.py", "tr(text)"): "_HEADERS of corner_table.py, tr_noop",
    ("widgets/crew_chief_tab.py", "tr(label)"): "_START, _TELLS and _UNITS, tr_noop",
    ("widgets/crew_chief_tab.py", "tr(text)"): "_OFTEN, tr_noop",
    ("widgets/personalization.py", "tr(name)"): "Skin names in skins.SKIN_NAMES, tr_noop",
}

#: Qt (and pyqtgraph) calls that put text on screen, with the positions
#: of their text arguments (``None``: every string argument is text).
_SINKS: dict[str, tuple[int, ...] | None] = {
    # widgets built with their text
    "QLabel": (0,),
    "QPushButton": (0, 1),
    "QToolButton": None,
    "QCheckBox": (0,),
    "QRadioButton": (0,),
    "QGroupBox": (0,),
    "QAction": (0, 1),
    "QMenu": (0,),
    "QDockWidget": (0,),
    "QProgressDialog": (0, 1),
    "QStandardItem": (0, 1),
    "QTreeWidgetItem": None,
    "QTableWidgetItem": (0,),
    "QListWidgetItem": (0,),
    "TextItem": None,
    "InfiniteLine": None,
    # text setters
    "setText": None,
    "setToolTip": None,
    "setStatusTip": None,
    "setWhatsThis": None,
    "setWindowTitle": None,
    "setTitle": (0,),
    "setPlaceholderText": None,
    "setLabelText": None,
    "setInformativeText": None,
    "setDetailedText": None,
    "setCancelButtonText": None,
    "setButtonText": None,
    "setSpecialValueText": None,
    "setSuffix": None,
    "setPrefix": None,
    "setFormat": None,
    "setHtml": None,
    "setPlainText": None,
    "setMarkdown": None,
    "appendPlainText": None,
    "appendHtml": None,
    "setAccessibleName": None,
    "setAccessibleDescription": None,
    "setTabText": (1,),
    "setTabToolTip": (1,),
    "setItemText": (1,),
    "setHeaderLabel": None,
    "setHeaderLabels": None,
    "setHorizontalHeaderLabels": None,
    "setVerticalHeaderLabels": None,
    "showMessage": (0,),
    # things added with their text
    "addItem": (0,),
    "addItems": None,
    "insertItem": (1,),
    "addTab": (1, 2),
    "insertTab": (2, 3),
    "addAction": (0, 1),
    "addMenu": (0, 1),
    "addSection": None,
    "addButton": (0,),
    "addRow": (0,),
    # painting and plots
    "drawText": None,
    "drawStaticText": None,
    "setLabel": (1, 2),
    "addLegend": None,
    # standard dialogs (static calls)
    "QMessageBox.information": None,
    "QMessageBox.warning": None,
    "QMessageBox.critical": None,
    "QMessageBox.question": None,
    "QMessageBox.about": None,
    "QInputDialog.getText": None,
    "QInputDialog.getItem": None,
    "QInputDialog.getInt": None,
    "QInputDialog.getDouble": None,
    "QInputDialog.getMultiLineText": None,
    "QFileDialog.getOpenFileName": None,
    "QFileDialog.getOpenFileNames": None,
    "QFileDialog.getSaveFileName": None,
    "QFileDialog.getExistingDirectory": None,
    # Studio's own helpers that forward a text to a widget
    "_tb": None,
    "_styled_plot": None,
    "_caption": None,
    "set_value": None,
    "set_caption": None,
}
#: Keyword arguments of those calls that carry text.
_TEXT_KEYWORDS = {
    "text",
    "title",
    "label",
    "labelText",
    "toolTip",
    "statusTip",
    "placeholderText",
    "suffix",
    "prefix",
    "html",
    "units",
    "caption",
}

#: Words that are the same in every language: a literal made only of
#: them (plus numbers, symbols and markup) needs no translation.
_NOT_WORDS = {
    # units and their prefixes
    *("km", "mm", "cm", "ms", "rpm", "kN", "Nm", "Hz", "deg", "rad", "px", "pt", "kB", "KB"),
    *("MB", "GB", "bar", "kPa", "psi", "kg", "kW", "kmh", "mps"),
    # the simulator, its protocols and file types
    *("LFS", "InSim", "OutSim", "OutGauge", "SteamVR", "OpenVR", "RAF", "PTH", "SMX", "KNW"),
    *("CSV", "PNG", "JSON", "cfg", "txt", "exe", "csv", "png", "json", "raf"),
    # wheel codes, as in the channel names
    *("FL", "FR", "RL", "RR"),
    # the application's name
    *("Race", "Engineer", "Studio"),
    # read the same in Spanish
    *("RPM", "DELTA"),
}

#: Whole literals that stay as they are, with the reason.
_NOT_TRANSLATED = {
    "Title": "keyword of a PNG text chunk (studio/export.py), read by programs",
    "Description": "keyword of a PNG text chunk (studio/export.py), read by programs",
    "Software": "keyword of a PNG text chunk (studio/export.py), read by programs",
    "CESAV": "community name used as a Studio skin label in all languages",
    "Crew Chief (CrewChiefV4.exe)": "filter of a file dialog: the names of a program and its file",
    "Oxanium": "font family",
    "Segoe UI": "font family",
    "openvr package not installed": (
        "diagnostic detail of the VR sink: logged, and shown after a translated "
        "'VR mirror unavailable:' like the text of an exception"
    ),
}

#: Functions whose strings are not interface text, with the reason.
_NOT_TEXT_FUNCTIONS = {
    ("assistant.py", "_show"): "what was opened, told to the assistant: it reads English",
    ("assistant.py", "_go_on_showing"): "what was opened, told to the assistant",
    ("assistant.py", "_show_corner"): "what was opened, told to the assistant",
    ("workbooks.py", "_kind"): "names of JSON types for WorkbookError messages",
}

#: Constants whose literals are not interface text, with the reason:
#: ``(file, name of the constant)``.
_NOT_TEXT_CONSTANTS = {
    ("widgets/live_modules/_example.py", "_TRAFFIC_DRIVERS"): "driver names in the traffic preview",
    ("widgets/track_elevation_dock.py", "_ENVIRONMENT_NAMES"): (
        "names LFS gives its track environments: proper names"
    ),
    ("vr/openvr_overlay.py", "APP_NAME"): "name registered with SteamVR: a product name",
    ("lfs_link.py", "CLIENT_NAME"): "name of the InSim connection, as LFS shows it: an identifier",
    ("workbooks.py", "_RESERVED_STEMS"): "file names Windows reserves",
}

#: Exemptions for code that the plan's clean-up (RED-03, RED-04) takes
#: out of Studio while this test is being written. Unlike every other
#: list here, these two are not checked for entries that are no longer
#: needed, so that the test passes before and after that clean-up:
#: delete them once it is merged.
#:
#: The table of environment names moves to ``telemetry.track.smx``.
_MOVING_OUT_CONSTANTS = {
    ("widgets/track_elevation_dock.py", "_ENVIRONMENT_NAMES"),
}
#: Overlay windows that no module opens (``live_tab._MODULES`` does not
#: list them): nothing they draw is ever seen, so their texts are left
#: alone.
_NEVER_SHOWN_CLASSES = {
    ("widgets/live_modules/simple.py", "PositionWindow"),
    ("widgets/live_modules/inputs.py", "ThrottleWindow"),
    ("widgets/live_modules/inputs.py", "BrakeWindow"),
    ("widgets/live_modules/inputs.py", "ClutchWindow"),
}

#: Patterns of literals that are deliberately not translated.
_NOT_TRANSLATED_PATTERNS = (
    # Other programs pick the overlay windows by title (OBS window
    # capture, SteamVR): a title that changed with the language would
    # break their scenes.
    (re.compile(r"^LFS (Live|RE) [-—] "), "window title of an overlay module: an identifier"),
)

#: Contexts in which a string is never interface text.
_LOG_RECEIVERS = re.compile(r"^(_?log(ger)?|_?LOG(GER)?|logging|warnings)$")
_NOT_UI_CALLS = {
    "getLogger",
    "setObjectName",
    "setStyleSheet",
    "setProperty",
    "property",
    "ArgumentParser",
    "add_argument",
    "compile",
    "getattr",
    "hasattr",
    "setattr",
    "RuntimeError",
    "ValueError",
    "TypeError",
    "KeyError",
    "OSError",
    "WorkbookError",
    "_failed",
}


@dataclass(frozen=True)
class Found:
    """One string literal of the source, and what the scanner made of it."""

    file: str
    line: int
    text: str
    kind: str  # "translated" | "sink" | "prose" | "dynamic"

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.text!r}"


# ---------------------------------------------------------------------------
# The scanner
# ---------------------------------------------------------------------------

_FIELD = re.compile(r"\{[^{}]*\}")
_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
# The two ends of a tag an f-string cuts in half: ``<span style='color:`` ... ``'>``.
_TAG_HEAD = re.compile(r"<[A-Za-z/][^<>]*$")
_TAG_TAIL = re.compile(r"^[^<>]*>")
_ENTITY = re.compile(r"&[A-Za-z]+;")
_WORD = re.compile(r"[^\W\d_]{2,}")
# A QSS border can also be split at both substitutions in
# f"border: {width}px solid {colour}".
_CSS = re.compile(r"[a-z-]+\s*:\s*[^;{}]+;|\{\s*[a-z-]+\s*:|px solid $")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9_./:\\#*%+-]*$")
_CAMEL = re.compile(r"^_?[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+$")


def _plain(text: str) -> str:
    """``text`` without format fields, markup and entities."""
    text = _TAG.sub(" ", _FIELD.sub(" ", text))
    text = _TAG_TAIL.sub(" ", _TAG_HEAD.sub(" ", text)) if ("<" in text or ">" in text) else text
    return _ENTITY.sub(" ", text)


def _words(text: str) -> list[str]:
    """The words of ``text`` a translator would have to translate."""
    return [word for word in _WORD.findall(_plain(text)) if word not in _NOT_WORDS]


def _needs_translation(text: str) -> bool:
    if text in _NOT_TRANSLATED or any(p.search(text) for p, _why in _NOT_TRANSLATED_PATTERNS):
        return False
    return bool(_words(text))


def _looks_like_prose(text: str) -> bool:
    """Is ``text`` something a person reads, rather than a key or markup?

    Two words in a row, or one capitalised or upper-case word standing
    alone ("Opacity", "AHEAD"). Lower-case single words are keys far
    more often than text ("distance", "left"), so they are not flagged:
    their only guard is the author's ``tr()``.
    """
    if _CSS.search(text):
        return False
    plain = _plain(text).strip()
    words = _words(text)
    if not words:
        return False
    if re.search(r"[^\W\d_]{2,}[ \t]+[^\W\d_]{2,}", plain):
        return True
    if _IDENTIFIER.match(plain) and ("_" in plain or "/" in plain or "." in plain.rstrip(".")):
        return False
    if _CAMEL.match(plain):
        return False
    return len(words) == 1 and words[0][0].isupper() and len(words[0]) >= 3


def _callee(call: ast.Call) -> tuple[str, str]:
    """``(name, receiver)`` of a call: ``("information", "QMessageBox")``."""
    func = call.func
    if isinstance(func, ast.Name):
        return func.id, ""
    if isinstance(func, ast.Attribute):
        receiver = func.value
        if isinstance(receiver, ast.Name):
            return func.attr, receiver.id
        if isinstance(receiver, ast.Attribute):
            return func.attr, receiver.attr
        return func.attr, "?"
    return "", ""


def _sink_positions(call: ast.Call) -> tuple[bool, tuple[int, ...] | None]:
    name, receiver = _callee(call)
    qualified = f"{receiver}.{name}"
    if qualified in _SINKS:
        return True, _SINKS[qualified]
    if name in _SINKS and "." not in name:
        return True, _SINKS[name]
    return False, None


def _text_literals(node: ast.AST) -> Iterator[ast.Constant]:
    """String literals that end up, as text, in the value of ``node``.

    Follows what builds a text (f-strings, ``+``, ``%``, ``a if c else
    b``, ``.format()``, ``.join()``, lists and tuples) and stops at any
    other call: its result is somebody else's text.
    """
    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            yield node
    elif isinstance(node, ast.JoinedStr):
        for part in node.values:
            if isinstance(part, ast.Constant):
                yield from _text_literals(part)
    elif isinstance(node, ast.BinOp):
        yield from _text_literals(node.left)
        if isinstance(node.op, ast.Add):
            yield from _text_literals(node.right)
    elif isinstance(node, ast.IfExp):
        yield from _text_literals(node.body)
        yield from _text_literals(node.orelse)
    elif isinstance(node, ast.BoolOp):
        for value in node.values:
            yield from _text_literals(value)
    elif isinstance(node, ast.List | ast.Tuple):
        for element in node.elts:
            yield from _text_literals(element)
    elif (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"format", "join"}
    ):
        yield from _text_literals(node.func.value)
        if node.func.attr == "join":
            for arg in node.args:
                yield from _text_literals(arg)


def _set_parents(tree: ast.AST) -> None:
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node  # type: ignore[attr-defined]


def _ancestors(node: ast.AST) -> Iterator[ast.AST]:
    parent = getattr(node, "parent", None)
    while parent is not None:
        yield parent
        parent = getattr(parent, "parent", None)


def _assigned_name(node: ast.AST) -> str:
    """Name of the constant a literal is (part of) the value of, or ''."""
    for parent in _ancestors(node):
        if isinstance(parent, ast.Assign) and len(parent.targets) == 1:
            target = parent.targets[0]
            return target.id if isinstance(target, ast.Name) else ""
        if isinstance(parent, ast.AnnAssign):
            return parent.target.id if isinstance(parent.target, ast.Name) else ""
        if isinstance(parent, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
            return ""
    return ""


def _enclosing_function(node: ast.AST) -> str:
    for parent in _ancestors(node):
        if isinstance(parent, ast.FunctionDef | ast.AsyncFunctionDef):
            return parent.name
    return ""


def _enclosing_class(node: ast.AST) -> str:
    for parent in _ancestors(node):
        if isinstance(parent, ast.ClassDef):
            return parent.name
    return ""


def _never_text(node: ast.Constant) -> bool:
    """Is the literal in a place whose strings are never shown?"""
    parent = getattr(node, "parent", None)
    if isinstance(parent, ast.Expr):  # docstring
        return True
    if isinstance(parent, ast.Compare | ast.Subscript):  # a key being looked up
        return True
    if isinstance(parent, ast.Dict) and any(key is node for key in parent.keys):
        return True
    for ancestor in _ancestors(node):
        if isinstance(ancestor, ast.Raise | ast.Assert):
            return True
        if isinstance(ancestor, ast.Call):
            name, receiver = _callee(ancestor)
            if name in _NOT_UI_CALLS or _LOG_RECEIVERS.match(receiver):
                return True
        if isinstance(ancestor, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            break
    return False


def _bilingual_constants(tree: ast.AST) -> set[str]:
    """Module constants with one variant per supported translation."""
    names = {
        target.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    }
    variants = {f"_{lang.upper()}" for lang in i18n.AVAILABLE_LANGS if lang != "en"}
    return {
        key
        for name in names
        if all(name + suffix in names for suffix in variants)
        for key in (name, *(name + suffix for suffix in variants))
    }


def scan_file(path: Path, root: Path) -> list[Found]:
    """Every literal of ``path`` that is, or looks like, interface text."""
    rel = path.relative_to(root).as_posix()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    _set_parents(tree)
    found: list[Found] = []
    seen: set[int] = set()
    bilingual = _bilingual_constants(tree)

    # 1. Literals that are translated or marked; dynamic tr() calls.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name, _receiver = _callee(node)
        if name not in _TRANSLATING | _MARKING or not node.args:
            continue
        first = node.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            found.append(Found(rel, node.lineno, first.value, "translated"))
        else:
            found.append(Found(rel, node.lineno, ast.unparse(node), "dynamic"))
        for inner in ast.walk(node):
            seen.add(id(inner))

    # 2. Literals handed to a call that shows text.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or id(node) in seen:
            continue
        is_sink, positions = _sink_positions(node)
        if not is_sink:
            continue
        arguments = [
            arg for index, arg in enumerate(node.args) if positions is None or index in positions
        ]
        arguments += [kw.value for kw in node.keywords if kw.arg in _TEXT_KEYWORDS]
        for argument in arguments:
            for literal in _text_literals(argument):
                if id(literal) in seen:
                    continue
                seen.add(id(literal))
                if _needs_translation(literal.value):
                    found.append(Found(rel, literal.lineno, literal.value, "sink"))

    # 3. Anything else that reads like text.
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
            continue
        if id(node) in seen or _never_text(node):
            continue
        constant = _assigned_name(node)
        if constant == "__all__" or (rel, constant) in _NOT_TEXT_CONSTANTS:
            continue
        if (rel, _enclosing_function(node)) in _NOT_TEXT_FUNCTIONS:
            continue
        if (rel, _enclosing_class(node)) in _NEVER_SHOWN_CLASSES:
            continue
        if constant in bilingual:
            # A text kept in both languages side by side (``_GUIDE`` and
            # ``_GUIDE_ES``), chosen by language where it is shown.
            continue
        parent = getattr(node, "parent", None)
        direct_argument = isinstance(parent, ast.Call | ast.keyword)
        if not _needs_translation(node.value) or not _looks_like_prose(node.value):
            continue
        if direct_argument and not re.search(r"[^\W\d_]{2,}[ \t]+[^\W\d_]{2,}", node.value):
            # A lone word passed to an ordinary function: a font, a
            # format, a style name. Sentences are flagged wherever
            # they are.
            continue
        found.append(Found(rel, node.lineno, node.value, "prose"))
    return found


#: Files of the package that hold no interface text of their own.
_SKIPPED_FILES = {
    "i18n.py": "the Spanish table itself",
    "i18n_fr.py": "French catalogue validated against the same source keys",
    "i18n_de.py": "German catalogue validated against the same source keys",
    "i18n_it.py": "Italian catalogue validated against the same source keys",
    "i18n_pt.py": "Portuguese catalogue validated against the same source keys",
    "i18n_ru.py": "Russian catalogue validated against the same source keys",
    "i18n_zh.py": "Chinese catalogue validated against the same source keys",
    "i18n_tr.py": "Turkish catalogue validated against the same source keys",
    "theme.py": "style sheets and colours",
}


def scan_studio(root: Path = STUDIO) -> list[Found]:
    found: list[Found] = []
    for path in sorted(root.rglob("*.py")):
        if path.relative_to(root).as_posix() in _SKIPPED_FILES:
            continue
        found.extend(scan_file(path, root))
    return found


def _command_line_only(item: Found) -> bool:
    """``__main__.py`` builds the command line before any window exists."""
    return item.file == "__main__.py" and item.kind == "prose"


@pytest.fixture(scope="module")
def scanned() -> list[Found]:
    return scan_studio()


# ---------------------------------------------------------------------------
# (a) every translated text has its Spanish entry
# ---------------------------------------------------------------------------


def test_the_scanner_finds_the_interface(scanned):
    """A scanner that finds nothing would pass every test below."""
    translated = {item.text for item in scanned if item.kind == "translated"}
    assert len(translated) > 400
    assert {"Captures", "NO DATA", "Opacity", "Save as…"} <= translated


_SAMPLE = '''
"""A module docstring with several words is not interface text."""
import logging

from PySide6.QtWidgets import QLabel, QMessageBox, QPushButton

from .i18n import tr, tr_noop

log = logging.getLogger(__name__)
_KEY = "overlay/locked"
TITLES = {"file": tr_noop("Marked title")}


class Panel:
    LABEL = "AHEAD"
    COLUMN = "speed_ms"
    FONT = QFont("Segoe UI", 9)

    def build(self, name, n):
        QLabel(tr("Translated label"))
        QLabel("Plain label")
        QPushButton(f"Open {name}")
        self.box.setToolTip("A tooltip nobody translated")
        self.box.setSuffix(" km/h")
        self.box.setText(f"<span style='color:{name}'>{n:.1f} ms</span>")
        self.combo.addItem(tr("Shown"), "stored_value")
        self.plot.setLabel("left", "Speed", units="m/s")
        QMessageBox.warning(self, tr("Title"), "Something failed: " + name)
        log.warning("not for the user: %s", name)
        self.status = "A sentence kept for later."
        self.title = tr(TITLES["file"])
        if name == "Some Name":
            raise ValueError("an exception text is not translated")
        return {"Key Name": 1}[name]
'''


def test_the_scanner_tells_text_from_the_rest(tmp_path):
    """What must be flagged is, and what must not is not."""
    (tmp_path / "sample.py").write_text(_SAMPLE, encoding="utf-8")
    found = scan_file(tmp_path / "sample.py", tmp_path)
    by_kind: dict[str, set[str]] = {}
    for item in found:
        by_kind.setdefault(item.kind, set()).add(item.text)
    assert by_kind["translated"] == {"Marked title", "Translated label", "Shown", "Title"}
    assert by_kind["dynamic"] == {"tr(TITLES['file'])"}
    assert by_kind["sink"] == {
        "Plain label",
        "Open ",
        "A tooltip nobody translated",
        "Speed",
        "Something failed: ",
    }
    assert by_kind["prose"] == {"AHEAD", "A sentence kept for later."}


def test_every_translated_text_has_a_spanish_entry(scanned):
    missing = sorted(
        {str(item) for item in scanned if item.kind == "translated" and item.text not in _ES}
    )
    assert missing == [], "texts passed to tr() without a Spanish entry"


def test_dynamic_tr_calls_are_accounted_for(scanned):
    """``tr(variable)`` is only as good as the table its values come from."""
    dynamic = {(item.file, item.text) for item in scanned if item.kind == "dynamic"}
    assert dynamic - set(_DYNAMIC_TR) == set(), "say where the texts of these calls are marked"
    assert set(_DYNAMIC_TR) - dynamic == set(), "these tr(variable) calls are gone"


# ---------------------------------------------------------------------------
# (b) no interface text bypasses tr()
# ---------------------------------------------------------------------------


def test_no_interface_text_bypasses_tr(scanned):
    outside = sorted(
        str(item)
        for item in scanned
        if item.kind in {"sink", "prose"} and not _command_line_only(item)
    )
    assert outside == [], (
        "interface texts that do not go through tr(): wrap them in tr() (or tr_noop() for a "
        "constant translated where it is shown) and add the Spanish entry"
    )


def test_bilingual_constants_are_found():
    """The help pages kept in both languages are what the scanner exempts."""
    tree = ast.parse((STUDIO / "widgets" / "help_dialog.py").read_text(encoding="utf-8"))
    assert _bilingual_constants(tree) == {
        "_APP_GUIDE",
        "_APP_GUIDE_ES",
        "_APP_GUIDE_FR",
        "_APP_GUIDE_DE",
        "_APP_GUIDE_IT",
        "_APP_GUIDE_PT",
        "_APP_GUIDE_RU",
        "_APP_GUIDE_ZH",
        "_APP_GUIDE_TR",
        "_DATA_SOURCES",
        "_DATA_SOURCES_ES",
        "_DATA_SOURCES_FR",
        "_DATA_SOURCES_DE",
        "_DATA_SOURCES_IT",
        "_DATA_SOURCES_PT",
        "_DATA_SOURCES_RU",
        "_DATA_SOURCES_ZH",
        "_DATA_SOURCES_TR",
    }


def test_the_allow_lists_are_still_needed():
    """An exemption nobody uses any more is a hole in the check."""
    literals: set[str] = set()
    constants: set[tuple[str, str]] = set()
    for path in sorted(STUDIO.rglob("*.py")):
        rel = path.relative_to(STUDIO).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                literals.add(node.value)
            elif isinstance(node, ast.Assign):
                constants |= {(rel, t.id) for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                constants.add((rel, node.target.id))
    functions = {
        (path.relative_to(STUDIO).as_posix(), node.name)
        for path in sorted(STUDIO.rglob("*.py"))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.FunctionDef)
    }
    assert set(_NOT_TRANSLATED) - literals == set()
    assert set(_NOT_TEXT_CONSTANTS) - constants - _MOVING_OUT_CONSTANTS == set()
    assert set(_NOT_TEXT_FUNCTIONS) - functions == set()
    for pattern, _why in _NOT_TRANSLATED_PATTERNS:
        assert any(pattern.search(text) for text in literals), pattern.pattern
    assert all((STUDIO / name).is_file() for name in _SKIPPED_FILES)


# ---------------------------------------------------------------------------
# (c) no Spanish entry is left behind
# ---------------------------------------------------------------------------


def _translator_literals(path: Path) -> set[str]:
    """Literals a module passes to the translator it is given, or marks."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (
            isinstance(node, ast.Call)
            and _callee(node)[0] in _TRANSLATING | _MARKING
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            found.add(node.args[0].value)
    return found


def test_every_spanish_entry_is_used(scanned):
    used = {item.text for item in scanned if item.kind == "translated"}
    # The channel registry translates its tooltip headings with the
    # translator Studio hands it.
    used |= _translator_literals(PACKAGE / "telemetry" / "channels.py")
    unused = sorted(set(_ES) - used)
    assert unused == [], "Spanish entries no code uses any more"


# ---------------------------------------------------------------------------
# The entries themselves
# ---------------------------------------------------------------------------


def _fields(text: str) -> set[str] | None:
    try:
        return {name for _lit, name, _spec, _conv in string.Formatter().parse(text) if name}
    except ValueError:  # a lone brace: not a format string
        return None


#: Texts that read the same in Spanish: names, symbols, abbreviations.
_SAME_IN_SPANISH = {
    "Pole",
    "Pole {time} · {who}",
    "Aurora",  # Studio skin
    "Rally",  # Studio skin
    "Skin",
    "Skins…",
    "TV",
    "Auto",
    " (ref)",
    "Crew Chief",  # the names of two programs
    "Delta",
    "Monitor",
    "Manual",  # connection method
    "Norm.",
    "No",
    "Overlay",
    "Pos",
    "Radar",
    "SPB",
    "SimHub",
    "Horizontal",
    "Vertical",
    "pp",  # percentage points
    "total",
}


@pytest.mark.parametrize("language_code", sorted(set(i18n.AVAILABLE_LANGS) - {"en"}))
def test_catalogue_covers_the_same_sources(language_code):
    entries = i18n.catalogue(language_code)
    assert entries.keys() == _ES.keys()
    assert all(value.strip() for value in entries.values())


@pytest.mark.parametrize("language_code", sorted(set(i18n.AVAILABLE_LANGS) - {"en"}))
def test_placeholders_survive_translation(language_code):
    for source, translation in i18n.catalogue(language_code).items():
        wanted = _fields(source)
        if wanted is None:
            continue
        assert _fields(translation) == wanted, source
        # Positional fields ({0}, {1}) and their format specs too.
        assert sorted(_FIELD.findall(translation)) == sorted(_FIELD.findall(source)), source


@pytest.mark.parametrize("language_code", sorted(set(i18n.AVAILABLE_LANGS) - {"en"}))
def test_markup_and_layout_survive_translation(language_code):
    for source, translation in i18n.catalogue(language_code).items():
        assert sorted(_TAG.findall(translation)) == sorted(_TAG.findall(source)), source
        assert translation.count("\n") == source.count("\n"), source
        # Leading and trailing blanks glue texts together.
        assert len(source) - len(source.lstrip(" ")) == len(translation) - len(
            translation.lstrip(" ")
        )
        assert len(source) - len(source.rstrip(" ")) == len(translation) - len(
            translation.rstrip(" ")
        )
        assert source.endswith("…") == translation.endswith("…"), source
        assert source.endswith(":") == translation.endswith(":"), source
        # A menu accelerator ("&File") stays one.
        assert bool(re.search(r"&\w", _ENTITY.sub("", source))) == bool(
            re.search(r"&\w", _ENTITY.sub("", translation))
        ), source


def test_spanish_entries_are_spanish():
    untranslated = sorted(
        source
        for source, spanish in _ES.items()
        if source == spanish and source not in _SAME_IN_SPANISH and _words(source)
    )
    assert untranslated == [], "entries whose Spanish text is the English one"
    assert _SAME_IN_SPANISH - set(_ES) == set()


@pytest.mark.parametrize("language_code", sorted(i18n.AVAILABLE_LANGS))
def test_studio_skin_names_and_modes_are_distinct(language_code):
    """Keep the saved skin keys language-independent and avoid ambiguous menu labels."""
    from lfs_telemetry.studio.skins import DEFAULT_SKIN, SKIN_NAMES

    labels = {key: i18n.tr(name, language=language_code) for key, name in SKIN_NAMES.items()}
    assert labels[DEFAULT_SKIN] == "LFS Race Engineer"
    assert labels["cesav"] == "CESAV"
    assert len({name.casefold() for name in labels.values()}) == len(SKIN_NAMES)
    # "Light" on its own means a minor impact in Observer.
    modes = {i18n.tr(key, language=language_code) for key in ("Dark mode", "Light mode")}
    assert len(modes) == 2
    assert i18n.tr("Light", language=language_code) not in modes


def _all_spanish_texts() -> Iterator[tuple[str, str]]:
    """Every Spanish text Studio can show: interface, channels and help."""
    yield from ((f"studio:{key[:40]}", value) for key, value in _ES.items())
    tables = {name: getattr(i18n_es, name) for name in i18n_es.__all__}
    # The focus notes of the wheel channels and of the groups live next
    # to their English originals.
    tables |= {
        name: getattr(channel_interpretations, name)
        for name in ("_FOCUS_BY_SUFFIX_ES", "_FOCUS_BY_PATTERN_ES", "_FOCUS_BY_GROUP_ES")
    }
    for name, table in tables.items():
        rows = table.items() if isinstance(table, dict) else table
        for key, value in rows:
            for text in value if isinstance(value, tuple) else (value,):
                yield f"{name}:{key[:40]}", text
    from lfs_telemetry.studio.widgets import help_dialog

    yield "help_dialog._APP_GUIDE_ES", help_dialog._APP_GUIDE_ES
    yield "help_dialog._DATA_SOURCES_ES", help_dialog._DATA_SOURCES_ES


def test_questions_and_exclamations_open_and_close():
    for where, text in _all_spanish_texts():
        assert text.count("?") == text.count("¿"), where
        assert text.count("!") == text.count("¡"), where


#: One vocabulary: wordings that were in use for the same thing, and the
#: term of the glossary (top of ``studio/i18n.py``) that replaces them.
_RETIRED_WORDINGS = {
    r"\btasas? de (guiñada|balanceo|cabeceo)": "velocidad de guiñada / balanceo / cabeceo",
    r"\bpit\b|pit-lane": "boxes, calle de boxes",
    r"\bworkbooks?\b|\bworksheets?\b": "libro de trabajo, hoja",
    r"hojas? de trabajo": "hoja",
    r"\btarjetas?\b": "componente",
    r"\brefrescar\b": "actualizar",
    r"\bcolapsar\b": "contraer",
    r"\bderrape lateral\b|\bángulo de deslizamiento\b": "deriva",
    r"\bbordillos?\b|\bkerbs?\b": "piano",
    r"\bcamber\b": "caída",
    r"\boffset\b": "desplazamiento",
    r"\bgráficos?\b": "gráfica",
    r"\bsólo\b": "solo",
    r"\bhuecos?\b": "diferencia (gap)",
    r"(?<!\()\bslip( ratio)?\b": "deslizamiento longitudinal (the English term only in brackets)",
    r"\bentrenamientos?\b": "práctica (the word LFS uses)",
}


def test_one_vocabulary():
    for where, text in _all_spanish_texts():
        for pattern, preferred in _RETIRED_WORDINGS.items():
            found = re.search(pattern, text, flags=re.IGNORECASE)
            assert found is None, f"{where}: {found.group(0)!r} (the glossary says: {preferred})"


def test_the_two_tables_agree():
    """A text present in both tables has one Spanish wording."""
    channel_tables = {
        **i18n_es._GROUP_ES_FALLBACK,
        **i18n_es._LABEL_ES_FALLBACK,
        **i18n_es._DESCRIPTION_ES_FALLBACK,
    }
    differing = {
        source: (_ES[source], spanish)
        for source, spanish in channel_tables.items()
        if source in _ES and _ES[source] != spanish
    }
    assert differing == {}


def test_every_channel_has_a_spanish_label():
    """The channel tree shows these labels: none may fall back to English."""
    same = {"RPM", "Turbo", "tan(α)", "Pos. X", "Pos. Y", "Pos. Z", "Vel. Z"}
    wheel = re.compile(r" (FL|FR|RL|RR)$")
    for column, info in CHANNELS.items():
        text = info.localized(language="es")
        assert text.group == i18n_es._GROUP_ES_FALLBACK[info.group], column
        if wheel.sub("", info.label) not in same:
            assert text.label != info.label, column
    assert same <= {wheel.sub("", info.label) for info in CHANNELS.values()}


# ---------------------------------------------------------------------------
# With a running application
# ---------------------------------------------------------------------------


@pytest.fixture
def language(qapp):
    """Switch the interface language for one test, whatever the system's."""

    def switch(code: str) -> None:
        i18n.set_language(code)
        i18n.install_translator(qapp)

    yield switch
    # The settings of the test are gone with it: back to the system's.
    from lfs_telemetry.lfs_paths import settings

    settings().remove(i18n._SETTINGS_KEY)
    i18n.install_translator(qapp)


def test_capitals_keep_the_dot_of_the_turkish_i(language):
    """An overlay title in capitals: "Pist haritası" is PİST HARİTASI, not PIST HARITASI."""
    language("tr")
    assert i18n.upper(i18n.tr("Track map")) == "PİST HARİTASI"
    assert i18n.upper("ışık") == "IŞIK"
    language("en")
    assert i18n.upper(i18n.tr("Track map")) == "TRACK MAP"
    assert i18n.upper("pit") == "PIT"


def test_tr_follows_the_installed_language(language):
    language("es")
    assert i18n.current_language() == "es"
    assert i18n.tr("Captures") == "Capturas"
    assert i18n.tr("A text nobody translated") == "A text nobody translated"
    language("en")
    assert i18n.current_language() == "en"
    assert i18n.tr("Captures") == "Captures"


@pytest.mark.parametrize(
    ("code", "yes", "cancel"),
    [
        ("es", "Sí", "Cancelar"),
        ("fr", "Oui", "Annuler"),
        ("de", "Ja", "Abbrechen"),
        ("it", "Sì", "Annulla"),
        ("pt", "Sim", "Cancelar"),
        ("ru", "Да", "Отмена"),
        ("zh", "是(Y)", "取消"),
        ("tr", "Evet", "İptal"),
    ],
)
def test_qt_own_buttons_are_translated(language, code, yes, cancel):
    """Yes, No, Cancel and the standard dialogs come from Qt's own catalogue."""
    from PySide6.QtCore import QCoreApplication, QLibraryInfo
    from PySide6.QtWidgets import QMessageBox

    folder = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
    qt_code = {"pt": "pt_BR", "zh": "zh_CN"}.get(code, code)
    if not (folder / f"qtbase_{qt_code}.qm").is_file():
        pytest.skip(f"this PySide6 installation has no qtbase_{qt_code}.qm in {folder}")

    language(code)
    assert QCoreApplication.translate("QPlatformTheme", "Cancel") == cancel
    box = QMessageBox(QMessageBox.Icon.Question, "t", "x")
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
    try:
        assert box.button(QMessageBox.StandardButton.Yes).text().replace("&", "") == yes
        assert box.button(QMessageBox.StandardButton.Cancel).text() == cancel
    finally:
        box.deleteLater()

    language("en")
    assert QCoreApplication.translate("QPlatformTheme", "Cancel") == "Cancel"


def test_translator_answers_each_context_from_the_right_place(qapp):
    """Studio's texts from the table, Qt's from its catalogue, the rest untouched."""
    from PySide6.QtCore import QTranslator

    class Catalogue(QTranslator):
        """Takes its arguments as text only, like the newer PySide6."""

        def translate(self, context, sourceText, disambiguation=None, n=-1):
            if not isinstance(context, str) or not isinstance(sourceText, str):
                raise TypeError("called with wrong argument types")
            known = {("CloseButton", "Close Tab"): "Cerrar pestaña", ("QShortcut", "Del"): "Supr"}
            return known.get((context, sourceText), "")

    table = {"Delete": "Eliminar", "Del": "Borrar"}
    translator = i18n.DictTranslator(table, qt_catalogue=Catalogue())
    assert translator.translate("app", "Delete") == "Eliminar"
    assert translator.translate(b"app", b"Delete") == "Eliminar"
    assert translator.translate("app", "Not in the table") == "Not in the table"
    # Qt's own texts: its catalogue, and never the table (a key name is not our button).
    assert translator.translate("QShortcut", "Del") == "Supr"
    assert translator.translate("QShortcut", "Delete") == "Delete"
    assert translator.translate("CloseButton", "Close Tab") == "Cerrar pestaña"
    assert translator.translate(b"CloseButton", b"Close Tab") == "Cerrar pestaña"
    # A context that is neither (self.tr() of a widget, a library): the table.
    assert translator.translate("MainWindow", "Delete") == "Eliminar"
    # Without Qt's catalogue (not installed), Qt's texts stay in English.
    assert i18n.DictTranslator(table).translate("QShortcut", "Delete") == "Delete"


def test_the_table_does_not_answer_for_qt(language):
    """Qt asks every translator: ours must leave Qt's own texts alone."""
    from PySide6.QtCore import QCoreApplication

    language("es")
    assert "Delete" in _ES
    # A key name in a shortcut, not our "Delete" button.
    assert QCoreApplication.translate("QShortcut", "Delete") != _ES["Delete"]


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        ("fr_CA", "fr"),
        ("de_AT", "de"),
        ("es_MX", "es"),
        ("it_IT", "it"),
        ("ru_RU", "ru"),
        ("pt_PT", "pt"),
        ("pt_BR", "pt"),
        ("zh_CN", "zh"),
        ("tr_TR", "tr"),
        ("nl_NL", "en"),
    ],
)
def test_language_default_and_explicit_choice(monkeypatch, locale, expected):
    from unittest.mock import Mock

    settings = Mock()
    settings.value.return_value = ""
    system = Mock()
    system.system.return_value.name.return_value = locale
    monkeypatch.setattr(i18n, "QLocale", system)
    monkeypatch.setattr(i18n, "app_settings", lambda: settings)
    assert i18n.preferred_language() == expected
    settings.value.return_value = "de"
    assert i18n.preferred_language() == "de"


def test_changing_the_language_does_not_mix_two_languages(language):
    """The choice is saved; what is on screen keeps its language until restart."""
    language("es")
    i18n.set_language("en")
    assert i18n.preferred_language() == "en"
    assert i18n.current_language() == "es"
    assert i18n.tr("Captures") == "Capturas"
    assert i18n.channel_label("beta_deg") == "Deriva β"


def test_create_app_follows_the_language_setting(qapp):
    """``create_app`` puts the application in the language that is set.

    It may skip the work when nothing changed, but what it compares must
    be the setting (``preferred_language``): ``current_language`` is the
    language already installed, which never differs from itself.
    """
    from lfs_telemetry.lfs_paths import settings
    from lfs_telemetry.studio.app import create_app

    try:
        for code, captures in (
            ("es", "Capturas"),
            ("fr", "Captures"),
            ("de", "Aufnahmen"),
            ("en", "Captures"),
            ("es", "Capturas"),
        ):
            i18n.set_language(code)
            assert create_app([sys.argv[0]]) is qapp
            assert i18n.current_language() == code, (
                "create_app did not install the language that is set: it must compare "
                "its last language with i18n.preferred_language(), not current_language()"
            )
            assert i18n.tr("Captures") == captures
    finally:
        settings().remove(i18n._SETTINGS_KEY)
        create_app([sys.argv[0]])


def test_installing_the_same_language_again_changes_nothing(language, qapp):
    """Swapping translators makes every widget retranslate: not done for nothing."""
    language("es")
    installed = i18n._translator
    assert installed is not None
    i18n.install_translator(qapp)
    assert i18n._translator is installed
    language("en")
    assert i18n._translator is None
    i18n.install_translator(qapp)
    assert i18n._translator is None and i18n.tr("Captures") == "Captures"


def test_channel_labels_follow_the_language(language):
    language("es")
    assert i18n.channel_label("accel_long_mps2") == "Acel. long."
    assert i18n.channel_label("wheel_FL_tyre_lat_force_n").endswith(" FL")
    assert i18n.channel_label("wheel_FL_tyre_lat_force_n") != "Tyre lat. force FL"
    assert i18n.channel_label("not_a_channel") == "not_a_channel"
    language("en")
    assert i18n.channel_label("accel_long_mps2") == "Long. accel"


def test_restart_command_runs_the_same_program(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["whatever", "C:/laps"])
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    assert i18n.restart_command() == [sys.executable, "-m", "lfs_telemetry.studio", "C:/laps"]
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert i18n.restart_command() == [sys.executable, "C:/laps"]


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    from lfs_telemetry.studio.main_window import MainWindow
    from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs

    opened = forbid_modal_dialogs(monkeypatch)
    workspace = tmp_path / "captures"
    workspace.mkdir()
    win = MainWindow(workspace)
    yield win
    dispose(win)
    assert opened == []


def test_language_menu_uses_native_names_and_saves_the_selected_language(
    language, window, monkeypatch
):
    from PySide6.QtWidgets import QMessageBox

    asked: list[str] = []

    def answer_no(_parent, _title, text, *_args, **_kwargs):
        asked.append(text)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", staticmethod(answer_no))
    labels = {code: action.text() for code, action in window._lang_actions.items()}
    assert labels == {
        "en": "English",
        "es": "Español",
        "fr": "Français",
        "de": "Deutsch",
        "it": "Italiano",
        "pt": "Português",
        "ru": "Русский",
        "zh": "简体中文",
        "tr": "Türkçe",
    }
    for code, action in window._lang_actions.items():
        action.trigger()
        assert i18n.preferred_language() == code
        assert [key for key, item in window._lang_actions.items() if item.isChecked()] == [code]
        if code != i18n.current_language():
            assert labels[code] in asked.pop(), "the question names it as the menu does"
    assert not asked


def test_language_menu_offers_to_restart(language, window, monkeypatch):
    """Choosing a language saves it and offers a restart; "no" changes nothing on screen."""
    from PySide6.QtWidgets import QMessageBox

    asked: list[str] = []
    restarted: list[bool] = []

    def answer_no(_parent, _title, text, *_args, **_kwargs):
        asked.append(text)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", staticmethod(answer_no))
    monkeypatch.setattr(i18n, "restart_application", lambda: restarted.append(True) or True)

    shown = i18n.current_language()
    other = "en" if shown == "es" else "es"
    title = window.windowTitle()
    menu_text = window.menuBar().actions()[0].text()

    window._action_set_language(other)

    assert len(asked) == 1
    assert i18n.preferred_language() == other
    assert i18n.current_language() == shown
    assert window._lang_actions[other].isChecked()
    assert not window._lang_actions[shown].isChecked()
    assert (window.windowTitle(), window.menuBar().actions()[0].text()) == (title, menu_text)
    assert restarted == []

    # Back to the language on screen: nothing to restart, nothing to ask.
    window._action_set_language(shown)
    assert len(asked) == 1
    assert i18n.preferred_language() == shown


def test_language_menu_restarts_on_yes(language, window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    restarted: list[bool] = []
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *_a, **_k: QMessageBox.StandardButton.Yes)
    )
    monkeypatch.setattr(i18n, "restart_application", lambda: restarted.append(True) or True)
    window.show()
    other = "en" if i18n.current_language() == "es" else "es"

    window._action_set_language(other)

    assert restarted == [True]
    assert not window.isVisible()


_VIDEO_HINTS = (
    "Open the address above on one device. In the {view} panel on Session, enter the code and "
    "press Connect within five minutes.",
    "Click {button} within five minutes and the video connects by itself. In a page that is "
    "already open, enter the code in the {view} panel on Session.",
)


@pytest.mark.parametrize("language_code", sorted(i18n.AVAILABLE_LANGS))
def test_the_hints_of_the_video_code_name_the_view_of_the_page_as_the_page_does(language_code):
    """They sent the reader to Overview, a name that the page gave up for Session."""
    source = (STUDIO / "widgets" / "observer_tab.py").read_text(encoding="utf-8")
    session = i18n.tr("Session", language=language_code)
    for hint in _VIDEO_HINTS:
        assert hint in source
        assert session in i18n.tr(hint, language=language_code)


def test_the_captions_of_session_info_are_all_in_the_language(qapp, language):
    """LAP was translated and the delta beside it read "DELTA" in every language."""
    from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
    from lfs_telemetry.studio.widgets.live_modules import SessionInfoWindow
    from tests.studio._live_fixtures import dispose, real_snapshot

    language("ru")
    source = LiveDataSource()
    win = SessionInfoWindow(source)
    try:
        drawn: list[str] = []
        draw = win._draw_text

        def observe(p, box, flags, text, font, colour):
            drawn.append(text)
            draw(p, box, flags, text, font, colour)

        win._draw_text = observe
        source.feed(real_snapshot())
        win.render_to_image()

        assert "КРУГ" in drawn, drawn
        assert "ДЕЛЬТА" in drawn and "DELTA" not in drawn, drawn
    finally:
        dispose(win)
