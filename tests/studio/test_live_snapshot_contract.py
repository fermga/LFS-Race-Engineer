"""The contract between the producer of ``live.json`` and its readers (RED-08).

The snapshot is written by the capture process
(``telemetry.live_publisher.build_snapshot``) and read by the overlay
modules of the Live tab, by the race dashboard and by the page of the
observer (``telemetry.observer_feed``). :data:`READERS` is the reader's
half of the contract: every key a view reads, and who reads it.
The tests check it three ways:

* against the code: each view is fed a snapshot that records the keys
  read from it, and must read exactly its keys of the table;
* against real data: the two connection flags and raw track node
  postdate the reference capture;
* against the producer: every key of the table is in what
  ``build_snapshot`` builds today.

:data:`UNREAD` lists what the producer publishes and nobody reads. The
aim of RED-08 is an empty list: when the producer stops publishing an
entry, delete it here. A key published without a reader that is *not*
listed fails the test. :data:`RETIRED` are the keys the producer has
stopped publishing: the snapshot of the real capture, taken before, still
has them.
"""

from __future__ import annotations

import json
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.app.observer_car import exported_fuel, local_driver
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.camera_panel import CameraPanel
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.session import build_session_view
from lfs_telemetry.studio.widgets.live_modules.track_traffic import build_traffic_view
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from lfs_telemetry.studio.widgets.observer_tab import _radar_driver
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from lfs_telemetry.telemetry.line_share import LineShare
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_feed import GapWatch, PlaceWatch, TyreWatch, observer_state
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    DL_ENGINE,
    DLF_ENGINE_SEVERE,
    HLVC_WALL,
    PSE_FR_DAM,
    PTYPE_REMOTE,
    CompCar,
    InSimHotLapValid,
    InSimMCI,
    InSimObjectHit,
    InSimPit,
    InSimPitStopFinish,
    InSimTakeOverCar,
)
from lfs_telemetry.telemetry.radar import RadarModel
from tests._capture_sim import feed
from tests._fake_insim import is_npl, is_sta
from tests.studio._live_fixtures import (
    VIEW_PLID,
    SpyDict,
    dispose,
    key_paths,
    real_snapshot,
    real_snapshot_from_disk,
    show,
)

DASHBOARD = "dashboard"
OBSERVER = "observer"
#: The one that reads the file, for every view of Studio.
SOURCE = "source"

