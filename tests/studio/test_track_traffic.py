"""Spatial order of the traffic layer, from InSim to the painted rows."""

from __future__ import annotations

import json
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QFontMetricsF, QImage

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import MAP_ARROW_COLORS, OVERLAY_DRIVER, OVERLAY_ROAD
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules._base import NOTE_PT
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules.track_traffic import (
    TrackTrafficWindow,
    build_traffic_view,
)
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import CCI_LAG, CCI_OOB, CompCar, InSimMCI
from lfs_telemetry.telemetry.track.loader import cached_track_geometry
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _snapshot(*others, track="BL1"):
    route = cached_track_geometry(track)
    assert route is not None
    ctx = RaceContext()
    ctx.track = track
    ctx.race_in_progress = 1
    ctx.view_player_id = 4
    ctx.connected = True
    # The observed car is at the line. Negative indices come before the line.
    ctx.last_mci = InSimMCI(
        cars=[
            CompCar(
                node=int(route.pth_node[i]),
                lap=3 if pos == 16 else 5,
                player_id=pos,
                position=pos,
                info=info,
                x_m=float(route.xy[i, 0]),
                y_m=float(route.xy[i, 1]),
                z_m=0.0,
                speed_ms=20.0,
                direction_rad=0.0,
                heading_rad=0.0,
                ang_vel_rads=0.0,
            )
            for pos, i, info in (*others, (4, 0, 0))
        ]
    )
    return json.loads(json.dumps(build_snapshot(ctx, armed=True, samples_count=1)))


@pytest.mark.parametrize("track", ["BL1", "BL1R"])
def test_three_nearest_per_side_across_finish_even_if_lapped(track):
    snap = _snapshot(
        (5, -2, 0),
        (1, 3, 0),
        (16, 1, 0),
        (8, 4, 0),
        (3, 2, 0),
        (7, -1, 0),
        (2, -3, 0),
        (6, -4, 0),
        track=track,
    )
    view = build_traffic_view(snap)
    assert view.own.place == "P4" and not view.message
    assert [r.place for r in view.ahead] == ["P16", "P3", "P1"]
    assert [r.place for r in view.behind] == ["P7", "P5", "P2"]
    assert 0 < view.ahead[0].metres < view.ahead[1].metres < view.ahead[2].metres
    assert 0 > view.behind[0].metres > view.behind[1].metres > view.behind[2].metres


@pytest.mark.parametrize(
    ("position", "node_offset", "ranked", "physical"),
    [
        (16, 2, "behind", "ahead"),
        (1, -2, "ahead", "behind"),
        (5, 2, "behind", "ahead"),
        (3, -2, "ahead", "behind"),
    ],
)
def test_gaps_prioritise_classification_while_traffic_keeps_track_order(
    position, node_offset, ranked, physical
):
    # P4 catches a lower-ranked car or is caught by a higher-ranked one.
    snap = _snapshot((position, node_offset, 0))
    gaps = snap["traffic"]
    me = observer_state(snap)["me"]
    assert gaps[f"{ranked}_pos"] == position
    # Only an immediate neighbour can supply Observer's split comparison.
    # The gap indicator can use the nearest available classified car.
    if abs(position - 4) == 1:
        assert me[ranked]["pos"] == position
    else:
        assert me[ranked] is None
    assert me[physical] is None
    for field in ("plid", "pos", "gap_m", "gap_s"):
        assert gaps[f"{physical}_{field}"] is None

    view = build_traffic_view(snap)
    assert [row.place for row in getattr(view, physical)] == [f"P{position}"]
    assert not getattr(view, ranked)


def _sent(snap):
    """The list of the engineer's page, as the overlay writes it."""
    state = observer_state(snap)
    traffic = state["me"]["traffic"]
    return [
        [(f"P{state['rows'][i]['pos']}", metres) for i, metres in traffic[side]]
        for side in ("ahead", "behind")
    ] + [traffic["note"]]


