"""The names vulture is told to leave alone are names the code still has.

``tools/vulture_allowlist.py`` says of itself: "Remove an entry when the
code it names goes". vulture matches by name alone, so an entry that
outlives its code would hide the next piece of dead code with that name.
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ALLOWLIST = REPO / "tools" / "vulture_allowlist.py"
SOURCE = REPO / "src" / "lfs_telemetry"


def _allowed() -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(ALLOWLIST.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.Name) and node.id != "_":
            names.add(node.id)
    return names


def _defined() -> set[str]:
    """Every name the code gives to something: what vulture can report."""
    names: set[str] = set()
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
                names.add(node.name)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                names.add(node.id)
            elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                names.add(node.attr)
            elif isinstance(node, ast.arg):
                names.add(node.arg)
            elif isinstance(node, ast.alias):
                names.add((node.asname or node.name).split(".")[0])
    return names


def test_the_list_has_names():
    assert len(_allowed()) > 100


def test_every_name_left_alone_is_still_in_the_code():
    assert sorted(_allowed() - _defined()) == []