#: Snapshot key -> the views that read it: ids of the Live tab's module
#: registry, the race dashboard and the page of the observer.
READERS: dict[str, tuple[str, ...]] = {
    # The clock of the capture, and how fast the race goes by it: when each
    # thing was where the snapshot says, for the pictures made after that. And
    # how long ago a car gained or lost a place.
    "ts": (SOURCE, OBSERVER),
    "cars_age_s": (SOURCE, OBSERVER),
    "game_pace": (SOURCE,),
    # --- observed car, from OutGauge / OutSim -----------------------------
    "view_gear": ("gear", DASHBOARD, OBSERVER),
    "view_throttle": ("controls", OBSERVER),
    "view_brake": ("controls", OBSERVER),
    "view_clutch": ("controls", OBSERVER),
    "view_steer_deg": ("controls", OBSERVER),
    "view_rpm": ("rpm", "rpm_dial", OBSERVER),
    "view_speed_kmh": ("speed", "speed_dial", "pit_limiter", "grip", DASHBOARD, OBSERVER),
    # Pace, sectors, consumption and tyre readings for the observer.
    "pace_3_ms": (OBSERVER,),
    "view_previous_best_sectors_ms": (OBSERVER,),
    "qualifying_ref_sectors_ms": (OBSERVER,),
    "fuel_burn_pct_per_lap": (OBSERVER,),
    "tyre_laps": (OBSERVER,),
    # The whole laps of the pace: the grip of each tyre over them and its air by sector.
    "tyre_trend": ("grip_trend", OBSERVER),
    "view_fuel_pct": ("fuel_pct", DASHBOARD, OBSERVER),
    "fuel_laps_remaining": ("fuel_laps", DASHBOARD, OBSERVER),
    "fuel_margin_laps": ("fuel_laps", DASHBOARD, OBSERVER),
    # Finer than the place of its row, and with its movement. The share of the
    # lap on the line is counted from it for the engineer too.
    "view_pose": ("track_map", "theoretical_line", OBSERVER),
    "view_pose.x": ("track_map", "theoretical_line", OBSERVER),
    "view_pose.y": ("track_map", "theoretical_line", OBSERVER),
    "view_pose.heading_rad": ("track_map", "theoretical_line"),
    "view_pose.vx_ms": ("track_map", "theoretical_line"),
    "view_pose.vy_ms": ("track_map", "theoretical_line"),
    "view_pose.yaw_rate": ("track_map", "theoretical_line"),
    "view_accel_lat_ms2": ("gmeter",),
    "view_accel_lon_ms2": ("gmeter",),
    "view_pit_limiter": ("pit_limiter",),
    "view_show_lights": ("pit_limiter", "rpm", OBSERVER),
    "tyres": ("grip", OBSERVER),
    "tyres[].corner": ("grip", OBSERVER),
    "tyres[].temp_c": (OBSERVER,),
    "tyres[].slip_frac": ("grip", OBSERVER),
    "tyres[].slip_ratio": ("grip",),
    "tyres[].load_n": ("grip", OBSERVER),
    "tyres[].tan_slip": ("grip",),
    "tyres[].touching": ("grip", OBSERVER),
    "tyres[].slip_frac_peak": ("grip", OBSERVER),
    "tyres[].slip_excess": ("grip",),
    "tyres[].lock": ("grip", OBSERVER),
    "tyres[].spin": ("grip", OBSERVER),
    "tyres[].slide": ("grip", OBSERVER),
    # --- timing -------------------------------------------------------------
    "current_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "last_lap_ms": ("session_info", DASHBOARD),
    "best_lap_ms": ("session_info", DASHBOARD),
    "delta_vs_best_ms": ("delta", "delta_dial", "session_info", DASHBOARD, OBSERVER),
    "speed_delta_kmh_vs_best": ("speed_delta", "speed_delta_dial", OBSERVER),
    "predicted_lap_ms": (DASHBOARD,),
    "spb_ms": (DASHBOARD,),
    "lap_averages_ms": (DASHBOARD,),
    "lap_averages_ms.stint": (DASHBOARD,),
    "lap_averages_ms.clean": (DASHBOARD,),
    "lap_averages_ms.total": (DASHBOARD,),
    # --- session ------------------------------------------------------------
    "track": ("track_traffic", "track_map", "theoretical_line", "race_circle", DASHBOARD, OBSERVER),
    "weather": (DASHBOARD,),
    "session_mode": (
        "session_info",
        "pace",
        "radar",
        "track_traffic",
        "track_map",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "session_generation": ("theoretical_line", OBSERVER),
    "view_local_driver": ("rpm", OBSERVER),
    "view_car_id": ("rpm", OBSERVER),
    "view_last_stop": (OBSERVER,),
    "view_last_stop.plid": (OBSERVER,),
    "view_last_stop.laps_done": (OBSERVER,),
    "view_last_stop.num_stops": (OBSERVER,),
    "view_last_stop.stop_time_ms": (OBSERVER,),
    "view_last_stop.work": (OBSERVER,),
    "view_last_stop.tyres": (OBSERVER,),
    "view_last_stop.fuel_add": (OBSERVER,),
    "race_laps_total": ("session_info", OBSERVER),
    "capture_ended": (
        "fuel_laps",
        "flags",
        "session_info",
        "track_traffic",
        "track_map",
        "theoretical_line",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "insim_connected": (
        "fuel_laps",
        "flags",
        "session_info",
        "track_traffic",
        "track_map",
        "theoretical_line",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "num_sectors": ("session_info", OBSERVER),
    "split_nodes": ("track_map", "theoretical_line", "race_circle", OBSERVER),
    "armed": (DASHBOARD,),
    "samples": (DASHBOARD,),
    "view_position": ("session_info", DASHBOARD),
    # --- traffic around the observed car -------------------------------------
    "traffic": (
        "radar",
        "session_info",
        "gap_ahead",
        "gap_behind",
        "flags",
        DASHBOARD,
        OBSERVER,
    ),
    "traffic.num_cars": ("session_info", DASHBOARD),
    "traffic.ahead_plid": ("radar", OBSERVER),
    "traffic.ahead_pos": ("gap_ahead",),
    "traffic.ahead_gap_m": ("radar", "gap_ahead", DASHBOARD, OBSERVER),
    "traffic.ahead_gap_s": ("session_info", "gap_ahead", DASHBOARD),
    "traffic.behind_plid": ("radar", OBSERVER),
    "traffic.behind_pos": ("gap_behind",),
    "traffic.behind_gap_m": ("radar", "gap_behind", DASHBOARD, OBSERVER),
    "traffic.behind_gap_s": ("session_info", "gap_behind", DASHBOARD),
    "traffic.blue_flag": ("flags",),
    "traffic.yellow_flag": ("flags",),
    # --- classification -----------------------------------------------------
    # (the pit limiter reads the observed car's own row: is it in the pit lane?)
    # (the radar gives each car its colour of the map)
    "standings": (
        "session_info",
        "pace",
        "pit_limiter",
        "fuel_laps",
        "radar",
        "track_traffic",
        "track_map",
        "theoretical_line",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].pos": (
        "session_info",
        "pace",
        "radar",
        "track_traffic",
        "track_map",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].name": (
        "session_info",
        "track_traffic",
        "theoretical_line",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].name_runs": ("session_info", "track_traffic", DASHBOARD, OBSERVER),
    "standings[].entry_id": (OBSERVER,),
    "standings[].handover": (OBSERVER,),
    "standings[].handover.count": (OBSERVER,),
    "standings[].handover.previous": (OBSERVER,),
    "standings[].handover.previous_runs": (OBSERVER,),
    "standings[].handover.lap": (OBSERVER,),
    "standings[].lap": ("session_info", "theoretical_line", DASHBOARD, OBSERVER),
    "standings[].is_ai": (OBSERVER,),  # Eligibility for the local driver's controls only.
    "standings[].laps_vs_view": (
        "pace",
        "radar",
        "track_traffic",
        "track_map",
        "race_circle",
        OBSERVER,
    ),
    "standings[].last_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "standings[].pace_3_ms": (OBSERVER,),
    "standings[].recent_laps": ("pace", OBSERVER),
    "standings[].best_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "standings[].view": (
        "session_info",
        "pace",
        "pit_limiter",
        "fuel_laps",
        "radar",
        "track_traffic",
        "track_map",
        "theoretical_line",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].gap_to_leader_s": ("session_info", OBSERVER),
    "standings[].gap_to_leader_ms": ("session_info", OBSERVER),
    "standings[].interval_s": ("session_info", OBSERVER),
    "standings[].interval_ms": ("session_info", OBSERVER),
    "standings[].laps_down": ("session_info", "fuel_laps", DASHBOARD, OBSERVER),
    "standings[].in_pit": (
        "session_info",
        "pit_limiter",
        "track_traffic",
        "track_map",
        "theoretical_line",
        "fuel_laps",
        "race_circle",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].pit_stops": ("session_info", OBSERVER),
    "standings[].penalty": ("session_info", OBSERVER),
    "standings[].events": (OBSERVER,),
    "standings[].events.incident": (OBSERVER,),
    "standings[].events.closing_kmh": (OBSERVER,),
    "standings[].events.repair": (OBSERVER,),
    "standings[].events.zones": (OBSERVER,),
    "standings[].off_path": ("session_info", OBSERVER),
    "standings[].retired": ("session_info", OBSERVER),
    # (for the page of the observer: which car is which from one snapshot to
    # the next, where it is on the track, the flag it is shown, the finish)
    "standings[].plid": (
        "pace",
        "radar",
        "track_traffic",
        "theoretical_line",
        "race_circle",
        OBSERVER,
    ),
    "standings[].grid_pos": (OBSERVER,),
    "standings[].checkpoint": (OBSERVER,),
    "standings[].speed_kmh": (OBSERVER,),
    "standings[].node": ("track_traffic", "track_map", "race_circle", OBSERVER),
    "standings[].x": ("track_traffic", "track_map", "theoretical_line", "race_circle", OBSERVER),
    "standings[].y": ("track_traffic", "track_map", "theoretical_line", "race_circle", OBSERVER),
    "standings[].heading_rad": ("track_map", "theoretical_line", OBSERVER),
    "standings[].vx": ("track_map", "theoretical_line"),
    "standings[].vy": ("track_map", "theoretical_line"),
    "standings[].w": ("track_map", "theoretical_line"),
    "standings[].blue_flag": (OBSERVER,),
    "standings[].yellow_flag": (OBSERVER,),
    "standings[].finished": ("fuel_laps", "session_info", DASHBOARD, OBSERVER),
    # (the sectors of the car's last lap, and which of them are a best)
    "standings[].sectors_ms": (OBSERVER,),
    "standings[].sector_marks": (OBSERVER,),
    "standings[].best_lap_sectors_ms": ("session_info", OBSERVER),
    "standings[].current_sectors_ms": ("session_info", OBSERVER),
    "standings[].current_sector_marks": (OBSERVER,),
    # --- radar --------------------------------------------------------------
    "cars": ("radar", OBSERVER),
    "cars[].plid": ("radar", OBSERVER),
    "cars[].x": ("radar", OBSERVER),
    "cars[].y": ("radar", OBSERVER),
    "cars[].d": ("radar", OBSERVER),
    "cars[].h": ("radar", OBSERVER),
    "cars[].vx": ("radar", OBSERVER),
    "cars[].vy": ("radar", OBSERVER),
    "cars[].w": ("radar", OBSERVER),
    "cars[].view": ("radar", OBSERVER),
}