def test_the_engineer_page_is_sent_the_cars_of_the_overlay():
    snap = _snapshot(
        (5, -2, 0), (1, 3, 0), (16, 1, 0), (8, 4, 0), (3, 2, 0), (7, -1, 0), (6, -4, 0)
    )
    snap["standings"].insert(0, None)  # the state leaves out what is not a row
    snap["standings"][1]["in_pit"] = True
    view = build_traffic_view(snap)
    ahead, behind, note = _sent(snap)
    assert ahead == [(row.place, row.metres) for row in view.ahead] and len(ahead) == 3
    assert behind == [(row.place, row.metres) for row in view.behind] and len(behind) == 3
    assert note == ""


@pytest.mark.parametrize(
    ("own", "other", "facts", "note"),
    [
        ({"in_pit": True}, {}, {}, "pits"),
        ({}, {}, {"track": "XX1"}, "no_track"),
        ({"node": None}, {}, {}, "no_position"),
        ({}, {"in_pit": True}, {}, "alone"),
        ({}, {"node": None}, {}, "no_position"),
    ],
)
def test_the_engineer_page_is_told_why_there_are_no_cars(own, other, facts, note):
    snap = {**_snapshot((5, 1, 0)), **facts}
    for row in snap["standings"]:
        row.update(own if row["view"] else other)
    assert _sent(snap) == [[], [], note]


def test_a_car_without_a_position_leaves_the_list_of_the_engineer_partial():
    snap = _snapshot((1, 1, CCI_LAG), (2, 2, 0))
    (ahead, behind, note) = _sent(snap)
    assert [place for place, _ in ahead] == ["P2"] and not behind and note == "partial"
    # Metres are live: they go with the signal, and spectators never have them.
    assert observer_state({**snap, "capture_ended": True})["me"]["traffic"] is None
    assert observer_state(snap, public_only=True)["me"] is None


def test_exactly_alongside_keeps_all_three_neighbours_on_the_busy_side():
    snap = _snapshot((3, 1, 0), (1, 2, 0), (6, 3, 0), (8, 0, 0))
    view = build_traffic_view(snap)
    assert [r.place for r in view.ahead] == ["P3", "P1", "P6"]
    assert [(r.place, r.metres) for r in view.behind] == [("P8", 0)]


def test_ties_are_stable_even_if_the_snapshot_order_changes():
    snap = _snapshot((9, 1, 0), (3, 1, 0), (7, 1, 0), (11, 1, 0))
    view = build_traffic_view(snap)
    assert [r.place for r in view.ahead] == ["P3", "P7", "P9"]
    snap["standings"].reverse()
    assert build_traffic_view(snap) == view


@pytest.mark.parametrize("info", [CCI_OOB, CCI_LAG])
def test_bad_car_data_cannot_displace_a_valid_car(info):
    snap = _snapshot((1, 1, info), (2, 2, 0), (3, 3, 0))
    assert snap["standings"][0]["node"] is None
    snap["standings"][1]["plid"] = "?"
    view = build_traffic_view(snap)
    assert view.message == tr("Partial data")
    assert [r.place for r in view.ahead] == ["P2", "P3"]


def test_no_guessing_from_place_or_invalid_positions():
    snap = _snapshot((2, 0, 0))
    other, own = snap["standings"]
    other.pop("x")
    view = build_traffic_view(snap)
    assert not view.ahead and not view.behind
    assert view.message == tr("Track position unavailable")
    own.pop("node")
    assert build_traffic_view(snap).own is None
    assert build_traffic_view(dict(snap, track="XX1")).message == tr("Track reference unavailable")
    assert build_traffic_view(dict(snap, insim_connected=False)).message == tr("Waiting for InSim")


def test_pits_and_qualifying():
    snap = _snapshot((2, 1, 0))
    snap["session_mode"] = "qualifying"
    view = build_traffic_view(snap)
    assert not view.own.place and not view.ahead[0].place
    other, own = snap["standings"]
    other["in_pit"] = True
    view = build_traffic_view(snap)
    assert view.own and not view.ahead and not view.behind
    assert view.message == tr("No other cars on track")
    own["in_pit"] = True
    assert build_traffic_view(snap).message == tr("IN THE PITS")


