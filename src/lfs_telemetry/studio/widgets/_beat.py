"""The rhythm of all that moves on the overlay: that of the screen.

With a timer of its own, a layer makes its pictures when the timer fires and
the screen shows them when it is refreshed. Some refreshes get two pictures and
others none, and what moves evenly on the road moves in jerks on the layer.

Here every layer makes its picture at the same moment, once for each refresh,
and for the time of that refresh. Windows says when one is over: a thread
waits for it, and does nothing else. Where there is no screen to follow a
timer takes its place.
"""

from __future__ import annotations

import contextlib
import ctypes
import math
import threading
import time
from collections import deque
from collections.abc import Callable

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication

#: Pictures a second a layer never needs more of. A faster screen gets one
#: every two refreshes, or three: always as many between one and the next.
MOST_A_SECOND = 75.0
#: Between two pictures of the timer, milliseconds.
TIMER_MS = 16
#: After this long without a word from the screen (it is off, or the session is
#: locked) the timer goes on, seconds.
SILENT_S = 0.1
#: The share of the time the layers may take to draw themselves. Over the first
#: one they make half as many pictures, or a third. Under the second, more again.
BUSY, IDLE = 0.5, 0.2

# A wait shorter than this did not wait: nothing is being shown.
_NO_WAIT_S = 0.002


class EvenTime:
    """When the screen was refreshed, from when we heard of it.

    The refreshes are even. We hear of them late, now more and now less.
    """

    def __init__(self) -> None:
        # The number of each refresh and when we heard of it: two seconds of a
        # common screen, for the time between two of them.
        self._heard: deque[tuple[int, float]] = deque(maxlen=120)
        self._at = 0.0

    @property
    def period(self) -> float:
        """Seconds between two refreshes."""
        if len(self._heard) < 2:
            return 1.0 / 60.0
        (first, began), (last, ended) = self._heard[0], self._heard[-1]
        return (ended - began) / (last - first)

    @property
    def number(self) -> int:
        """Refreshes since the first one."""
        return self._heard[-1][0] if self._heard else 0

    def heard(self, now: float) -> float:
        """There was one more, and we hear of it *now*. Return when it was."""
        since = now - self._heard[-1][1] if self._heard else math.inf
        if since > 0.5:  # the first one, or the first after a silence
            self._heard.clear()
            self._heard.append((0, now))
            self._at = now
            return now
        period = self.period
        steps = max(1, round(since / period))
        expected = self._at + steps * period
        self._heard.append((self.number + steps, now))
        self._at = expected + 0.1 * (now - expected)
        return self._at


class _Watch:
    """What the thread that waits for the screen and the one that draws share."""

    def __init__(self, tell: Callable[[float], None], share: int) -> None:
        self._tell: Callable[[float], None] | None = tell
        self._lock = threading.Lock()
        #: A picture is asked for and not begun: the next one has to wait.
        self.due = False
        #: One picture for every so many of those the screen could show.
        self.share = share
        #: Windows could not say when the screen is refreshed.
        self.failed = False

    @property
    def wanted(self) -> bool:
        return self._tell is not None

    def tell(self, at: float) -> None:
        """Ask for the picture of the moment *at*."""
        with self._lock:
            if self._tell is not None:
                self.due = True
                self._tell(at)

    def stop(self) -> None:
        """No more pictures. The thread ends with the refresh it is waiting for.

        From here on it holds nothing of the layers: it must not be the last
        to let go of a Qt object, which belongs to the other thread.
        """
        with self._lock:
            self._tell = None


