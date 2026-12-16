"""Keep Python's garbage collector off the worker threads.

Python's cyclic garbage collector has no thread of its own: it runs in
whichever thread allocates the object that trips its threshold. A worker
thread that computes is the one that trips it (loading one lap allocates
tens of thousands of objects), and the garbage it then frees is
everybody's. Among it are the widgets, actions and timers of windows and
dialogs closed earlier, which are kept alive by reference cycles until a
collection, and which are then destroyed on the worker thread.

A Qt object must be destroyed on the thread it lives on. Destroyed from a
worker, its destructor takes Qt's signal lock and then asks for the GIL,
while the GUI thread, which holds the GIL, is waiting for that same lock:
the application freezes for good. (Seen with the lap loader as soon as it
did its computing on its workers.)

So while workers compute, the automatic collector is switched off, and it
is switched on again from the GUI thread, where the collection that
became due meanwhile runs at once. :class:`GcPause` is one holder of that
process-wide pause; the collector runs again when the last holder lets
go. Explicit ``gc.collect()`` calls are not affected, and a collector
that is already off when the first holder arrives (an application that
collects on its GUI thread by its own means keeps it off for good) is
left off: the pause then changes nothing.
"""

from __future__ import annotations

import gc
import threading

_lock = threading.Lock()
_holders = 0
# Whether the collector was on when the first holder switched it off.
_switch_back_on = False


class GcPause:
    """One owner's hold on the garbage-collector pause (see the module docstring).

    The owner of some worker threads calls :meth:`hold` before it hands
    work to them and :meth:`release` once every result has come back, and
    when it shuts down. Both are meant for the GUI thread: the collection
    that is due after a pause runs inside :meth:`release`, on the calling
    thread. Holding twice, or releasing what is not held, does nothing.
    """

    def __init__(self) -> None:
        self._held = False

    @property
    def held(self) -> bool:
        return self._held

    def hold(self) -> None:
        """Switch the automatic collector off, unless a holder already did."""
        global _holders, _switch_back_on
        if self._held:
            return
        self._held = True
        with _lock:
            if _holders == 0:
                _switch_back_on = gc.isenabled()
                gc.disable()
            _holders += 1

    def release(self) -> None:
        """Let go; the last holder switches the collector back on and collects."""
        global _holders
        if not self._held:
            return
        self._held = False
        with _lock:
            _holders -= 1
            resume = _holders == 0 and _switch_back_on
            if resume:
                gc.enable()
        if resume:
            # The objects allocated during the pause are overdue. Collect
            # them here and now, rather than in whichever thread makes
            # the next allocation.
            gc.collect(0)

    def collect_young(self) -> None:
        """Collect the youngest garbage now, on the calling thread, if held.

        For an owner whose workers run for long (a folder of hundreds of
        captures being read): called on the GUI thread as results come
        in, it keeps the pause from letting garbage pile up.
        """
        if self._held:
            gc.collect(0)


def paused() -> bool:
    """``True`` while some :class:`GcPause` is held."""
    with _lock:
        return _holders > 0


__all__ = ["GcPause", "paused"]