#: Published today, read by nobody. Shrink it as the producer is pruned.
UNREAD: frozenset[str] = frozenset(
    {
        "tyres[].fx_n",
        "tyres[].fy_n",
    }
)

#: Published today, but not yet by the capture that left the real snapshot.
NEWER: frozenset[str] = frozenset(
    {
        "cars_age_s",
        "game_pace",
        "capture_ended",
        "insim_connected",
        "session_generation",
        "view_local_driver",
        "view_car_id",
        "view_last_stop",
        "view_last_stop.plid",
        "view_last_stop.laps_done",
        "view_last_stop.num_stops",
        "view_last_stop.stop_time_ms",
        "view_last_stop.work",
        "view_last_stop.tyres",
        "view_last_stop.fuel_add",
        "view_steer_deg",
        "view_pose",
        "view_pose.x",
        "view_pose.y",
        "view_pose.heading_rad",
        "view_pose.vx_ms",
        "view_pose.vy_ms",
        "view_pose.yaw_rate",
        "standings[].grid_pos",
        "standings[].name_runs",
        "standings[].entry_id",
        "standings[].handover",
        "standings[].handover.count",
        "standings[].handover.previous",
        "standings[].handover.previous_runs",
        "standings[].handover.lap",
        "standings[].checkpoint",
        "split_nodes",
        "view_show_lights",
        "standings[].node",
        "standings[].heading_rad",
        "standings[].vx",
        "standings[].vy",
        "standings[].w",
        "cars[].vx",
        "cars[].vy",
        "cars[].w",
        "standings[].recent_laps",
        "standings[].is_ai",
        "standings[].laps_vs_view",
        "standings[].pace_3_ms",
        "standings[].penalty",
        "standings[].events",
        "standings[].events.incident",
        "standings[].events.closing_kmh",
        "standings[].events.repair",
        "standings[].events.zones",
        "standings[].off_path",
        "standings[].retired",
        "standings[].current_sectors_ms",
        "standings[].current_sector_marks",
        "standings[].best_lap_sectors_ms",
        "tyre_laps",
        "tyre_trend",
        "pace_3_ms",
        "view_previous_best_sectors_ms",
        "qualifying_ref_sectors_ms",
    }
)

