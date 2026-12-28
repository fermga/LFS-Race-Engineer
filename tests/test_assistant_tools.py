"""What an assistant can ask, answered from laps on disk and from a live file."""

from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path

import pytest

from lfs_telemetry.app import assistant_desk
from lfs_telemetry.app import assistant_link as link
from lfs_telemetry.app.assistant_desk import Desk
from lfs_telemetry.app.assistant_protocol import ToolError, problem
from lfs_telemetry.app.assistant_tools import CONVENTIONS, PAGES, Reader, tools
from lfs_telemetry.telemetry import lap_kpis
from lfs_telemetry.telemetry.channels import GROUP_ORDER
from lfs_telemetry.telemetry.corner_report import corner_table, zone_times, zones
from lfs_telemetry.telemetry.corners import corners_of
from lfs_telemetry.telemetry.lap import LapTelemetry
from tests._shared import wait_until
from tests.studio._live_fixtures import real_snapshot

SAMPLES = Path(__file__).resolve().parents[1] / "assets"
LAPS = ("synthetic_BL1_FBM_lap01", "synthetic_BL1_FBM_lap02")
STINT = "2026-05-01 10-00-00"


@pytest.fixture(scope="module")
def workspace(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("Laps of Somebody")
    folder = root / "BL1" / "FBM" / STINT
    folder.mkdir(parents=True)
    for name in LAPS:
        shutil.copy2(SAMPLES / f"{name}.csv", folder)
    return root


@pytest.fixture(scope="module")
def measured() -> list[LapTelemetry]:
    return [LapTelemetry.from_csv(SAMPLES / f"{name}.csv") for name in LAPS]


def allow(workspace: Path, **studio) -> None:
    """Studio, open or not, with leave given to the assistant."""
    state = {"allowed": True, "workspace": str(workspace), "language": "es"}
    if studio:
        state["studio"] = {"at": time.time(), **studio}
    assert link.write(link.STATE, state)


def path_of(workspace: Path, name: str) -> str:
    return str(workspace / "BL1" / "FBM" / STINT / f"{name}.csv")


def ask(name: str, reader: Reader | None = None, **arguments) -> dict:
    tool = next(tool for tool in tools(reader or Reader()) if tool.name == name)
    assert problem(tool.schema(), arguments) == ""
    return json.loads(tool.run(arguments))


def rows(table: dict) -> list[dict]:
    assert all(len(row) == len(table["columns"]) for row in table["rows"])
    return [dict(zip(table["columns"], row, strict=True)) for row in table["rows"]]


# ----- Leave --------------------------------------------------------


@pytest.mark.parametrize("state", [None, {}, {"allowed": False}, {"allowed": "yes"}])
def test_nothing_is_read_until_the_user_gives_leave(workspace, state):
    if state is not None:
        link.write(link.STATE, {**state, "workspace": str(workspace)})
    for tool in tools(Reader()):
        with pytest.raises(ToolError, match="has not connected"):
            tool.run({"channels": ["speed_ms"]})


def test_leave_taken_away_counts_from_the_next_question(workspace):
    allow(workspace)
    reader = Reader()
    assert ask("list_laps", reader)["found"] == 2
    link.write(link.STATE, {"allowed": False, "workspace": str(workspace)})
    with pytest.raises(ToolError, match="disconnected"):
        ask("list_laps", reader)


def test_the_first_questions_load_the_analysis_once_even_together(workspace):
    """Claude Code sends two at once. Loaded by two threads, neither had it whole."""
    allow(workspace)
    loads = []

    def load() -> Desk:
        loads.append(threading.current_thread().name)
        time.sleep(0.05)
        return Desk()

    reader, found = Reader(load), []
    threads = [
        threading.Thread(target=lambda: found.append(ask("list_laps", reader)["found"]))
        for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert found == [2, 2, 2] and len(loads) == 1


def test_no_answer_holds_a_folder_of_the_computer(workspace):
    allow(workspace, page="summary", lap=path_of(workspace, LAPS[1]))
    reader = Reader()
    asked = {
        "studio_context": {},
        "list_laps": {},
        "lap_report": {},
        "chassis_report": {},
        "compare_laps": {},
        "stint_report": {},
        "list_channels": {"lap": LAPS[0]},
        "read_channels": {"channels": ["speed_ms"]},
        "car_data": {},
        "read_manual": {},
    }
    for name, arguments in asked.items():
        said = json.dumps(ask(name, reader, **arguments), ensure_ascii=False)
        assert "Somebody" not in said and "\\\\" not in said, name
        # What a client takes without cutting it or putting it away in a file.
        assert len(said) < 25_000, (name, len(said))


# ----- What is there ------------------------------------------------


def test_the_context_says_what_is_open_and_nothing_when_studio_is_closed(workspace):
    allow(
        workspace,
        page="summary",
        laps=[path_of(workspace, name) for name in LAPS],
        lap=path_of(workspace, LAPS[1]),
        reference=path_of(workspace, LAPS[0]),
        corner=3,
        cursor_m=1234.567,
    )
    said = ask("studio_context")
    assert said["studio_open"] is True and said["page"] == "summary"
    assert said["laps_open"] == list(LAPS)
    assert (said["lap_on_screen"], said["reference"]) == (LAPS[1], LAPS[0])
    assert (said["corner"], said["cursor_m"]) == (3, 1234.6)

    state = link.read(link.STATE)
    state["studio"]["at"] -= 60  # It was closed a minute ago, or it died.
    link.write(link.STATE, state)
    said = ask("studio_context")
    assert said["studio_open"] is False and "page" not in said
    assert said["laps_in_workspace"] == 2 and said["newest_lap"] == LAPS[1]


def test_laps_are_listed_newest_first_and_can_be_narrowed(workspace, measured):
    allow(workspace)
    said = ask("list_laps")
    listed = rows(said["laps"])
    assert [row["lap"] for row in listed] == list(reversed(LAPS))
    assert {(row["track"], row["car"], row["stint"]) for row in listed} == {("BL1", "FBM", STINT)}
    assert listed[0]["time_s"] == pytest.approx(measured[1].facts.lap_time_s, abs=0.001)
    assert ask("list_laps", limit=1)["laps"]["rows"] == [list(listed[0].values())]
    assert ask("list_laps", car="fbm", track="bl1")["found"] == 2
    assert ask("list_laps", car="XFG")["found"] == 0


def test_two_files_with_one_name_are_told_apart_by_their_folder(workspace, tmp_path):
    for folder in ("one", "two"):
        (tmp_path / folder).mkdir()
        shutil.copy2(SAMPLES / f"{LAPS[0]}.csv", tmp_path / folder / "lap.csv")
    allow(tmp_path)
    assert {row["lap"] for row in rows(ask("list_laps")["laps"])} == {"one/lap", "two/lap"}
    assert ask("lap_report", lap="two\\lap.csv")["lap"] == "two/lap"


def test_a_lap_recorded_meanwhile_is_found(workspace, tmp_path, monkeypatch):
    monkeypatch.setattr(assistant_desk, "_LISTING_S", 0.0)
    allow(tmp_path)
    reader = Reader()
    with pytest.raises(ToolError, match="no whole lap"):
        ask("lap_report", reader)
    shutil.copy2(SAMPLES / f"{LAPS[0]}.csv", tmp_path)
    assert ask("lap_report", reader)["lap"] == LAPS[0]


def test_a_folder_that_is_gone_is_said_and_so_is_an_unknown_lap(workspace, tmp_path):
    allow(tmp_path / "unplugged")
    with pytest.raises(ToolError, match="folder of the laps"):
        ask("list_laps")
    allow(workspace)
    with pytest.raises(ToolError, match="no lap called 'lap 7'"):
        ask("lap_report", lap="lap 7")


# ----- Laps ---------------------------------------------------------


def test_a_lap_is_told_with_the_figures_of_the_summary(workspace, measured):
    lap = measured[1]
    allow(workspace, lap=path_of(workspace, LAPS[1]))
    said = ask("lap_report")
    assert said["lap"] == LAPS[1]
    assert said["time_s"] == pytest.approx(lap.facts.lap_time_s, abs=0.001)
    assert said["figures"]["top_speed_kmh"] == pytest.approx(lap_kpis.top_speed(lap).value, abs=0.1)
    corners = corners_of(lap)
    told = rows(said["corners"])
    assert [row["corner"] for row in told] == [corner.number for corner in corners]
    figures = corner_table([lap], corners)[0][0]
    assert told[0]["lowest_kmh"] == pytest.approx(figures.min_kmh, abs=0.1)
    assert told[0]["time_s"] == pytest.approx(figures.time_s, abs=0.001)
    if figures.brake_from_m is not None:
        before = corners[0].apex_m - figures.brake_from_m
        assert told[0]["brakes_m_before_apex"] == round(before)


def test_without_a_lap_on_screen_the_newest_one_is_meant(workspace):
    allow(workspace)
    assert ask("lap_report")["lap"] == LAPS[1]


def test_a_comparison_adds_up_to_the_difference_of_the_laps(workspace, measured):
    ref, lap = measured
    allow(workspace, lap=path_of(workspace, LAPS[1]))
    said = ask("compare_laps")
    assert (said["lap"], said["reference"]) == (LAPS[1], LAPS[0])
    assert said["reference_is"] == "the fastest other lap of its stint"
    where = rows(said["where"])
    cut = zones(corners_of(ref), float(ref.track_length_m))
    expected = zone_times(lap, cut) - zone_times(ref, cut)
    assert [row["difference_s"] for row in where] == pytest.approx(list(expected), abs=0.001)
    # Positive is slower, and the worst of them come first.
    assert said["difference_s"] == pytest.approx(
        lap.facts.lap_time_s - ref.facts.lap_time_s, abs=0.001
    )
    worst = max(where, key=lambda row: row["difference_s"])
    if worst["difference_s"] > 0:
        assert said["loses_most"][0] == [worst["stretch"], worst["difference_s"]]
    pairs = rows(said["corners"])
    assert [row["of"] for row in pairs[:2]] == ["lap", "reference"]


def test_the_reference_of_studio_comes_before_the_fastest_lap(workspace):
    allow(workspace, lap=path_of(workspace, LAPS[0]), reference=path_of(workspace, LAPS[1]))
    said = ask("compare_laps")
    assert (said["reference"], said["reference_is"]) == (LAPS[1], "the reference lap of Studio")
    # The lap on screen can be the reference itself: then it is another one.
    allow(workspace, lap=path_of(workspace, LAPS[1]), reference=path_of(workspace, LAPS[1]))
    assert ask("compare_laps")["reference"] == LAPS[0]
    with pytest.raises(ToolError, match="same lap"):
        ask("compare_laps", lap=LAPS[0], reference=LAPS[0])


def test_a_lap_alone_has_nothing_to_be_compared_with(tmp_path):
    shutil.copy2(SAMPLES / f"{LAPS[0]}.csv", tmp_path)
    allow(tmp_path)
    with pytest.raises(ToolError, match="no other lap of FBM at BL1"):
        ask("compare_laps")


def test_the_car_is_told_wheel_by_wheel(workspace, measured):
    lap = measured[0]
    allow(workspace)
    said = ask("chassis_report", lap=LAPS[0])
    wheels = {row["wheel"]: row for row in rows(said["wheels"])}
    assert list(wheels) == ["FL", "FR", "RL", "RR"]
    assert wheels["RR"]["suspension_travel_used_mm"] == pytest.approx(
        lap_kpis.suspension_travel(lap, ("RR",)).value, abs=0.1
    )
    for row in rows(said["dampers"]):
        shares = [value for name, value in row.items() if name.endswith("_pct")]
        assert sum(shares) == pytest.approx(100, abs=0.3)
    assert len(said["corners"]["rows"]) == len(corners_of(lap))


def test_a_stint_is_told_lap_by_lap(workspace, measured):
    allow(workspace)
    said = ask("stint_report", lap=LAPS[0])
    assert (said["stint"], said["track"], said["car"]) == (STINT, "BL1", "FBM")
    told = rows(said["laps"])
    assert [row["lap"] for row in told] == list(LAPS)
    times = [lap.facts.lap_time_s for lap in measured]
    assert [row["time_s"] for row in told] == pytest.approx(times, abs=0.001)
    assert said["best_s"] == pytest.approx(min(times), abs=0.001)
    assert said["laps_left_out"] == 0


def test_a_long_stint_is_read_from_its_last_laps(workspace, monkeypatch):
    monkeypatch.setattr(assistant_desk, "_MOST_OF_A_STINT", 1)
    allow(workspace)
    said = ask("stint_report")
    assert [row["lap"] for row in rows(said["laps"])] == [LAPS[1]]
    assert said["laps_left_out"] == 1


# ----- Channels -----------------------------------------------------


def test_channels_are_found_by_words_and_a_short_list_explains_them(workspace):
    allow(workspace)
    said = ask("list_channels", search="damper velocity")
    found = rows(said["channels"])
    assert [row["channel"] for row in found] == ["wheel_FL_susp_speed_mps"]
    assert found[0]["unit"] == "mm/s" and found[0]["how_to_read_it"]
    everything = ask("list_channels")
    assert everything["found"] > 100 and "what_it_is" not in everything["channels"]["columns"]
    assert ask("list_channels", search="no such thing")["found"] == 0
    group = rows(ask("list_channels", group="Driver")["channels"])
    assert group and {row["group"] for row in group} == {"Driver"}


def test_the_groups_that_can_be_asked_for_are_those_there_are():
    tool = next(tool for tool in tools(Reader()) if tool.name == "list_channels")
    assert set(tool.arguments["group"]["enum"]) == set(GROUP_ORDER)


def test_channels_are_read_along_the_lap_in_the_units_shown(workspace, measured):
    allow(workspace)
    said = ask("read_channels", lap=LAPS[0], channels=["speed_ms", "brake", "speed_ms"], points=5)
    told = rows(said["samples"])
    assert list(told[0]) == ["position_m", "time_s", "speed_ms (km/h)", "brake (%)"]
    assert len(told) == 5
    first, last = measured[0].lap_span
    assert (told[0]["position_m"], told[-1]["position_m"]) == pytest.approx((first, last), abs=0.1)
    middle = float(measured[0].resample("speed_ms", [told[2]["position_m"]])[0]) * 3.6
    assert told[2]["speed_ms (km/h)"] == pytest.approx(middle, abs=0.2)

    corner = corners_of(measured[0])[1]
    near = rows(ask("read_channels", lap=LAPS[0], channels=["brake"], corner=2)["samples"])
    assert near[0]["position_m"] < corner.start_m < corner.end_m < near[-1]["position_m"]


def test_two_laps_are_read_at_the_same_places_and_with_their_peaks(workspace, measured):
    allow(workspace)
    said = ask(
        "read_channels", lap=LAPS[1], reference=LAPS[0], channels=["speed_ms"], from_m=500, points=4
    )
    assert (said["lap"], said["reference"]) == (LAPS[1], LAPS[0])
    told = rows(said["samples"])
    assert list(told[0]) == [
        "position_m",
        "time_s",
        "time_s of the reference",
        "speed_ms (km/h)",
        "speed_ms of the reference (km/h)",
    ]
    assert told[0]["position_m"] == 500
    ref = measured[0]
    at = float(ref.resample("speed_ms", [told[1]["position_m"]])[0]) * 3.6
    assert told[1]["speed_ms of the reference (km/h)"] == pytest.approx(at, abs=0.3)
    # Four rows do not show the top speed. It is said apart, with its place.
    peaks = {row["channel"]: row for row in rows(said["lowest_and_highest_in_between"])}
    position = ref.axis.position_m
    inside = position[ref.axis.body] >= 500
    speeds = ref.enriched["speed_ms"].to_numpy()[ref.axis.body][inside] * 3.6
    peak = peaks["speed_ms of the reference (km/h)"]
    assert peak["highest"] == pytest.approx(speeds.max(), abs=0.001)
    assert peak["lowest"] == pytest.approx(speeds.min(), abs=0.001)


def test_a_long_table_is_thinned_out(workspace):
    allow(workspace)
    channels = ["speed_ms", "brake", "throttle", "input_steer", "rpm", "gear_lfs", "accel_x"]
    said = ask("read_channels", channels=channels, reference=LAPS[0], points=400)
    cells = sum(len(row) for row in said["samples"]["rows"])
    assert 2000 < cells <= 2400


@pytest.mark.parametrize("channel", ["gear", "eng_temp_c", "oil_temp_c", "oil_pressure_bar"])
def test_channels_that_are_not_what_they_say_are_not_offered(workspace, channel):
    """Claude took the raw gear, where first is 2, for the gear that was engaged."""
    allow(workspace)
    offered = [row["channel"] for row in rows(ask("list_channels", group="Engine")["channels"])]
    assert "gear_lfs" in offered and channel not in offered
    with pytest.raises(ToolError, match=r"gear_lfs is the gear|LFS does not send it"):
        ask("read_channels", channels=[channel])


@pytest.mark.parametrize(
    ("arguments", "words"),
    [
        ({"channels": ["no_such_channel"]}, "no channel 'no_such_channel'"),
        ({"channels": ["speed_ms"], "corner": 99}, "corners"),
        ({"channels": ["speed_ms"], "from_m": 900, "to_m": 100}, "between"),
    ],
)
def test_what_cannot_be_read_is_explained(workspace, arguments, words):
    allow(workspace)
    with pytest.raises(ToolError, match=words):
        ask("read_channels", **arguments)


# ----- Now ----------------------------------------------------------


def test_without_a_capture_there_is_nothing_live(workspace, tmp_path):
    allow(workspace, page="live")
    with pytest.raises(ToolError, match="Nothing is arriving"):
        ask("live_session")
    stale = tmp_path / "live.json"
    stale.write_text(json.dumps(real_snapshot()), encoding="utf-8")
    os.utime(stale, (time.time() - 60, time.time() - 60))
    allow(workspace, live_file=str(stale))
    assert ask("studio_context")["live_data"] is False
    with pytest.raises(ToolError, match="Nothing is arriving"):
        ask("live_session")


def test_the_session_of_the_moment_is_the_one_of_the_observer(workspace, tmp_path):
    live = tmp_path / "live.json"
    live.write_text(json.dumps(real_snapshot(insim_connected=True)), encoding="utf-8")
    allow(workspace, live_file=str(live))
    said = ask("live_session")
    assert said["session"]["kind"] == "race" and said["session"]["cars"] == 11
    table = rows(said["standings"])
    assert [row["position"] for row in table] == list(range(1, 12))
    assert table[1]["gap_to_first_s"] == 0.7
    own = said["car_on_screen"]
    assert (own["position"], own["ahead"]["driver"], own["behind"]) == (11, "AI 10", None)
    assert own["ahead"]["gap_s"] == 2.0  # What Observer shows: one decimal.
    assert (own["fuel_pct"], own["laps_of_fuel_left"]) == (47.3, 38.3)
    assert [row["wheel"] for row in rows(own["tyres"])] == ["FL", "FR", "RL", "RR"]
    assert "standings" not in ask("live_session", standings=False)


def test_how_a_gap_changes_is_followed_while_somebody_asks(workspace, tmp_path, monkeypatch):
    monkeypatch.setattr(assistant_desk._LiveWatch, "_EVERY_S", 0.01)
    monkeypatch.setattr(assistant_desk._LiveWatch, "_IDLE_S", 0.3)
    live = tmp_path / "live.json"
    allow(workspace, live_file=str(live))
    desk = Desk()
    reader = Reader(lambda: desk)

    def drive(lap: int, node: int, gap: float, clock: float) -> None:
        snap = real_snapshot(insim_connected=True, ts=clock)
        for row in snap["standings"]:
            row["lap"] = lap
            row["node"] = node
            if row["view"]:
                row["interval_s"] = gap
        draft = live.with_suffix(".tmp")
        draft.write_text(json.dumps(snap), encoding="utf-8")
        os.replace(draft, live)

    drive(3, 42, 2.04, 100.0)
    ask("live_session", reader)
    drive(4, 1, 1.80, 170.0)  # Over the line, and nobody asks at that moment.
    wait_until(lambda: desk._live._watches[1]._lap == 4, 5, "the watch to see the new lap")
    drive(4, 42, 1.54, 200.0)
    own = ask("live_session", reader)["car_on_screen"]
    assert own["ahead"]["gap_change_over_the_last_lap_s"] == -0.5
    # Nobody asks any more: the file is left alone.
    watch = desk._live._thread
    assert watch is not None
    watch.join(5)
    assert not watch.is_alive()
    # And the next question starts it again.
    ask("live_session", reader)
    assert desk._live._thread is not watch


# ----- Reference ----------------------------------------------------


def test_a_car_is_told_with_where_each_figure_comes_from(workspace):
    allow(workspace)
    said = ask("car_data")
    assert said["car"] == "FBM" and said["driven_wheels"] == "RWD"
    assert said["mass_with_driver_kg"] > 400
    assert set(said["where_from"]) < set(said)
    with pytest.raises(ToolError, match="no figures for the car ABCDEF"):
        ask("car_data", car="ABCDEF")


def test_the_manual_is_read_by_sections_in_the_language_of_studio(workspace):
    allow(workspace)
    said = ask("read_manual")
    assert said["language"] == "es" and len(said["sections"]) > 40
    one = said["sections"][3]
    assert ask("read_manual", section=one)["section"] == one
    by_number = ask("read_manual", section="5.1", language="en")
    assert by_number["section"].startswith("5.1.") and len(by_number["text"]) > 200
    fewer = ask("read_manual", search="combustible")["sections"]
    assert 0 < len(fewer) < len(said["sections"])
    with pytest.raises(ToolError, match="no such section"):
        ask("read_manual", section="99.9")


# ----- On the screen of the user ------------------------------------


def test_studio_shows_what_the_user_asked_the_assistant_for(workspace, monkeypatch):
    asked = []
    monkeypatch.setattr(link, "ask_to_show", lambda request: asked.append(request) or "Done.")
    allow(workspace, page="summary")
    assert ask("show_in_studio", laps=[LAPS[1]], page="tyres", corner=2) == {"studio": "Done."}
    assert asked == [{"laps": [path_of(workspace, LAPS[1])], "page": "tyres", "corner": 2}]
    with pytest.raises(ToolError, match="what to show"):
        ask("show_in_studio")
    monkeypatch.setattr(link, "ask_to_show", lambda _request: "")
    with pytest.raises(ToolError, match="did not answer"):
        ask("show_in_studio", page="tyres")
    allow(workspace)
    with pytest.raises(ToolError, match="not open"):
        ask("show_in_studio", page="tyres")


def test_only_one_tool_changes_what_is_on_screen():
    listed = {tool.name: tool.listing() for tool in tools(Reader())}
    changing = [
        name for name, one in listed.items() if one["annotations"]["readOnlyHint"] is not True
    ]
    assert changing == ["show_in_studio"]
    assert tuple(listed["show_in_studio"]["inputSchema"]["properties"]["page"]["enum"]) == PAGES


def test_what_the_assistant_is_told_fits_and_gives_no_orders():
    # Claude Code cuts both at 4096 characters. Others are not known to cut them.
    listed = tools(Reader())
    assert len(CONVENTIONS) < 2048
    assert all(len(tool.description) < 1024 for tool in listed)
    said = " ".join([CONVENTIONS, *(tool.description for tool in listed)]).casefold()
    for order in ("you must", "you should", "always ", "never ", "make sure", "act as"):
        assert order not in said, order
