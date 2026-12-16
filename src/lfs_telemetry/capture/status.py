"""Where a capture says what is happening.

Every event of a capture (armed, a lap written, stopped...) goes through a
:class:`StatusReporter`. It prints the line of text the command has always
printed on stderr, and hands the same event, by name and with its data, to
whoever listens: a program that follows a capture does not have to read
its state back out of the text.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable
from typing import Any, TextIO

#: Called with the name of the event and its data.
Listener = Callable[[str, dict[str, Any]], None]


class StatusReporter:
    """Prints the progress lines of a capture and notifies listeners.

    ``stream`` is where the text goes; left as ``None`` it is whatever
    ``sys.stderr`` is at the time of each line. Safe to use from several
    threads: lines never interleave.
    """

    def __init__(self, stream: TextIO | None = None, *, prefix: str = "[capture]") -> None:
        self._stream = stream
        self._prefix = prefix
        self._lock = threading.Lock()
        self._listeners: list[Listener] = []

    def subscribe(self, listener: Listener) -> None:
        """Have ``listener(event, data)`` called for every event."""
        self._listeners.append(listener)

    def say(self, text: str, event: str = "message", **data: Any) -> None:
        """Report ``event``: print ``text`` and notify the listeners."""
        self._write(f"{self._prefix} {text}")
        self._notify(event, data)

    def debug(self, text: str) -> None:
        """A diagnostic line (``--debug-insim``)."""
        self._write(f"[debug] {text}")

    def _write(self, line: str) -> None:
        with self._lock:
            print(line, file=self._stream if self._stream is not None else sys.stderr)

    def _notify(self, event: str, data: dict[str, Any]) -> None:
        for listener in list(self._listeners):
            listener(event, data)