#: In the real snapshot, and no longer published: nobody read them (RED-08).
RETIRED: frozenset[str] = frozenset(
    {
        "view_plid",
        "view_lap",  # completed laps; the views show the lap of the car's own row
        "view_speed_ms",
        "view_handbrake",
        "view_max_slip",
        "view_max_slip_ratio",
        "view_x_m",
        "view_y_m",
        "view_heading_rad",
        "view_node",
        "ghost_node",
        "race_in_progress",  # the views use session_mode, derived from it
        "standings[].rank_mode",
        "standings[].gap_to_leader_m",
        "standings[].interval_m",
        "cars[].rel_v",
        "cars[].node",
        "cars[].lap",
        "cars_world",
        "cars_world[].plid",
        "cars_world[].x",
        "cars_world[].y",
        "cars_world[].pos",
        "cars_world[].node",
        "cars_world[].lap",
        "cars_world[].view",
    }
)

CONSUMERS = [mid for mid, _label, _factory in _MODULES] + [DASHBOARD, OBSERVER]


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _expected_reads(consumer: str) -> set[str]:
    # What a view shows comes from the source, which has read its own keys.
    who = {consumer} if consumer == OBSERVER else {consumer, SOURCE}
    return {key for key, readers in READERS.items() if who & set(readers)}


