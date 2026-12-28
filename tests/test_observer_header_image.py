"""The image of the menu bar of Studio in the header of the Observer pages."""

from __future__ import annotations

import hashlib
import json

import pytest

from lfs_telemetry.app.observer_server import HEADER_MAX_BYTES, HEADER_PATH, ObserverServer
from tests import test_observer_remote as remote
from tests import test_observer_server as local
from tests.test_observer_server import _DRIVER_DOM, _run_page_script, ask

server = local.server
invite = remote.invite

_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG = _SIGNATURE + b"the picture of a team"
_OTHER = _SIGNATURE + b"another picture"


def _mark(png: bytes) -> str:
    return hashlib.sha256(png).hexdigest()[:12]


def _appearance(served: ObserverServer) -> dict | None:
    return json.loads(ask(served, "/state.json")[2]).get("appearance")


def _assert_image(response, png: bytes) -> None:
    status, headers, body = response
    assert status == 200 and headers["content-type"] == "image/png"
    assert headers["x-content-type-options"] == "nosniff"
    assert "no-store" in headers["cache-control"]
    assert body == png and len(body) == int(headers["content-length"])


def test_the_pages_learn_of_the_image_by_a_mark_and_fetch_the_picture_apart(server):
    assert HEADER_PATH == "/header.png"
    assert ask(server, HEADER_PATH)[0] == 404
    server.set_appearance("engineer", False)
    assert _appearance(server) == {"skin": "engineer", "light": False}
    server.set_header_image(_PNG)
    # The appearance says only that there is a picture, and which: nothing of it.
    assert _appearance(server) == {"skin": "engineer", "light": False, "image": _mark(_PNG)}
    assert len(_mark(_PNG)) == 12 and b"picture" not in ask(server, "/state.json")[2]
    _assert_image(ask(server, HEADER_PATH), _PNG)
    assert ask(server, HEADER_PATH + "?x=1")[0] == 404
    # Another skin keeps the image, and a new picture of the timing keeps both.
    server.set_appearance("engineer", True)
    server.set_state({"rows": [], "session": {}})
    assert _appearance(server) == {"skin": "engineer", "light": True, "image": _mark(_PNG)}
    # Another image is another mark; none takes the mark and the picture away.
    server.set_header_image(_OTHER)
    assert _appearance(server)["image"] == _mark(_OTHER) != _mark(_PNG)
    _assert_image(ask(server, HEADER_PATH), _OTHER)
    server.set_header_image(None)
    assert _appearance(server) == {"skin": "engineer", "light": True}
    assert ask(server, HEADER_PATH)[0] == 404


def test_an_image_set_before_the_skin_goes_out_with_it():
    served = ObserverServer()
    served.set_header_image(_PNG)
    assert served.header_image() == _PNG
    served.set_appearance("engineer", False)
    served.start(0)
    try:
        assert _appearance(served) == {"skin": "engineer", "light": False, "image": _mark(_PNG)}
    finally:
        served.stop()


@pytest.mark.parametrize(
    "bad",
    [
        b"GIF89a a picture",
        b"\xff\xd8\xff\xe0 a photograph",
        b"",
        _SIGNATURE + b"x" * HEADER_MAX_BYTES,
        bytearray(_PNG),
        "a path/to/a.png",
    ],
)
def test_only_a_small_png_is_shared(server, bad):
    server.set_appearance("engineer", False)
    server.set_header_image(_PNG)
    with pytest.raises(ValueError, match="header image"):
        server.set_header_image(bad)
    # What was shared before is still what is shared.
    assert _appearance(server)["image"] == _mark(_PNG)
    _assert_image(ask(server, HEADER_PATH), _PNG)
    largest = _SIGNATURE + b"x" * (HEADER_MAX_BYTES - len(_SIGNATURE))
    server.set_header_image(largest)
    assert server.header_image() == largest


def test_a_guest_over_the_internet_has_the_image_while_the_invitation_lasts(invite):
    room = invite()
    room.source.set_appearance("engineer", False)
    room.source.set_header_image(_PNG)
    assert room.call("header.png")[0] == 403
    first = room.approve()
    assert room.share.add_device()
    second = room.approve()
    _assert_image(room.call("header.png", cookie=first), _PNG)
    # Only the picture itself: never a path that the guest writes.
    assert room.call("header.png?file=x", cookie=first)[0] == 403
    assert room.call("/header.png", cookie=first)[0] == 403
    assert room.share.disconnect(1)
    assert room.call("header.png", cookie=first)[0] == 403
    _assert_image(room.call("header.png", cookie=second), _PNG)
    # No image is not the end of the invitation.
    room.source.set_header_image(None)
    assert room.call("header.png", cookie=second)[0] == 404
    status, _headers, body = room.call("state.json", cookie=second)
    assert status == 200 and "image" not in json.loads(body)["appearance"]


def test_an_engineer_who_waits_for_the_driver_has_the_image_as_everybody_does(invite):
    """The page of a guest that waits is told of the image: it must be able to fetch it."""
    room = invite(engineer=True)
    room.source.set_appearance("engineer", False)
    room.source.set_header_image(_PNG)
    cookie = room.approve()
    room.source.set_state({**remote._DRIVER, "live": False})
    room.share._tick()
    state = json.loads(room.call("state.json", cookie=cookie)[2])
    assert state["session"]["waiting_driver"] and not state["me"]
    assert state["appearance"]["image"] == _mark(_PNG)
    _assert_image(room.call("header.png", cookie=cookie), _PNG)
    # And nothing of the driver comes with it.
    assert not json.loads(room.call("track.json", cookie=cookie)[2])


