"""Studio's side of the user's own assistant: what is open, and what it is asked to open.

While the user has an assistant connected, the files of
:mod:`..app.assistant_link` are kept up to date: the folder of the laps, what is
on screen, and the book of the session that is being captured
(:mod:`..app.assistant_book`). What the user asks the assistant to show comes
the other way, and is opened here as a click would open it. The window is never
brought to the front: LFS may be in full screen.

A few times a second it is looked at what has changed. The files are read and
written on a thread of their own, because the overlay is painted by this
process and cannot wait for a disk. Without an assistant nothing runs and
nothing is written.

An assistant can also come without Studio having connected it, by a plugin or by
an entry that the user wrote. It leaves a note, which is looked for when the
window is gone to, and it reads nothing until the user lets it in.
"""

from __future__ import annotations

import contextlib
import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from ..app import assistant_link as link
from ..app.assistant_apps import ASSISTANTS, ConnectError, survey, who
from ..app.assistant_book import SessionBook
from ..app.capture_runner import CaptureRunner
from ..lfs_paths import settings, settings_bool
from ..telemetry.catalog import CaptureInfo
from .i18n import current_language
from .signals import AXIS_DISTANCE, SignalBus
from .widgets._background import BackgroundJobs
from .widgets.captures_dock import CapturesDock
from .widgets.center_tabs import CenterTabs
from .widgets.live_data_source import shared_live_source
from .widgets.question_page import QuestionPage
from .workspace_state import WorkspaceState

_LOG = logging.getLogger(__name__)

_ALLOWED = "assistant/allowed"
_CHOSEN = "assistant/chosen"
_OURS = "assistant/ours"
#: What is chosen when the user put the program in the settings of another assistant.
BY_HAND = "by-hand"

#: How often it is looked at what is open and what has been asked for (ms).
_LOOK_MS = 250
#: How long laps are waited for before a corner of them is shown (s), and how
#: often they are looked at (ms). The server gives up a little later.
_LOADING_S = link.SHOW_WAIT_S - 1.0
_LOADING_MS = 50
#: An assistant that came longer ago than this and was not let in asks no more (s).
_ASKED_S = 12 * 3600.0