def _variants() -> list[dict]:
    """Real snapshot, plus the cases that take the other branches of the views."""
    race = real_snapshot(insim_connected=True, view_local_driver=True, view_car_id="XFG")
    # Profile lookup requires a confirmed human in the viewed car.
    next(row for row in race["standings"] if row["view"])["is_ai"] = False
    race["standings"][0].update(
        entry_id=101,
        handover={"count": 1, "previous": "Lee", "previous_runs": [[4, "Lee"]], "lap": 2},
    )
    race["view_last_stop"] = {
        "plid": VIEW_PLID,
        "laps_done": 2,
        "num_stops": 1,
        "stop_time_ms": 8_409,
        "work": PSE_FR_DAM,
        "tyres": [255, 255, 1, 1],
        "fuel_add": None,
    }

    qualifying = real_snapshot(session_mode="qualifying", race_in_progress=2)
    for row in qualifying["standings"]:
        row.update(gap_to_leader_s=None, interval_s=None, gap_to_leader_ms=300, interval_ms=100)

    close = real_snapshot(view_pit_limiter=True, race_laps_total=10, fuel_margin_laps=-0.2)
    close["track"] = "BL1"
    for i, row in enumerate(close["standings"]):
        row.update(node=364 + i, x=None, y=None)
    close["cars"][0].update(x=2.0, y=0.5, d=2.06)
    close["traffic"]["ahead_plid"] = close["cars"][0]["plid"]

    pits = real_snapshot(
        view_show_lights=DL_ENGINE | DLF_ENGINE_SEVERE,
        insim_connected=True,
        view_local_driver=True,
        view_steer_deg=8.5,
    )
    pits["standings"][2]["penalty"] = 1
    pits["standings"][5].update(laps_down=1, in_pit=True, pit_stops=2)
    for i, row in enumerate(pits["standings"]):
        row["view"] = i == 2  # cars on both sides of the observed driver in the order
        row.update(events={}, retired=i == 3, off_path=i == 1, heading_rad=0.4)
    pits["standings"][2]["events"] = {"repair": "repaired", "zones": ["front"]}
    pits["standings"][1]["events"] = {"incident": "wall"}
    pits["standings"][3]["events"] = {"incident": "contact", "closing_kmh": 3.6}
    pits["standings"][4]["events"] = {"incident": "object", "closing_kmh": 45.0}
    pits["standings"][5]["events"] = {"repair": "repairing", "zones": ["rr"]}

    pose = {"x": 132.45, "y": 521.86, "heading_rad": 0.4, "vx_ms": 2, "vy_ms": 7, "yaw_rate": 0}
    sectors = real_snapshot(track="BL1", num_sectors=3, split_nodes=[94, 254], view_pose=pose)
    for row in sectors["standings"]:
        row.update(heading_rad=0.4, vx=2.0, vy=7.0, w=0.0)  # the cars go on between snapshots
        row.update(sectors_ms=[33_100, 34_050, 34_109], sector_marks=[0, 1, 2])
        row.update(current_sectors_ms=[33_020, 34_060], current_sector_marks=[1, 0])
    qualifying.update(num_sectors=3)
    for row in qualifying["standings"]:
        row.update(current_sectors_ms=[33_100], current_sector_marks=[2])
    for snap in (sectors, qualifying):
        for row in snap["standings"]:
            row["best_lap_sectors_ms"] = [33_100, 34_050, row["best_lap_ms"] - 67_150]
    return [race, qualifying, close, pits, sectors]