def test_layer_picker_shows_the_full_group_and_a_lapped_car(qapp):
    example = ExampleSource("track_traffic")
    view = build_traffic_view(example.snapshot)
    assert view.own.place == "P4" and not view.message
    assert [r.place for r in view.ahead] == ["P16", "P3", "P1"]
    assert [r.place for r in view.behind] == ["P7", "P5", "P6"]


def test_traffic_uses_driver_colours_without_reordering_the_rows(qapp):
    snap = _snapshot((1, 1, 0), (7, -1, 0))
    for row in snap["standings"]:
        row["name"] = f"Car {row['pos']}"
    source = LiveDataSource()
    win = TrackTrafficWindow(source)
    try:
        source.feed(snap)
        # Off-screen there are no system fonts, and the first text drawn in a
        # process is what loads the bundled one. Alone, this test began with boxes.
        win.render_to_image()
        plain = win.render_to_image()
        rows = [dict(row, name_runs=[[row["pos"], row["name"]]]) for row in snap["standings"]]
        source.feed(dict(snap, standings=rows))
        coloured = win.render_to_image()
        view = win._build_view()
        assert view.ahead[0].name_runs == ((1, "Car 1"),)
        assert view.own.name_runs == ((4, "Car 4"),)
        assert view.behind[0].name_runs == ((7, "Car 7"),)
        assert coloured.size() == plain.size() and coloured != plain
        source.feed(snap)
        assert win.render_to_image() == plain
    finally:
        dispose(win)


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("full", [True, False])
def test_driver_stays_in_middle_without_direction_labels(qapp, monkeypatch, scale, full):
    snap = _snapshot((16, 1, 0), (3, 2, 0), (7, -1, 0), (5, -2, 0), (2, 3, 0), (9, -3, 0))
    for car in snap["standings"]:
        car["name"] = f"N{car['pos']}"
        if not full and car["pos"] not in (4, 7):
            car["in_pit"] = True
    source = LiveDataSource()
    source.feed(snap)
    win = TrackTrafficWindow(source)
    draws = {}
    original = win._draw_text

    def record(painter, rect, flags, text, font, colour):
        draws[text] = (rect.center().y(), colour)
        return original(painter, rect, flags, text, font, colour)

    try:
        win.resize(*(round(n * scale) for n in win._default_size))
        monkeypatch.setattr(win, "_draw_text", record)
        win.render_to_image()
        assert not {tr("AHEAD"), tr("BEHIND"), "YOU", "TÚ", "▲", "▼"}.intersection(draws)
        assert draws["N4"][1] == draws["P4"][1] == OVERLAY_DRIVER
        assert draws["N7"][1] != OVERLAY_DRIVER
        assert draws["N4"][0] == pytest.approx(win.height() / 2)
        names = sorted((key for key in draws if key.startswith("N")), key=lambda key: draws[key][0])
        assert names == (["N2", "N3", "N16", "N4", "N7", "N5", "N9"] if full else ["N4", "N7"])
    finally:
        dispose(win)


@pytest.fixture()
def painted(qapp):
    """The pixels of the layer for a snapshot, at twice its size."""
    source = LiveDataSource()
    win = TrackTrafficWindow(source)
    win.resize(500, 360)

    def paint(snap) -> np.ndarray:
        source.feed(snap)
        image = win.render_to_image().convertToFormat(QImage.Format.Format_ARGB32)
        return np.frombuffer(image.constBits(), dtype=np.uint32).reshape(360, 500).copy()

    yield paint
    dispose(win)


#: The road at twice its size, and the rows of three cars, ours and three more.
ROAD = slice(120, 180)
ROWS = [slice(round(22 + 316 / 7 * n), round(22 + 316 / 7 * (n + 1))) for n in range(7)]


