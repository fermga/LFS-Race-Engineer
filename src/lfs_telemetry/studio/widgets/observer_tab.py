"""The Observer tab: a page for somebody who watches, and where to find it.

During a session somebody beside the driver wants to follow what is
going on: who is where, the laps, the fastest lap, the flags, how the
driver is doing. The application serves that as a web page
(:mod:`lfs_telemetry.app.observer_server`) that a phone, a tablet or
another computer opens. This tab shows access, the address and a concise summary of fresh data.

The Observer uses Studio's shared live snapshot when available. Spectator
mode can also read public timing directly over InSim. The browser never
receives the camera car's private data in that mode.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from dataclasses import dataclass
from html import escape
from importlib.util import find_spec
from typing import Any

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QResizeEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...app.observer_car import exported_fuel, local_driver
from ...app.observer_gauges import dash_config
from ...app.observer_laps_feed import LapsFeed
from ...app.observer_pit_access import LOCAL_OPERATOR, PitTarget
from ...app.observer_pits import pit_strings
from ...app.observer_server import DEFAULT_PORT, ObserverServer, lan_addresses
from ...appearance import CUSTOM_SKIN
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool
from ...signs import RADAR_RED_M, RADAR_SCALE_M, RADAR_WHITE_M, RADAR_YELLOW_M
from ...telemetry.observer_battles import BattleWatch
from ...telemetry.observer_events import EventWatch
from ...telemetry.observer_feed import (
    GapWatch,
    PlaceWatch,
    TyreWatch,
    driver_identity,
    observer_state,
    track_outline,
    venue_outline,
)
from ...telemetry.observer_timing import TimingWatch
from ...telemetry.radar import RadarModel
from .. import theme
from ..camera_director import CameraDirector, visible_driver
from ..i18n import current_language, tr, tr_noop
from ..lfs_link import is_local_host
from ..observer_spectator import SpectatorFeed
from ..signals import SignalBus
from ..theme import (
    LED_IDLE_COLOR,
    LED_OK_COLOR,
    LED_WAITING_COLOR,
    STATUS_ERROR_COLOR,
)
from ._driver_name import rich_name
from ._format import (
    format_clock_ms,
    format_lap_number,
    format_position,
    format_signed_delta_s,
    signed,
)
from ._observer_controls import ModeCard, ObserverCheckBox
from ._tiles import TileRow
from ._type import FONT_FAMILY
from .camera_panel import CameraPanel, StudioCamera
from .live_data_source import shared_live_source
from .personalization import header_image_png, on_header_image_change
from .remote_invitation import RemoteInvitation
from .replay_launcher import SpectatorLauncher

LOG = logging.getLogger(__name__)

KEY_SERVE = "observer/serve"
KEY_LAN = "observer/lan"
# The cameras beside each track that the user does without: {track: [key of the camera]}.
KEY_CAMERAS_OFF = "observer/track_cameras_off"


def stored_cameras_off() -> dict[str, list[int]]:
    """What ``KEY_CAMERAS_OFF`` holds, without whatever is not a list of cameras."""
    try:
        stored = json.loads(str(app_settings().value(KEY_CAMERAS_OFF, "") or "{}"))
    except ValueError:
        return {}
    if not isinstance(stored, dict):
        return {}
    return {
        track: keys
        for track, keys in stored.items()
        if isinstance(keys, list) and keys and all(type(key) is int for key in keys)
    }


# What the camera controls need of each car. With the entry and the handover
# the page knows the driver of the timing, whose number LFS can give to another.
_CAMERA_ROW = ("plid", "entry_id", "handover", "name", "name_runs", "pos", "speed_kmh")


@dataclass(slots=True)
class _ReplayFocus:
    """A single event cut, held only while LFS rebuilds the MPR grid."""

    token: int
    position_ms: int
    event: dict[str, Any]
    expires: float = 0.0


def _radar_driver(snap: dict[str, Any], plid: int) -> dict[str, Any] | None:
    """Only join the two views when the same local car is unambiguous in both."""
    driver = local_driver(snap)
    cars = snap.get("cars")
    if driver is None or driver["plid"] != plid or not isinstance(cars, list):
        return None
    matches = [
        car
        for car in cars
        if isinstance(car, dict) and (car.get("plid") == plid or car.get("view"))
    ]
    if len(matches) != 1:
        return None
    car = matches[0]
    if car.get("view") is not True or type(car.get("plid")) is not int or car["plid"] != plid:
        return None
    for key in ("x", "y", "d"):
        coordinate = car.get(key)
        if coordinate != 0 or isinstance(coordinate, bool):
            return None
    return driver


# By default LFS falls silent while another window is in front. Name its
# option as LFS shows it in English, whatever the language of Studio.
BACKGROUND_SOUND = tr_noop(
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options."
)


def page_strings() -> dict[str, str]:
    """The texts of the page, in the language of the application."""
    return {
        "lang": current_language(),
        **pit_strings(current_language()),
        "title": tr("Live timing · LFS Race Engineer"),
        "h_board": tr("Classification"),
        "bc_tab": tr("Monitor"),
        "bc_remote_intro": tr(
            "Watch Live for Speed live. Connecting video shares your public IP address with the host. Timing works without video."
        ),
        "bc_remote_watch": tr("Watch live"),
        "bc_remote_error": tr(
            "Could not connect directly to the host. Check both networks or try again. Timing continues."
        ),
        "bc_remote_guest": tr(
            "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues."
        ),
        "bc_remote_host_route": tr(
            "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues."
        ),
        "bc_remote_host_window": tr(
            "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues."
        ),
        "bc_remote_host_nat": tr(
            "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues."
        ),
        "bc_remote_lost": tr("The video connection was lost. Try again. Timing continues."),
        "bc_remote_ended": tr("This device is disconnected. Ask the host to invite you again."),
        "bc_remote_unsupported": tr("Video requires a browser with WebRTC. Timing continues."),
        "bc_remote_audio_off": tr("The host is not sharing audio."),
        "remote_leave": tr("Disconnect"),
        "remote_leave_confirm": tr(
            "Disconnect from Observer? You’ll need the host’s approval to join again."
        ),
        "remote_waiting": tr("Waiting for the driver"),
        "driver_away": tr("Driver swap · Public timing"),
        "handover": tr("Driver change"),
        "remote_retry": tr("Connection lost. Retrying…"),
        "remote_leave_failed": tr("Could not disconnect. Try again."),
        "remote_left": tr("You’ve disconnected from Observer."),
        "bc_fastest": tr("Fastest lap"),
        "pole": tr("Pole"),
        "lap_gaining": tr("Ahead of personal best at the last split"),
        "lap_losing": tr("Behind personal best at the last split"),
        "bc_enlarge": tr("Enlarge"),
        "bc_collapse": tr("Back"),
        "bc_fullscreen": tr("Full screen"),
        "bc_exit_fullscreen": tr("Exit full screen"),
        "observer_fullscreen": tr("Full screen for the entire Observer"),
        "timing_all": tr("Show all timing columns"),
        "timing_auto": tr("Fit timing columns to the panel"),
        "observer_fullscreen_error": tr("The browser could not switch full screen mode."),
        "bc_driver_view": tr("Driver view"),
        "bc_driver_intro": tr(
            "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p and 30 fps. Stop video at any time without interrupting telemetry."
        ),
        "bc_join_hint": tr(
            "For local video, click Studio → Observer → Share LFS video on the PC running LFS. "
            "Enter the six-digit code shown in Studio here."
        ),
        "bc_help": tr("Video help"),
        "bc_code": tr("Video code"),
        "bc_code_help": tr("One device per code. You have five minutes to connect."),
        "bc_code_wrong": tr(
            "Check the code in Studio. If it has expired, share again for a new one."
        ),
        "bc_code_busy": tr(
            "Already paired. Stop video in Studio and share again to switch devices."
        ),
        "bc_code_wait": tr("Too many attempts. Wait 30 seconds and check the code in Studio."),
        "bc_connect": tr("Connect"),
        "bc_connected": tr("Connected"),
        "bc_connecting": tr("Connecting…"),
        "bc_share": tr("Share video"),
        "bc_share_audio": tr("Share video and audio"),
        "bc_unshare": tr("Stop sharing"),
        "bc_pair_hint": tr(
            "Enter this code on one trusted device to watch live with any audio you included."
        ),
        "bc_pair_error": tr("Video link unavailable. Check the local network and use a new code."),
        "bc_intro": tr(
            "Choose the Live for Speed window. Video stays on this PC until you share it. Live sessions keep up to three minutes in memory."
        ),
        "bc_start": tr("Show LFS window"),
        "bc_audio": tr("LFS audio"),
        "bc_no_audio": tr("No audio"),
        "bc_audio_interrupted": tr("Audio interrupted"),
        "bc_audio_retry": tr("Waiting for audio to resume. Your mute setting will be kept."),
        "bc_audio_off": tr(
            "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use "
            "the browser’s window picker, also allow the window’s audio."
        ),
        "bc_pair_ended": tr("Video sharing ended. Use a new code to reconnect."),
        "bc_muted": tr("Unmute"),
        "bc_audible": tr("Mute"),
        "bc_audio_hint": tr(
            "Share only application audio. If you hear an echo, mute the video. The driver will still hear LFS."
        ),
        "bc_audio_background": tr(BACKGROUND_SOUND),
        "bc_silent": tr("No application audio available. The video will play without sound."),
        "bc_mute": tr("Mute video"),
        "bc_unmute": tr("Unmute video"),
        "bc_stop": tr("Stop video"),
        "bc_back": tr("Back 10 seconds"),
        "bc_forward": tr("Forward 10 seconds"),
        "bc_resume": tr("Resume playback"),
        "bc_pause": tr("Pause playback"),
        "bc_slow": tr("Slow motion"),
        "bc_timeline": tr("Playback position"),
        "bc_delay": tr("Delayed"),
        "bc_delay_hint": tr("Playing earlier footage. Return to live to control the LFS camera."),
        "bc_live": tr("Live"),
        "bc_captions": tr("Captions"),
        "bc_captions_hint": tr(
            "Show the standings, the driver on camera and its battle over the picture"
        ),
        "bc_battle": tr("Battle for P{pos}"),
        "bc_caption_menu": tr("Choose captions"),
        "bc_caption_ranks": tr("Classification"),
        "bc_caption_third": tr("On camera"),
        "bc_caption_duel": tr("Battle"),
        "bc_return": tr("Return to live"),
        "bc_jump": tr("Replay the lead-up to this event for {driver}"),
        "bc_unsupported": tr(
            "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS."
        ),
        "bc_cancelled": tr("No window was shared."),
        "bc_window": tr("Choose the LFS window instead of a screen or browser tab."),
        "bc_failed": tr("Video unavailable. Keep LFS open in windowed mode and try again."),
        "bc_ended": tr("Window sharing ended."),
        "bc_unbuffered": tr(
            "Live video only. This browser could not buffer the last three minutes."
        ),
        "bc_expired": tr("That moment has left the buffer. Back to live."),
        "driver_hint": tr("Click to locate · Right-click to mark"),
        "driver_hint_touch": tr("Tap to locate · Hold to mark"),
        "mark_side": tr("Mark as {side}"),
        "clear_side": tr("Clear {side}"),
        "improving": tr("Improving laps"),
        "split_info": tr(
            "Cumulative time at the latest split compared with the same point on the reference lap."
        ),
        "vs_pole": tr("vs pole"),
        "vs_best": tr("vs PB"),
        "log": tr("Actions"),
        "log_key": tr("Highlights only"),
        "log_no_key": tr("No highlights in recent events"),
        "log_empty": tr("No events recorded yet"),
        "log_failed": tr("Actions unavailable"),
        "log_fastest": tr("sets the fastest race lap in {time}"),
        "log_pole": tr("takes provisional pole with {time}"),
        "log_practice": tr("sets the fastest practice time with {time}"),
        "log_best": tr("improves their personal best to {time}"),
        "log_lap": tr("completes a lap in {time}"),
        "log_split": tr("completes S{sector} in {time} s"),
        "log_leader": tr("takes the race lead"),
        "log_pit": tr("enters the pit lane"),
        "log_pit_exit": tr("leaves the pit lane"),
        "log_stop": tr("records pit stop {number}"),
        "log_penalty": tr("receives a penalty ({penalty})"),
        "log_penalty_clear": tr("no longer has a listed penalty ({penalty})"),
        "log_contact": tr("makes contact with another car"),
        "log_object": tr("hits an object"),
        "log_wall": tr("makes contact with the wall"),
        "log_closing": tr("relative speed {speed} km/h"),
        "log_repairing": tr("starts repairs in the pits"),
        "log_repaired": tr("finishes a pit stop with repairs"),
        "log_retired": tr("retires from the session"),
        "log_off_path": tr("goes off course"),
        "log_blue": tr("receives a blue flag"),
        "log_blue_clear": tr("is no longer shown a blue flag"),
        "log_yellow": tr("is marked by a yellow flag"),
        "log_yellow_clear": tr("is no longer marked by a yellow flag"),
        "log_finish": tr("takes the chequered flag"),
        "log_finish_pos": tr("takes the chequered flag in P{pos}"),
        "grid": tr("Grid P{pos}"),
        "overview": tr("Session"),
        "cards": tr("Driver tracking"),
        "engineer": tr("Driver"),
        "tracking_hint": tr("Mark drivers on the map or in {view} to follow them here."),
        "traffic": tr("Track traffic"),
        "circle": tr("Race circle"),
        "traffic_pits": tr("IN THE PITS"),
        "traffic_no_track": tr("Track reference unavailable"),
        "traffic_no_position": tr("Track position unavailable"),
        "traffic_alone": tr("No other cars on track"),
        "traffic_partial": tr("Partial data"),
        "map_view": tr("Map"),
        "observer": tr("Observer"),
        "finish": tr("Finish"),
        "penalty_dt": tr("Drive-through penalty"),
        "penalty_sg": tr("Stop-go penalty"),
        "penalty_time": tr("Time penalty {time}"),
        "h_map": tr("Track"),
        "map_photo_retry": tr("Circuit image unavailable. Click to retry."),
        "map_layers": tr("Layers"),
        "map_layer_picture": tr("Aerial picture"),
        "map_layer_edges": tr("Track edges"),
        "map_layer_corners": tr("Corner numbers"),
        "map_layer_sectors": tr("Finish line and sectors"),
        "map_layer_line": tr("Theoretical line"),
        "map_line": tr("Theoretical line"),
        "map_line_hint": tr(
            "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road."
        ),
        "line_none": tr("Track reference unavailable"),
        "line_no_place": tr("Track position unavailable"),
        "map_zoom_in": tr("Zoom in"),
        "map_zoom_out": tr("Zoom out"),
        "map_zoom_reset": tr("Reset zoom"),
        "map_follow": tr("Follow on map"),
        "map_following": tr("Followed on map"),
        "cam_title": tr("Director"),
        "cam_auto": tr("Auto"),
        "cam_driver": tr("Choose a driver"),
        "cam_ahead": tr("Driver ahead"),
        "cam_behind": tr("Driver behind"),
        "cam_on_air": tr("On camera"),
        "cam_tv": tr("TV"),
        "cam_cockpit": tr("Cockpit"),
        "cam_chase": tr("Chase"),
        "cam_aerial": tr("Aerial"),
        "cam_shots": tr("Shots"),
        "cam_front": tr("Front"),
        "cam_side": tr("Side"),
        "cam_low": tr("Low"),
        "cam_track": tr("Trackside"),
        "cam_beside_off": tr("Skip this camera"),
        "cam_beside_off_hint": tr(
            "For a camera with something in front of it: it is not used again on this track"
        ),
        "cam_beside_all": tr("Use all again"),
        "cam_beside_all_hint": tr("Use again the cameras skipped on this track"),
        "cam_hud": tr("LFS panel"),
        "cam_hud_tyres": tr("Tyres (F9)"),
        "cam_hud_damage": tr("Damage (F10)"),
        "cam_hud_cycle": tr("Cycle"),
        "cam_hud_off": tr("Off"),
        "cam_watch": tr("Watch"),
        "cam_empty": tr("No active alerts"),
        "cam_focus": tr("Focus in LFS"),
        "cam_locked": tr("Permission needed"),
        "cam_locked_here": tr(
            "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}."
        ).format(button=tr("Open in browser")),
        "cam_locked_lan": tr(
            "To direct from this device, tick {permission} in Studio, click {copy} and open that link here."
        ).format(permission=tr("Allow camera control"), copy=tr("Copy control link")),
        "cam_locked_guest": tr(
            "The host can let this device choose the driver and the camera from Studio."
        ),
        "cam_unavailable": tr("Camera control unavailable"),
        "cam_changed": tr("The camera or alert has changed. Choose again."),
        "cam_hint": tr(
            "These controls change the view in LFS. The map and tracked drivers stay independent."
        ),
        "impact_light": tr("Light"),
        "impact_medium": tr("Moderate"),
        "impact_strong": tr("Strong"),
        "event_retired": tr("Retired"),
        "zone_front": tr("front"),
        "zone_rear": tr("rear"),
        "zone_fl": tr("front left"),
        "zone_fr": tr("front right"),
        "zone_rl": tr("rear left"),
        "zone_rr": tr("rear right"),
        "zone_body_minor": tr("minor bodywork"),
        "zone_body_major": tr("major bodywork"),
        "map_full": tr("Full map"),
        "h_me": tr("Observed driver"),
        "h_pos": tr("Pos"),
        "h_driver": tr("Driver"),
        "h_lap": tr("Lap"),
        "h_gap": tr("Gap"),
        "h_int": tr("Interval"),
        "h_diff": tr("Diff."),
        "h_last": tr("Last"),
        "h_best": tr("Best"),
        "h_sector": tr("S{n}"),
        "h_pit": tr("Pits"),
        "lap_down": tr("lap"),
        "laps_down": tr("laps"),
        "mode_race": tr("Race"),
        "mode_qualifying": tr("Qualifying"),
        "mode_practice": tr("Practice"),
        "lap_of": tr("Lap {lap} of {total}"),
        "fastest": tr("Fastest lap {time} · {who}"),
        "pole_time": tr("Pole {time} · {who}"),
        "practice_best": tr("Session best {time} · {who}"),
        "flag_green": tr("TRACK CLEAR"),
        "flag_yellow": tr("YELLOW FLAG"),
        "flag_finish": tr("CHEQUERED FLAG"),
        "live": tr("live"),
        "replay": tr("Replay"),
        "paused": tr("Paused"),
        "waiting": tr("Waiting for the session…"),
        "map_pending": tr("Waiting for track or car positions…"),
        "no_signal": tr("No signal from the application"),
        "me_ahead": tr("Ahead"),
        "me_behind": tr("Behind"),
        "me_leader": tr("Leader"),
        "me_gap_leader": tr("To leader {gap}"),
        "me_session_best": tr("Session best"),
        "me_gap_best": tr("To session best {gap}"),
        "me_fuel_margin": tr("Finish ≈ {margin} laps"),
        "me_gear": tr("Gear"),
        "me_speed": tr("Speed"),
        "me_inputs": tr("Driver inputs"),
        "me_radar": tr("Radar"),
        "me_throttle": tr("Throttle"),
        "me_brake": tr("Brake"),
        "me_clutch": tr("Clutch"),
        "me_steer": tr("Steering"),
        "me_steer_hint": tr(
            "Angle of the front wheels in degrees, with an arrow to the side they turn to. "
            "The drawing turns four times as far, so that you see small corrections."
        ),
        "me_revs": tr("Rev counter"),
        "me_limiter": tr("Pit limiter"),
        "me_gaps": tr("Gaps to rivals"),
        "me_delta_time": tr("Δ time"),
        "me_delta_speed": tr("Δ speed"),
        "me_best_hint": tr("Against the driver's best lap, at this point of the track"),
        "me_change": tr("Change per lap"),
        "me_per_lap": tr("{change}/lap"),
        "me_previous_best": tr("Previous best"),
        "me_sector_times": tr("Sectors (s)"),
        "me_performance": tr("Performance"),
        "me_pace": tr("3-lap avg."),
        "pace": tr("Pace"),
        "pace_trend": tr("Trend"),
        "pace_none": tr("No whole laps yet"),
        "me_tyres": tr("Tyres"),
        "me_air_sectors": tr("Air by sector °C"),
        "warn_engine": tr("Engine damage"),
        "warn_engine_severe": tr("Severe engine damage"),
        "warn_oil_warn": tr("Oil pressure warning"),
        "warn_battery": tr("Battery warning"),
        "warn_fuel_warn": tr("Low fuel"),
        "me_front": tr("Front {change}"),
        "me_rear": tr("Rear {change}"),
        "me_left": tr("Left {change}"),
        "me_right": tr("Right {change}"),
        "me_grip": tr("Grip"),
        "me_no_grip": tr("Unloaded tyre or no reading"),
        "me_lock": tr("Lock-up"),
        "me_spin": tr("Wheelspin"),
        "me_slide": tr("Lateral slide"),
        "me_blue": tr("Blue flag"),
        "me_yellow": tr("Yellow flag"),
        "me_strategy": tr("Strategy"),
        "me_burn": tr("Avg. / lap"),
        "me_range": tr("Range"),
        "me_delta": tr("This lap"),
        "me_delta_sub": tr("against the best"),
        "me_sectors": tr("Current lap in bright text, previous lap dimmed"),
        "me_fuel": tr("Fuel"),
        # The laps of the session, for the engineer.
        "laps": tr("Laps"),
        "laps_none": tr("No whole laps yet"),
        "laps_soon": tr("Each lap appears here as it ends."),
        "laps_best": tr("Best lap"),
        "laps_mean": tr("Mean lap"),
        "laps_theoretical": tr("Theoretical best"),
        "laps_fuel": tr("Fuel per lap"),
        "laps_range": tr("{laps} left"),
        "laps_time": tr("Time"),
        "laps_fuel_pct": tr("Fuel %"),
        "laps_stint": tr("Stint {n}"),
        "laps_start": tr("Start"),
        "laps_pit": tr("Pits"),
        "laps_top": tr("Top speed"),
        "laps_follow": tr("Follow the newest lap"),
        "laps_ref": tr(" (ref)"),
        "laps_paint": tr("Colour by"),
        "laps_paint_lap": tr("Lap"),
        "laps_paint_delta": tr("Time gained / lost"),
        "laps_paint_speed": tr("Speed"),
        "laps_paint_pedals": tr("Throttle / brake"),
        "laps_paint_tyres": tr("Tyre state"),
        "laps_paint_missing": tr("not in this capture"),
        "laps_legend_delta": tr("Time gained (−) / lost (+)"),
        "laps_legend_speed": tr("Speed"),
        "laps_legend_pedals": tr("Brake (−) / throttle (+)"),
        "laps_legend_tyres": tr("Tyres: the worst wheel"),
        "laps_band_1": tr("grip in hand"),
        "laps_band_2": tr("near the limit"),
        "laps_band_3": tr("past the limit"),
        "laps_band_4": tr("far past the limit"),
        "laps_corners": tr("Corner by corner"),
        "laps_reference": tr("Reference lap"),
        "laps_compared": tr("Lap to compare"),
        "laps_spread": tr("Consistency"),
        "laps_one": tr("Another whole lap is needed to compare two."),
        "laps_loading": tr("Loading {name}…"),
        "laps_corner": tr("Corner"),
        "laps_in_kmh": tr("In [km/h]"),
        "laps_low_kmh": tr("Lowest [km/h]"),
        "laps_out_kmh": tr("Out [km/h]"),
        "laps_brakes": tr("Brakes [m before]"),
        "laps_slows": tr("Slows [m before]"),
        "laps_rivals": tr("Other cars"),
        "laps_rival_note": tr(
            "Of another car only its positions are known: no pedals, steering or gear."
        ),
        "laps_floored": tr("Full throttle [m after]"),
        "laps_limit": tr("Past the limit [s]"),
        "laps_past_lock": tr("lock {seconds}"),
        "laps_past_spin": tr("spin {seconds}"),
        "laps_past_front": tr("front slide {seconds}"),
        "laps_past_rear": tr("rear slide {seconds}"),
        "laps_time_s": tr("Time [s]"),
        "laps_lost": tr("Δ ref [s]"),
        "laps_same_metre": tr("same metre"),
        "laps_earlier": tr("{n} m earlier"),
        "laps_later": tr("{n} m later"),
        "laps_straights": tr("Straights"),
        "laps_delta": tr("Δ time"),
        "laps_speed": tr("Speed"),
        "laps_pedals": tr("Throttle and brake"),
        "laps_throttle": tr("Throttle"),
        "laps_brake": tr("Brake"),
        "laps_steering": tr("Steering"),
        "laps_gear": tr("Gear"),
        "lg_first": tr("First place"),
        "lg_second": tr("Second place"),
        "lg_third": tr("Third place"),
        "lg_other": tr("Other cars"),
        "lg_lapped": tr("Lapped by leader"),
        "lg_lap_ahead": tr("Has lapped you"),
        "lg_lap_behind": tr("You have lapped"),
    }


def _race_gap(row: dict[str, Any]) -> str:
    """Keep lap deficits distinct from differences measured in seconds."""
    if row["pos"] == 1:
        return tr("Leader")
    down = row["laps_down"]
    if down > 0:
        unit = tr("lap") if down == 1 else tr("laps")
        if current_language() == "ru" and not 11 <= down % 100 <= 14:
            if down % 10 == 1:
                unit = tr("lap")
            elif 2 <= down % 10 <= 4:
                unit = "круга"
        gap = f"+{down} {unit}"
    elif row["gap_s"] is not None:
        gap = f"{signed(row['gap_s'], 1)} s"
    elif row["gap_ms"] is not None:
        gap = f"{signed(row['gap_ms'] / 1000, 1)} s"
    else:
        return ""
    return tr("To leader {gap}").format(gap=gap)


def _time_note(lap: int | None, reference: int | None, *, personal: bool) -> str:
    if not lap or not reference or lap < reference or reference <= 0:
        return ""
    if lap == reference:
        return tr("Personal best") if personal else tr("Session best")
    text = tr("{gap} s to PB") if personal else tr("{gap} s to fastest")
    return text.format(gap=format_signed_delta_s((lap - reference) / 1000))


def _show_indicator(label: QLabel, colour: str, text: str) -> None:
    """Keep availability distinct from the telemetry status even without symbol fonts."""
    if label.text() != text:
        label.setText(text)
        theme.set_style(
            label,
            f"background: @strip; color: @ink; border-left: 3px solid {colour};"
            "padding: 4px 9px; font-weight: 600; border-radius: 4px;",
        )


class ObserverTab(QWidget):
    """Whether the page for whoever watches is served, and its address."""

    camera_closed = Signal(bool)

    def __init__(self, runner: Any, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._signals = signals
        self._runner = runner
        self._source = shared_live_source(runner)
        self._server = ObserverServer()
        # The laps of the capture, for the engineer's page: read on a thread of their own.
        self._laps = LapsFeed(self._server)
        self._apply_appearance()
        theme.on_skin_change(self._apply_appearance)
        # The image of the menu bar goes in the header of the pages too.
        self._share_header_image()
        on_header_image_change(self._share_header_image)
        self._direct: SpectatorFeed | None = None
        # Serving the page must leave the current LFS shot untouched.
        self._camera = CameraDirector(initial_tv=False)
        self._directing = False
        self._host_ready = False
        self._control_key = ""
        self._operator_cut = False
        self._operator_hud = False
        self._cameras_off = stored_cameras_off()
        self._replay_epoch: int | None = None
        self._seeking = False
        self._replay_focus: _ReplayFocus | None = None
        self._replay_from_epoch: int | None = None
        self._panel: CameraPanel | None = None
        self._hidden_panel: CameraPanel | None = None
        self._target: tuple[str, int] | None = None
        self._connected = False
        self._owner: tuple[object, ...] | None = None
        self._relay_driver: tuple[object, ...] | None = None
        self._pit_stops: int | None = None
        self._tank: tuple[str, float] | None = None
        self._radar_config = RADAR_SCALE_M, RADAR_RED_M, RADAR_YELLOW_M, RADAR_WHITE_M
        self._radar: tuple[tuple[object, ...], RadarModel] | None = None
        self._dash = dash_config()
        self._direct_last = 0.0
        self._poll = QTimer(self)
        self._poll.setInterval(100)
        self._poll.setTimerType(Qt.TimerType.PreciseTimer)
        self._poll.timeout.connect(self._read_spectator)
        self._events = EventWatch()
        self._reset_watches()
        self._track: str | None = None
        self._last_state: dict[str, Any] | None = None

        self._shown_addresses: list[str] = []
        self._shown_summary: tuple[object, ...] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = self._scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        outer.addWidget(scroll)
        panel = QWidget()
        face = panel.font()
        face.setFamily(FONT_FAMILY)
        panel.setFont(face)
        # Match the maximum span of the four timing tiles on wide screens.
        panel.setMaximumWidth(1084)
        scroll.viewport().setBackgroundRole(panel.backgroundRole())
        scroll.setWidget(panel)
        layout = self._body = QVBoxLayout(panel)
        layout.setSpacing(10)

        def card() -> tuple[QFrame, QVBoxLayout]:
            section = QFrame()
            section.setObjectName("observerCard")
            theme.set_style(
                section,
                "QFrame#observerCard {background: @panel; border: 1px solid @line;"
                "border-radius: 6px;}",
            )
            layout.addWidget(section)
            stack = QVBoxLayout(section)
            stack.setContentsMargins(14, 10, 14, 11)
            stack.setSpacing(7)
            return section, stack

        def heading(stack: QVBoxLayout, title: str) -> QLabel:
            line = QHBoxLayout()
            label = QLabel(title)
            theme.set_style(label, "font-weight:600; font-size:15px; color:@ink;")
            label.setWordWrap(True)
            line.addWidget(label, 1)
            indicator = QLabel()
            indicator.setTextFormat(Qt.TextFormat.PlainText)
            indicator.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            line.addWidget(
                indicator, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
            stack.addLayout(line)
            return indicator

        def caption(text: str) -> QLabel:
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            theme.set_style(label, "color: @soft;")
            return label

        header = self._header = QHBoxLayout()
        header.setSpacing(10)
        intro = QVBoxLayout()
        intro.setSpacing(4)
        title = QLabel(tr("Observer"))
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        intro.addWidget(title)
        intro.addWidget(
            caption(
                tr("Live timing, driver tracking and map in your browser. Read-only by default.")
            )
        )
        header.addLayout(intro, 1)
        self._activation = QHBoxLayout()
        self._activation.setSpacing(8)
        self._serve = ObserverCheckBox(tr("Enable observer page"), primary=True)
        self._serve.setChecked(settings_bool(app_settings().value(KEY_SERVE, False), False))
        self._activation.addWidget(self._serve, 0, Qt.AlignmentFlag.AlignVCenter)
        self._open = QPushButton(tr("Open in browser"))
        self._open.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(
            self._open,
            """
            QPushButton { font-weight: 600; padding: 8px 16px; border-radius: 5px; }
            QPushButton:enabled { color: @accent; background: @panel; border: 1px solid @accent; }
            QPushButton:enabled:hover, QPushButton:enabled:focus { background: @strip; border-color: @ink; }
            QPushButton:disabled {background:@base; color:@soft; border:1px solid @line;}
        """,
        )
        self._open.clicked.connect(self._open_page)
        self._open.setMinimumHeight(36)
        self._activation.addWidget(self._open)
        header.addLayout(self._activation)
        layout.addLayout(header)

        def subheading(text: str) -> QLabel:
            label = QLabel(text)
            label.setWordWrap(True)
            theme.set_style(label, "color:@ink;font-size:13px;font-weight:600;")
            return label

        self._start_hint = caption(
            tr(
                "Enable the Observer page to open it on this PC, share it on your network or "
                "create a private Internet link."
            )
        )
        self._serve.setAccessibleDescription(self._start_hint.text())
        theme.set_style(
            self._start_hint,
            "background:@strip; color:@ink; border-left:3px solid @accent; padding:7px 10px;",
        )
        layout.addWidget(self._start_hint)
        layout.addWidget(subheading(tr("Viewing mode")))
        self._modes = QHBoxLayout()
        self._modes.setSpacing(10)
        layout.addLayout(self._modes)
        group = QButtonGroup(self)

        def mode(text: str, description: str) -> ModeCard:
            frame = ModeCard(text, description)
            group.addButton(frame.radio)
            self._modes.addWidget(frame, 1)
            return frame

        self._spectator_card = mode(
            tr("Spectator"),
            tr(
                "Public timing and tracking for up to four drivers. Works while driving or spectating in LFS, without starting a capture."
            ),
        )
        self._engineer_card = mode(
            tr("Race engineer"),
            tr(
                "Share your telemetry and optional cockpit video. You can invite your engineer before you drive."
            ),
        )
        self._spectator = self._spectator_card.radio
        self._engineer = self._engineer_card.radio
        self._spectator.setChecked(True)
        self._engineer.setEnabled(False)

        _, options = card()
        self._status = heading(options, tr("Browser access"))
        self._access = QHBoxLayout()
        self._access.setSpacing(14)
        options.addLayout(self._access)
        controls = QVBoxLayout()
        controls.setSpacing(6)
        self._access.addLayout(controls, 1)
        self._lan = ObserverCheckBox(tr("Allow access from my local network"))
        self._lan.setChecked(settings_bool(app_settings().value(KEY_LAN, False), False))
        controls.addWidget(self._lan)
        warning = caption(
            tr(
                "If enabled, anyone on your network can view the page without a password. Windows may ask for permission."
            )
        )
        self._lan.setAccessibleDescription(warning.text())
        warning.setContentsMargins(2, 0, 0, 2)
        controls.addWidget(warning)

        self._destination = QFrame()
        self._destination.setObjectName("observerAddress")
        theme.set_style(
            self._destination,
            "QFrame#observerAddress {background:@strip; border:1px solid @line; border-radius: 6px;}",
        )
        self._access.addWidget(self._destination, 1)
        links = QVBoxLayout(self._destination)
        links.setContentsMargins(12, 9, 12, 10)
        links.setSpacing(6)
        actions = self._address_actions = QHBoxLayout()
        self._scope = QLabel()
        self._scope.setWordWrap(True)
        self._scope.setStyleSheet("font-weight:600; font-size:13px;")
        actions.addWidget(self._scope, 1)
        self._copy = QPushButton(tr("Copy addresses"))
        self._copy.setMinimumWidth(self._copy.sizeHint().width())
        self._copy.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(
            self._copy,
            """
            QPushButton {color: @accent; border: 1px solid @line;}
            QPushButton:hover, QPushButton:focus {background: @strip; border-color: @accent;}
        """,
        )
        self._copy.clicked.connect(self._copy_address)
        actions.addWidget(self._copy)
        links.addLayout(actions)
        self._copy_timer = QTimer(self)
        self._copy_timer.setSingleShot(True)
        self._copy_timer.timeout.connect(self._reset_copy)
        QWidget.setTabOrder(self._serve, self._open)
        self._address = QLabel()
        self._address.setTextFormat(Qt.TextFormat.RichText)
        self._address.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._address.setOpenExternalLinks(True)
        theme.set_style(self._address, "font-family:'@digits'; font-size:15px; font-weight:600;")
        self._address.setWordWrap(True)
        links.addWidget(self._address)
        theme.on_skin_change(self._render_address)
        self._note = caption("")
        links.addWidget(self._note)
        self._host_camera = StudioCamera()
        self._host_camera.command.connect(self._host_command)
        links.addWidget(self._host_camera)
        # A local user gesture is required for every native video grant.
        # Keep the optional codecs out of the telemetry process until then.
        self._video = QPushButton(tr("Share LFS video"))
        self._video.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(
            self._video,
            """
            QPushButton { color:@accent; border:1px solid @accent; border-radius:5px;
                background:@strip; font-weight:600; padding:5px 8px; }
            QPushButton:hover { border-color:@accent; }
            QPushButton[active="true"] { color:@bad; border-color:@bad; background:@strip; }
        """,
        )
        self._video.clicked.connect(self._toggle_video)
        self._video_audio = ObserverCheckBox(tr("LFS audio"))
        self._audio_hint = caption(tr(BACKGROUND_SOUND))
        self._video_audio.setAccessibleDescription(self._audio_hint.text())
        self._audio_hint.hide()
        self._video_audio.toggled.connect(self._sync_audio_hint)
        self._video_code = QLabel()
        self._video_code.setTextFormat(Qt.TextFormat.PlainText)
        self._video_code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._video_code.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(
            self._video_code,
            "font-family:'@digits'; background:palette(base); "
            "border-radius:5px; padding:5px; font-size:19px; font-weight:600;",
        )
        self._video_code.hide()
        self._video_hint = caption("")
        self._video_timer = QTimer(self)
        self._video_timer.setInterval(500)
        self._video_timer.timeout.connect(self._refresh_video)
        self._game_video = sys.platform == "win32" and all(
            find_spec(name) is not None for name in ("windows_capture", "aiortc", "av", "cv2")
        )
        self._video_title = subheading(tr("Video and audio"))
        links.addWidget(self._video_title)
        video_controls = self._video_controls = QHBoxLayout()
        video_controls.addWidget(self._video)
        video_controls.addWidget(self._video_audio)
        links.addLayout(video_controls)
        links.addWidget(self._audio_hint)
        links.addWidget(self._video_code)
        links.addWidget(self._video_hint)
        for widget in (self._video_title, self._video, self._video_hint, self._video_audio):
            widget.setVisible(self._game_video)
        links.addStretch()
        self._permissions_title = subheading(tr("Local permissions"))
        controls.addWidget(self._permissions_title)
        self._control = ObserverCheckBox(tr("Allow camera control"))
        self._control.setCursor(Qt.CursorShape.PointingHandCursor)
        self._control.setEnabled(False)
        controls.addWidget(self._control)
        self._control_hint = caption("")
        self._control_hint.setContentsMargins(2, 0, 0, 0)
        controls.addWidget(self._control_hint)
        self._control_copy = QPushButton(tr("Copy control link"))
        self._control_copy.clicked.connect(self._copy_control)
        self._control_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self._control_copy.hide()
        controls.addWidget(self._control_copy, alignment=Qt.AlignmentFlag.AlignLeft)
        self._hide_floating = ObserverCheckBox(tr("Hide floating controls"))
        self._hide_floating.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(self._hide_floating, "color: @soft;")
        self._hide_floating.setEnabled(False)
        self._hide_floating.hide()
        self._hide_floating.toggled.connect(self._set_panel_hidden)
        controls.addWidget(self._hide_floating)
        self._control.toggled.connect(self._permission)
        self._pit_control = ObserverCheckBox(tr("Allow next pit stop instructions (F12)"))
        self._pit_control.setToolTip(
            tr(
                "Tick this before you open the page to manage your next stop on this PC. "
                "Share the link only with your engineer. Anyone with the link can send "
                "instructions to LFS for your next stop."
            )
        )
        self._pit_control.hide()
        controls.addWidget(self._pit_control)
        self._pit_hint = caption(self._pit_control.toolTip())
        self._pit_control.setAccessibleDescription(self._pit_hint.text())
        self._pit_hint.hide()
        controls.addWidget(self._pit_hint)
        self._pit_copy = QPushButton(tr("Copy pit control link"))
        self._pit_copy.clicked.connect(self._copy_pits)
        self._pit_copy.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pit_copy.hide()
        controls.addWidget(self._pit_copy, alignment=Qt.AlignmentFlag.AlignLeft)
        self._pit_control.toggled.connect(self._set_local_pits)
        self._tank_confirm = ObserverCheckBox()
        self._tank_confirm.hide()
        self._tank_confirm.setToolTip(
            tr("Check the full tank capacity before converting percentages to litres.")
        )
        controls.addWidget(self._tank_confirm)
        controls.addStretch()

        self._remote = RemoteInvitation(self._server, video_available=self._game_video)
        layout.addWidget(self._remote)
        self._remote.active_changed.connect(self._remote_active)
        self._remote.camera_changed.connect(self._remote_camera_changed)
        self._remote.step_changed.connect(
            lambda: QTimer.singleShot(
                0, self._remote, lambda: scroll.ensureWidgetVisible(self._remote, 8, 12)
            )
        )
        self._engineer.toggled.connect(self._remote.sync)

        self._session_card, preview = card()
        self._signal = heading(preview, tr("Session"))
        self._message = caption("")
        self._message.setTextFormat(Qt.TextFormat.RichText)
        preview.addWidget(self._message)
        self._summary = TileRow()
        self._position = self._summary.add_tile(
            "position",
            tr("Position"),
            tr("The observed driver's position and the number of cars in the standings."),
        )
        self._lap = self._summary.add_tile(
            "lap",
            tr("Lap"),
            tr("The lap of the observed driver. The leader may be on a different lap."),
        )
        self._last = self._summary.add_tile(
            "last",
            tr("Last lap"),
            tr("Last lap and gap to this driver's best lap in this session."),
        )
        self._best = self._summary.add_tile(
            "best", tr("Best lap"), tr("Personal best and gap to the fastest lap of the session.")
        )
        preview.addWidget(self._summary)
        # Starting LFS is independent of page activation and browser permissions.
        self._launch_card, launcher = card()
        launcher.addWidget(subheading(tr("LFS launch options")))
        self._launcher = SpectatorLauncher(lambda: self._runner.running)
        launcher.addWidget(self._launcher)
        self._launch_card.setVisible(sys.platform == "win32")
        if sys.platform == "win32":
            self._spectator.toggled.connect(self._launch_card.setVisible)
        layout.addStretch(1)

        self._serve.toggled.connect(self._on_choice)
        self._lan.toggled.connect(self._on_choice)
        self._spectator.clicked.connect(self._choose_mode)
        self._engineer.clicked.connect(self._choose_mode)
        self._source.snapshot_changed.connect(self._on_snapshot)
        self._source.stale_changed.connect(self._on_stale)
        self._apply()

    # ------------------------------------------------------------------
    # What the tab says (read by the tests)
    # ------------------------------------------------------------------

    def _share_header_image(self) -> None:
        try:
            self._server.set_header_image(header_image_png())
        except ValueError:
            LOG.warning("observer: the image of the menu bar cannot be shared")
            self._server.set_header_image(None)

    def _apply_appearance(self) -> None:
        skin = theme.current_skin()
        if skin.key in theme.SKIN_NAMES:
            self._server.set_appearance(skin.key, skin.light)
        elif skin.key == CUSTOM_SKIN:
            self._server.set_custom_appearance(skin)

    def is_serving(self) -> bool:
        return self._server.is_running()

    def addresses(self) -> list[str]:
        """Where the page is, this computer first; empty while it is not served."""
        port = self._server.port()
        if port is None:
            return []
        found = [f"http://127.0.0.1:{port}/"]
        if self._server.on_lan():
            found += [f"http://{address}:{port}/" for address in lan_addresses()]
        return found

    def status_text(self) -> str:
        return self._status.text()

    # ------------------------------------------------------------------

    def _on_choice(self, *_args) -> None:
        self._control.setChecked(False)
        app_settings().setValue(KEY_SERVE, self._serve.isChecked())
        app_settings().setValue(KEY_LAN, self._lan.isChecked())
        self._apply()

    def _choose_mode(self) -> None:
        if self._engineer.isChecked():
            self._control.setChecked(False)
        if not self._serve.isChecked():
            self._serve.setChecked(True)
            return
        if self._spectator.isChecked():
            self._revoke_engineer()
        self._sync_spectator()
        if self._source.snapshot:
            self._on_snapshot(self._source.snapshot)
        self._show_session()

    def _revoke_engineer(self, *, suspend: bool = False) -> None:
        """Drop private readings before rendering the next public frame."""
        self._clear_pits(suspend=suspend)
        self._laps.reset()
        if suspend:
            self._remote.set_driver_away(True)
        else:
            self._relay_driver = None
            self._video.setEnabled(True)
            if not self._remote.keeps_engineer:
                self._spectator.setChecked(True)
        if self._last_state and self._last_state.get("me"):
            state = self._last_state
            rows = [
                {
                    **row,
                    "me": False,
                    "arrow": "unknown",
                    "pace_3_ms": None if row["me"] else row["pace_3_ms"],
                }
                for row in state["rows"]
            ]
            self._last_state = {**state, "me": None, "rows": rows}
            if suspend:
                # Polling between these two frames must not reset tracking or map follow.
                self._last_state["session"] = {**state["session"], "driver_away": True}
            self._server.set_state(self._last_state)
        self._gaps = GapWatch()
        self._tyres = TyreWatch()
        self._radar = None

    def _same_relay(self, snap: dict[str, Any], previous: tuple[object, ...]) -> bool:
        """Only an actual change on the same entry can keep the engineer in the race."""
        track, mode, generation, driver, plid = previous
        if (
            not self._engineer.isChecked()
            or not self._runner.running
            or snap.get("insim_connected") is not True
            or snap.get("capture_ended")
            or snap.get("spectator_replay")
            or not track
            or mode != "race"
            or type(generation) is not int
            or not isinstance(driver, tuple)
            or (snap.get("track"), snap.get("session_mode"), snap.get("session_generation"))
            != (track, mode, generation)
            or not isinstance(snap.get("standings"), list)
        ):
            return False
        rows = [
            row for row in snap["standings"] if isinstance(row, dict) and row.get("plid") == plid
        ]
        if len(rows) != 1 or rows[0].get("finished") or rows[0].get("retired"):
            return False
        current = driver_identity(rows[0])
        return isinstance(current, tuple) and current[0] == driver[0] and current[1] > driver[1]

    def _check_driver(self, snap: dict[str, Any]) -> None:
        viewed = local_driver(snap)
        self._remote.set_grid(
            self._runner.running
            and snap.get("insim_connected") is True
            and not snap.get("capture_ended")
            and viewed is None
            and not snap.get("spectator_replay")
        )
        owner = None
        if viewed is not None:
            driver = driver_identity(viewed)
            owner = (
                snap.get("track"),
                snap.get("session_mode"),
                snap.get("session_generation"),
                driver if isinstance(driver, tuple) else None,
                viewed["plid"],
            )
        if owner != self._owner or self._relay_driver is not None:
            previous = self._relay_driver or self._owner
            swap = bool(previous and self._same_relay(snap, previous))
            if (
                owner
                and previous
                and (owner[-1] != previous[-1] or not isinstance(owner[-2], tuple))
            ):
                swap = False
            if owner is None and self._relay_driver and swap:
                return
            self._revoke_engineer(suspend=swap)
            self._relay_driver = previous if swap and not owner else None
            self._video.setEnabled(self._relay_driver is None)
            if owner:
                self._remote.set_driver_away(False)
            self._owner = owner
            self._engineer.setEnabled(owner is not None)

    def _sync_direction(self) -> None:
        """Default to Auto once per spectator broadcast, never for public timing alone."""
        active = self._spectator.isChecked() and bool(
            self._panel or self._remote.spectator_video or self._video.property("active")
        )
        if self._directing == active:
            return
        self._directing = active
        self._camera.stop(self._direct)
        self._operator_cut = False
        self._camera = CameraDirector(initial_tv=bool(self._panel), initial_auto=active)
        self._host_camera.update_state({})

    def set_camera_overlay(self, enabled: bool) -> None:
        """Use the public timing feed independently of the read-only browser page."""
        if enabled and self._panel is None:
            self._panel = CameraPanel()
            self._panel.command.connect(self._panel_command)
            self._panel.skins_requested.connect(self._request_skins)
            self._panel.closed.connect(self._close_panel)
            self._panel.update_state({})
            self._source.add_viewer(self._panel)
            self._panel.show()
        elif not enabled and self._panel is not None:
            panel, self._panel = self._panel, None
            self._control.setChecked(False)
            self._source.remove_viewer(panel)
            panel.hide()
            panel.deleteLater()
        self._sync_spectator()

    def _close_panel(self) -> None:
        self.set_camera_overlay(False)
        self.camera_closed.emit(False)

    def _panel_command(self, cmd: dict[str, Any]) -> None:
        if self._panel:
            self._local_command(cmd)

    def _host_command(self, cmd: dict[str, Any]) -> None:
        if (
            not self._host_camera.isHidden()
            and self.is_serving()
            and self._spectator.isChecked()
            and self._connected
            and not self._owner
            and not self._runner.running
            and not self._seeking
        ):
            self._local_command(cmd)

    def _local_command(self, cmd: dict[str, Any]) -> None:
        if self._runner.running or self._owner or not self._spectator.isChecked():
            return
        if self._direct and self._camera.command(self._direct, cmd, time.monotonic()):
            self._replay_focus = None
            if "hud" in cmd:
                self._operator_hud = False
            elif "track_cameras" not in cmd:
                self._operator_cut = False
            if operator := self._remote.camera_operator:
                operator.discard_camera_command()
            if self._control_key:
                self._server.discard_camera_command()
                self._direct.cancel_replay()

    def _set_panel_hidden(self, hidden: bool) -> None:
        """Only restore the still-open panel hidden by this browser grant."""
        if hidden:
            if self._control_key and self._panel and self._panel.isVisible():
                self._hidden_panel = self._panel
                self._panel.hide()
        else:
            if self._panel and self._panel is self._hidden_panel:
                self._panel.show()
            self._hidden_panel = None

    def _permission(self, granted: bool) -> None:
        """Only Studio grants a non-persistent operator link: this box, or opening the page."""
        self._replay_focus = None
        self._control_copy.setVisible(granted and not self._remote.active)
        self._hide_floating.setEnabled(granted and self._panel is not None)
        self._hide_floating.setVisible(granted and self._panel is not None)
        self._control_copy.setText(tr("Copy control link"))
        if granted:
            if not self._control.isEnabled() or not self._can_offer_controls():
                self._control.setChecked(False)
                return
            self._control_key = self._server.enable_camera()
        else:
            self._control_key = ""
            self._server.disable_camera()
            self._hide_floating.setChecked(False)
            if self._operator_hud and self._direct:
                self._direct.clear_hud_choice()
            self._operator_hud = False
            if self._direct:
                self._direct.cancel_replay()
                self._direct.release_speed()
            if self._operator_cut:
                self._camera.stop(self._direct)
                self._operator_cut = False

    def _can_offer_controls(self) -> bool:
        # A browser on the LFS PC does not need the floating overlay. While
        # sharing online, only offer a fresh loopback link to a verified host.
        return bool(
            self._direct
            and self.is_serving()
            and self._spectator.isChecked()
            and not self._runner.running
            and not self._owner
            and not self._remote.camera_operator
            and (not self._remote.active or (self._host_ready and not self._server.on_lan()))
        )

    def _update_requirement(self) -> None:
        text = ""
        if not self._engineer.isEnabled() and not self._engineer.isChecked():
            if not self._runner.running:
                text = tr("Start capture to enable Race engineer.")
            elif not self.is_serving():
                text = tr("Enable the page to follow the session in a browser.")
            else:
                text = tr("Available when Studio detects you driving in LFS.")
        self._engineer_card.set_requirement(text)

    def _sync_permission(self) -> None:
        available = self._can_offer_controls()
        if not available:
            self._control.setChecked(False)
        # Show the permission before it is available. The enablement and the
        # actual grant still require a safe spectator feed and an explicit click.
        show_camera = self._spectator.isChecked()
        self._permissions_title.setVisible(
            show_camera or not self._pit_control.isHidden() or not self._tank_confirm.isHidden()
        )
        self._update_requirement()
        self._control.setVisible(show_camera)
        self._control_hint.setVisible(show_camera)
        self._control.setEnabled(available)
        floating = self._control.isChecked() and self._panel is not None
        self._hide_floating.setEnabled(floating)
        self._hide_floating.setVisible(floating)
        if self._remote.camera_operator:
            hint = tr(
                "A guest controls the shared camera. Clear the camera permission on their device to take back control."
            )
        elif not available and (not self.is_serving() or self._runner.running):
            hint = tr("To control the camera, enable the Observer page with capture stopped.")
        elif not available:
            hint = tr("Available when LFS allows spectator cameras and capture is off.")
        elif self._remote.active:
            hint = tr("Ticked when you open the page on this PC. Guests need separate permission.")
        else:
            hint = tr(
                "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both."
            )
        if self._control_hint.text() != hint:
            self._control_hint.setText(hint)
            self._control.setAccessibleDescription(hint)

    def _control_url(self) -> str:
        if self._remote.active or not self._control_key or not self._shown_addresses:
            return ""
        return self._shown_addresses[0] + "#camera=" + self._control_key

    def _set_local_pits(self, checked: bool) -> None:
        if checked:
            if self._remote.active or not self._server.pits.allow(LOCAL_OPERATOR):
                self._pit_control.setChecked(False)
                return
        else:
            self._server.pits.revoke(LOCAL_OPERATOR)
        self._pit_copy.setVisible(checked)

    def _pit_url(self) -> str:
        key = self._server.pits.grant(LOCAL_OPERATOR)
        if not key or self._remote.active or not self._shown_addresses:
            return ""
        return self._shown_addresses[0] + "#pits=" + key

    def _copy_pits(self) -> None:
        if url := self._pit_url():
            QGuiApplication.clipboard().setText(url)

    def _clear_pits(self, *, suspend: bool = False) -> None:
        self._server.pits.update(None)
        self._pit_stops = None
        self._pit_control.setChecked(False)
        self._pit_control.hide()
        self._pit_hint.hide()
        self._permissions_title.setVisible(self._spectator.isChecked())
        self._remote.allow_pit_planning(False, suspend=suspend)
        self._tank = None
        self._tank_confirm.setChecked(False)
        self._tank_confirm.hide()

    def _publish_pits(self, snap: dict[str, Any], state: dict[str, Any]) -> None:
        me = state["me"]
        if (
            not me
            or not self._owner
            or not state["live"]
            or not self._runner.running
            or self._source.is_stale
            or self._source.snapshot is not snap
            or self._direct
            or local_driver(snap) is None
        ):
            self._clear_pits()
            return
        tank = exported_fuel(snap)
        if self._tank != tank:
            self._tank = tank
            self._tank_confirm.setChecked(False)
            self._tank_confirm.setVisible(tank is not None)
            if tank:
                self._tank_confirm.setText(
                    tr("Full tank for {car}: {litres} L").format(car=tank[0], litres=f"{tank[1]:g}")
                )
        if tank and self._tank_confirm.isChecked():
            me["fuel_capacity_l"] = tank[1]
        row = state["rows"][me["row"]]
        generation = snap.get("session_generation")
        target = None
        race = None
        if (
            self._target
            and is_local_host(self._target[0])
            and type(generation) is int
            and row["plid"] == self._owner[-1]
            and not row["finished"]
            and not row["events"].get("retired")
            and snap.get("track")
            and snap.get("session_mode") in ("race", "practice", "qualifying")
        ):
            if snap["session_mode"] == "race" and row.get("entry_id"):
                race = (
                    self._target,
                    snap["track"],
                    generation,
                    row["entry_id"],
                    row["plid"],
                    snap.get("view_car_id"),
                )
            if not row["pit"]:
                target = PitTarget(
                    self._target[1],
                    row["plid"],
                    snap["track"],
                    snap["session_mode"],
                    generation,
                    snap.get("view_car_id"),
                )
        if self._pit_stops is not None and row["stops"] != self._pit_stops:
            # A brief stop can be reported between two frames outside pit lane.
            self._server.pits.update(None)
            self._remote.allow_pit_planning(False, suspend=True)
        self._pit_stops = row["stops"] if target else None
        self._server.pits.update(target)
        self._remote.allow_pit_planning(target is not None, race=race)
        local_pits = target is not None and not self._remote.active
        self._pit_control.setVisible(local_pits)
        self._pit_hint.setVisible(local_pits)
        self._permissions_title.setVisible(local_pits or tank is not None)
        if not self._server.pits.grant(LOCAL_OPERATOR):
            self._pit_control.setChecked(False)

    def _feed_laps(self, snap: dict[str, Any], state: dict[str, Any]) -> None:
        """Hand the engineer's page the laps of the capture as their files are written.

        They are the telemetry of the verified local driver: nothing is taken in for
        anybody else, and :meth:`_revoke_engineer` forgets them with the pedals. The
        snapshot goes with them: where it says the other cars are is what the best
        lap of each is made of, for the page to compare a lap of the driver with.
        """
        me = state["me"]
        if not me or not self._owner or self._direct:
            self._laps.reset()
            return
        if self._runner.running:
            self._laps.offer(self._runner.last_lap_file)
            self._laps.watch(snap)
        me["laps"] = self._laps.revision

    def _copy_control(self) -> None:
        if url := self._control_url():
            QGuiApplication.clipboard().setText(url)
            self._control_copy.setText(tr("Copied"))
            self._copy_timer.start(1800)

    def _request_skins(self, token: int) -> None:
        if self._direct and self._panel:
            self._replay_focus = None
            if operator := self._remote.camera_operator:
                operator.discard_camera_command()
            if self._control_key:
                self._server.discard_camera_command()
                self._direct.cancel_replay()
            self._direct.request_skins(token)

    def set_insim_target(self, host: str, port: int) -> None:
        """Only open a saved spectator connection once Studio is running."""
        if self._target != (host, port):
            self._clear_pits()
        self._target = host, port
        self._launcher.set_target(host, port)
        self._sync_spectator()

    def _stop_spectator(self) -> None:
        self._host_ready = False
        self._remote.allow_spectator_camera(False)
        self._poll.stop()
        self._control.setChecked(False)
        self._replay_epoch = None
        self._seeking = False
        self._replay_focus = None
        self._replay_from_epoch = None
        self._camera.stop(self._direct)
        self._host_camera.update_state({})
        if self._panel:
            self._panel.update_state({})
        if self._direct is not None:
            self._direct.stop()
            self._direct = None
            self._connected = False
        self._sync_permission()

    def _sync_spectator(self) -> None:
        """Prefer the running capture. Never start, stop or reconfigure it."""
        self._sync_direction()
        shared = self._source.snapshot
        capturing = bool(
            shared and shared.get("insim_connected") is True and not shared.get("capture_ended")
        )
        available = self._spectator.isChecked() and not capturing
        if not available or self._target is None or (not self.is_serving() and not self._panel):
            self._stop_spectator()
            return
        if self._direct and self._direct.target == self._target:
            self._sync_permission()
            return
        switching = self._direct is not None
        self._stop_spectator()
        if switching:
            # The replacement endpoint may never supply a first frame.
            self._clear_spectator_state()
            self._show_session()
        self._direct = SpectatorFeed(*self._target, self._cameras_off)
        self._direct_last = time.monotonic()
        self._direct.start()
        self._poll.start()
        self._sync_permission()

    def _read_spectator(self) -> None:
        if not self._direct:
            return
        snap = self._direct.take()
        if snap is not None:
            self._direct_last = time.monotonic()
            self._keep_cameras_off(snap.get("camera_beside"))
            self._publish(snap)
        elif self._connected and time.monotonic() - self._direct_last > 1.5:
            self._publish({"insim_connected": False})

    def _keep_cameras_off(self, beside: dict[str, Any] | None) -> None:
        """Remember for the next run which cameras beside this track are done without."""
        if not beside or not beside["track"]:
            return
        track, off = beside["track"], beside["off"]
        if self._cameras_off.get(track, []) == off:
            return
        if off:
            self._cameras_off[track] = off
        else:
            del self._cameras_off[track]
        app_settings().setValue(KEY_CAMERAS_OFF, json.dumps(self._cameras_off, sort_keys=True))

    def _reset_watches(self) -> None:
        """Only retain timing and wheel events within a continuous feed."""
        self._places = PlaceWatch()
        self._gaps = GapWatch()
        self._tyres = TyreWatch()
        self._battles = BattleWatch()
        self._timing = TimingWatch()
        self._radar = None

    def _apply(self) -> None:
        """Apply the access choices, then select the active timing source."""
        self._remote.stop()
        problem = ""
        if self._serve.isChecked():
            try:
                self._server.start(DEFAULT_PORT, lan=self._lan.isChecked())
            except OSError as exc:
                LOG.warning("the observer page cannot be served on port %d: %s", DEFAULT_PORT, exc)
                try:
                    self._server.start(0, lan=self._lan.isChecked())  # any free port
                except OSError as again:
                    problem = str(again)
            if self._server.is_running():
                self._server.set_strings(page_strings())
                self._source.add_viewer(self)  # keep the live file read while we serve
                if self._source.snapshot:
                    self._on_snapshot(self._source.snapshot)
                elif self._last_state:
                    self._on_stale(True)
            else:
                self._source.remove_viewer(self)
        else:
            self._server.stop()
            self._host_camera.update_state({})
            self._check_driver({})
            # Closing the browser must not drop a battle the overlay is following.
            if not (self._panel and self._direct):
                self._connected = False
                self._reset_watches()
            self._events = EventWatch()
            self._server.set_events([])
            self._source.remove_viewer(self)
            self._last_state = None
            self._track = None
            self._server.set_track(None)
            self._server.set_state(observer_state({}))
        self._lan.setEnabled(self._serve.isChecked())
        self._remote.sync(self._engineer.isChecked())
        self._sync_spectator()
        self._show_status(problem)
        self._show_session()

    def _remote_camera_changed(self, enabled: bool) -> None:
        if not enabled and self._operator_cut:
            self._camera.stop(self._direct)
            self._operator_cut = False
        self._sync_permission()

    def _remote_active(self, active: bool) -> None:
        # Never carry a previous operator link across a change of sharing scope.
        self._pit_control.setChecked(False)
        self._pit_control.hide()
        self._pit_hint.hide()
        self._control.setChecked(False)
        if self._remote.keeps_engineer:
            self._engineer.setChecked(True)
            self._sync_spectator()
        elif not active and not self._owner and self._engineer.isChecked():
            self._spectator.setChecked(True)
        self._lan.setEnabled(self._serve.isChecked() and not active)
        self._sync_direction()
        self._sync_permission()
        for widget in (self._video_title, self._video, self._video_audio, self._video_hint):
            widget.setVisible(self._game_video and not active)
        self._sync_audio_hint()

    def _sync_audio_hint(self) -> None:
        """LFS mutes itself in the background unless its own option says otherwise."""
        self._audio_hint.setVisible(
            not self._video_audio.isHidden() and self._video_audio.isChecked()
        )

    def _toggle_video(self) -> None:
        if (
            self._relay_driver
            or not self._game_video
            or not self._server.is_running()
            or self._remote.active
        ):
            return
        if self._server.game_video_status()[0]:
            self._server.stop_game_video()
        elif not self._server.start_game_video(audio=self._video_audio.isChecked()):
            self._video_hint.setText(
                tr("Stop sharing in the browser before starting another video.")
            )
            return
        self._refresh_video()

    def _refresh_video(self) -> None:
        if not self._game_video:
            return
        active, code = self._server.game_video_status()
        if self._video.property("active") != active:
            self._video.setText(tr("Stop video") if active else tr("Share LFS video"))
            self._video.setProperty("active", active)
            self._sync_direction()
            self._video.style().unpolish(self._video)
            self._video.style().polish(self._video)
        badge = tr("Video code  {code}").format(code=code) if code else ""
        if self._video_code.text() != badge:
            self._video_code.setText(badge)
            self._video_code.setVisible(bool(code))
        self._video_audio.setEnabled(not active and not self._relay_driver)
        if active:
            view = tr("Driver view") if self._engineer.isChecked() else tr("Monitor")
            if not code:
                hint = tr("One device paired. To switch devices, stop video and share again.")
            elif self._server.on_lan():
                hint = tr(
                    "Open the address above on one device. In the {view} panel on Session, enter the code and press Connect within five minutes."
                ).format(view=view)
            else:
                hint = tr(
                    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session."
                ).format(button=tr("Open in browser"), view=view)
            if not self._video_timer.isActive():
                self._video_timer.start()
        else:
            if self._video_timer.isActive():
                self._video_audio.setChecked(False)
            self._video_timer.stop()
            hint = tr(
                "Choose whether to include audio, then share LFS video to get a one-use code. Timing works without a code."
            )
        if self._relay_driver:
            hint = tr("Driver swap · Public timing")
        if self._video_hint.text() != hint:
            self._video_hint.setText(hint)

    def _show_status(self, problem: str = "") -> None:
        self._refresh_video()
        addresses = self.addresses()
        self._start_hint.setVisible(not self._serve.isChecked())
        self._session_card.setVisible(bool(addresses))
        self._open.setEnabled(bool(addresses))
        if problem:
            colour, text = STATUS_ERROR_COLOR, tr("Not available: {error}").format(error=problem)
        elif addresses:
            colour, text = LED_OK_COLOR, tr("Available")
        else:
            colour, text = LED_IDLE_COLOR, tr("Not served")
        self._status.setWordWrap(bool(problem))
        _show_indicator(self._status, colour, text)
        # The address somebody else types is the one of the network, when there is one.
        shown = addresses[1:] or addresses
        self._shown_addresses = shown
        self._destination.setVisible(bool(shown))
        self._scope.setText(tr("Local network") if len(addresses) > 1 else tr("Page address"))
        self._render_address()
        self._copy.setEnabled(bool(shown))
        self._copy_timer.stop()
        self._reset_copy()
        if not addresses:
            self._note.setText("")
        elif self._server.on_lan() and len(addresses) == 1:
            self._note.setText(
                tr("No local network address found. The address above works on this computer.")
            )
        elif self._server.on_lan():
            self._note.setText(tr("On this computer, use {local}").format(local=addresses[0]))
        else:
            self._note.setText(tr("It opens on this computer only."))

    def _render_address(self) -> None:
        self._address.setText(
            "<br>".join(
                f'<a style="color: {theme.current_skin().accent};" href="{escape(url)}">{escape(url)}</a>'
                for url in self._shown_addresses
            )
        )

    def _reset_copy(self) -> None:
        self._control_copy.setText(tr("Copy control link"))
        self._copy.setText(
            tr("Copy addresses") if len(self._shown_addresses) > 1 else tr("Copy address")
        )

    def _copy_address(self) -> None:
        if self._shown_addresses:
            QGuiApplication.clipboard().setText("\n".join(self._shown_addresses))
            self._copy.setText(tr("Copied"))
            self._copy_timer.start(1800)

    def _show_session(self) -> None:
        """Distinguish a reachable page from fresh telemetry on that page."""
        if not self.isVisible():
            return
        state = self._last_state
        row: dict[str, Any] = {}
        session = state["session"] if state else {}
        fastest = state.get("fastest") if state else None
        if not self.is_serving():
            colour, status = LED_IDLE_COLOR, tr("Inactive")
            message = tr("Enable the page to follow the session in a browser.")
        elif self._spectator.isChecked() and not self._connected and self._target is not None:
            colour, status = LED_WAITING_COLOR, tr("Waiting for InSim")
            message = tr("Join a session in LFS and enable InSim. No capture is required.")
        elif self._spectator.isChecked() and self._connected and (not state or not state["rows"]):
            colour, status = LED_WAITING_COLOR, tr("InSim connected")
            message = tr("Waiting for drivers on track.")
        elif not state or not state["rows"]:
            colour, status = LED_WAITING_COLOR, tr("Waiting for the session…")
            message = tr(
                "Enable InSim in LFS for public timing. To share your telemetry, also start capture. "
                "Overlay-only mode works too."
            )
        elif not state["live"]:
            colour, status = LED_WAITING_COLOR, tr("Data paused")
            message = tr("The browser is showing the last update. Waiting for fresh data.")
        else:
            colour = LED_OK_COLOR
            status = tr("Spectator") if self._spectator.isChecked() else tr("Race engineer")
            if session.get("driver_away"):
                status = tr("Driver swap · Public timing")
            me = state.get("me")
            if me:
                row = state["rows"][me["row"]]
            mode = {"race": tr("Race"), "qualifying": tr("Qualifying"), "practice": tr("Practice")}
            record_text = {
                "qualifying": tr("Pole {time} · {who}"),
                "practice": tr("Session best {time} · {who}"),
            }.get(session["mode"], tr("Fastest lap {time} · {who}"))
            record = (
                escape(record_text).format(
                    time=format_clock_ms(fastest["ms"]), who=rich_name(fastest)
                )
                if fastest
                else ""
            )
            message = " &nbsp;·&nbsp; ".join(
                part
                for part in (
                    escape(str(session.get("track") or "")),
                    escape(mode.get(session["mode"], "")),
                    rich_name(row),
                    record,
                )
                if part
            )
        race = session.get("mode") == "race"
        # Use the same sampled gap as the browser.
        position_note = _race_gap(row) if row and race else ""
        signature = (
            status,
            message,
            row.get("pos"),
            row.get("lap"),
            row.get("last_ms"),
            row.get("best_ms"),
            position_note,
            row.get("pit"),
            row.get("finished"),
            session.get("cars"),
            session.get("leader_lap"),
            session.get("laps_total"),
        )
        if signature == self._shown_summary:
            return
        self._shown_summary = signature
        _show_indicator(self._signal, colour, status)
        self._message.setText(message)
        self._summary.setVisible(bool(row))
        if row and state:
            self._position.set_value(format_position(row["pos"], session["cars"]), position_note)
            note = ""
            if row["finished"]:
                note = tr("FINISHED")
            elif row["pit"]:
                note = tr("IN THE PITS")
            elif race and session["leader_lap"]:
                total = session["laps_total"]
                distance = f"/{total}" if total and total > 0 else ""
                note = f"{tr('Leader')} · {session['leader_lap']}{distance}"
            self._lap.set_value(format_lap_number(row["lap"]), note)
            self._last.set_value(
                format_clock_ms(row["last_ms"]),
                _time_note(row["last_ms"], row["best_ms"], personal=True),
            )
            self._best.set_value(
                format_clock_ms(row["best_ms"]),
                _time_note(row["best_ms"], fastest["ms"] if fastest else None, personal=False),
            )
        else:
            self._summary.clear_values()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        direction = QHBoxLayout.Direction
        width = event.size().width()
        side = 6 if width < 420 else 16
        self._body.setContentsMargins(side, 12, side, 12)
        action_width = self._serve.sizeHint().width() + self._open.sizeHint().width() + 40
        self._header.setDirection(
            direction.TopToBottom if width < max(780, action_width + 340) else direction.LeftToRight
        )
        self._activation.setDirection(
            direction.TopToBottom if width < max(460, action_width) else direction.LeftToRight
        )
        self._modes.setDirection(direction.TopToBottom if width < 640 else direction.LeftToRight)
        self._access.setDirection(direction.TopToBottom if width < 820 else direction.LeftToRight)
        column_width = min(width, 1084) - 2 * side - 46
        if width >= 820:
            column_width //= 2
        for buttons in (self._video_controls, self._address_actions):
            needed = sum(
                widget.sizeHint().width()
                for i in range(buttons.count())
                if (item := buttons.itemAt(i)) is not None and (widget := item.widget()) is not None
            )
            buttons.setDirection(
                direction.TopToBottom if column_width < needed + 38 else direction.LeftToRight
            )

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._update_requirement()
        self._show_session()

    def _open_page(self) -> None:
        """Open the page on this PC with everything this PC may already use.

        The keys go in the fragment of the address, which a browser never sends.
        Loopback also lets it capture the game window where a LAN address cannot.
        """
        addresses = self.addresses()
        if not addresses:
            return
        given = {"pits": self._server.pits.grant(LOCAL_OPERATOR)}
        self._sync_permission()
        if self._control.isEnabled():
            self._control.setChecked(True)
            given["camera"] = self._control_key
        if not self._server.on_lan():
            # On a network the one-use code may be meant for another device.
            given["video"] = self._server.game_video_status()[1]
        keys = "&".join(f"{name}={value}" for name, value in given.items() if value)
        QDesktopServices.openUrl(QUrl(addresses[0] + (f"#{keys}" if keys else "")))

    def _on_snapshot(self, snap: object) -> None:
        # An empty snapshot is the reader saying the data stopped: the page
        # keeps the last picture (see ``_on_stale``), it is not wiped.
        if not isinstance(snap, dict) or not snap:
            return
        if not self.is_serving():
            if self._panel:
                self._sync_spectator()
            return
        self._check_driver(snap)
        if self._spectator.isChecked():
            self._sync_spectator()
            if self._direct:
                return
        self._publish(snap)

    def _clear_spectator_state(self) -> None:
        """Invalidate camera, track and timing history on a seek or source change."""
        self._replay_focus = None
        self._replay_from_epoch = None
        self._operator_cut = False
        self._server.set_camera_state({})
        self._host_camera.update_state({})
        if operator := self._remote.camera_operator:
            operator.set_camera_state({})
        self._reset_watches()
        self._events = EventWatch()
        empty = observer_state({})
        empty["event_revision"] = self._server.set_events([])
        self._track = None
        self._server.set_track(None)
        self._last_state = None
        self._server.set_state(empty)
        if self._panel:
            self._panel.update_state({})

    def _focus_replay_event(
        self,
        feed: SpectatorFeed,
        state: dict[str, Any],
        replay: dict[str, Any] | None,
        now: float,
    ) -> None:
        """Use the new camera grant and the driver recorded at the event."""
        focus = self._replay_focus
        if focus is None:
            return
        if now >= focus.expires or (replay and replay["token"] != focus.token):
            self._replay_focus = None
            return
        # A successful IS_RIP precedes the fresh player list and positions.
        if not replay or replay["busy"] or not state["live"]:
            return
        event = focus.event
        if (
            replay["paused"]
            or not focus.position_ms - 1000 <= replay["position_ms"] <= event["at_ms"] + 1000
        ):
            self._replay_focus = None
            return
        cars = [r for r in state["rows"] if r["plid"] == event["plid"]]
        if not cars:
            return
        # Just before a change of driver the outgoing driver still owns the car.
        names = {event["name"]}
        if event["kind"] == "handover" and event.get("previous"):
            names.add(event["previous"])
        if len(cars) != 1 or cars[0]["name"] not in names:
            self._replay_focus = None
            return
        director = self._camera.status()
        if not director["allowed"] or not visible_driver(cars[0]):
            return
        self._replay_focus = None
        cut = {"token": director["token"], "plid": event["plid"], "view": 255}
        self._operator_cut = self._camera.command(feed, cut, now)

    def _publish_control(
        self,
        feed: SpectatorFeed,
        state: dict[str, Any],
        replay: dict[str, Any] | None,
        now: float,
    ) -> None:
        """Dispatch at most one authorized command using this frame's permissions."""
        operator = self._remote.camera_operator
        if operator:
            cmd = operator.take_camera_command(self._camera.status())
            if cmd and set(cmd) - {"token", "plid", "view", "suggestion"}:
                cmd = None
        elif self._control_key:
            cmd = self._server.take_camera_command(self._camera.status(), replay=replay)
        else:
            return
        if cmd and "speed" in cmd:
            # Slow motion does not compete with a camera cut that is on its way.
            feed.request_speed(cmd["token"], cmd["speed"])
            cmd = None
        if cmd or operator:
            self._replay_focus = None
        else:
            self._focus_replay_event(feed, state, replay, now)
        if cmd and "position_ms" in cmd and not operator:
            if replay is not None:
                # A cut still in flight would otherwise compete with the replay command.
                self._camera.stop(feed)
                self._operator_cut = False
                if feed.request_replay(cmd["token"], cmd["position_ms"], cmd["paused"]):
                    replay = {**replay, "busy": True}
                    if cmd["position_ms"] is not None:
                        self._seeking = True
                        self._clear_spectator_state()
                        if "event" in cmd:
                            # Don't apply the startup TV shot or Auto ahead of a manual cut.
                            self._camera = CameraDirector(initial_tv=False)
                            self._replay_focus = _ReplayFocus(
                                cmd["token"], cmd["position_ms"], cmd["event"]
                            )
        elif cmd and self._camera.command(feed, cmd, now):
            if "hud" in cmd:
                self._operator_hud = True
            elif "track_cameras" not in cmd:
                self._operator_cut = True

        rows = [
            {k: row[k] for k in _CAMERA_ROW if k in row}
            for row in state["rows"]
            if not self._seeking and visible_driver(row)
        ]
        if operator:
            operator.set_camera_state({"director": self._camera.status(), "rows": rows})
        else:
            self._server.set_camera_state(
                {"director": self._camera.status(), "rows": rows, "replay": replay}
            )

    def set_radar_config(self, scale: float, red: float, yellow: float, white: float) -> None:
        """Follow the overlay controls without polling application settings."""
        self._radar_config = scale, red, yellow, white

    def set_dash_config(
        self, delta_ms: int, rev_limit_rpm: int, pit_limit_kmh: float, speed_kmh: int
    ) -> None:
        """The engineer reads the instruments as the driver has set those of the overlay."""
        self._dash = dash_config(delta_ms, rev_limit_rpm, pit_limit_kmh, speed_kmh)

    def _engineer_radar(self, snap: dict[str, Any], state: dict[str, Any]) -> None:
        me = state["me"]
        if (
            not me
            or not state["live"]
            or not self._owner
            or self._direct
            or not self._runner.running
            or self._source.is_stale
            or self._source.snapshot is not snap
        ):
            self._radar = None
            return
        plid = state["rows"][me["row"]]["plid"]
        driver = _radar_driver(snap, plid) if plid and self._owner[-1] == plid else None
        if driver is None:
            self._radar = None
            return
        context = (*self._owner, driver.get("name"))
        if self._radar is None or self._radar[0] != context:
            self._radar = context, RadarModel()
        scale, red, yellow, white = self._radar_config
        # The page colours each car as its map does, from its row.
        rows = {row["plid"]: i for i, row in enumerate(state["rows"])}
        self._radar[1].read(snap, rows)
        reach, (cars, ahead, behind, lamps) = self._radar[1].view(scale, red)
        me["radar"] = {
            "range_m": reach,
            "bands_m": [red, yellow, white],
            "cars": [list(car) for car in cars],
            "lamps": list(lamps),
            "ahead": ahead and list(ahead),
            "behind": behind and list(behind),
        }

    def _publish(self, snap: dict[str, Any]) -> None:
        self._connected = bool(snap.get("insim_connected"))
        spectating = bool(
            self._direct
            and self._spectator.isChecked()
            and not self._runner.running
            and not self._owner
        )
        serving_spectator = spectating and self._connected and self.is_serving()
        if self._direct:
            self._direct.set_broadcast(
                serving_spectator
                and (self._server.spectator_video_active() or self._remote.spectator_streaming),
                controls=spectating and self._connected and bool(self._panel or self.is_serving()),
            )
        host_control = serving_spectator and snap.get("camera_allowed") is True
        if self._direct and not spectating:
            # Capture can start between two InSim frames. Drop a queued browser
            # cut before the spectator connection hands over to the driver.
            self._control.setChecked(False)
            self._camera.stop(self._direct)
            if self._panel:
                self._panel.update_state({})
        if host_control != self._host_ready or (not spectating and self._control.isEnabled()):
            self._host_ready = host_control
            self._sync_permission()
        self._remote.allow_spectator_camera(host_control)
        if not host_control and not self._host_camera.isHidden():
            self._host_camera.update_state({})
            if not self._panel:
                self._camera.interrupt(self._direct, snap, time.monotonic())
        try:
            replay = None
            if self._direct:
                playing = self._connected and snap.get("spectator_replay")
                epoch = snap.get("session_generation") if playing else None
                if playing and isinstance(snap.get("camera_replay"), dict):
                    replay = snap["camera_replay"]
                if self._seeking and playing and snap.get("spectator_seeking"):
                    return
                if self._seeking and self._replay_focus:
                    focus = self._replay_focus
                    if (
                        playing
                        and epoch != self._replay_epoch
                        and snap.get("spectator_confirmed_seek_ms") == focus.position_ms
                    ):
                        self._replay_from_epoch = self._replay_epoch
                        focus.expires = time.monotonic() + 3.0
                    else:
                        self._replay_focus = None
                if not self._seeking and epoch != self._replay_epoch:
                    self._camera.stop(self._direct)
                    self._clear_spectator_state()
                self._replay_epoch = epoch
                self._seeking = False
            now = time.monotonic()
            # MCI can arrive before the circuit and player list after an MPR seek.
            # Keep the cleared frame until the game identifies the drivers. Publishing
            # temporary "PLID n" rows would discard both the cut and browser selections.
            if (
                self._replay_focus
                and now < self._replay_focus.expires
                and (not snap.get("track") or not host_control)
            ):
                return
            if not self._engineer.isChecked() or not self._owner:
                self._radar = None
                # ViewPLID follows the LFS camera, even for a spectator.
                # Remove that association before deriving pace, colours or
                # telemetry. Never edit the snapshot used by other views.
                state = observer_state(snap, self._places.update(snap), public_only=True)
                state["session"]["clock_ms"] = round(now * 1000)
                if self._relay_driver and self._engineer.isChecked():
                    state["session"]["driver_away"] = True
            else:
                state = observer_state(
                    snap,
                    self._places.update(snap),
                    self._gaps.update(snap),
                    self._tyres.update(snap),
                )
                share = self._source.line_share
                share.update(snap)
                if state["me"]:
                    state["me"]["dash"] = self._dash
                    lap, last = share.shares()
                    state["me"]["line"] = {"lap": lap, "last": last}
                self._engineer_radar(snap, state)
                self._publish_pits(snap, state)
                self._feed_laps(snap, state)
            if self._direct and self._connected:
                state["session"]["replay"] = bool(snap.get("spectator_replay"))
                state["session"]["paused"] = bool(snap.get("spectator_paused"))
                if state["session"]["replay"]:
                    if self._replay_from_epoch is not None:
                        state["session"]["replay_from_epoch"] = self._replay_from_epoch
                    state["session"]["replay_ms"] = snap.get("spectator_replay_ms")
                    state["session"]["replay_length_ms"] = snap.get("spectator_replay_length_ms")
            self._battles.update(state, now)
            remote_control = self._remote.camera_operator is not None
            if spectating and self._direct and (self._panel or host_control or self._control_key):
                options = self._battles.camera_battles(snap.get("camera_target"))
                local = {**state, "battles": options}
                self._camera.update(self._direct, snap, local, now)
                if self._control_key or remote_control:
                    if not self._connected:
                        self._control.setChecked(False)
                    else:
                        self._publish_control(self._direct, state, replay, now)
                        if self._seeking:
                            self._show_session()
                            return
                if host_control:
                    director = self._camera.status()
                    self._host_camera.update_state({"director": director, "rows": state["rows"]})
                if self._panel:
                    self._panel.update_state(
                        {
                            **local,
                            "director": self._camera.status(),
                            "skin_token": snap.get("skin_token"),
                            "skin_status": snap.get("skin_status"),
                        }
                    )
            if not self.is_serving():
                return
            # Only identify the car actually reported by LFS. A spectator can
            # watch video without operator rights. Never turn this into a
            # selected driver, a map target or an engineer telemetry source.
            if serving_spectator and state["live"]:
                target = snap.get("camera_target")
                if (
                    type(target) is int
                    and 0 < target < 255
                    and snap.get("camera_view") is not None
                    and not self._seeking
                    and not self._camera.status()["pending"]
                    and sum(row["plid"] == target for row in state["rows"]) == 1
                ):
                    state["session"]["on_air"] = target
            state["event_revision"] = self._server.set_events(self._events.update(state, now))
            self._timing.update(state, now)
            track = snap.get("track")
            if track != self._track:
                self._track = str(track) if track else None
                # An open configuration has no road of its own: the picture it is driven on.
                self._server.set_track(
                    track_outline(self._track, line=True) or venue_outline(self._track)
                )
        except Exception:
            LOG.exception("could not update spectator timing")
            return
        self._last_state = state
        self._server.set_state(state)
        self._show_session()

    def _on_stale(self, stale: bool) -> None:
        """The data stopped: the page keeps the last picture and says it is not live."""
        if stale and self._panel and not self.is_serving():
            self._sync_spectator()
        if stale and self.is_serving():
            self._check_driver({})
            if self._direct:
                return
            self._connected = False
            self._sync_spectator()
        if stale and self._last_state is not None and self._server.is_running():
            self._reset_watches()
            rows: list[dict[str, Any]] = [
                {**row, "move": 0, "speed_kmh": None, "events": {}, "penalty": ""}
                for row in self._last_state["rows"]
            ]
            self._last_state = {**self._last_state, "live": False, "rows": rows}
            self._events.update(self._last_state, time.monotonic())
            self._server.set_state(self._last_state)
            self._show_session()

    def shutdown(self) -> None:
        """Stop the server and its thread (the window is closing)."""
        self._target = None
        self._laps.close()
        self._remote.stop()
        if self._panel:
            self.set_camera_overlay(False)
        self._stop_spectator()
        self._server.stop()
        self._copy_timer.stop()
        self._refresh_video()
        self._source.remove_viewer(self)


__all__ = ["KEY_LAN", "KEY_SERVE", "ObserverTab", "page_strings"]