def _reads(make) -> set[str]:
    """Keys read by the view built by ``make(source)`` over every variant."""
    log: set[str] = set()
    for snap in _variants():
        source = LiveDataSource()
        widget = show(make(source))
        try:
            source.feed(SpyDict(snap, log))
            if isinstance(widget, lm.SessionInfoWindow):
                for compact in (True, False):
                    widget.set_compact_mode(compact)
                    widget.render_to_image()
            elif hasattr(widget, "render_to_image"):
                widget.render_to_image()
        finally:
            dispose(widget)
    return log


def _observer_reads() -> set[str]:
    """Keys read to make the picture the page of the observer is sent."""
    log: set[str] = set()
    for snap in _variants():
        spy = SpyDict(snap, log)
        exported_fuel(spy)
        LineShare().update(spy)
        if local_driver(spy) is not None and _radar_driver(spy, VIEW_PLID):
            radar = RadarModel()
            radar.read(spy)
            radar.view()
        observer_state(
            spy, PlaceWatch().update(spy), GapWatch().update(spy), TyreWatch().update(spy)
        )
    # Replay status belongs to the direct spectator feed, outside live.json.
    return log - {"spectator_replay"}


def _make(consumer: str):
    if consumer == DASHBOARD:
        return lambda source: RaceDashboardDock(CaptureRunner(), SignalBus(), source=source)
    factory = next(f for mid, _label, f in _MODULES if mid == consumer)
    return lambda source: factory(source, 0.85)


# ---------------------------------------------------------------------------
# The table against the code
# ---------------------------------------------------------------------------


def test_table_names_only_real_consumers():
    named = {reader for readers in READERS.values() for reader in readers}
    assert named == {SOURCE, *CONSUMERS}, "every module of the Live tab reads something"


@pytest.mark.parametrize("consumer", CONSUMERS)
def test_each_view_reads_exactly_its_keys_of_the_table(qapp, consumer):
    read = _observer_reads() if consumer == OBSERVER else _reads(_make(consumer))
    assert read == _expected_reads(consumer)


def test_every_window_class_is_offered_by_the_live_tab(qapp):
    """A window nobody can open is dead code (RED-03 removed four of them)."""
    registered = set()
    for _mid, _label, factory in _MODULES:
        window = factory(LiveDataSource(), 0.85)
        registered.add(type(window).__name__)
        window.deleteLater()
    exported = {name for name in lm.__all__ if name.endswith("Window") and not name.startswith("_")}
    assert exported == registered


# ---------------------------------------------------------------------------
# The table against real data
# ---------------------------------------------------------------------------


def test_every_key_read_is_in_the_real_snapshot():
    published = key_paths(real_snapshot())
    assert set(READERS) - published == NEWER
    assert published - set(READERS) == UNREAD | RETIRED


def test_fixture_is_the_real_live_json():
    on_disk = real_snapshot_from_disk()
    if on_disk is None:
        pytest.skip("the real capture is not on this machine")
    assert real_snapshot() == on_disk
    assert set(READERS) - key_paths(on_disk) == NEWER


# ---------------------------------------------------------------------------
# The table against the producer
# ---------------------------------------------------------------------------


def _car(plid: int, position: int, x: float, y: float, node: int) -> CompCar:
    return CompCar(
        node=node,
        lap=3,
        player_id=plid,
        position=position,
        info=0,
        x_m=x,
        y_m=y,
        z_m=0.0,
        speed_ms=30.0,
        direction_rad=0.0,
        heading_rad=0.0,
        ang_vel_rads=0.0,
    )