def test_each_car_is_on_the_road_in_its_colour_of_the_map(painted):
    # The leader of the race in front of a lapped car, and ours fourth.
    snap = _snapshot((1, 1, 0), (16, 2, 0), (3, 3, 0), (5, -1, 0), (2, -2, 0), (9, -3, 0))
    lapped = next(row for row in snap["standings"] if row["pos"] == 16)
    lapped["laps_vs_view"] = -2
    view = build_traffic_view(snap)
    roles = [row.role for row in (*reversed(view.ahead), view.own, *view.behind)]
    assert roles == ["bronze", "lap_behind", "gold", "own", "behind", "silver", "behind"]
    pixels = painted(snap)
    tones = {role: MAP_ARROW_COLORS[role].rgba() for role in roles}
    for role, row in zip(roles, ROWS, strict=True):
        body = pixels[row, ROAD]
        assert np.count_nonzero(body == tones[role]) > 150, role
        others = [tone for other, tone in tones.items() if other != role]
        assert not np.isin(body, others).any(), "one row for each car"


def test_outside_a_race_no_car_is_ahead_of_ours(painted):
    snap = _snapshot((1, 1, 0), (5, -1, 0)) | {"session_mode": "practice"}
    view = build_traffic_view(snap)
    assert (view.ahead[0].role, view.own.role, view.behind[0].role) == ("unknown", "own", "unknown")
    pixels = painted(snap)
    assert np.count_nonzero(pixels[ROWS[2], ROAD] == MAP_ARROW_COLORS["unknown"].rgba()) > 150
    assert not (pixels == MAP_ARROW_COLORS["gold"].rgba()).any()


def test_the_road_goes_on_beyond_the_rows_and_is_not_drawn_without_our_car(painted):
    snap = _snapshot((1, 1, 0))
    road = painted(snap) == OVERLAY_ROAD.rgba()
    assert road[60:300, 128:172].mean() > 0.8, "whole between the first row and the last"
    assert not road[:10].any() and not road[-10:].any(), "it fades at the ends"
    assert not road[:, :118].any() and not road[:, 182:].any()
    for row in snap["standings"]:
        row["node"] = None
    assert not (painted(snap) == OVERLAY_ROAD.rgba()).any()


def test_a_note_fits_under_the_last_row(painted):
    snap = _snapshot((3, 1, 0), (5, -1, 0), (6, -2, 0), (7, -3, 0), (9, 4, 0))
    whole = painted(snap)
    next(row for row in snap["standings"] if row["pos"] == 9)["node"] = None
    assert build_traffic_view(snap).message == tr("Partial data")
    partial = painted(snap)
    assert (partial[-28:] != whole[-28:]).any()
    # P9 was also in the list: compare from our row down.
    assert (partial[ROWS[3].start : -28] == whole[ROWS[3].start : -28]).all()


def test_a_long_name_is_narrowed_before_it_is_cut(qapp, monkeypatch):
    source = LiveDataSource()
    win = TrackTrafficWindow(source)
    drawn = {}
    original = win._draw_text

    def record(painter, rect, flags, text, font, colour):
        drawn[text] = (font.stretch(), rect.width())
        return original(painter, rect, flags, text, font, colour)

    def show(name: str) -> None:
        snap = _snapshot((1, 1, 0))
        for row in snap["standings"]:
            row["name"] = "Me" if row["view"] else name
        drawn.clear()
        source.feed(snap)
        win.render_to_image()

    try:
        monkeypatch.setattr(win, "_draw_text", record)
        show("n")
        whole, room = drawn["n"]
        assert whole in (0, 100)
        fitting = room / QFontMetricsF(win._font(NOTE_PT + 1.0)).horizontalAdvance("n")
        long = "n" * int(fitting * 1.15)
        show(long)
        assert 80 < drawn[long][0] < 100
        show("n" * int(fitting * 2))
        cut = next(text for text in drawn if text.endswith("\N{HORIZONTAL ELLIPSIS}"))
        assert drawn[cut][0] == 80 and len(cut) > fitting
    finally:
        dispose(win)
