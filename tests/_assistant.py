"""What the tests of the assistant share: leave to read, and how something is asked."""

from __future__ import annotations

import json
import time
from pathlib import Path

from lfs_telemetry.app import assistant_link as link
from lfs_telemetry.app.assistant_protocol import problem
from lfs_telemetry.app.assistant_tools import Reader, tools

#: What a client takes without cutting it or putting it away in a file.
MOST_CHARACTERS = 25_000


def allow(workspace: Path, **studio) -> None:
    """Studio, open or not, with leave given to the assistant."""
    state = {"allowed": True, "workspace": str(workspace), "language": "es"}
    if studio:
        state["studio"] = {"at": time.time(), **studio}
    assert link.write(link.STATE, state)


def ask(name: str, reader: Reader | None = None, **arguments) -> dict:
    tool = next(tool for tool in tools(reader or Reader()) if tool.name == name)
    assert problem(tool.schema(), arguments) == ""
    text = tool.run(arguments)
    assert len(text) < MOST_CHARACTERS, (name, len(text))
    return json.loads(text)


def rows(table: dict) -> list[dict]:
    assert all(len(row) == len(table["columns"]) for row in table["rows"])
    return [dict(zip(table["columns"], row, strict=True)) for row in table["rows"]]