def _produced_snapshot() -> dict:
    """What the capture publishes for a three-car race, as read back from JSON."""
    ctx = RaceContext(connected=True)
    feed(
        ctx,
        is_sta(view_plid=1),
        is_npl(1, pname=b"^1^lA^r^4^v^3^^^7Ana"),
        is_npl(2, ucid=6, pname=b"^4Lee", ptype=PTYPE_REMOTE),
    )
    ctx.update(InSimTakeOverCar(2, 6, 8))
    feed(ctx, is_npl(2, ucid=8, pname=b"^7T^0^v^3Driver", ptype=PTYPE_REMOTE, req_i=1))
    ctx.lap_count = {1: 2, 2: 2, 3: 2}
    ctx.last_lap_ms = {1: 106_582, 2: 101_259, 3: 101_235}
    ctx.lap_times_ms = {1: [110_766, 106_582], 2: [101_300, 101_259], 3: [101_400, 101_235]}
    ctx.last_mci = InSimMCI(
        cars=[
            _car(2, 1, 0.0, 60.0, 30),
            _car(1, 2, 0.0, 0.0, 20),
            _car(3, 3, 2.0, -30.0, 10),
        ]
    )
    ctx.update(InSimHotLapValid(2, HLVC_WALL, 1000, 20, 0, 0, 0, 0))
    ctx.update(InSimObjectHit(3, 12.5, 1200, 0, 0, 30, 0, 0, 0, 0, 0, 0, 0))
    ctx.update(InSimPit(1, 2, 0, 0, 0, 1, (0, 0, 0, 0), PSE_FR_DAM))
    ctx.update(InSimPitStopFinish(1, 8_409))
    snap = build_snapshot(
        ctx,
        armed=True,
        samples_count=24_186,
        current_lap_ms=23_298,
        last_sample_speed_ms=7.587,
        last_sample_rpm=4129.0,
        last_sample_gear=2,
        last_sample_fuel_pct=47.29,
        last_sample_throttle=0.0,
        last_sample_brake=0.0,
        last_sample_pose={
            "x": 0.0,
            "y": 0.0,
            "heading_rad": 0.0,
            "vx_ms": 0.0,
            "vy_ms": 7.587,
            "yaw_rate": 0.0,
        },
        last_sample_accel_lat_ms2=-0.196,
        last_sample_accel_lon_ms2=0.799,
        last_sample_tyres=real_snapshot()["tyres"],
        monotonic_ts=428_818.854,
        delta_to_best_ms=2749,
        predicted_lap_ms=55_164,
        spb_ms=None,
        fuel_laps_remaining=38.3,
        last_sample_pit_limiter=False,
        last_sample_show_lights=0,
        speed_delta_ms_vs_best=-17.14,
        node_to_s_m=[float(10 * i) for i in range(100)],
        track_length_m=1000.0,
    )
    return json.loads(json.dumps(snap))


def test_coloured_team_tags_and_symbols_reach_studio_through_live_json(qapp):
    snap = _produced_snapshot()
    leader = ((7, "T"), (0, "|"), (3, "Driver"))
    driver = ((1, "<A>"), (4, "|"), (3, "^"), (7, "Ana"))
    compact = build_session_view(snap, compact=True)
    detail = build_session_view(snap)
    traffic = build_traffic_view(snap)
    assert compact.leader == "T|Driver"
    assert compact.leader_runs == detail.rows[0].name_runs == traffic.ahead[0].name_runs == leader
    assert detail.rows[1].name == traffic.own.name == "<A>|^Ana"
    assert detail.rows[1].name_runs == traffic.own.name_runs == driver

    source = LiveDataSource()
    dock = show(RaceDashboardDock(CaptureRunner(), SignalBus(), source=source))
    panel = CameraPanel()
    try:
        source.feed(snap)
        table = dock._standings_table
        assert table._names == {1: leader, 2: driver}
        assert "> 2 <A>|^Ana" in table.text()
        coloured = table.grab().toImage()
        text = table.text()
        plain = [dict(row, name_runs=[]) for row in snap["standings"]]
        source.feed(dict(snap, standings=plain))
        assert not table._names and table.text() == text
        assert table.grab().toImage() != coloured

        state = observer_state(snap, public_only=True)
        state["director"] = {"token": 10, "allowed": True, "target": 1}
        panel.update_state(state)
        assert panel._driver.currentText() == "P2  <A>|^Ana"
        assert panel._options[1][2] == ((8, "P2  "), *driver)
    finally:
        dispose(panel)
        dock.shutdown()
        dispose(dock)


def test_every_key_read_is_published_by_the_producer():
    published = key_paths(_produced_snapshot())
    missing = set(READERS) - published
    assert not missing, f"the views read keys the producer no longer publishes: {sorted(missing)}"


def test_producer_publishes_no_new_key_without_a_reader():
    published = key_paths(_produced_snapshot())
    without_reader = published - set(READERS)
    unexpected = without_reader - UNREAD
    assert not unexpected, (
        f"published without a reader: {sorted(unexpected)}. "
        "Give the key a reader (and a line in READERS) or do not publish it."
    )
