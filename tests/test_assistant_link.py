"""The files that Studio and the server of the assistant leave for each other."""

from __future__ import annotations

import os
import threading
import time

import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.app import assistant_link as link


def test_what_is_written_is_read_and_nothing_is_left_beside_it():
    assert link.read(link.STATE) == {}
    assert link.write(link.STATE, {"allowed": True, "language": "ру"})
    assert link.read(link.STATE) == {"allowed": True, "language": "ру"}
    assert [path.name for path in link.folder().iterdir()] == [link.STATE]
    assert link.folder().parent == user_dirs.data_dir()
    link.forget(link.STATE)
    link.forget(link.STATE)
    assert link.read(link.STATE) == {}


@pytest.mark.parametrize("content", [b"", b"{", b"[1]", b"\xff\xfe", b"null"])
def test_a_damaged_file_counts_as_none(content):
    link.write(link.STATE, {})
    (link.folder() / link.STATE).write_bytes(content)
    assert link.read(link.STATE) == {}


def test_a_file_that_somebody_reads_is_waited_for(monkeypatch):
    real, tries = os.replace, []

    def busy(source, target):
        tries.append(source)
        if len(tries) < 3:
            raise PermissionError
        real(source, target)

    monkeypatch.setattr(link.os, "replace", busy)
    assert link.write(link.STATE, {"allowed": True})
    assert len(tries) == 3 and link.read(link.STATE) == {"allowed": True}


def test_a_folder_that_cannot_be_written_is_no_accident(monkeypatch):
    def refuse(*_args):
        raise PermissionError

    monkeypatch.setattr(link.os, "replace", refuse)
    assert link.write(link.STATE, {"allowed": True}) is False
    assert list(link.folder().iterdir()) == []


def test_studio_counts_as_open_while_it_keeps_saying_so():
    state = {"studio": {"at": 1000.0, "page": "summary"}}
    assert link.studio(state, 1000.0 + link.HEARTBEAT_S) == state["studio"]
    assert link.studio(state, 1000.0 + 10 * link.HEARTBEAT_S) is None
    # A clock put back must not keep a closed Studio open for hours.
    assert link.studio(state, 1000.0 - 3600) is None
    for none in ({}, {"studio": None}, {"studio": {}}, {"studio": {"at": "now"}}):
        assert link.studio(none, 1000.0) is None


def test_the_answer_of_studio_is_the_one_to_this_request():
    def studio():
        while not (request := link.read(link.SHOW)):
            time.sleep(0.01)
        link.write(link.SHOWN, {"id": "of another one", "text": "no"})
        time.sleep(0.1)
        link.write(link.SHOWN, {"id": request["id"], "text": f"page {request['page']}"})

    thread = threading.Thread(target=studio)
    thread.start()
    assert link.ask_to_show({"page": "tyres"}) == "page tyres"
    thread.join()


def test_a_request_that_nobody_took_is_not_found_later(monkeypatch):
    monkeypatch.setattr(link, "SHOW_WAIT_S", 0.1)
    assert link.ask_to_show({"page": "tyres"}) == ""
    assert link.read(link.SHOW) == {}
