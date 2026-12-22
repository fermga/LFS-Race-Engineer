"""While Studio is up, Python's garbage collector runs in the GUI thread only.

A collection that started in a lap-loader thread froze Studio: that
thread and the GUI thread were both destroying Qt objects, each waiting
for a lock the other held. ``create_app`` therefore switches the
automatic collector off and collects from a timer of the GUI thread.
"""

from __future__ import annotations

import gc
import subprocess
import sys
import threading
import time
import weakref

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio import app as studio_app
from lfs_telemetry.studio.app import GuiThreadCollector, collect_due_garbage, create_app

# No timer tick of a collector under test, unless the test wants one.
_NEVER_MS = 3_600_000


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class _Node:
    """One object the collector counts; two tied in a ring only it can free."""

    __slots__ = ("__weakref__", "other")


def _ring() -> weakref.ref:
    first, second = _Node(), _Node()
    first.other, second.other = second, first
    return weakref.ref(first)


def _litter(rings: int) -> None:
    """Leave ``2 * rings`` unreachable objects behind."""
    for _ in range(rings):
        _ring()


@pytest.fixture
def collections():
    """``(generation, thread id)`` of every collection, as they start."""
    seen: list[tuple[int, int]] = []

    def note(phase: str, info: dict[str, int]) -> None:
        if phase == "start":
            seen.append((info["generation"], threading.get_ident()))

    gc.callbacks.append(note)
    yield seen
    gc.callbacks.remove(note)


def test_the_application_takes_the_collector_to_the_gui_thread(qapp):
    collector = studio_app._collector

    assert isinstance(collector, GuiThreadCollector) and collector.active
    assert collector.parent() is qapp
    assert not gc.isenabled(), "the automatic collector is off"
    # Asking for the application again does not stack a second one.
    assert create_app([sys.argv[0]]) is qapp
    assert studio_app._collector is collector
    assert len(qapp.findChildren(GuiThreadCollector)) == 1


def test_a_worker_thread_never_collects(qapp, collections):
    gc.collect()
    collections.clear()
    survivor: list[weakref.ref] = []

    def work() -> None:
        # Several times what makes the automatic collector start.
        survivor.append(_ring())
        _litter(3 * gc.get_threshold()[0])

    worker = threading.Thread(target=work)
    worker.start()
    worker.join()

    assert collections == [], "a collection started in the worker thread"
    assert survivor[0]() is not None, "its garbage waits for the GUI thread"

    assert collect_due_garbage() >= 0
    assert survivor[0]() is None
    assert {thread for _generation, thread in collections} == {threading.get_ident()}


def test_what_is_due_goes_by_the_number_of_new_objects(qapp, collections):
    thresholds = gc.get_threshold()
    gc.set_threshold(1000, 2, 2)
    collector = GuiThreadCollector(interval_ms=_NEVER_MS)
    try:
        gc.collect()
        collections.clear()
        assert collector.collect_due() == -1, "nothing new, nothing to do"

        done = []
        for _ in range(8):
            _litter(600)  # 1200 objects: over the first threshold, each time
            done.append(collector.collect_due())

        # The youngest generation every time, the middle one once more than
        # 2 x 1000 objects are new, everything once more than 2 x 2 x 1000 are.
        assert done == [0, 1, 0, 2, 0, 1, 0, 2]
        assert [generation for generation, _thread in collections] == done
    finally:
        collector.shutdown()
        gc.set_threshold(*thresholds)


def test_the_timer_collects_without_being_asked(qapp, collections):
    collector = GuiThreadCollector(interval_ms=10)
    try:
        # Drain queued Qt cleanup before measuring net allocations.
        qapp.processEvents()
        gc.collect()
        collections.clear()
        garbage = _ring()

        deadline = time.monotonic() + 10.0
        while garbage() is not None and time.monotonic() < deadline:
            # Earlier widgets can still release more objects than we made
            # on a tick. Keep a collection due without asking for one.
            if gc.get_count()[0] <= gc.get_threshold()[0]:
                _litter(gc.get_threshold()[0])
            qapp.processEvents()
            time.sleep(0.005)

        assert garbage() is None
        assert {thread for _generation, thread in collections} == {threading.get_ident()}
    finally:
        collector.shutdown()


def test_shutdown_gives_the_automatic_collector_back(qapp):
    gc.enable()  # as it is before the application exists
    try:
        collector = GuiThreadCollector(interval_ms=_NEVER_MS)
        assert not gc.isenabled() and collector.active

        collector.shutdown()
        assert gc.isenabled() and not collector.active
        collector.shutdown()  # twice is harmless
        assert gc.isenabled()
    finally:
        gc.disable()  # as the application's collector left it


def test_a_second_collector_leaves_the_switch_to_the_first(qapp):
    assert not gc.isenabled()
    inner = GuiThreadCollector(interval_ms=_NEVER_MS)

    inner.shutdown()

    assert not gc.isenabled(), "the application's collector still wants it off"
    assert studio_app._collector.active


def test_without_an_application_there_is_nothing_to_collect_by_hand(qapp, monkeypatch):
    monkeypatch.setattr(studio_app, "_collector", None)

    assert collect_due_garbage() == -1


# ---------------------------------------------------------------------------
# The freeze itself, in a process of its own (a frozen one can be killed)
# ---------------------------------------------------------------------------

# Qt objects that only the cyclic collector can free (a widget, a child of
# it and a plain QObject connected to both), then a worker thread that
# allocates until a collection is due while the main thread runs Python
# without allocating. With Python's automatic collector the collection
# starts in the worker and this never gets to "DONE".
_FREEZE_SCRIPT = r"""
import gc
import os
import sys
import threading
import time

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from lfs_telemetry.studio.app import collect_due_garbage, create_app

app = create_app([])


class Panel(QWidget):
    changed = Signal(int)

    def disconnectNotify(self, signal):  # Qt has to ask Python
        super().disconnectNotify(signal)


class Listener(QObject):
    def on_changed(self, *_args):
        pass


collected_in = set()
gc.callbacks.append(lambda phase, info: collected_in.add(threading.current_thread().name))
gc.collect()
collected_in.clear()
# All of it is still garbage when the worker starts, whatever the collector.
automatic = gc.isenabled()
gc.disable()
for _ in range(600):
    panel, listener = Panel(), Listener()
    panel.changed.connect(listener.on_changed)
    QObject(panel).destroyed.connect(listener.on_changed)
    panel.partner, listener.partner = listener, panel
started, finished = [False], [False]


def churn():
    while not started[0]:
        time.sleep(0.001)
    keep = []
    for _ in range(400):
        keep.append([[i] for i in range(500)])
        del keep[:-10]
    finished[0] = True


worker = threading.Thread(target=churn, name="worker")
worker.start()
if automatic:
    gc.enable()
started[0] = True
while not finished[0]:
    time.sleep(0.0005)
worker.join()
collect_due_garbage()
print("DONE", "collections in:", sorted(collected_in), flush=True)
os._exit(0)
"""


def test_a_busy_worker_thread_does_not_freeze_the_application():
    try:
        probe = subprocess.run(
            [sys.executable, "-c", _FREEZE_SCRIPT],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
    except subprocess.TimeoutExpired:
        pytest.fail("the application froze: a collection in the worker thread met the GUI thread")

    assert probe.returncode == 0, probe.stderr[-2000:]
    assert "DONE collections in: ['MainThread']" in probe.stdout, probe.stdout
