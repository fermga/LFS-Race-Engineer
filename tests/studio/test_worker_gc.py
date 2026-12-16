"""No garbage collection on worker threads (OPT-11).

Python's collector runs on whichever thread trips its threshold, and what
it frees then includes Qt objects of the GUI thread. The lap loader and
the captures dock compute on worker threads, so they switch the automatic
collector off for as long as their workers run.
"""

from __future__ import annotations

import gc
import threading

import pytest

from lfs_telemetry.studio import worker_gc
from lfs_telemetry.studio.worker_gc import GcPause
from tests.lap_builders import (
    GarbageWitness,
    automatic_collector,
    eager_collector,
    settle_worker_gc,
)


@pytest.fixture(autouse=True)
def _collector_as_found():
    pytest.importorskip("PySide6")
    settle_worker_gc()
    enabled = gc.isenabled()
    yield
    assert not worker_gc.paused(), "a test left the collector paused"
    assert gc.isenabled() == enabled


def test_the_collector_is_off_while_someone_holds_the_pause():
    loader, dock = GcPause(), GcPause()
    with automatic_collector():
        loader.hold()
        assert not gc.isenabled() and worker_gc.paused() and loader.held
        loader.hold()  # twice by the same owner counts once
        dock.hold()
        loader.release()
        assert not gc.isenabled(), "the dock still has workers running"
        loader.release()  # not held any more: nothing
        assert not gc.isenabled()
        dock.release()
        assert gc.isenabled() and not worker_gc.paused() and not dock.held


def test_a_collector_that_was_off_is_left_off():
    # An application that collects on the GUI thread by other means keeps
    # the automatic collector off for good: the pause must not undo that.
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        pause = GcPause()
        pause.hold()
        assert worker_gc.paused()
        pause.release()
        assert not gc.isenabled() and not worker_gc.paused()
    finally:
        if was_enabled:
            gc.enable()


def test_what_became_due_is_collected_by_the_one_who_lets_go():
    with eager_collector():
        pause = GcPause()
        pause.hold()
        freed_on = GarbageWitness.scatter(20)
        # Far more allocations than the threshold: nothing is collected.
        _ = [[i] for i in range(500)]
        assert freed_on == []
        # While it lasts, the owner can have the young garbage collected...
        pause.collect_young()
        assert len(freed_on) == 20
        more = GarbageWitness.scatter(5)
        # ... and what is left goes when the pause ends, on this thread.
        pause.release()
        assert len(more) == 5
        assert set(freed_on + more) == {threading.current_thread()}
        pause.collect_young()  # not held: does nothing
