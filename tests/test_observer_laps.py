"""The laps of the session on the Observer server: the engineer's, and nobody else's.

Every server of these tests listens on 127.0.0.1 and on a port the system picks.
"""

from __future__ import annotations

import gzip
import http.client
import json
from collections.abc import Iterator
from contextlib import closing

import pytest

from lfs_telemetry.app.observer_server import LAPS_PATH, ObserverServer, is_laps_path

_ENGINEER = {"live": True, "me": {"row": 0}, "rows": [{"name": "Test Driver", "plid": 3}]}
_PUBLIC = {**_ENGINEER, "me": None}
_LIST = {
    "revision": 5,
    "track": "BL1",
    "car": "XFG",
    "laps": [{"id": 3, "stint": 1, "lap": 7, "time_ms": 78096}],
}
_LAP = {"id": 3, "lap": 7, "traces": {"t": list(range(0, 80000, 40)), "speed": [101.5] * 2000}}


@pytest.fixture
def server() -> Iterator[ObserverServer]:
    served = ObserverServer()
    served.start(0)
    try:
        yield served
    finally:
        served.stop()


def read(
    server: ObserverServer, path: str, encoding: str = ""
) -> tuple[int, dict[str, str], bytes]:
    with closing(http.client.HTTPConnection("127.0.0.1", server.port(), timeout=5)) as client:
        client.request("GET", path, headers={"Accept-Encoding": encoding} if encoding else {})
        answer = client.getresponse()
        return answer.status, {k.lower(): v for k, v in answer.getheaders()}, answer.read()


def _laps(server: ObserverServer) -> None:
    server.set_lap(3, _LAP)
    server.set_laps(_LIST)


def test_the_engineer_page_reads_the_list_and_each_lap_by_its_number(server):
    server.set_state(_ENGINEER)
    _laps(server)
    status, headers, body = read(server, "/laps.json")
    assert status == 200 and headers["content-type"].startswith("application/json")
    assert headers["cache-control"] == "no-store" and json.loads(body) == _LIST
    status, _headers, body = read(server, "/laps/3.json")
    assert status == 200 and json.loads(body) == _LAP
    # A newer list or lap replaces the one before.
    server.set_laps({**_LIST, "revision": 6})
    assert json.loads(read(server, "/laps.json")[2])["revision"] == 6
    assert read(server, "/laps/4.json")[0] == 404


def test_a_lap_travels_compressed_to_a_browser_that_asks_for_it(server):
    server.set_state(_ENGINEER)
    _laps(server)
    plain = read(server, "/laps/3.json")[2]
    status, headers, body = read(server, "/laps/3.json", "gzip, deflate")
    assert status == 200 and headers["content-encoding"] == "gzip"
    assert headers["vary"] == "Accept-Encoding" and int(headers["content-length"]) == len(body)
    assert len(body) < len(plain) / 3 and gzip.decompress(body) == plain


def test_the_laps_are_kept_only_while_the_picture_is_the_engineers(server):
    """They are the telemetry of the verified driver, like the pedals."""
    # Before any picture, and with the public one, a lap handed over is not taken.
    for state in (None, _PUBLIC):
        if state:
            server.set_state(state)
        _laps(server)
        assert read(server, "/laps.json")[0] == 404 and read(server, "/laps/3.json")[0] == 404
    server.set_state(_ENGINEER)
    _laps(server)
    assert read(server, "/laps.json")[0] == 200 and read(server, "/laps/3.json")[0] == 200
    # The driver leaves the car, or Studio goes back to the spectators' page.
    server.set_state(_PUBLIC)
    assert read(server, "/laps.json")[0] == 404 and read(server, "/laps/3.json")[0] == 404
    assert read(server, "/state.json")[0] == 200
    # A lap that was still being reduced arrives late: it is not served, now or afterwards.
    server.set_lap(3, _LAP)
    assert read(server, "/laps/3.json")[0] == 404
    server.set_state(_ENGINEER)
    assert read(server, "/laps/3.json")[0] == 404 and read(server, "/laps.json")[0] == 404


def test_forgetting_the_laps_forgets_every_lap_and_nothing_else(server):
    server.set_state(_ENGINEER)
    _laps(server)
    server.set_lap(4, {**_LAP, "id": 4})
    server.set_laps(None)
    for path in ("/laps.json", "/laps/3.json", "/laps/4.json"):
        assert read(server, path)[0] == 404, path
    for path in ("/state.json", "/track.json", "/events.json", "/strings.json"):
        assert read(server, path)[0] == 200, path


@pytest.mark.parametrize(
    "path",
    [
        "/laps",
        "/laps/",
        "/laps/0.json",
        "/laps/03.json",
        "/laps/x.json",
        "/laps/3",
        "/laps/3.json/x",
        "/laps/1234567890.json",
        "/laps/../state.json",
        "/laps.json/3.json",
        "/laps/-3.json",
    ],
)
def test_nothing_else_under_that_name_is_a_lap(server, path):
    server.set_state(_ENGINEER)
    _laps(server)
    assert not is_laps_path(path)
    assert read(server, path)[0] == 404


