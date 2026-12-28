"""What Studio and the server of the assistant share: four small files in the user's profile.

``state.json`` is Studio's: whether an assistant may read, the folder of the
laps and what is open. The server reads it before every answer, so leave taken
away counts at once, and laps can be read with Studio closed. ``seen.json`` is
the server's: who asked last and when, for Studio to show it. ``show.json`` is
what the user asked the assistant to open in Studio, and ``shown.json`` what
Studio did about it.

A file is written whole beside its place and then moved there, so that nobody
reads half of one. Several servers can run at once, one for each conversation:
the last to write is the one that is seen.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import time
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .. import user_dirs

_LOG = logging.getLogger(__name__)

STATE = "state.json"
SEEN = "seen.json"
SHOW = "show.json"
SHOWN = "shown.json"

#: Studio writes its state at least this often (s) while it is open ...
HEARTBEAT_S = 5.0
#: ... and one older than this is of a Studio that is closed.
_SILENCE_S = 3 * HEARTBEAT_S
#: How long the server waits (s) for Studio to open what it was asked to.
SHOW_WAIT_S = 4.0


def folder() -> Path:
    return user_dirs.data_dir() / "assistant"


def read(name: str) -> dict[str, Any]:
    """The file *name*, or nothing at all when it is missing or is not what it should be."""
    try:
        content = json.loads((folder() / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return content if isinstance(content, dict) else {}


def write(name: str, content: Mapping[str, Any]) -> bool:
    """Put *content* in the file *name*. ``False`` when it could not be written."""
    target = folder() / name
    draft = target.with_name(f"{name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        draft.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        for attempt in range(5):
            try:
                os.replace(draft, target)
                return True
            except PermissionError:
                # Windows: whoever is reading the old one holds it for an instant.
                if attempt == 4:
                    raise
                time.sleep(0.02)
    except OSError:
        _LOG.warning("could not write %s", name, exc_info=True)
        with contextlib.suppress(OSError):
            draft.unlink()
    return False


def forget(name: str) -> None:
    with contextlib.suppress(OSError):
        (folder() / name).unlink()


def studio(state: Mapping[str, Any], now: float) -> dict[str, Any] | None:
    """What *state* says is open in Studio, or ``None`` when Studio is closed."""
    said = state.get("studio")
    at = said.get("at") if isinstance(said, dict) else None
    if not isinstance(said, dict) or not isinstance(at, (int, float)):
        return None
    return said if abs(now - at) <= _SILENCE_S else None


def ask_to_show(request: Mapping[str, Any]) -> str:
    """Ask Studio to open something. Returns what it answered, or ``""`` when it did not."""
    ident = uuid.uuid4().hex
    forget(SHOWN)
    if not write(SHOW, {"id": ident, **request}):
        return ""
    limit = time.monotonic() + SHOW_WAIT_S
    while time.monotonic() < limit:
        answer = read(SHOWN)
        if answer.get("id") == ident:
            return str(answer.get("text") or "")
        time.sleep(0.05)
    forget(SHOW)  # Studio is not listening: it must not find this later.
    return ""


__all__ = [
    "HEARTBEAT_S",
    "SEEN",
    "SHOW",
    "SHOWN",
    "SHOW_WAIT_S",
    "STATE",
    "ask_to_show",
    "folder",
    "forget",
    "read",
    "studio",
    "write",
]
