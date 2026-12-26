"""Where a capture says what is happening.

Every event of a capture (armed, a lap written, stopped...) goes through a
:class:`StatusReporter`. It prints the line of text the command has always
printed on stderr, and hands the same event, by name and with its data, to
whoever listens: a program that follows a capture does not have to read
its state back out of the text.

The event channel
-----------------
A program that runs the capture as a child process (Studio's capture bar)
cannot subscribe to an object of that process. For it the reporter can
write every event as one line of JSON on a stream of its own (``events``;
the ``capture`` command gives it standard output when started with
``--status-events``)::

    {"event": "lap_written", "level": "info", "seq": 14, "t": 212.345,
     "text": "wrote 10637 rows to ...\\stint_lap01.csv (streaming) (106.580s)",
     "data": {"lap_index": 1, "path": "...", "rows": 10637,
              "lap_time_ms": 106580, "complete": true}}

* ``event`` is the name of the event; the names are the vocabulary of
  the channel (see :data:`EVENTS`), the text is for people;
* ``level`` is ``"error"`` for an event that reports a failure (its text
  says what went wrong; see :data:`FAILURES`) and ``"info"`` otherwise, so
  a reader can show errors without knowing every name;
* ``seq`` counts the events of the capture from 1, so a reader can tell
  that it missed none;
* ``t`` is the time since the reporter was made, in seconds;
* ``text`` is the line printed on stderr, without its prefix;
* ``data`` holds the facts of the event, with JSON types only.

The line is pure ASCII (``\\uXXXX`` for everything else), whatever the
encoding of the stream, and is flushed at once: a pipe does not hold an
event back.

Why a stream of its own and not marked lines among the text: the text is
for people and goes through a log that rotates and may be cut anywhere;
the events must all arrive, whole and in order, and a reader should not
have to tell them from text that happens to look like them (a path, a
player name). Standard output was unused by ``capture``, so the events
have it to themselves and stderr is left exactly as it was.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from collections.abc import Callable
from typing import Any, TextIO

#: Called with the name of the event and its data.
Listener = Callable[[str, dict[str, Any]], None]

#: The events a capture reports, and what each one means. Most carry data
#: (see where they are reported); a reader must ignore names it does not
#: know, new ones may be added.
EVENTS: dict[str, str] = {
    "starting": "the command was accepted; the ports and limits follow in the text",
    "no_stop_condition": "no time or lap limit: the capture runs until it is stopped",
    "insim_waiting": "waiting for LFS to accept the InSim connection (host, port)",
    "insim_connected": "the InSim connection is up (again)",
    "insim_lost": "the InSim connection dropped; the capture goes on and reconnects",
    "insim_ready": "InSim is up and the capture waits for the car to move",
    "armed": "the car moves: recording starts (speed_ms)",
    "tracking": "the car that is followed is known, or changed (plid)",
    "new_stint": "the session restarted or the lap count went back (reason)",
    "out_lap_completed": "the run to the first finish crossing is over (lap_index)",
    "warmup_lap": "a lap that is discarded on request was completed",
    "lap_completed": "a complete lap was recorded (lap, lap_index, lap_time_ms)",
    "lap_written": "a lap file is on disk (lap_index, path, rows, lap_time_ms, complete)",
    "session_written": "the session file is closed (path, rows)",
    "stale_parts_removed": "unfinished lap files of an earlier capture were deleted (files)",
    "unfinished_laps_kept": "the lap an earlier capture was writing is now a lap file (files)",
    "nothing_to_write": "no sample was recorded",
    "overlay_only": "the capture ended without writing files, as asked",
    "progress": "samples taken so far (samples); every couple of seconds",
    "stop_file": "the stop file appeared",
    "stop_requested": "a stop was asked for (Ctrl+C, the stop file)",
    "time_limit": "the time limit of the capture was reached (seconds)",
    "stopped": "the capture was stopped on request",
    "aborted": "the capture ended on an error (error)",
    "bad_arguments": "the options cannot be used together; nothing was started",
    "no_lap_boundary": "laps were asked for and no finish crossing was seen",
    "no_data": "the time limit passed and not a sample was recorded",
    "unwritable_samples": "samples that could not be written were left out (samples)",
    "write_failed": "writing the files failed",
    "lap_write_failed": "writing one lap file failed (lap_index)",
    "live_write_failed": "the live snapshot cannot be written",
    "racing_line_failed": "the node table of the track could not be loaded (track)",
    "finished": "last event: the capture is over (exit_code, samples, laps)",
    "message": "text without a name of its own",
}

#: Events that report a failure: their text is what went wrong.
FAILURES = frozenset({"aborted", "bad_arguments", "write_failed", "lap_write_failed", "no_data"})


class StatusReporter:
    """Prints the progress lines of a capture and notifies listeners.

    ``stream`` is where the text goes; left as ``None`` it is whatever
    ``sys.stderr`` is at the time of each line. ``events``, when given, is
    the stream of the event channel (see the module docstring). Safe to
    use from several threads: lines never interleave.
    """

    def __init__(
        self,
        stream: TextIO | None = None,
        *,
        prefix: str = "[capture]",
        events: TextIO | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._stream = stream
        self._prefix = prefix
        self._events = events
        self._clock = clock
        self._started = clock()
        self._seq = 0
        # A writer can fail while the receive loop continues normally.
        # The command reads this after the writer has joined.
        self.failed = False
        self._lock = threading.Lock()
        self._listeners: list[Listener] = []

    def subscribe(self, listener: Listener) -> None:
        """Have ``listener(event, data)`` called for every event."""
        self._listeners.append(listener)

    def say(self, text: str, event: str = "message", **data: Any) -> None:
        """Report ``event``: print ``text`` and notify the listeners."""
        with self._lock:
            failure = event in FAILURES
            if failure:
                self.failed = True
            self._print(f"{self._prefix} {text}")
            if self._events is not None:
                self._seq += 1
                record = {
                    "event": event,
                    "level": "error" if failure else "info",
                    "seq": self._seq,
                    "t": round(self._clock() - self._started, 3),
                    "text": text,
                    "data": data,
                }
                # One write per line, flushed: a reader on the other end of
                # a pipe gets whole lines, and gets them now.
                self._events.write(json.dumps(record, default=str) + "\n")
                self._events.flush()
        self._notify(event, data)

    def debug(self, text: str) -> None:
        """A diagnostic line (``--debug-insim``)."""
        with self._lock:
            self._print(f"[debug] {text}")

    def _print(self, line: str) -> None:
        print(line, file=self._stream if self._stream is not None else sys.stderr)

    def _notify(self, event: str, data: dict[str, Any]) -> None:
        for listener in list(self._listeners):
            listener(event, data)