def _watch_screen(wait: Callable[[], int], clock: Callable[[], float], watch: _Watch) -> None:
    """Tell of each refresh a picture is wanted for, until nobody wants any."""
    even, told, last = EvenTime(), 0, clock()
    while watch.wanted:
        if wait() != 0:
            watch.failed = True
            return
        now = clock()
        if now - last < _NO_WAIT_S:
            time.sleep(TIMER_MS / 1000.0)
            now = clock()
        last = now
        at = even.heard(now)
        every = max(1, math.ceil(1.0 / even.period / MOST_A_SECOND - 0.05)) * watch.share
        if even.number == 0:
            told = -every
        if watch.due or even.number - told < every:
            continue
        told = even.number
        with contextlib.suppress(RuntimeError):  # the layers are being destroyed
            watch.tell(at)


def _next_refresh() -> Callable[[], int] | None:
    """The wait of Windows for the next refresh of the screen; it gives 0 unless it fails."""
    if QGuiApplication.platformName() != "windows":
        return None
    with contextlib.suppress(AttributeError, OSError):
        return ctypes.WinDLL("dwmapi").DwmFlush
    return None


class Beat(QObject):
    """Calls *tick* for each picture of the screen while it runs."""

    _heard = Signal(float)

    def __init__(
        self,
        tick: Callable[[], None],
        *,
        clock: Callable[[], float] = time.perf_counter,
        screen: Callable[[], Callable[[], int] | None] = _next_refresh,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._tick = tick
        self._clock = clock
        self._screen = screen
        self._watch: _Watch | None = None
        self._at = 0.0
        # The share of the time that goes in drawing, and how much went since
        # the last picture.
        self._busy = 0.0
        self._work = 0.0
        self._share = 1
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._on_timer)
        self._heard.connect(self._on_heard, Qt.ConnectionType.QueuedConnection)

    @property
    def is_running(self) -> bool:
        return self._timer.isActive()

    @property
    def at(self) -> float:
        """The moment of the picture that is being made, or of the last one."""
        return self._at

    @property
    def share(self) -> int:
        """One picture is made for every so many the screen could show."""
        return self._share

    def run(self, on: bool) -> None:
        if on == self.is_running:
            return
        if not on:
            self._timer.stop()
            if self._watch is not None:
                self._watch.stop()
                self._watch = None
            return
        self._at = self._clock()
        self._busy = self._work = 0.0
        self._share = 1
        wait = self._screen()
        if wait is not None:
            self._watch = _Watch(self._heard.emit, self._share)
            threading.Thread(
                target=_watch_screen,
                args=(wait, self._clock, self._watch),
                name="lfs-overlay-beat",
                daemon=True,
            ).start()
        self._timer.start(TIMER_MS if wait is None else round(1000 * SILENT_S))

    def note_work(self, seconds: float) -> None:
        """Drawing a layer has just taken this long."""
        self._work += seconds

    def _on_heard(self, at: float) -> None:
        if self._watch is not None:  # else it was on its way when the beat stopped
            self._watch.due = False
            self._picture(at)

    def _on_timer(self) -> None:
        now = self._clock()
        if self._watch is not None:
            if self._watch.failed:
                self._watch = None
                self._timer.setInterval(TIMER_MS * self._share)
            elif now - self._at <= SILENT_S:
                return
        self._picture(now)

    def _picture(self, at: float) -> None:
        self._mind_the_load(at - self._at)
        self._at = at
        began = time.perf_counter()
        self._tick()
        self._work = time.perf_counter() - began  # what was noted meanwhile is in it

    def _mind_the_load(self, seconds: float) -> None:
        """Make fewer pictures while they take too much of the *seconds* between two."""
        work, self._work = self._work, 0.0
        if seconds <= 0.0:
            return
        self._busy += 0.05 * (work / seconds - self._busy)
        if self._busy > BUSY and self._share < 4:
            share = self._share + 1
        elif self._busy < IDLE and self._share > 1:
            share = self._share - 1
        else:
            return
        self._busy *= self._share / share  # so many pictures, so much work
        self._share = share
        if self._watch is not None:
            self._watch.share = share
        else:
            self._timer.setInterval(TIMER_MS * share)


__all__ = ["Beat", "EvenTime"]
