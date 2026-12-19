"""Every text of the analysis tabs and dialogs has its Spanish entry.

A ``tr("...")`` call whose text is not in the Spanish table shows English
in the Spanish interface without any error. The check reads the source,
so it does not depend on the language the tests run in.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

import lfs_telemetry.studio as studio
from lfs_telemetry.studio.i18n import _ES

# Modules in which every ``tr()`` text is translated. Add a module here
# once it is complete; a text added to one of them without its entry
# fails the test.
_COMPLETE = (
    "widgets/stint_tab.py",
    "widgets/sectors_tab.py",
    "widgets/dampers_tab.py",
    "widgets/help_dialog.py",
    "widgets/lfs_config_dialog.py",
    "widgets/manual_dialog.py",
    "widgets/center_tabs.py",
    "widgets/channels_dock.py",
    "widgets/capture_bar.py",
    "widgets/capture_settings_dialog.py",
)


def _tr_texts(path: Path) -> list[tuple[int, str]]:
    """``(line, text)`` of every ``tr("literal")`` call in ``path``."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "tr"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            found.append((node.lineno, node.args[0].value))
    return found


@pytest.mark.parametrize("module", _COMPLETE)
def test_every_text_has_a_spanish_entry(module):
    path = Path(studio.__file__).parent / module
    texts = _tr_texts(path)
    assert texts, f"{module} has no tr() call: is the path right?"
    missing = [f"{module}:{line}: {text!r}" for line, text in texts if text not in _ES]
    assert missing == []


def test_placeholders_survive_translation():
    """A translation must take the same ``{fields}`` as its source text."""
    import string

    def fields(text: str) -> set[str]:
        return {name for _lit, name, _spec, _conv in string.Formatter().parse(text) if name}

    for module in _COMPLETE:
        for line, text in _tr_texts(Path(studio.__file__).parent / module):
            try:
                wanted = fields(text)
            except ValueError:
                continue  # not a format string (a lone brace)
            assert fields(_ES[text]) == wanted, f"{module}:{line}: {text!r}"