def test_a_remote_guest_gets_the_laps_only_with_their_own_permission(server):
    server.set_state(_ENGINEER)
    _laps(server)
    session = server.remote_session(True)
    assert session is not None
    for path in (LAPS_PATH, "/laps/3.json"):
        assert server.remote_document(session, path) is None
        assert json.loads(server.remote_document(session, path, laps=True)) in (_LIST, _LAP)
    # The permission adds the laps and nothing else, and only to a live invitation.
    for path in ("/laps/x.json", "/camera.json", "/video.json", "/index.html"):
        assert server.remote_document(session, path, laps=True) is None
    assert server.remote_document(object(), LAPS_PATH, laps=True) is None
    assert server.remote_document(session, "/state.json", laps=True) is not None


# ---------------------------------------------------------------------------
# The best lap of another car, which the list names among its rivals
# ---------------------------------------------------------------------------

_RIVAL = {**_LAP, "id": "r12", "lap": 5, "driver": "Ana"}
_WITH_RIVAL = {**_LIST, "rivals": [{"id": "r12", "driver": "Ana", "lap": 5, "time_ms": 77000}]}


def _rival(server: ObserverServer) -> None:
    server.set_lap("r12", _RIVAL)
    server.set_laps(_WITH_RIVAL)


def test_the_best_lap_of_another_car_is_read_by_the_name_the_list_gives_it(server):
    server.set_state(_ENGINEER)
    _laps(server)
    _rival(server)
    assert is_laps_path("/laps/r12.json") and is_laps_path("/laps/r255.json")
    status, headers, body = read(server, "/laps/r12.json", "gzip")
    assert status == 200 and headers["content-encoding"] == "gzip"
    assert json.loads(gzip.decompress(body)) == _RIVAL
    assert json.loads(read(server, "/laps.json")[2]) == _WITH_RIVAL
    # A car that betters its lap goes on by the same name.
    server.set_lap("r12", {**_RIVAL, "lap": 6})
    assert json.loads(read(server, "/laps/r12.json")[2])["lap"] == 6
    # A remote guest reads it with the permission of the laps, and not without.
    session = server.remote_session(True)
    assert server.remote_document(session, "/laps/r12.json") is None
    assert json.loads(server.remote_document(session, "/laps/r12.json", laps=True))["id"] == "r12"


@pytest.mark.parametrize(
    "listing", [{**_WITH_RIVAL, "rivals": []}, _LIST, {**_LIST, "rivals": None}, None]
)
def test_a_list_that_names_another_car_no_more_forgets_its_lap(server, listing):
    server.set_state(_ENGINEER)
    _laps(server)
    _rival(server)
    server.set_lap("r30", {**_RIVAL, "id": "r30"})
    server.set_laps({**_WITH_RIVAL, "rivals": [*_WITH_RIVAL["rivals"], {"id": "r30"}]})
    assert read(server, "/laps/r12.json")[0] == read(server, "/laps/r30.json")[0] == 200
    server.set_laps(listing)
    assert read(server, "/laps/r12.json")[0] == read(server, "/laps/r30.json")[0] == 404
    # The laps of the driver stay for as long as there is a list.
    assert read(server, "/laps/3.json")[0] == (404 if listing is None else 200)
    # One of the two is still named: only the other goes.
    server.set_state(_ENGINEER)
    _laps(server)
    _rival(server)
    server.set_lap("r30", {**_RIVAL, "id": "r30"})
    server.set_laps({**_WITH_RIVAL, "rivals": [{"id": "r30"}]})
    assert read(server, "/laps/r12.json")[0] == 404 and read(server, "/laps/r30.json")[0] == 200


@pytest.mark.parametrize(
    "name", ["x", "r", "r0", "r07", "r1234", "R7", "rr7", "7r", "../state", "3/x", "", 0, -3, "03"]
)
def test_a_lap_under_a_name_that_is_no_lap_is_not_taken(server, name):
    server.set_state(_ENGINEER)
    _laps(server)
    before = json.loads(read(server, "/state.json")[2])
    server.set_lap(name, _RIVAL)
    path = f"/laps/{name}.json"
    assert not is_laps_path(path)
    assert read(server, path)[0] == 404
    assert json.loads(read(server, "/state.json")[2]) == before


def test_the_best_lap_of_another_car_is_kept_only_for_the_engineer(server):
    for state in (None, _PUBLIC):
        if state is not None:
            server.set_state(state)
        _rival(server)
        assert read(server, "/laps/r12.json")[0] == 404
    server.set_state(_ENGINEER)
    _rival(server)
    assert read(server, "/laps/r12.json")[0] == 200
    # The picture goes back to everybody's: it goes with the laps of the driver.
    server.set_state(_PUBLIC)
    assert read(server, "/laps/r12.json")[0] == 404
