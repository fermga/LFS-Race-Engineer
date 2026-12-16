"""While Studio is up, Python's garbage collector runs in the GUI thread only.

A collection that started in a lap-loader thread froze Studio: that
thread and the GUI thread were both destroying Qt objects, each waiting
for a lock the other held. ``create_app`` therefore switches the
automatic collector off and collects from a timer of the GUI thread.
"""

from __future__ import annotations

import gc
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
        gc.collect()
        collections.clear()
        garbage = _ring()
        _litter(gc.get_threshold()[0])

        deadline = time.monotonic() + 10.0
        while garbage() is not None and time.monotonic() < deadline:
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