class _Files:
    """The files that are shared with the server. Used by one thread at a time."""

    def __init__(self) -> None:
        self._said: dict[str, Any] = {}
        self._said_at = 0.0
        self._seen: tuple[int, int] | None = None

    def begin(self, *, allowed: bool) -> dict[str, Any]:
        """Studio opens. What was asked while it was closed is not opened now.

        What the window says of who may read is what counts, also when the
        settings of the program were lost. Returns who is asking for leave.
        """
        if allowed:
            link.forget(link.SHOW)
            return {}
        if link.read(link.STATE).get("allowed"):
            self.end(None)
        # For whoever comes with the plugin to leave its note (see ``link.folder``).
        with contextlib.suppress(OSError):
            link.folder().mkdir(parents=True, exist_ok=True)
        return self.who_asks()

    def who_asks(self) -> dict[str, Any]:
        """The assistant that came lately without anybody having let it in, if there is one."""
        asks = link.read(link.ASKS)
        met = asks.get("met")
        recent = isinstance(met, (int, float)) and abs(time.time() - met) < _ASKED_S
        return asks if recent else {}

    def let_in(self, asks: Mapping[str, Any]) -> None:
        link.write(link.SEEN, asks)
        link.forget(link.ASKS)

    def turn(self, state: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """Say how things are. Returns who has asked and what is to be opened, if it is new."""
        self._tell(state)
        request = link.read(link.SHOW)
        if request:
            link.forget(link.SHOW)
        return self._who_asked(), request

    def _tell(self, state: Mapping[str, Any]) -> None:
        now = time.time()
        if state != self._said or abs(now - self._said_at) >= link.HEARTBEAT_S:
            studio = {**state["studio"], "at": now}
            if link.write(link.STATE, {**state, "studio": studio}):
                self._said, self._said_at = dict(state), now

    def answer(self, state: Mapping[str, Any], answer: Mapping[str, Any]) -> None:
        """Say what came of opening something. By then, what is open now has to be known."""
        self._tell(state)
        link.write(link.SHOWN, answer)

    def _who_asked(self) -> dict[str, Any]:
        try:
            stat = (link.folder() / link.SEEN).stat()
        except OSError:
            return {}
        stamp = stat.st_mtime_ns, stat.st_ino
        if stamp == self._seen:
            return {}
        seen = link.read(link.SEEN)
        if seen:
            self._seen = stamp
        return seen

    def leave(self, state: Mapping[str, Any]) -> None:
        """Studio closes. The laps can still be read, but nothing is open."""
        link.write(link.STATE, {name: value for name, value in state.items() if name != "studio"})

    def end(self, book: SessionBook | None) -> None:
        """Nobody may read any more. What was written down for them goes as well."""
        self._said = {}
        link.write(link.STATE, {"allowed": False})
        if book is not None:
            book.close()
        for name in (link.SEEN, link.ASKS, link.SHOW, link.SHOWN, link.NOW, link.BOOK):
            link.forget(name)


@dataclass(slots=True)
class _Request:
    """Something that is being opened for the assistant."""

    ident: str
    corner: int | None
    until: float
    said: list[str] = field(default_factory=list)


class AssistantBridge(QObject):
    """Keeps the assistant informed while the user has one connected, and opens what it asks."""

    changed = Signal()
    """Another assistant, a question more, or what is known of those of this PC."""

    failed = Signal(str, str, str)
    """An assistant could not be connected or disconnected: its key, the kind of
    :class:`ConnectError` and what the system said."""

    def __init__(
        self,
        workspace: WorkspaceState,
        signals: SignalBus,
        captures: CapturesDock,
        center: CenterTabs,
        runner: CaptureRunner,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._workspace = workspace
        self._signals = signals
        self._captures = captures
        self._center = center
        self._runner = runner
        self._allowed = settings_bool(settings().value(_ALLOWED), False)
        self._chosen = str(settings().value(_CHOSEN) or "")
        self._ours = settings_bool(settings().value(_OURS), True)
        self._found: dict[str, str] | None = None
        self._seen: dict[str, Any] = {}
        self._asks: dict[str, Any] = {}
        self._working = ""
        self._started = self._ending = False
        self._book: SessionBook | None = None
        self._request: _Request | None = None
        # Where the pointer was last on the lap, once it has stopped there.
        self._pointer: float | None = None
        self._pointer_before: float | None = None
        self._pointed: float | None = None
        self._laps: list[Path] = []
        # The files in one thread, and the settings of the assistants, which
        # can take seconds, in another.
        self._files = _Files()
        self._turns = BackgroundJobs(self)
        self._errands = BackgroundJobs(self)
        self._timer = QTimer(self)
        self._timer.setInterval(_LOOK_MS)
        self._timer.timeout.connect(self._look)
        signals.cursor_moved.connect(self._on_cursor)

    # ----- Who is connected -------------------------------------------

    @property
    def allowed(self) -> bool:
        """Whether the user has an assistant connected."""
        return self._allowed

    @property
    def chosen(self) -> str:
        """Who the questions go to: a key of :data:`ASSISTANTS`, or :data:`BY_HAND`."""
        return self._chosen if self._allowed else ""

    @property
    def lost(self) -> bool:
        """The chosen one no longer has the entry that Studio put in its settings."""
        return (
            self.chosen in ASSISTANTS
            and self._ours
            and self._found is not None
            and self._found.get(self._chosen) != "here"
        )

    @property
    def asking(self) -> str:
        """The assistant that wants to read and has not been let in, by its name."""
        if self._allowed or not self._asks:
            return ""
        client = str(self._asks.get("client") or "?")
        known = ASSISTANTS.get(who(client))
        return known.name if known is not None else client

    @property
    def found(self) -> dict[str, str] | None:
        """The assistants of this PC and how each one stands. ``None``: not looked at yet."""
        return self._found

    @property
    def seen(self) -> Mapping[str, Any]:
        """What the server wrote of the assistant that came last. Empty until one does."""
        return self._seen

    @property
    def working(self) -> str:
        """The assistant that is being connected or disconnected at the moment."""
        return self._working

    @property
    def recording(self) -> bool:
        """Whether a capture runs, and so there is a session to be read."""
        return self._runner.running

    def on_screen(self) -> tuple[CaptureInfo | None, int | None]:
        """What the list knows of the lap that is being looked at, and the corner."""
        path = self._center.pages["summary"].study_path()
        page = self._center.currentWidget()
        return (
            self._captures.capture(path) if path is not None else None,
            page.corner_number() if isinstance(page, QuestionPage) else None,
        )

    def look_for_assistants(self) -> None:
        """See which ones there are on this PC. ``changed`` tells when it is known."""
        self._errands.submit("survey", survey, self._on_survey)

    def _on_survey(self, found: dict[str, str] | None, error: BaseException | None) -> None:
        if error is not None:
            _LOG.warning("the assistants of this PC could not be looked for", exc_info=error)
        self._found = found or {}
        self.changed.emit()

    def connect_to(self, key: str) -> None:
        """Put the program in the settings of the assistant *key*, and let it read."""

        def work() -> dict[str, str]:
            # Before the assistant knows of the folder (see ``link.folder``).
            link.folder().mkdir(parents=True, exist_ok=True)
            ASSISTANTS[key].connect()
            link.forget(link.SEEN)
            return survey()

        self._run_errand(key, work, lambda: self._allow(key))

    def connected_by_hand(self) -> None:
        """The user has put the program in the settings of an assistant. Let it read."""
        self._allow(BY_HAND)
        self.changed.emit()

    def look_who_asks(self) -> None:
        """See whether one that Studio did not connect wants to read. ``changed`` tells."""
        if self._started and not self._allowed and not self._ending:
            self._turns.submit("asks", self._files.who_asks, self._on_asks)

    def _on_asks(self, asks: dict[str, Any] | None, error: BaseException | None) -> None:
        if error is not None:
            self._on_turn_over(None, error)
        elif not self._allowed and asks != self._asks:
            self._asks = asks or {}
            self.changed.emit()

    def let_in(self) -> None:
        """The user says yes to the one that is asking, which is already there."""
        asks = self._asks
        if self._allowed or not asks:
            return
        self._turns.submit("leave", lambda: self._files.let_in(asks), self._on_turn_over)
        self._allow(who(str(asks.get("client"))) or BY_HAND, ours=False)
        self._seen = asks
        self.changed.emit()

    def turn_away(self) -> None:
        """The user says no. It asks again only when they ask it something."""
        self._asks = {}
        self._turns.submit("end", lambda: self._files.end(None), self._on_turn_over)
        self.changed.emit()

    def disconnect_all(self) -> None:
        """No assistant may read any more, from now. The program leaves their settings."""
        key = self.chosen
        self._allowed, self._chosen, self._seen, self._asks = False, "", {}, {}
        self._remember()
        self._timer.stop()
        self._request = None
        book = self._take_book()
        self._ending = True
        self._turns.submit("end", lambda: self._files.end(book), self._on_ended)

        def work() -> dict[str, str]:
            trouble: ConnectError | None = None
            for name, assistant in ASSISTANTS.items():
                try:
                    if assistant.installed() and assistant.state():
                        assistant.disconnect()
                except ConnectError as exc:
                    # The rest are disconnected all the same.
                    exc.key = name
                    trouble = trouble or exc
            if trouble is not None:
                raise trouble
            return survey()

        self._run_errand(key, work, lambda: None)

    def _on_ended(self, result: Any, error: BaseException | None) -> None:
        self._ending = False
        self._on_turn_over(result, error)

    def _run_errand(
        self, key: str, work: Callable[[], dict[str, str]], well: Callable[[], None]
    ) -> None:
        def done(found: dict[str, str] | None, error: BaseException | None) -> None:
            self._working = ""
            if error is None:
                self._found = found
                well()
            elif isinstance(error, ConnectError):
                _LOG.warning("%s: %s", error.key or key, error)
                self.failed.emit(error.key or key, error.kind, str(error))
            else:
                _LOG.error("%s could not be connected or disconnected", key, exc_info=error)
                self.failed.emit(key, "command", str(error))
            self.changed.emit()

        self._working = key
        self._errands.submit(("errand", key), work, done)
        self.changed.emit()

    def _allow(self, key: str, *, ours: bool = True) -> None:
        self._allowed, self._chosen, self._ours = True, key, ours
        self._seen, self._asks = {}, {}
        self._remember()
        self._go()

    def _remember(self) -> None:
        settings().setValue(_ALLOWED, self._allowed)
        settings().setValue(_CHOSEN, self._chosen)
        settings().setValue(_OURS, self._ours)

    # ----- While Studio is open ----------------------------------------

    def start(self) -> None:
        """The window is on screen: from now on, what it shows is told."""
        self._started = True
        allowed = self._allowed
        self._turns.submit("begin", lambda: self._files.begin(allowed=allowed), self._on_asks)
        self._go()

    def _go(self) -> None:
        if self._started and self._allowed and not self._timer.isActive():
            self._timer.start()
            self._look()

    def stop(self) -> None:
        """Studio closes. The capture is over, and its book is finished here."""
        self._timer.stop()
        book = self._take_book()
        if book is not None:
            book.close()
        self._turns.shutdown()
        self._errands.shutdown()
        if self._ending:
            self._files.end(None)  # it was still waiting for its turn
        elif self._started and self._allowed:
            self._files.leave(self._state())

    def _look(self) -> None:
        """See what has changed since the last time, for the other thread to write it."""
        self._keep_book()
        self._rest_pointer()
        if not self._turns.is_running("turn"):
            state = self._state()
            self._turns.submit("turn", lambda: self._files.turn(state), self._on_turn)

    def _on_turn(self, result: Any, error: BaseException | None) -> None:
        if error is not None:
            self._on_turn_over(None, error)
            return
        if not self._allowed:
            return
        seen, request = result
        if seen:
            self._seen = seen
            self.changed.emit()
        if request:
            self._show(request)

    def _on_turn_over(self, _result: Any, error: BaseException | None) -> None:
        if error is not None:
            _LOG.error("the files of the assistant failed", exc_info=error)

    # ----- What is said -------------------------------------------------

    def _state(self) -> dict[str, Any]:
        """Everything the server reads of Studio, except when it was written."""
        page = self._center.currentWidget()
        laps = self._center.lap_set.paths
        shown = self._center.pages["summary"].study_path()
        return {
            "allowed": True,
            "workspace": str(self._workspace.workspace),
            "language": current_language(),
            "studio": {
                "page": self._center.page_name(),
                "laps": [str(path) for path in laps],
                "lap": str(shown) if shown is not None else None,
                "reference": str(laps[0]) if len(laps) > 1 else None,
                "corner": page.corner_number() if isinstance(page, QuestionPage) else None,
                "cursor_m": self._pointed,
                "recording": self._runner.running,
            },
        }

    def _on_cursor(self, x: float) -> None:
        self._pointer = float(x) if self._signals.x_axis_kind() == AXIS_DISTANCE else None

    def _rest_pointer(self) -> None:
        """Take the place the pointer has stopped at, and forget it with other laps."""
        laps = self._center.lap_set.paths
        if laps != self._laps:
            self._laps = list(laps)
            self._pointer = self._pointed = None
        if self._pointer == self._pointer_before:
            self._pointed = self._pointer
        self._pointer_before = self._pointer

    # ----- The book of the session --------------------------------------

    def _keep_book(self) -> None:
        """Have one while a capture runs, and finish it when the capture ends."""
        if self._runner.running == (self._book is not None):
            return
        if self._book is None:
            self._book = SessionBook()
            source = shared_live_source(self._runner)
            source.snapshot_changed.connect(self._on_snapshot)
            source.add_viewer(self)
            return
        book = self._take_book()
        if book is not None:
            self._turns.submit(("book", id(book)), book.close, self._on_turn_over)

    def _take_book(self) -> SessionBook | None:
        """The book, which gets no more snapshots."""
        book, self._book = self._book, None
        if book is not None:
            source = shared_live_source(self._runner)
            source.snapshot_changed.disconnect(self._on_snapshot)
            source.remove_viewer(self)
        return book

    def _on_snapshot(self, snapshot: Mapping[str, Any]) -> None:
        if self._book is not None:
            self._book.watch(snapshot, self._runner.last_lap_file)

    # ----- What is opened -------------------------------------------------

    def _show(self, asked: Mapping[str, Any]) -> None:
        """Open the laps, the page and the corner that were asked for, and say what came of it."""
        corner = asked.get("corner")
        request = _Request(
            str(asked.get("id")),
            corner if isinstance(corner, int) else None,
            time.monotonic() + _LOADING_S,
        )
        self._request = request
        laps = [Path(str(path)) for path in asked.get("laps") or ()]
        if laps:
            opened = self._captures.open_laps(laps)
            request.said.append("laps open: " + (", ".join(path.name for path in opened) or "none"))
            missing = [path.name for path in laps if path not in opened]
            if missing:
                request.said.append("not in its list: " + ", ".join(missing))
        page = self._center.by_name.get(str(asked.get("page")))
        if page is None and corner is not None:
            page = self._center.currentWidget()
            if not isinstance(page, QuestionPage):
                page = self._center.pages["summary"]
        if page is not None:
            self._center.setCurrentWidget(page)
            request.said.append(f"page: {self._center.page_name()}")
        self._go_on_showing(request)

    def _go_on_showing(self, request: _Request) -> None:
        """The corner comes when its laps are there, and the answer after it."""
        if request is not self._request:
            return  # another one came, or the assistant was disconnected
        number = request.corner
        if number is not None:
            loading = self._center.lap_set.pending() > 0 and time.monotonic() < request.until
            if loading:
                QTimer.singleShot(_LOADING_MS, self, lambda: self._go_on_showing(request))
                return
            request.said.append(self._show_corner(number))
        self._request = None
        if self._center.window().isMinimized():
            request.said.append("its window is minimized")
        state, answer = self._state(), {"id": request.ident, "text": "; ".join(request.said)}
        self._turns.submit(
            ("answer", request.ident),
            lambda: self._files.answer(state, answer),
            self._on_turn_over,
        )

    def _show_corner(self, number: int) -> str:
        page = self._center.currentWidget()
        if not isinstance(page, QuestionPage):
            return f"corner {number} cannot be shown on that page"
        if self._signals.x_axis_kind() != AXIS_DISTANCE:
            # A corner is a place on the lap, not a time.
            self._signals.set_x_axis_kind(AXIS_DISTANCE)
        if page.open_corner(number):
            return f"corner {number}"
        return f"corner {number} is not in the lap that is open"


__all__ = ["AssistantBridge"]
