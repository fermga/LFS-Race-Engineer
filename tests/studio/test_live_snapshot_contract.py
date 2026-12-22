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
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_tab import _MODULES
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_feed import GapWatch, PlaceWatch, observer_state
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimMCI
from tests.studio._live_fixtures import (
    SpyDict,
    dispose,
    key_paths,
    real_snapshot,
    real_snapshot_from_disk,
    show,
)

DASHBOARD = "dashboard"
OBSERVER = "observer"

#: Snapshot key -> the views that read it: ids of the Live tab's module
#: registry, the race dashboard and the page of the observer.
READERS: dict[str, tuple[str, ...]] = {
    # The clock of the capture: how long ago a car gained or lost a place.
    "ts": (OBSERVER,),
    # --- observed car, from OutGauge / OutSim -----------------------------
    "view_gear": ("gear", DASHBOARD, OBSERVER),
    "view_rpm": ("rpm",),
    "view_speed_kmh": ("speed", "pit_limiter", "grip", DASHBOARD, OBSERVER),
    # (the pedals, for the page of the observer: how the car is being driven)
    "pace_3_ms": (OBSERVER,),
    "view_previous_best_sectors_ms": (OBSERVER,),
    "qualifying_ref_sectors_ms": (OBSERVER,),
    "fuel_burn_pct_per_lap": (OBSERVER,),
    "last_lap_tyres": (OBSERVER,),
    "view_fuel_pct": ("fuel_pct", DASHBOARD, OBSERVER),
    "fuel_laps_remaining": ("fuel_laps", DASHBOARD, OBSERVER),
    "fuel_margin_laps": ("fuel_laps", DASHBOARD, OBSERVER),
    "view_accel_lat_ms2": ("gmeter",),
    "view_accel_lon_ms2": ("gmeter",),
    "view_pit_limiter": ("pit_limiter",),
    "tyres": ("grip", OBSERVER),
    "tyres[].corner": ("grip", OBSERVER),
    "tyres[].temp_c": (OBSERVER,),
    "tyres[].slip_frac": ("grip",),
    "tyres[].slip_ratio": ("grip",),
    "tyres[].load_n": ("grip",),
    "tyres[].tan_slip": ("grip",),
    "tyres[].touching": ("grip",),
    "tyres[].slip_frac_peak": ("grip",),
    "tyres[].slip_excess": ("grip",),
    "tyres[].lock": ("grip",),
    "tyres[].spin": ("grip",),
    "tyres[].slide": ("grip",),
    # --- timing -------------------------------------------------------------
    "current_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "last_lap_ms": ("session_info", DASHBOARD),
    "best_lap_ms": ("session_info", DASHBOARD),
    "delta_vs_best_ms": ("delta", "session_info", DASHBOARD, OBSERVER),
    "speed_delta_kmh_vs_best": ("speed_delta", OBSERVER),
    "predicted_lap_ms": (DASHBOARD,),
    "spb_ms": (DASHBOARD,),
    "lap_averages_ms": (DASHBOARD,),
    "lap_averages_ms.stint": (DASHBOARD,),
    "lap_averages_ms.clean": (DASHBOARD,),
    "lap_averages_ms.total": (DASHBOARD,),
    # --- session ------------------------------------------------------------
    "track": ("track_traffic", "track_map", DASHBOARD, OBSERVER),
    "weather": (DASHBOARD,),
    "session_mode": ("session_info", "track_traffic", "track_map", DASHBOARD, OBSERVER),
    "race_laps_total": ("session_info", OBSERVER),
    "capture_ended": ("fuel_laps", "track_traffic", "track_map", DASHBOARD, OBSERVER),
    "insim_connected": ("fuel_laps", "track_traffic", "track_map", DASHBOARD, OBSERVER),
    "num_sectors": (OBSERVER,),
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
    ),
    "traffic.num_cars": ("session_info", DASHBOARD),
    "traffic.ahead_plid": ("radar",),
    "traffic.ahead_pos": ("gap_ahead",),
    "traffic.ahead_gap_m": ("radar", "gap_ahead", DASHBOARD),
    "traffic.ahead_gap_s": ("session_info", "gap_ahead", DASHBOARD),
    "traffic.behind_plid": ("radar",),
    "traffic.behind_pos": ("gap_behind",),
    "traffic.behind_gap_m": ("radar", "gap_behind", DASHBOARD),
    "traffic.behind_gap_s": ("session_info", "gap_behind", DASHBOARD),
    "traffic.blue_flag": ("flags",),
    "traffic.yellow_flag": ("flags",),
    # --- classification -----------------------------------------------------
    # (the pit limiter reads the observed car's own row: is it in the pit lane?)
    "standings": (
        "session_info",
        "pit_limiter",
        "fuel_laps",
        "track_traffic",
        "track_map",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].pos": ("session_info", "track_traffic", "track_map", DASHBOARD, OBSERVER),
    "standings[].name": ("session_info", "track_traffic", DASHBOARD, OBSERVER),
    "standings[].lap": ("session_info", DASHBOARD, OBSERVER),
    "standings[].is_ai": ("track_map", OBSERVER),
    "standings[].laps_vs_view": ("track_map", OBSERVER),
    "standings[].last_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "standings[].best_lap_ms": ("session_info", DASHBOARD, OBSERVER),
    "standings[].view": (
        "session_info",
        "pit_limiter",
        "fuel_laps",
        "track_traffic",
        "track_map",
        DASHBOARD,
        OBSERVER,
    ),
    "standings[].gap_to_leader_s": ("session_info", OBSERVER),
    "standings[].gap_to_leader_ms": ("session_info", OBSERVER),
    "standings[].interval_s": ("session_info", OBSERVER),
    "standings[].interval_ms": ("session_info", OBSERVER),
    "standings[].laps_down": ("session_info", "fuel_laps", DASHBOARD, OBSERVER),
    "standings[].in_pit": ("session_info", "pit_limiter", "track_traffic", "track_map", OBSERVER),
    "standings[].pit_stops": ("session_info", OBSERVER),
    # (for the page of the observer: which car is which from one snapshot to
    # the next, where it is on the track, the flag it is shown, the finish)
    "standings[].plid": ("track_traffic", OBSERVER),
    "standings[].node": ("track_traffic", "track_map", OBSERVER),
    "standings[].x": ("track_traffic", "track_map", OBSERVER),
    "standings[].y": ("track_traffic", "track_map", OBSERVER),
    "standings[].heading_rad": ("track_map", OBSERVER),
    "standings[].blue_flag": (OBSERVER,),
    "standings[].yellow_flag": (OBSERVER,),
    "standings[].finished": ("fuel_laps", DASHBOARD, OBSERVER),
    # (the sectors of the car's last lap, and which of them are a best)
    "standings[].sectors_ms": (OBSERVER,),
    "standings[].sector_marks": (OBSERVER,),
    # --- radar --------------------------------------------------------------
    "cars": ("radar",),
    "cars[].plid": ("radar",),
    "cars[].x": ("radar",),
    "cars[].y": ("radar",),
    "cars[].d": ("radar",),
    "cars[].h": ("radar",),
    "cars[].view": ("radar",),
}

#: Published today, read by nobody. Shrink it as the producer is pruned.
UNREAD: frozenset[str] = frozenset(
    {
        # Kept in the snapshot for compatibility with earlier readers.
        "view_throttle",
        "view_brake",
        "tyres[].fx_n",
        "tyres[].fy_n",
    }
)

#: Published today, but not yet by the capture that left the real snapshot.
NEWER: frozenset[str] = frozenset(
    {
        "capture_ended",
        "insim_connected",
        "standings[].node",
        "standings[].heading_rad",
        "standings[].is_ai",
        "standings[].laps_vs_view",
        "last_lap_tyres",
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
        # Only the pedal windows read them, and no view offered those (RED-03).
        "view_clutch",
        "view_handbrake",
        "view_max_slip",
        "view_max_slip_ratio",
        "view_x_m",
        "view_y_m",
        "view_heading_rad",
        "view_node",
        "ghost_node",
        "race_in_progress",  # the views use session_mode, derived from it
        "standings[].speed_kmh",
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
    return {key for key, readers in READERS.items() if consumer in readers}


def _variants() -> list[dict]:
    """Real snapshot, plus the cases that take the other branches of the views."""
    race = real_snapshot()

    qualifying = real_snapshot(session_mode="qualifying", race_in_progress=2)
    for row in qualifying["standings"]:
        row.update(gap_to_leader_s=None, interval_s=None, gap_to_leader_ms=300, interval_ms=100)

    close = real_snapshot(view_pit_limiter=True, race_laps_total=10, fuel_margin_laps=-0.2)
    close["track"] = "BL1"
    for i, row in enumerate(close["standings"]):
        row.update(node=364 + i, x=None, y=None)
    close["cars"][0].update(x=2.0, y=0.5, d=2.06)
    close["traffic"]["ahead_plid"] = close["cars"][0]["plid"]

    pits = real_snapshot()
    pits["standings"][5].update(laps_down=1, in_pit=True, pit_stops=2)
    for i, row in enumerate(pits["standings"]):
        row["view"] = i == 2  # cars on both sides of the observed driver in the order

    sectors = real_snapshot(num_sectors=3)  # a track with two split lines
    for row in sectors["standings"]:
        row.update(sectors_ms=[33_100, 34_050, 34_109], sector_marks=[0, 1, 2])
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
        observer_state(spy, PlaceWatch().update(spy), GapWatch().update(spy))
    return log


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
    assert named <= set(CONSUMERS)
    assert set(CONSUMERS) == named, "every module of the Live tab reads something"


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
    ctx = RaceContext()
    ctx.track = "BL1"
    ctx.weather = 0
    ctx.race_in_progress = 1
    ctx.view_player_id = 1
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
        last_sample_accel_lat_ms2=-0.196,
        last_sample_accel_lon_ms2=0.799,
        last_sample_tyres=real_snapshot()["tyres"],
        monotonic_ts=428_818.854,
        delta_to_best_ms=2749,
        predicted_lap_ms=55_164,
        spb_ms=None,
        fuel_laps_remaining=38.3,
        last_sample_pit_limiter=False,
        speed_delta_ms_vs_best=-17.14,
        node_to_s_m=[float(10 * i) for i in range(100)],
        track_length_m=1000.0,
    )
    return json.loads(json.dumps(snap))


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