def test_the_page_fetches_the_image_when_its_mark_changes_and_shows_it_in_the_header():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const asked = [], revoked = [], timers = [];
const good = {ok:true, headers:{get:name => name === "Content-Type" ? "image/png" : null}, blob:async () => ({})};
let reply = good, made = 0;
globalThis.fetch = async (path,options) => {
  asked.push(path);
  assert.deepEqual([options.cache,options.mode,options.credentials,options.redirect],["no-store","same-origin","same-origin","error"]);
  if (reply instanceof Error) throw reply;
  return reply;
};
URL.createObjectURL = () => "blob:"+(++made);
URL.revokeObjectURL = url => revoked.push(url);
globalThis.setTimeout = (run,ms) => timers.push([run,ms]);
const image = $("header-image");
image.removeAttribute = name => { delete image[name]; };
(async () => {
  await syncHeaderImage("0123456789ab");
  assert.deepEqual(asked,["header.png"]);
  assert.deepEqual([image.src,image.hidden],["blob:1",false]);
  // The same mark is the same picture: nothing is asked for.
  await syncHeaderImage("0123456789ab");
  assert.equal(asked.length,1);
  // Another mark is another picture, and the one before it is let go.
  await syncHeaderImage("ba9876543210");
  assert.deepEqual([asked.length,image.src,revoked],[2,"blob:2",["blob:1"]]);
  // What is not a mark is no image: the header goes without one.
  for (const bad of [undefined,null,"","0123456789AB","0123456789abc","../header.png",7]) await syncHeaderImage(bad);
  assert.deepEqual([asked.length,image.src,image.hidden,revoked],[2,undefined,true,["blob:1","blob:2"]]);
  // A picture that does not come, or is not one: the page is shown without it and asks again in a while.
  for (const [failed,count] of [[{...good, ok:false},3],[{...good, headers:{get:() => "text/html"}},4],[Error("offline"),5]]) {
    reply = failed;
    await syncHeaderImage("0123456789ab");
    assert.deepEqual([asked.length,image.hidden,timers.at(-1)[1]],[count,true,5000]);
    await syncHeaderImage("0123456789ab");
    assert.equal(asked.length,count);  // not at once
    timers.at(-1)[0]();
  }
  reply = good;
  await syncHeaderImage("0123456789ab");
  assert.deepEqual([asked.length,image.src,image.hidden],[6,"blob:3",false]);
  // A late retry does not undo a picture that came in the meantime.
  for (const [run] of timers) run();
  await syncHeaderImage("0123456789ab");
  assert.equal(asked.length,6);
  // A mark that changes while its picture is on its way: the older picture is dropped.
  let arrive;
  reply = {...good, blob:() => new Promise(done => { arrive = done; })};
  const slow = syncHeaderImage("111111111111");
  await null; await null;
  reply = good;
  await syncHeaderImage("222222222222");
  assert.equal(image.src,"blob:4");
  arrive({});
  await slow;
  assert.deepEqual([image.src,revoked.at(-1)],["blob:4","blob:5"]);
  // The mark rides the appearance that the timing carries.
  document.documentElement = {dataset:{}, style:{setProperty() {}, removeProperty() {}}};
  syncAppearance({skin:"engineer", light:false, image:"333333333333"});
  await null; await null; await null; await null;
  assert.deepEqual([asked.length,image.src],[9,"blob:6"]);
  syncAppearance({skin:"engineer", light:false});
  await null;
  assert.equal(image.hidden,true);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_an_image_that_did_not_come_is_asked_for_again_with_the_same_appearance():
    """The retry was left to the next picture of the timing, and that one never asked.

    The appearance had not changed, so the page went no further: one failed
    request left the header without its image until the skin changed.
    """
    _run_page_script(
        _DRIVER_DOM
        + r"""
const asked = [], timers = [];
const good = {ok:true, headers:{get:name => name === "Content-Type" ? "image/png" : null}, blob:async () => ({})};
let reply = Error("offline");
globalThis.fetch = async path => {
  asked.push(path);
  if (reply instanceof Error) throw reply;
  return reply;
};
URL.createObjectURL = () => "blob:1";
URL.revokeObjectURL = () => {};
globalThis.setTimeout = (run,ms) => timers.push([run,ms]);
const image = $("header-image");
image.removeAttribute = name => { delete image[name]; };
document.documentElement = {dataset:{}, style:{setProperty() {}, removeProperty() {}}};
const turn = () => new Promise(resolve => setImmediate(resolve));
const look = {skin:"engineer", light:false, image:"0123456789ab"};
(async () => {
  syncAppearance(look);
  await turn();
  assert.deepEqual([asked.length,image.src],[1,undefined]);
  // Every picture of the timing brings the same appearance: nothing is asked for at once.
  syncAppearance({...look});
  await turn();
  assert.equal(asked.length,1);
  // After a while it is asked for again, and this time it comes.
  timers.at(-1)[0]();
  reply = good;
  syncAppearance({...look});
  await turn();
  assert.deepEqual([asked.length,image.src],[2,"blob:1"]);
  syncAppearance({...look});
  await turn();
  assert.equal(asked.length,2);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )
