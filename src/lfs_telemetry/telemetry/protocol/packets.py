"""Live for Speed binary packet structures.

References: ``docs/InSim.txt`` and ``docs/OutSimPack.txt`` shipped with LFS.
All packets are little-endian.

We model the full set of LFS data sources useful for structural analysis:

* **OutSim** – physics packet (UDP).

  - Basic layout (``OutSim Opts 0``): :class:`OutSimPacket`, 64/68 B.
  - Extended layout (``OutSim Opts > 0``): :class:`OutSimPack2`, up to 280 B
    when ``OutSim Opts 1ff`` (all flags). Provides per-wheel forces, slip,
    suspension deflection, lap distance, steering torque, and inputs.

  Recommended ``cfg.txt`` block for full coverage::

      OutSim Mode 2
      OutSim Delay 1
      OutSim IP 127.0.0.1
      OutSim Port 30000
      OutSim ID 0
      OutSim Opts 1ff

  (``OutSim Opts`` selects the extended OutSimPack2 layout; ``OutSim Mode``
  only says when LFS sends: 1 = driving, 2 = driving + replay. ``InSim``
  has no cfg.txt entry — enable it at runtime with ``/insim 29999`` in the
  LFS console or by launching ``LFS.exe /insim=29999``.)

* **OutGauge** – dashboard packet (UDP). Configured via ``cfg.txt``::

      OutGauge Mode 1
      OutGauge Delay 1
      OutGauge IP 127.0.0.1
      OutGauge Port 30001
      OutGauge ID 0

* **InSim** – control/event channel (TCP). Subset implemented:
  IS_ISI, IS_VER, IS_TINY, IS_SMALL, IS_STA, IS_RST, IS_NCN, IS_CNL,
  IS_CPR, IS_NPL, IS_PLP, IS_PLL, IS_LAP, IS_SPX, IS_PIT, IS_PSF, IS_PLA,
  IS_CCH, IS_PEN, IS_TOC, IS_FLG, IS_PFL, IS_FIN, IS_RES, IS_NLP,
  IS_MCI, IS_CON, IS_OBH, IS_HLV, IS_SLC, IS_CSC, IS_CIM, IS_MAL.
  Text fields (names, number plates) go through :func:`decode_lfs_text`.

We implement InSim version 10 (``INSIM_VERSION``, LFS 0.8B and later).
Version 10 is not wire-compatible with version 9: IS_CON, IS_OBH and IS_HLV
grew to carry an unsigned millisecond ``Time`` (LFS no longer sends them at
all to a client that announces a lower version) and IS_CSC reports its time
in milliseconds. :func:`build_isi_packet` announces version 10, so every
parser below follows the version-10 layout of ``docs/InSim.txt``.
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field
from typing import ClassVar

from ..constants import (  # noqa: F401  (the wheel orders are re-exported)
    FIXED_POINT_SCALE,
    WHEEL_ORDER,
    WHEEL_ORDER_CANON,
    WHEEL_ORDER_WIRE,
)

# ---------------------------------------------------------------------------
# OutSim (basic + extended) — moved to packets_outsim.py for MH4.
# ---------------------------------------------------------------------------
from .packets_outsim import (  # noqa: F401  (re-export for back-compat)
    OSO_ALL,
    OSO_DISTANCE,
    OSO_DRIVE,
    OSO_EXTRA_1,
    OSO_HEADER,
    OSO_ID,
    OSO_INPUTS,
    OSO_MAIN,
    OSO_TIME,
    OSO_WHEELS,
    OUTSIM_SIZE,
    OUTSIM_SIZE_WITH_ID,
    OUTSIM_WHEEL_FMT,
    OUTSIM_WHEEL_SIZE,
    OUTSIMPACK2_FULL_SIZE,
    OutSimPack2,
    OutSimPacket,
    OutSimWheel,
    outsim2_size,
)

# ---------------------------------------------------------------------------
# OutGauge
# ---------------------------------------------------------------------------

# Layout (LFS default OutGauge Opts = 0):
#   uint32 Time
#   char   Car[4]
#   uint16 Flags
#   byte   Gear           (0 = R, 1 = N, 2 = 1st, ...)
#   byte   PLID
#   float  Speed          m/s
#   float  RPM
#   float  Turbo          bar
#   float  EngTemp        deg C
#   float  Fuel           0..1
#   float  OilPressure    bar
#   float  OilTemp        deg C
#   uint32 DashLights
#   uint32 ShowLights
#   float  Throttle       0..1
#   float  Brake          0..1
#   float  Clutch         0..1
#   char   Display1[16]
#   char   Display2[16]
#   int32  ID             (only if "OutGauge ID" != 0)
_OUTGAUGE_FMT = "<I4sHBB" + "f" * 7 + "II" + "fff" + "16s16s"
OUTGAUGE_SIZE = struct.calcsize(_OUTGAUGE_FMT)  # 92
OUTGAUGE_SIZE_WITH_ID = OUTGAUGE_SIZE + 4  # 96


@dataclass(slots=True)
class OutGaugePacket:
    time_ms: int
    car: str
    flags: int
    gear: int
    player_id: int
    speed_ms: float
    rpm: float
    turbo_bar: float
    eng_temp_c: float
    fuel: float
    oil_pressure_bar: float
    oil_temp_c: float
    dash_lights: int
    show_lights: int
    throttle: float
    brake: float
    clutch: float
    display1: str
    display2: str
    packet_id: int | None = None

    _STRUCT: ClassVar[struct.Struct] = struct.Struct(_OUTGAUGE_FMT)

    @classmethod
    def parse(cls, data: bytes) -> OutGaugePacket:
        if len(data) not in (OUTGAUGE_SIZE, OUTGAUGE_SIZE_WITH_ID):
            raise ValueError(f"unexpected OutGauge packet size: {len(data)}")
        unpacked = cls._STRUCT.unpack_from(data, 0)
        (
            t,
            car,
            flags,
            gear,
            plid,
            speed,
            rpm,
            turbo,
            eng_t,
            fuel,
            oilp,
            oilt,
            dash,
            show,
            thr,
            brk,
            clu,
            d1,
            d2,
        ) = unpacked
        pid = None
        if len(data) == OUTGAUGE_SIZE_WITH_ID:
            pid = struct.unpack_from("<i", data, OUTGAUGE_SIZE)[0]
        return cls(
            time_ms=t,
            car=decode_car_id(car),
            flags=flags,
            gear=gear,
            player_id=plid,
            speed_ms=speed,
            rpm=rpm,
            turbo_bar=turbo,
            eng_temp_c=eng_t,
            fuel=fuel,
            oil_pressure_bar=oilp,
            oil_temp_c=oilt,
            dash_lights=dash,
            show_lights=show,
            throttle=thr,
            brake=brk,
            clutch=clu,
            display1=d1.split(b"\x00", 1)[0].decode("latin-1", "replace"),
            display2=d2.split(b"\x00", 1)[0].decode("latin-1", "replace"),
            packet_id=pid,
        )


# ---------------------------------------------------------------------------
# InSim (minimal subset)
# ---------------------------------------------------------------------------

# InSim.txt: ``const int INSIM_VERSION = 10;`` (LFS 0.8B). Sent in IS_ISI;
# LFS answers in IS_VER with the version it will actually speak.
INSIM_VERSION = 10

ISP_NONE = 0
ISP_ISI = 1  # InSim init (client → host)
ISP_VER = 2  # version info
ISP_TINY = 3  # generic 4-byte request/response
ISP_SMALL = 4
ISP_STA = 5  # state info (race/replay/spr_x)
ISP_SFP = 7  # set a state flag
ISP_SCC = 8  # set car camera (in-game views only)
ISP_CPP = 9  # camera position: a car view or the free view (SHIFT+U)
ISP_MST = 13  # local message or command
ISP_RST = 17  # race start
ISP_NCN = 18  # new connection (host)
ISP_CNL = 19  # connection left
ISP_CPR = 20  # connection renamed (player name / number plate)
ISP_NPL = 21  # new player joining
ISP_PLP = 22  # player pits (telepit, slot kept)
ISP_PLL = 23  # player leaves (spectates, slot freed)
ISP_LAP = 24  # lap time
ISP_SPX = 25  # split time
ISP_PIT = 26  # pit stop start
ISP_PSF = 27  # pit stop finish
ISP_PLA = 28  # pit lane (enter/exit)
ISP_CCH = 29  # camera changed
ISP_PEN = 30  # penalty given / cleared
ISP_TOC = 31  # take over car (driver swap)
ISP_FLG = 32  # flag shown (yellow/blue)
ISP_PFL = 33  # player flags changed (TC/ABS/help toggles)
ISP_FIN = 34  # finished race (provisional)
ISP_RES = 35  # race result confirmed
ISP_NLP = 37  # node and lap info (compact, all players)
ISP_MCI = 38  # multi-car info (CompCar array)
ISP_RIP = 48  # replay information
ISP_CON = 50  # contact between cars
ISP_OBH = 51  # object hit
ISP_HLV = 52  # hot lap validity (off-track / wall etc.)
ISP_SLC = 62  # connection selected a car
ISP_CSC = 63  # car state changed (currently start or stop)
ISP_CIM = 64  # connection interface mode (which screen the driver is on)
ISP_MAL = 65  # mods allowed on host

# Tiny SubTypes: "the fourth byte of an IS_TINY packet is one of these".
TINY_NONE = 0  # keep-alive
TINY_VER = 1
TINY_CLOSE = 2  # instruction: close this InSim connection
TINY_PING = 3
TINY_REPLY = 4
TINY_VTC = 5  # info: a vote was cancelled
TINY_SCP = 6
TINY_SST = 7  # request: send IS_STA (state info)
TINY_GTM = 8
TINY_MPE = 9  # info: multiplayer ended (host ended or left)
TINY_ISM = 10
TINY_REN = 11  # info: race end (return to the pre-race screen)
TINY_CLR = 12  # info: all players cleared from the race
TINY_NCN = 13
TINY_NPL = 14  # request all current players (gets a flood of IS_NPL)
TINY_RES = 15
TINY_NLP = 16
TINY_MCI = 17
TINY_REO = 18
TINY_RST = 19  # request: send IS_RST (track, timing, race rules)
TINY_AXI = 20
TINY_AXC = 21
TINY_RIP = 22
TINY_NCI = 23  # request IS_NCI for all guests (admin host only)
TINY_ALC = 24
TINY_AXM = 25
TINY_SLC = 26  # request IS_SLC for all connections
TINY_MAL = 27  # request IS_MAL listing the allowed mods
TINY_PLH = 28
TINY_IPB = 29
TINY_LCL = 30

# Small SubTypes (4th byte of IS_SMALL packets)
SMALL_NONE = 0
SMALL_SSP = 1
SMALL_SSG = 2
SMALL_VTA = 3  # vote action (race end/restart/qualify)
SMALL_TMS = 4
SMALL_STP = 5
SMALL_RTP = 6
SMALL_NLI = 7
SMALL_ALC = 8
SMALL_LCS = 9
SMALL_LCL = 10
SMALL_AII = 11

# Vote actions (carried in SMALL_VTA UVal)
VOTE_NONE = 0
VOTE_END = 1
VOTE_RESTART = 2
VOTE_QUALIFY = 3

# Pit lane facts (IS_PLA.fact)
PITLANE_EXIT = 0
PITLANE_ENTER = 1
PITLANE_NO_PURPOSE = 2
PITLANE_DT = 3  # drive-through
PITLANE_SG = 4  # stop-go

# ISI flags (subset)
ISF_LOCAL = 0x0004
ISF_CON = 0x0040  # Send IS_CON (car-to-car contact)
ISF_OBH = 0x0080  # Send IS_OBH (object hit)
ISF_NLP = 0x0010  # Send IS_NLP packets
ISF_MCI = 0x0020  # Send IS_MCI packets
ISF_HLV = 0x0100  # Send IS_HLV packets
ISF_AXM_LOAD = 0x0200
ISF_AXM_EDIT = 0x0400
ISF_REQ_JOIN = 0x0800

# IS_NPL SetF flags
SETF_SYMM_WHEELS = 1
SETF_TC_ENABLE = 2
SETF_ABS_ENABLE = 4

# IS_STA Flags ("ISS state flags").
ISS_GAME = 1  # in game (or MPR)
ISS_REPLAY = 2  # in SPR
ISS_PAUSED = 4  # paused
ISS_SHIFTU = 8  # free view mode
ISS_DIALOG = 16  # in a dialog
ISS_SHIFTU_FOLLOW = 32  # FOLLOW view
ISS_SHIFTU_NO_OPT = 64  # free view buttons hidden
ISS_SHOW_2D = 128  # showing 2d display
ISS_FRONT_END = 256  # entry screen
ISS_MULTI = 512  # multiplayer mode
ISS_MPSPEEDUP = 1024  # multiplayer speedup option
ISS_WINDOWED = 2048  # LFS is running in a window
ISS_SOUND_MUTE = 4096  # sound is switched off
ISS_VIEW_OVERRIDE = 8192  # override user view
ISS_VISIBLE = 16384  # InSim buttons visible
ISS_TEXT_ENTRY = 32768  # in a text entry dialog

# View identifiers (IS_STA InGameCam, IS_CCH Camera). OutSim and OutGauge are
# only sent "while in VIEW_DRIVER or VIEW_CUSTOM".
VIEW_FOLLOW = 0  # arcade
VIEW_HELI = 1  # helicopter
VIEW_CAM = 2  # tv camera
VIEW_DRIVER = 3  # cockpit
VIEW_CUSTOM = 4  # custom
SPECTATOR_VIEWS = (VIEW_CAM, VIEW_DRIVER, VIEW_FOLLOW, VIEW_HELI)
# Views of this program on top of those of LFS: shots that follow a car with the
# free view of the game, placed again with every IS_MCI. LFS knows nothing of
# these numbers: they are never sent as an InGameCam.
SHOT_FRONT = 16  # ahead of the car, looking back at it and at whoever follows
SHOT_SIDE = 17  # beside the car
SHOT_LOW = 18  # behind the car, close to the ground
FOLLOW_SHOTS = (SHOT_FRONT, SHOT_SIDE, SHOT_LOW)
# And one that does not: cameras that stand beside the track and turn towards
# the car, each for its stretch of the lap.
SHOT_TRACK = 19
OWN_SHOTS = (*FOLLOW_SHOTS, SHOT_TRACK)
CAMERA_VIEWS = SPECTATOR_VIEWS + OWN_SHOTS
# What can be asked of those cameras: do without the one on air on this track,
# or use them all again.
TRACK_CAMERA_CHANGES = ("off", "all")
SPECTATOR_HUD_MODES = ("cycle", "tyres", "damage", "off")
REPLAY_SPEEDS = (1.0, 0.5, 0.25)  # multipliers offered for slow motion
VIEW_ANOTHER = 255  # viewing another car
# IS_SCC and IS_CPP: "Set InGameCam or ViewPLID to 255 to leave that option unchanged".
CAMERA_KEEP = 255

# IS_NPL PType bits: "bit 0: female / bit 1: AI / bit 2: remote".
PTYPE_FEMALE = 1
PTYPE_AI = 2
PTYPE_REMOTE = 4

# Fuel bytes (IS_NPL Fuel, IS_LAP / IS_SPX Fuel200, IS_PIT FuelAdd) hold this
# value when the host hides fuel: "/showfuel yes: ... / no: 255".
FUEL_UNKNOWN = 255

# IS_HLV HLVC reasons
HLVC_GROUND = 0
HLVC_WALL = 1
HLVC_SPEEDING = 4
HLVC_OUT_OF_BOUNDS = 5

_HLVC_NAMES = {
    HLVC_GROUND: "ground",
    HLVC_WALL: "wall",
    HLVC_SPEEDING: "speeding",
    HLVC_OUT_OF_BOUNDS: "out_of_bounds",
}


def hlvc_name(code: int) -> str:
    return _HLVC_NAMES.get(code, f"hlvc_{code}")


# OutGauge DashLights / ShowLights bits (DL_*).
#
# Source: the ``DL_x`` enum at the end of InSim.txt (the enum values are bit
# indices). ``DashLights`` lists the lights the dashboard has, ``ShowLights``
# the ones currently lit. ``DLF_ENGINE_SEVERE`` (0x1000_0000) lies outside
# the enum range and is set when the engine damage is severe.
DL_SHIFT = 0x00000001
DL_FULLBEAM = 0x00000002
DL_HANDBRAKE = 0x00000004
DL_PITSPEED = 0x00000008
DL_TC = 0x00000010
DL_SIGNAL_L = 0x00000020
DL_SIGNAL_R = 0x00000040
DL_SIGNAL_ANY = 0x00000080
DL_OILWARN = 0x00000100
DL_BATTERY = 0x00000200
DL_ABS = 0x00000400
DL_ENGINE = 0x00000800  # engine damage warning
DL_FOG_REAR = 0x00001000
DL_FOG_FRONT = 0x00002000
DL_DIPPED = 0x00004000
DL_FUELWARN = 0x00008000
DL_SIDELIGHTS = 0x00010000
DL_NEUTRAL = 0x00020000
DLF_ENGINE_SEVERE = 0x10000000  # set together with DL_ENGINE for severe damage

_DL_NAMES: tuple[tuple[int, str], ...] = (
    (DL_SHIFT, "shift"),
    (DL_FULLBEAM, "fullbeam"),
    (DL_HANDBRAKE, "handbrake"),
    (DL_PITSPEED, "pit_limiter"),
    (DL_TC, "tc"),
    (DL_SIGNAL_L, "signal_l"),
    (DL_SIGNAL_R, "signal_r"),
    (DL_SIGNAL_ANY, "signal_any"),
    (DL_OILWARN, "oil_warn"),
    (DL_BATTERY, "battery"),
    (DL_ABS, "abs"),
    (DL_ENGINE, "engine"),
    (DL_FOG_REAR, "fog_rear"),
    (DL_FOG_FRONT, "fog_front"),
    (DL_DIPPED, "dipped"),
    (DL_FUELWARN, "fuel_warn"),
    (DL_SIDELIGHTS, "sidelights"),
    (DL_NEUTRAL, "neutral"),
    (DLF_ENGINE_SEVERE, "engine_severe"),
)


def decode_dash_lights(bits: int) -> list[str]:
    """Return active OutGauge dash light names for ``bits`` (DL_*)."""
    return [name for mask, name in _DL_NAMES if bits & mask]


# IS_OBH OBHFlags bits.
OBH_LAYOUT_OBJECT = 0x01  # OBH_LAYOUT: an added (layout) object
OBH_CAN_MOVE = 0x02  # a movable object
OBH_WAS_MOVING = 0x04  # was moving before this hit
OBH_ON_SPOT = 0x08  # object in original position


# CCI_* bits of the ``Info`` byte in CompCar (IS_MCI) and CarContact (IS_CON).
# Bit 4 is unassigned.
CCI_BLUE = 0x01  # in the way of a driver who is a lap ahead
CCI_YELLOW = 0x02  # slow or stopped and in a dangerous place
CCI_OOB = 0x04  # outside the path (new in InSim 10)
CCI_RETIRED = 0x08  # retired from the race
CCI_LAG = 0x20  # lagging (missing or delayed position packets)
CCI_FIRST = 0x40  # first CompCar in this set of MCI packets
CCI_LAST = 0x80  # last CompCar in this set of MCI packets


# ---------------------------------------------------------------------------
# IS_PIT.Work bits (PSE_*) — what was done during the pit stop.
# ---------------------------------------------------------------------------
# InSim.txt gives the ``PSE_`` enum as *bit indices*, starting with
# ``PSE_NOTHING, // bit 0 (1)`` and ``PSE_STOP, // bit 1 (2)``:
#
#     PSE_NOTHING, PSE_STOP, PSE_FR_DAM, PSE_FR_WHL, PSE_LE_FR_DAM,
#     PSE_LE_FR_WHL, PSE_RI_FR_DAM, PSE_RI_FR_WHL, PSE_RE_DAM, PSE_RE_WHL,
#     PSE_LE_RE_DAM, PSE_LE_RE_WHL, PSE_RI_RE_DAM, PSE_RI_RE_WHL,
#     PSE_BODY_MINOR, PSE_BODY_MAJOR, PSE_SETUP, PSE_REFUEL, PSE_NUM
#
# so the mask of each entry is ``1 << index``.
PSE_NOTHING = 1 << 0
PSE_STOP = 1 << 1
PSE_FR_DAM = 1 << 2
PSE_FR_WHL = 1 << 3
PSE_LE_FR_DAM = 1 << 4
PSE_LE_FR_WHL = 1 << 5
PSE_RI_FR_DAM = 1 << 6
PSE_RI_FR_WHL = 1 << 7
PSE_RE_DAM = 1 << 8
PSE_RE_WHL = 1 << 9
PSE_LE_RE_DAM = 1 << 10
PSE_LE_RE_WHL = 1 << 11
PSE_RI_RE_DAM = 1 << 12
PSE_RI_RE_WHL = 1 << 13
PSE_BODY_MINOR = 1 << 14
PSE_BODY_MAJOR = 1 << 15
PSE_SETUP = 1 << 16
PSE_REFUEL = 1 << 17

# ``PSE_NOTHING`` is deliberately absent: it says that no work was done.
_PSE_NAMES: tuple[tuple[int, str], ...] = (
    (PSE_STOP, "stop"),
    (PSE_FR_DAM, "front_damage"),
    (PSE_FR_WHL, "front_wheels"),
    (PSE_LE_FR_DAM, "front_left_damage"),
    (PSE_LE_FR_WHL, "front_left_wheel"),
    (PSE_RI_FR_DAM, "front_right_damage"),
    (PSE_RI_FR_WHL, "front_right_wheel"),
    (PSE_RE_DAM, "rear_damage"),
    (PSE_RE_WHL, "rear_wheels"),
    (PSE_LE_RE_DAM, "rear_left_damage"),
    (PSE_LE_RE_WHL, "rear_left_wheel"),
    (PSE_RI_RE_DAM, "rear_right_damage"),
    (PSE_RI_RE_WHL, "rear_right_wheel"),
    (PSE_BODY_MINOR, "body_minor"),
    (PSE_BODY_MAJOR, "body_major"),
    (PSE_SETUP, "setup"),
    (PSE_REFUEL, "refuel"),
)


def decode_pit_work(bits: int) -> list[str]:
    """Return the names of the work done, for an ``IS_PIT.Work`` bitfield.

    ``PSE_NOTHING`` (bit 0) yields no name: an empty list means "no work".
    """
    return [name for mask, name in _PSE_NAMES if bits & mask]


_REPAIR_ZONES = (
    (PSE_FR_DAM, "front"),
    (PSE_RE_DAM, "rear"),
    (PSE_LE_FR_DAM, "fl"),
    (PSE_RI_FR_DAM, "fr"),
    (PSE_LE_RE_DAM, "rl"),
    (PSE_RI_RE_DAM, "rr"),
)


def pit_repair_zones(work: int) -> tuple[str, ...]:
    """Damage work only, shared by live warnings and completed stop reports."""
    zones = [name for bit, name in _REPAIR_ZONES if work & bit]
    if work & PSE_BODY_MAJOR:
        zones.append("body_major")
    elif work & PSE_BODY_MINOR:
        zones.append("body_minor")
    return tuple(zones)


# ---------------------------------------------------------------------------
# IS_RST.Flags / host options (HOSTF_*) — race rules in force.
# ---------------------------------------------------------------------------
# InSim.txt ("Race flags"):
#
#     HOSTF_CAN_VOTE 1        HOSTF_CAN_SELECT 2
#     HOSTF_MID_RACE 32       HOSTF_MUST_PIT 64       HOSTF_CAN_RESET 128
#     HOSTF_FCV 0x100         HOSTF_CRUISE 0x200      HOSTF_SHOW_FUEL 0x400
#     HOSTF_CAN_REFUEL 0x800  HOSTF_ALLOW_MODS 0x1000 HOSTF_UNAPPROVED 0x2000
#     HOSTF_TEAMARROWS 0x4000 HOSTF_NO_FLOOD 0x8000
HOSTF_CAN_VOTE = 0x0001
HOSTF_CAN_SELECT = 0x0002
HOSTF_MID_RACE = 0x0020  # mid-race join allowed
HOSTF_MUST_PIT = 0x0040
HOSTF_CAN_RESET = 0x0080
HOSTF_FCV = 0x0100  # forced cockpit view
HOSTF_CRUISE = 0x0200
HOSTF_SHOW_FUEL = 0x0400  # /showfuel: fuel values are sent instead of 255
HOSTF_CAN_REFUEL = 0x0800
HOSTF_ALLOW_MODS = 0x1000
HOSTF_UNAPPROVED = 0x2000
HOSTF_TEAMARROWS = 0x4000
HOSTF_NO_FLOOD = 0x8000

_HOSTF_NAMES: tuple[tuple[int, str], ...] = (
    (HOSTF_CAN_VOTE, "can_vote"),
    (HOSTF_CAN_SELECT, "can_select"),
    (HOSTF_MID_RACE, "mid_race_join"),
    (HOSTF_MUST_PIT, "must_pit"),
    (HOSTF_CAN_RESET, "can_reset"),
    (HOSTF_FCV, "force_cockpit_view"),
    (HOSTF_CRUISE, "cruise"),
    (HOSTF_SHOW_FUEL, "show_fuel"),
    (HOSTF_CAN_REFUEL, "can_refuel"),
    (HOSTF_ALLOW_MODS, "allow_mods"),
    (HOSTF_UNAPPROVED, "unapproved_mods"),
    (HOSTF_TEAMARROWS, "team_arrows"),
    (HOSTF_NO_FLOOD, "no_flood"),
)


def decode_host_flags(bits: int) -> list[str]:
    """Return active host-rule names for an ``IS_RST.flags`` bitfield."""
    return [name for mask, name in _HOSTF_NAMES if bits & mask]


# ---------------------------------------------------------------------------
# IS_RST.RaceLaps encoding (InSim.txt ``RaceLaps`` paragraph).
# ---------------------------------------------------------------------------
def race_laps_kind(race_laps: int) -> tuple[str, int | None]:
    """Decode the ``IS_STA.race_laps`` / ``IS_RST.race_laps`` byte.

    Returns one of:
      * ``("practice", None)``  — 0 means practice / no race scheduled.
      * ``("laps", n)``         — 1–99 = literal lap count.
      * ``("laps", n)``         — 100–190 = (rl-100)*10 + 100 laps.
      * ``("hours", h)``        — 191–238 = (rl-190) hours.
      * ``("no_timing", None)`` — 255 means timing disabled.
      * ``("unknown", None)``   — anything else.
    """
    if race_laps == 0:
        return ("practice", None)
    if 1 <= race_laps <= 99:
        return ("laps", race_laps)
    if 100 <= race_laps <= 190:
        return ("laps", (race_laps - 100) * 10 + 100)
    if 191 <= race_laps <= 238:
        return ("hours", race_laps - 190)
    if race_laps == 255:
        return ("no_timing", None)
    return ("unknown", None)


# ---------------------------------------------------------------------------
# IS_FLG / IS_PEN / IS_CIM enums.
# ---------------------------------------------------------------------------
# Flag values shown in IS_FLG.flag
FLG_BLUE = 1
FLG_YELLOW = 2

# IS_PEN penalty codes (NewPen / OldPen).
PENALTY_NONE = 0
PENALTY_DT = 1  # drive-through
PENALTY_DT_VALID = 2
PENALTY_SG = 3  # stop-go
PENALTY_SG_VALID = 4
PENALTY_30 = 5  # +30 s
PENALTY_45 = 6  # +45 s

_PENALTY_NAMES = {
    PENALTY_NONE: "none",
    PENALTY_DT: "drive_through",
    PENALTY_DT_VALID: "drive_through_valid",
    PENALTY_SG: "stop_go",
    PENALTY_SG_VALID: "stop_go_valid",
    PENALTY_30: "plus_30s",
    PENALTY_45: "plus_45s",
}


def penalty_name(code: int) -> str:
    return _PENALTY_NAMES.get(code, f"penalty_{code}")


# IS_PEN reason (PENR_*).
PENR_UNKNOWN = 0
PENR_ADMIN = 1
PENR_WRONG_WAY = 2
PENR_FALSE_START = 3
PENR_SPEEDING = 4
PENR_STOP_SHORT = 5
PENR_STOP_LATE = 6

_PENR_NAMES = {
    PENR_UNKNOWN: "unknown",
    PENR_ADMIN: "admin",
    PENR_WRONG_WAY: "wrong_way",
    PENR_FALSE_START: "false_start",
    PENR_SPEEDING: "pit_speeding",
    PENR_STOP_SHORT: "stop_short",
    PENR_STOP_LATE: "stop_late",
}


def penalty_reason_name(code: int) -> str:
    return _PENR_NAMES.get(code, f"reason_{code}")


# Player flags (PIF_*), as sent in IS_NPL, IS_PFL, IS_LAP, IS_PIT, IS_FIN
# and IS_RES. Names and values as in InSim.txt ("Player flags").
PIF_LEFTSIDE = 0x0001
PIF_RESERVED_2 = 0x0002
PIF_RESERVED_4 = 0x0004
PIF_AUTOGEARS = 0x0008
PIF_SHIFTER = 0x0010
PIF_FLEXIBLE_STEER = 0x0020  # new in InSim 10
PIF_HELP_B = 0x0040  # brake help
PIF_AXIS_CLUTCH = 0x0080
PIF_INPITS = 0x0100
PIF_AUTOCLUTCH = 0x0200
PIF_MOUSE = 0x0400
PIF_KB_NO_HELP = 0x0800
PIF_KB_STABILISED = 0x1000
PIF_CUSTOM_VIEW = 0x2000


# IS_CIM modes.
CIM_NORMAL = 0
CIM_OPTIONS = 1
CIM_HOST_OPTS = 2
CIM_GARAGE = 3
CIM_CAR_SELECT = 4
CIM_TRACK_SELECT = 5
CIM_SHIFTU = 6  # SHIFT+U mode (free-look / autocross editor)

_CIM_NAMES = {
    CIM_NORMAL: "normal",
    CIM_OPTIONS: "options",
    CIM_HOST_OPTS: "host_options",
    CIM_GARAGE: "garage",
    CIM_CAR_SELECT: "car_select",
    CIM_TRACK_SELECT: "track_select",
    CIM_SHIFTU: "shift_u",
}


def cim_mode_name(code: int) -> str:
    return _CIM_NAMES.get(code, f"cim_{code}")


# Read-only status screens within CIM_NORMAL. Submodes 3 and 4 are
# interactive settings screens and are never selected by the spectator.
NRM_NORMAL = 0
NRM_WHEEL_TEMPS = 1
NRM_WHEEL_DAMAGE = 2

# IS_CIM uses a different set of submodes when Mode == CIM_GARAGE.
GRG_INFO = 0
GRG_COLOURS = 1
GRG_BRAKE_TC = 2
GRG_SUSP = 3
GRG_STEER = 4
GRG_DRIVE = 5
GRG_TYRES = 6
GRG_AERO = 7
GRG_PASS = 8


# IS_CSC action.
CSC_STOP = 0
CSC_START = 1


# The wheel orders (wire: RL, RR, FL, FR; canonical: FL, FR, RL, RR) are
# defined in ``telemetry.constants`` and re-exported from here, where every
# per-wheel packet lives.


def _isi_text(value: str, field: str, *, truncate: bool) -> bytes:
    """Encode an IS_ISI ``char[16]`` field (LFS default code page, CP1252)."""
    try:
        raw = value.encode("cp1252")
    except UnicodeEncodeError:
        raise ValueError(
            f"IS_ISI {field} must be Latin-1 (code page 1252) text, got {value!r}"
        ) from None
    if len(raw) > 16:
        if not truncate:
            raise ValueError(f"IS_ISI {field} is limited to 16 bytes, got {len(raw)}")
        raw = raw[:16]
    return raw.ljust(16, b"\x00")


def build_isi_packet(
    *,
    udp_port: int = 0,
    flags: int = ISF_LOCAL,
    prefix: str = "",
    interval_ms: int = 0,
    admin_password: str = "",
    iname: str = "lfs-telemetry",
    insim_ver: int = INSIM_VERSION,
    req_i: int = 0,
) -> bytes:
    """Build an IS_ISI (InSim init) packet (44 bytes).

    InSim.txt::

        struct IS_ISI // InSim Init - packet to initialise the InSim system
        {
            byte    Size;       // 44
            byte    Type;       // ISP_ISI
            byte    ReqI;       // If non-zero LFS will send an IS_VER packet
            byte    Zero;       // 0

            word    UDPPort;    // Port for UDP replies from LFS (0 to 65535)
            word    Flags;      // Bit flags for options (see below)

            byte    InSimVer;   // The INSIM_VERSION used by your program
            byte    Prefix;     // Special host message prefix character
            word    Interval;   // Time in ms between NLP or MCI (0 = none)

            char    Admin[16];  // Admin password (if set in LFS)
            char    IName[16];  // A short name for your program
        };

    ``req_i`` must be non-zero for LFS to answer with IS_VER, which is the
    only way to learn the InSim version it will speak. ``prefix`` defaults to
    none: on a host, messages typed with the prefix character go to the InSim
    program in IS_MSO "and [are] not displayed on anyone's screen", so a
    prefix nobody reads would silently swallow chat commands.

    Raises ``ValueError`` when the admin password cannot be sent as it is
    (more than 16 bytes, or characters outside code page 1252): a truncated
    password is a wrong password. A long ``iname`` is merely cut.
    """
    if len(prefix) > 1 or (prefix and ord(prefix) > 0xFF):
        raise ValueError(f"IS_ISI Prefix is a single byte character, got {prefix!r}")
    # Since InSim 9 the Size byte holds the size divided by 4 (44 -> 11).
    return struct.pack(
        "<BBBBHHBBH16s16s",
        44 // 4,
        ISP_ISI,
        int(req_i) & 0xFF,
        0,
        udp_port,
        flags,
        int(insim_ver) & 0xFF,
        ord(prefix) if prefix else 0,
        interval_ms,
        _isi_text(admin_password, "Admin", truncate=False),
        _isi_text(iname, "IName", truncate=True),
    )


# ---------------------------------------------------------------------------
# InSim packet payload parsers
# ---------------------------------------------------------------------------
#
# Conventions (from InSim.txt, INSIM_VERSION 10):
#
# * Every InSim packet starts with: byte Size, byte Type, byte ReqI, byte X.
# * The 4th header byte (``X``) is **packet-specific** — for many event
#   packets it carries the PLID (player id); for handshake packets it is a
#   reserved zero. Each IS_xxx dataclass below is therefore parsed from the
#   **full packet bytes** (offset 0 = Size byte) and recovers that byte itself.
# * Since InSim 9 (LFS 0.7A) the ``Size`` byte holds the packet size
#   **divided by 4** ("New size byte for packets - now represents packet
#   size / 4"); earlier versions stored the size in bytes. The sizes quoted
#   in the docstrings below are real sizes in bytes.


def _require_size(data: bytes, expected: int, name: str) -> None:
    """Reject a packet whose length is not the InSim 10 size of ``name``.

    The parsers of packets whose layout changed in InSim 10 call this: an
    older LFS sends the same packet type with a shorter, differently laid
    out body, and unpacking that with the new layout yields plausible but
    wrong numbers instead of an error.
    """
    if len(data) != expected:
        raise ValueError(
            f"{name}: expected {expected} bytes (InSim {INSIM_VERSION}), got {len(data)}"
        )


def _cstr(raw: bytes) -> str:
    """Decode a plain field (track, version, skin file name): bytes up to the first NUL."""
    return raw.split(b"\x00", 1)[0].decode("latin-1", "replace")


# ---------------------------------------------------------------------------
# LFS text: code pages, escaped characters and colours
# ---------------------------------------------------------------------------
#
# Names and number plates are not plain Latin-1. LFS writes text as bytes of
# a Windows code page that the text itself selects with two-character codes
# starting with '^'; the same '^' introduces colours and a few characters
# that LFS cannot store directly. InSim.txt does not describe this; the
# tables below are the ones in the LFS manual, "LFS Programming", section
# "LFS strings and escape codes" (https://en.lfsmanual.net/wiki/LFS_Programming):
#
#     Code pages    ^L Latin-1 (CP1252)   ^G Greek (CP1253)
#                   ^C Cyrillic (CP1251)  ^J Japanese (CP932)
#                   ^E Central Europe (CP1250)   ^T Turkish (CP1254)
#                   ^B Baltic (CP1257)    ^H Traditional Chinese (CP950)
#                   ^S Simplified Chinese (CP936)   ^K Korean (CP949)
#
#     Characters    ^v |   ^a *   ^c :   ^d \   ^s /   ^q ?   ^t "
#                   ^l <   ^r >   ^h #   ^^ ^
#
#     Colours       ^0 black  ^1 red  ^2 light green  ^3 yellow  ^4 blue
#                   ^5 purple  ^6 light blue  ^7 white
#
#     Resets        ^8 original text colour and codepage
#                   ^9 original text colour
#                   ^: original text colour and Latin-1 codepage
#
# A string that selects nothing is Latin-1, which is therefore the "original"
# code page of the names LFS sends.
_LFS_DEFAULT_CODEC = "cp1252"
_LFS_CODEPAGES: dict[int, str] = {
    ord("L"): "cp1252",
    ord("G"): "cp1253",
    ord("C"): "cp1251",
    ord("J"): "cp932",
    ord("E"): "cp1250",
    ord("T"): "cp1254",
    ord("B"): "cp1257",
    ord("H"): "cp950",
    ord("S"): "cp936",
    ord("K"): "cp949",
}
_LFS_ESCAPES: dict[int, int] = {
    ord("v"): ord("|"),
    ord("a"): ord("*"),
    ord("c"): ord(":"),
    ord("d"): ord("\\"),
    ord("s"): ord("/"),
    ord("q"): ord("?"),
    ord("t"): ord('"'),
    ord("l"): ord("<"),
    ord("r"): ord(">"),
    ord("h"): ord("#"),
    ord("^"): ord("^"),
}
# First bytes of two-byte characters in the East Asian code pages. The byte
# after one belongs to the same character whatever its value, including 0x5E
# ('^'): in CP932 the katakana TA is 0x83 0x5E.
_LFS_LEAD_BYTES: dict[str, tuple[tuple[int, int], ...]] = {
    "cp932": ((0x81, 0x9F), (0xE0, 0xFC)),
    "cp936": ((0x81, 0xFE),),
    "cp949": ((0x81, 0xFE),),
    "cp950": ((0x81, 0xFE),),
}
_CARET = 0x5E
_DEFAULT_COLOUR = 8
_NameRuns = tuple[tuple[int, str], ...]


def _decode_run(run: bytes, codec: str) -> str:
    try:
        return run.decode(codec, "replace")
    except LookupError:  # codec missing from a stripped-down Python build
        return run.decode("latin-1")


def decode_lfs_text(raw: bytes) -> str:
    """Decode an LFS text field (player name, user name, number plate).

    The result is plain text ready to display: the bytes are read in the
    code page the text selects (``^L``, ``^G``, ``^C``, ``^E``, ``^T``,
    ``^B``, ``^J``, ``^S``, ``^K``, ``^H``; Latin-1 until one appears),
    escaped characters are restored (``^v`` is ``|``, ``^^`` is ``^`` ...)
    and colour codes are removed. ``^8`` also returns to the original code
    page and ``^:`` to Latin-1, as LFS does; ``^9`` resets the colour only.

    The field ends at the first NUL, or at its last byte when it has none
    (number plates: "NO ZERO AT END!"). A ``^`` that starts no known code is
    kept as it is, and bytes that are not valid in the current code page
    become U+FFFD, so the function never raises.
    """
    return _decode_lfs_field(raw, colours=False)[0]


def _player_name(raw: bytes) -> tuple[str, _NameRuns]:
    name, runs = _decode_lfs_field(raw, colours=True)
    if runs and "\ufffd" in name:
        # A broken multibyte character can straddle a colour boundary.
        # Preserve the original decoder's replacement and driver identity.
        return decode_lfs_text(raw), ()
    return name, runs


def _decode_lfs_field(raw: bytes, *, colours: bool) -> tuple[str, _NameRuns]:
    """Keep optional display colours alongside the same plain text, in one pass."""
    data = raw.split(b"\x00", 1)[0]
    if _CARET not in data and data.isascii():
        return data.decode("ascii"), ()
    out: list[tuple[int, str]] = []
    run = bytearray()
    codec = _LFS_DEFAULT_CODEC
    colour = _DEFAULT_COLOUR
    lead_ranges = _LFS_LEAD_BYTES.get(codec)

    def flush() -> None:
        if run:
            text = _decode_run(bytes(run), codec)
            run.clear()
            if out and out[-1][0] == colour:
                # Switching code pages can keep the same colour.
                text = out.pop()[1] + text
            out.append((colour, text))

    i, n = 0, len(data)
    while i < n:
        byte = data[i]
        if (
            lead_ranges is not None
            and i + 1 < n
            and any(low <= byte <= high for low, high in lead_ranges)
        ):
            run += data[i : i + 2]  # a two-byte character: never an escape
            i += 2
            continue
        if byte != _CARET or i + 1 >= n:
            run.append(byte)
            i += 1
            continue
        code = data[i + 1]
        new_codec = codec
        new_colour = colour
        if code in _LFS_ESCAPES:
            run.append(_LFS_ESCAPES[code])
        elif code in _LFS_CODEPAGES:
            new_codec = _LFS_CODEPAGES[code]
        elif 0x30 <= code <= 0x3A:  # ^0..^7 set a colour. ^8, ^9 and ^: reset it.
            if colours:
                new_colour = min(code - 0x30, _DEFAULT_COLOUR)
            if code in (0x38, 0x3A):  # ^8 and ^: also reset the code page
                new_codec = _LFS_DEFAULT_CODEC
        else:  # an ordinary '^'
            run.append(byte)
            i += 1
            continue
        i += 2
        if new_codec != codec or new_colour != colour:
            flush()
            codec = new_codec
            colour = new_colour
            lead_ranges = _LFS_LEAD_BYTES.get(codec)
    flush()
    plain = "".join(text for _, text in out)
    return plain, tuple(out) if any(code != _DEFAULT_COLOUR for code, _ in out) else ()


# ---------------------------------------------------------------------------
# Car-ID decoder shared by OutGauge.Car[4], IS_NPL.CName[4], IS_SLC.CName[4],
# IS_RES.CName[4] and the 32-bit SkinIDs in IS_MAL.
# ---------------------------------------------------------------------------
#
# LFS InSim spec (0.7F):
#   * The 4-byte ``CName`` / ``Car`` fields hold either:
#       - a stock-car short name (1-3 ASCII letters/digits + NUL pad), or
#       - a mod ``SkinID`` in "compressed format" (3 bytes ID + NUL pad,
#         little-endian, matching the unsigned 32-bit SkinIDs sent in
#         IS_MAL).
#   * The canonical text form for a mod ID is 6 lowercase hex chars
#     (the format used by Detect&Monitor's ``cars/mod_sizes.car`` and by
#     the URLs at ``lfs.net/files/vehmods/<6HEX>``).
#
# Decoding naively as ``raw.split(b"\x00",1)[0].decode("latin-1")`` (as the
# old ``_cstr`` did for these fields) yielded garbage like ``\xfe\xf1V`` for
# mods, which then propagated into capture filenames and broke
# :class:`CarSpecStore` lookups. ``decode_car_id`` handles both cases
# uniformly.
_STOCK_CARS: frozenset[str] = frozenset(
    {
        "UF1",
        "XFG",
        "XRG",
        "LX4",
        "LX6",
        "RB4",
        "FXO",
        "XRT",
        "RAC",
        "FZ5",
        "UFR",
        "XFR",
        "FXR",
        "XRR",
        "FZR",
        "MRT",
        "FBM",
        "FOX",
        "FO8",
        "BF1",
    }
)


def decode_car_id(raw: bytes) -> str:
    """Decode a 4-byte LFS car identifier.

    * Stock car (e.g. ``b"FBM\\x00"``) → ASCII short name in upper case.
    * Mod SkinID (e.g. ``b"\\xfe\\xf1\\x56\\x00"``) → 6-char lowercase hex
      string formed from the little-endian 32-bit value (→ ``"56f1fe"``).
    * Empty / malformed input → ``""``.
    """
    if not raw:
        return ""
    raw4 = raw[:4].ljust(4, b"\x00")
    head = raw4.rstrip(b"\x00")
    if head:
        try:
            ascii_name = head.decode("ascii")
        except UnicodeDecodeError:
            ascii_name = ""
        if ascii_name and ascii_name.upper() in _STOCK_CARS:
            return ascii_name.upper()
    u32 = int.from_bytes(raw4, "little")
    if u32 == 0:
        return ""
    return f"{u32:06x}"


@dataclass(slots=True)
class InSimVersion:
    """IS_VER — version info. Size = 20.

    LFS sends it in answer to an IS_ISI whose ``ReqI`` is non-zero, or to a
    ``TINY_VER``. ``insim_ver`` is the InSim version LFS will speak on this
    connection: the one requested in IS_ISI when LFS can still provide it,
    lower when LFS is older, higher when LFS has dropped that compatibility.
    """

    req_i: int
    version: str  # LFS version e.g. "0.8B"
    product: str  # "DEMO" / "S1" / "S2" / "S3"
    insim_ver: int

    @classmethod
    def parse(cls, data: bytes) -> InSimVersion:
        # offsets 0-3: Size, Type, ReqI, Zero
        # offset 4: char Version[8]
        # offset 12: char Product[6]
        # offset 18: byte InSimVer
        # offset 19: byte Spare
        reqi = data[2]
        ver, prod, insim_ver, _sp = struct.unpack_from("<8s6sBB", data, 4)
        return cls(req_i=reqi, version=_cstr(ver), product=_cstr(prod), insim_ver=insim_ver)


@dataclass(slots=True)
class InSimReplayInfo:
    """IS_RIP reply. Keep the replay identity local to the InSim connection."""

    position_ms: int | None
    paused: bool = False
    identity: bytes = field(default=b"", repr=False)
    length_ms: int = 0

    @classmethod
    def parse(cls, data: bytes) -> InSimReplayInfo:
        if len(data) != 80:
            raise ValueError("Invalid IS_RIP length")
        if data[3] not in (0, 1) or data[4] != 1 or data[5] > 1 or not data[16]:
            return cls(None)
        position, length = struct.unpack_from("<II", data, 8)
        return cls(position, bool(data[5]), data[16:].split(b"\0", 1)[0], length)


@dataclass(slots=True)
class InSimState:
    """IS_STA — overall race/replay state. Size = 28."""

    replay_speed: float  # 1.0 = normal
    flags: int  # ISS_* bits
    in_game_cam: int
    view_plid: int
    num_players: int
    num_connections: int
    num_finished: int
    race_in_progress: int  # 0=none, 1=race, 2=qualifying
    qual_minutes: int
    race_laps: int
    track: str  # 6 chars (e.g. "BL1", "AS5R")
    weather: int
    wind: int

    @classmethod
    def parse(cls, data: bytes) -> InSimState:
        # Payload at offset 4: float, word, 8 bytes, 6s, 2 bytes
        (rs, fl, cam, vplid, np_, nc, nf, rip, qm, rl, _sp2, _sp3, track, wx, wd) = (
            struct.unpack_from("<fHBBBBBBBB BB 6s BB", data, 4)
        )
        return cls(
            replay_speed=rs,
            flags=fl,
            in_game_cam=cam,
            view_plid=vplid,
            num_players=np_,
            num_connections=nc,
            num_finished=nf,
            race_in_progress=rip,
            qual_minutes=qm,
            race_laps=rl,
            track=_cstr(track),
            weather=wx,
            wind=wd,
        )


@dataclass(slots=True)
class InSimRaceStart:
    """IS_RST — race start info. Size = 28."""

    req_i: int
    race_laps: int
    qual_minutes: int
    num_players: int
    timing: int
    track: str
    weather: int
    wind: int
    flags: int  # HOSTF_* bits (race rules: must pit, can reset, ...)
    num_nodes: int
    finish_node: int
    split1_node: int
    split2_node: int
    split3_node: int

    @classmethod
    def parse(cls, data: bytes) -> InSimRaceStart:
        reqi = data[2]
        # Payload at offset 4 (total packet size = 28 bytes):
        # RaceLaps, QualMins, NumP, Timing,
        # Track[6], Weather, Wind,
        # Flags(word), NumNodes(word), Finish(word),
        # Split1(word), Split2(word), Split3(word).
        (rl, qm, np_, tm, track, wx, wd, fl, nn, fn, s1, s2, s3) = struct.unpack_from(
            "<BBBB6sBBHHHHHH", data, 4
        )
        return cls(
            req_i=reqi,
            race_laps=rl,
            qual_minutes=qm,
            num_players=np_,
            timing=tm,
            track=_cstr(track),
            weather=wx,
            wind=wd,
            flags=fl,
            num_nodes=nn,
            finish_node=fn,
            split1_node=s1,
            split2_node=s2,
            split3_node=s3,
        )


@dataclass(slots=True)
class InSimNewPlayer:
    """IS_NPL — new player joining race. Size = 76.

    "if PLID already exists, then leaving pits". ``req_i`` is non-zero when
    the packet answers a ``TINY_NPL`` request, i.e. it lists a player who is
    already in the race instead of announcing something that just happened.
    ``RWAdj`` / ``FWAdj`` are exposed as raw bytes; InSim.txt defines only
    their low 4 bits (tyre width reduction, rear / front).
    """

    player_id: int
    connection_id: int
    player_type: int  # PTYPE_* bits (female / AI / remote)
    flags: int  # PIF_* bits
    player_name: str  # plain text (see decode_lfs_text)
    plate: str  # plain text, up to 8 characters
    car_name: str  # short id e.g. "FOX", "FO8", "BF1"
    skin_name: str
    tyres: tuple[int, int, int, int]  # compounds in WHEEL_ORDER (RL, RR, FL, FR)
    handicap_mass_kg: int
    handicap_t_res: int  # H_TRes: intake restriction
    model: int
    passengers: int  # bitfield
    rear_wheel_adjust: int  # RWAdj (raw byte; low 4 bits = tyre width reduction)
    front_wheel_adjust: int  # FWAdj (raw byte; low 4 bits = tyre width reduction)
    set_flags: int  # SETF_*
    num_in_race: int  # NumP: "number in race - ZERO if this is a join request"
    config: int
    fuel_pct: int | None  # Fuel: 0..100, None when the host hides it (255)
    req_i: int = 0
    name_runs: _NameRuns = ()

    @classmethod
    def parse(cls, data: bytes) -> InSimNewPlayer:
        reqi = data[2]
        plid = data[3]
        # Payload at offset 4: UCID, PType, Flags(word),
        # PName[24], Plate[8], CName[4], SName[16],
        # Tyres[4], H_Mass, H_TRes, Model, Pass,
        # RWAdj, FWAdj, Sp[2], SetF, NumP, Config, Fuel.
        (
            ucid,
            ptype,
            flags,
            pname,
            plate,
            cname,
            sname,
            t1,
            t2,
            t3,
            t4,
            hm,
            htr,
            model,
            pass_,
            rwadj,
            fwadj,
            _s1,
            _s2,
            setf,
            nump,
            config,
            fuel,
        ) = struct.unpack_from("<BBH 24s 8s 4s 16s 4B 4B 4B 4B", data, 4)
        name, runs = _player_name(pname)
        return cls(
            player_id=plid,
            connection_id=ucid,
            player_type=ptype,
            flags=flags,
            player_name=name,
            name_runs=runs,
            plate=decode_lfs_text(plate),
            car_name=decode_car_id(cname),
            skin_name=_cstr(sname),
            tyres=(t1, t2, t3, t4),
            handicap_mass_kg=hm,
            handicap_t_res=htr,
            model=model,
            passengers=pass_,
            rear_wheel_adjust=rwadj,
            front_wheel_adjust=fwadj,
            set_flags=setf,
            num_in_race=nump,
            config=config,
            fuel_pct=None if fuel == FUEL_UNKNOWN else fuel,
            req_i=reqi,
        )


# Scale factor to convert IS_LAP / IS_SPX ``Fuel200`` ("double fuel percent",
# 0..200) into a percentage (0..100). Prefer the ``fuel_pct`` property of the
# packets, which also knows the "unknown" value 255.
FUEL_SCALE = 2.0


def _fuel200_to_pct(fuel200: int) -> float | None:
    return None if fuel200 == FUEL_UNKNOWN else fuel200 / FUEL_SCALE


@dataclass(slots=True)
class InSimLap:
    """IS_LAP — lap time. Size = 20."""

    player_id: int
    laps_done: int
    lap_time_ms: int
    elapsed_time_ms: int
    flags: int
    penalty: int
    num_stops: int
    fuel200: int  # Fuel200: "/showfuel yes: double fuel percent / no: 255"

    @property
    def fuel_pct(self) -> float | None:
        """Fuel left in percent, or ``None`` when the host hides it."""
        return _fuel200_to_pct(self.fuel200)

    @classmethod
    def parse(cls, data: bytes) -> InSimLap:
        plid = data[3]
        # Payload at offset 4: LTime u32, ETime u32, LapsDone u16, Flags u16,
        # Sp0, Penalty, NumStops, Fuel200 (4 bytes).
        (ltime, etime, lapsdone, flags, _sp0, pen, stops, fuel200) = struct.unpack_from(
            "<IIHH BBBB", data, 4
        )
        return cls(
            player_id=plid,
            laps_done=lapsdone,
            lap_time_ms=ltime,
            elapsed_time_ms=etime,
            flags=flags,
            penalty=pen,
            num_stops=stops,
            fuel200=fuel200,
        )


@dataclass(slots=True)
class InSimSplit:
    """IS_SPX — split time. Size = 16."""

    player_id: int
    split_time_ms: int
    elapsed_time_ms: int
    split: int  # 1, 2 or 3
    penalty: int
    num_stops: int
    fuel200: int  # Fuel200: "/showfuel yes: double fuel percent / no: 255"

    @property
    def fuel_pct(self) -> float | None:
        """Fuel left in percent, or ``None`` when the host hides it."""
        return _fuel200_to_pct(self.fuel200)

    @classmethod
    def parse(cls, data: bytes) -> InSimSplit:
        plid = data[3]
        (stime, etime, split, pen, stops, fuel200) = struct.unpack_from("<II BBBB", data, 4)
        return cls(
            player_id=plid,
            split_time_ms=stime,
            elapsed_time_ms=etime,
            split=split,
            penalty=pen,
            num_stops=stops,
            fuel200=fuel200,
        )


@dataclass(slots=True)
class InSimPit:
    """IS_PIT — pit-stop start. Size = 24."""

    player_id: int
    laps_done: int
    flags: int  # PIF_* bits
    fuel_add: int | None  # FuelAdd: percent added, None when the host hides it (255)
    penalty: int
    num_stops: int
    tyres: tuple[int, int, int, int]
    work: int  # PSE_* bitfield (what was changed)

    @classmethod
    def parse(cls, data: bytes) -> InSimPit:
        plid = data[3]
        # Payload: LapsDone(word), Flags(word), FuelAdd(byte), Penalty(byte),
        # NumStops(byte), Sp3(byte), Tyres[4], Work(uint), Spare(uint).
        (lapsdone, flags, fuel_add, pen, stops, _sp3, t1, t2, t3, t4, work, _spare) = (
            struct.unpack_from("<HH BBBB 4B II", data, 4)
        )
        return cls(
            player_id=plid,
            laps_done=lapsdone,
            flags=flags,
            fuel_add=None if fuel_add == FUEL_UNKNOWN else fuel_add,
            penalty=pen,
            num_stops=stops,
            tyres=(t1, t2, t3, t4),
            work=work,
        )


@dataclass(slots=True)
class InSimPitStopFinish:
    """IS_PSF — pit-stop finish. Size = 12."""

    player_id: int
    stop_time_ms: int

    @classmethod
    def parse(cls, data: bytes) -> InSimPitStopFinish:
        plid = data[3]
        # Payload: STime(u32), Spare(u32) = 8 bytes (12 - 4).
        (stime, _spare) = struct.unpack_from("<II", data, 4)
        return cls(player_id=plid, stop_time_ms=stime)


# CarContOBJ (8 bytes) — the car's own state in IS_OBH, IS_HLV, IS_CSC and
# IS_UCO. InSim.txt::
#
#     struct CarContOBJ // 8 bytes: car in a contact with an object
#     {
#         byte    Direction;  // car's motion if Speed > 0: 0 = world y direction, 128 = 180 deg
#         byte    Heading;    // direction of forward axis: 0 = world y direction, 128 = 180 deg
#         byte    Speed;      // m/s
#         byte    Zbyte;
#
#         short   X;          // position (1 metre = 16)
#         short   Y;          // position (1 metre = 16)
#     };
_CAR_CONT_OBJ = struct.Struct("<BBBB hh")
_BYTE_ANGLE_TO_RAD = math.tau / 256.0  # byte angles: 128 = 180 degrees

_IS_HLV_SIZE = 20
_IS_OBH_SIZE = 28
_IS_CON_SIZE = 44
_IS_CSC_SIZE = 20


@dataclass(slots=True)
class InSimHotLapValid:
    """IS_HLV — an incident that would violate HLVC. Size = 20 (InSim 10).

    InSim.txt::

        struct IS_HLV // Hot Lap Validity - off track / hit wall / speeding in pits / out of bounds
        {
            byte    Size;       // 20
            byte    Type;       // ISP_HLV
            byte    ReqI;       // 0
            byte    PLID;       // player's unique id

            byte    HLVC;       // 0: ground / 1: wall / 4: speeding / 5: out of bounds
            byte    Sp1;
            word    SpW;

            unsigned    Time;   // time stamp

            CarContOBJ  C;
        };

    Up to InSim 9 the packet was 16 bytes, with a looping ``word Time`` in
    hundredths of a second where ``SpW`` is now and ``C`` four bytes earlier.
    """

    player_id: int
    hlvc: int  # HLVC_GROUND / WALL / SPEEDING / OUT_OF_BOUNDS
    time_ms: int  # Time: unsigned milliseconds
    car_speed_ms: float  # C.Speed (m/s, whole numbers)
    car_direction_rad: float  # C.Direction (byte, 256 = 360°)
    car_heading_rad: float  # C.Heading (byte, 256 = 360°)
    car_x_m: float  # C.X / 16
    car_y_m: float  # C.Y / 16

    @classmethod
    def parse(cls, data: bytes) -> InSimHotLapValid:
        _require_size(data, _IS_HLV_SIZE, "IS_HLV")
        plid = data[3]
        # Offset 4: HLVC, Sp1, SpW(word); offset 8: Time(unsigned);
        # offset 12: CarContOBJ.
        (hlvc, _sp1, _spw, time_ms) = struct.unpack_from("<BBH I", data, 4)
        (direction, heading, speed, _zbyte, x_s, y_s) = _CAR_CONT_OBJ.unpack_from(data, 12)
        return cls(
            player_id=plid,
            hlvc=hlvc,
            time_ms=time_ms,
            car_speed_ms=float(speed),
            car_direction_rad=direction * _BYTE_ANGLE_TO_RAD,
            car_heading_rad=heading * _BYTE_ANGLE_TO_RAD,
            car_x_m=x_s / 16.0,
            car_y_m=y_s / 16.0,
        )


@dataclass(slots=True)
class CompCar:
    """One car entry inside an IS_MCI packet (28 B)."""

    node: int
    lap: int
    player_id: int
    position: int
    info: int  # CCI_* bits (BLUE=1, YELLOW=2, OOB=4, LAG=32)
    x_m: float
    y_m: float
    z_m: float
    speed_ms: float
    direction_rad: float
    heading_rad: float
    ang_vel_rads: float

    _STRUCT: ClassVar[struct.Struct] = struct.Struct("<HHBBBB iii HHHh")

    @classmethod
    def parse(cls, data: bytes, off: int) -> CompCar:
        (node, lap, plid, pos, info, _sp, x, y, z, speed, direction, heading, ang_vel) = (
            cls._STRUCT.unpack_from(data, off)
        )
        return cls(
            node=node,
            lap=lap,
            player_id=plid,
            position=pos,
            info=info,
            x_m=x / FIXED_POINT_SCALE,
            y_m=y / FIXED_POINT_SCALE,
            z_m=z / FIXED_POINT_SCALE,
            speed_ms=speed * 100.0 / 32768.0,
            direction_rad=direction * (math.tau / FIXED_POINT_SCALE),
            heading_rad=heading * (math.tau / FIXED_POINT_SCALE),
            ang_vel_rads=ang_vel * (math.tau / 16384.0),
        )


@dataclass(slots=True)
class InSimMCI:
    """IS_MCI — multi-car info. Variable size (4 + NumC * 28, at most 16 cars)."""

    cars: list[CompCar]

    @classmethod
    def parse(cls, data: bytes) -> InSimMCI:
        # InSim header (4 B): Size, Type, ReqI, NumC.
        # CompCar array (NumC × 28 B) starts immediately at offset 4.
        # Total packet size = 4 + NumC * 28.
        numc = data[3]
        cars = [CompCar.parse(data, 4 + i * 28) for i in range(numc)]
        return cls(cars=cars)


@dataclass(slots=True)
class NodeLap:
    """Per-player entry inside an IS_NLP packet (6 B)."""

    node: int
    lap: int
    player_id: int
    position: int

    @classmethod
    def parse(cls, data: bytes, off: int) -> NodeLap:
        node, lap, plid, pos = struct.unpack_from("<HHBB", data, off)
        return cls(node=node, lap=lap, player_id=plid, position=pos)


@dataclass(slots=True)
class InSimNodeLap:
    """IS_NLP — compact node/lap snapshot for every car. Variable size."""

    entries: list[NodeLap]

    @classmethod
    def parse(cls, data: bytes) -> InSimNodeLap:
        # Layout: Size, Type, ReqI, NumP, then NumP × NodeLap(6).
        nump = data[3]
        return cls(entries=[NodeLap.parse(data, 4 + i * 6) for i in range(nump)])


@dataclass(slots=True)
class InSimObjectHit:
    """IS_OBH — a car hit an object. Size = 28 (InSim 10).

    InSim.txt::

        struct IS_OBH // OBject Hit - car hit an autocross object or an unknown object
        {
            byte    Size;       // 28
            byte    Type;       // ISP_OBH
            byte    ReqI;       // 0
            byte    PLID;       // player's unique id

            word    SpClose;    // high 4 bits: reserved / low 12 bits: closing speed (10 = 1 m/s)
            word    SpW;

            unsigned    Time;   // time stamp (ms)

            CarContOBJ  C;

            short   X;          // as in ObjectInfo
            short   Y;          // as in ObjectInfo

            byte    Zbyte;      // if OBH_LAYOUT is set: Zbyte as in ObjectInfo
            byte    Sp1;
            byte    Index;      // AXO_x as in ObjectInfo or zero if it is an unknown object
            byte    OBHFlags;   // see below
        };

    Up to InSim 9 the packet was 24 bytes, with a looping ``word Time`` in
    hundredths of a second where ``SpW`` is now and everything after it four
    bytes earlier. ``ObjectInfo`` positions use 1 metre = 16 for X and Y
    and 1 metre = 4 for ``Zbyte`` (layout file format).
    """

    player_id: int
    closing_speed_ms: float  # SpClose low 12 bits / 10
    time_ms: int  # Time: unsigned milliseconds
    contact_direction_rad: float  # C.Direction (byte, 256 = 360°)
    contact_heading_rad: float  # C.Heading (byte, 256 = 360°)
    contact_speed_ms: int  # C.Speed (m/s)
    contact_x_m: float  # C.X / 16 (the car)
    contact_y_m: float  # C.Y / 16
    map_x_m: float  # X / 16 (the object; signed)
    map_y_m: float  # Y / 16
    map_z_m: float  # Zbyte / 4 (meaningful only with OBH_LAYOUT_OBJECT)
    object_index: int  # AXO_x, or 0 for an unknown object
    flags: int  # OBH_* bits

    @classmethod
    def parse(cls, data: bytes) -> InSimObjectHit:
        _require_size(data, _IS_OBH_SIZE, "IS_OBH")
        plid = data[3]
        # Offset 4: SpClose(word), SpW(word); offset 8: Time(unsigned);
        # offset 12: CarContOBJ; offset 20: X(short), Y(short), Zbyte, Sp1,
        # Index, OBHFlags.
        (sp_close, _spw, time_ms) = struct.unpack_from("<HH I", data, 4)
        (cdir, chead, cspeed, _czb, cx, cy) = _CAR_CONT_OBJ.unpack_from(data, 12)
        (mx, my, mz, _sp1, idx, flags) = struct.unpack_from("<hh BBBB", data, 20)
        return cls(
            player_id=plid,
            closing_speed_ms=(sp_close & 0x0FFF) / 10.0,
            time_ms=time_ms,
            contact_direction_rad=cdir * _BYTE_ANGLE_TO_RAD,
            contact_heading_rad=chead * _BYTE_ANGLE_TO_RAD,
            contact_speed_ms=cspeed,
            contact_x_m=cx / 16.0,
            contact_y_m=cy / 16.0,
            map_x_m=mx / 16.0,
            map_y_m=my / 16.0,
            map_z_m=mz / 4.0,
            object_index=idx,
            flags=flags,
        )


@dataclass(slots=True)
class InSimNewConnection:
    """IS_NCN — new connection on the host. Size = 56."""

    connection_id: int  # UCID (0 = host)
    user_name: str  # LFS account name
    player_name: str  # nickname, plain text (see decode_lfs_text)
    admin: int  # 1 if admin
    total: int  # total connections incl. host
    flags: int  # bit 2 = remote
    name_runs: _NameRuns = ()

    @classmethod
    def parse(cls, data: bytes) -> InSimNewConnection:
        ucid = data[3]
        # Payload at offset 4: UName[24], PName[24], Admin, Total, Flags, Sp3.
        uname, pname, admin, total, flags, _sp3 = struct.unpack_from("<24s24sBBBB", data, 4)
        name, runs = _player_name(pname)
        return cls(
            connection_id=ucid,
            user_name=decode_lfs_text(uname),
            player_name=name,
            name_runs=runs,
            admin=admin,
            total=total,
            flags=flags,
        )


@dataclass(slots=True)
class InSimConnectionLeft:
    """IS_CNL — a connection left the host. Size = 8."""

    connection_id: int
    reason: int  # LEAVR_* (timeout, kicked, banned, ...)
    total: int  # remaining connections incl. host

    @classmethod
    def parse(cls, data: bytes) -> InSimConnectionLeft:
        ucid = data[3]
        reason, total, _sp2, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(connection_id=ucid, reason=reason, total=total)


@dataclass(slots=True)
class InSimConnPlayerRename:
    """IS_CPR — a connection changed its player name or number plate. Size = 36.

    InSim.txt::

        struct IS_CPR // Conn Player Rename
        {
            byte    Size;       // 36
            byte    Type;       // ISP_CPR
            byte    ReqI;       // 0
            byte    UCID;       // unique id of the connection

            char    PName[24];  // new name
            char    Plate[8];   // number plate - NO ZERO AT END!
        };
    """

    connection_id: int  # UCID
    player_name: str  # plain text (see decode_lfs_text)
    plate: str  # plain text, up to 8 characters
    name_runs: _NameRuns = ()

    @classmethod
    def parse(cls, data: bytes) -> InSimConnPlayerRename:
        ucid = data[3]
        pname, plate = struct.unpack_from("<24s8s", data, 4)
        name, runs = _player_name(pname)
        return cls(
            connection_id=ucid,
            player_name=name,
            name_runs=runs,
            plate=decode_lfs_text(plate),
        )


@dataclass(slots=True)
class InSimSelectedCar:
    """IS_SLC — a connection selected a car (empty if no car). Size = 8.

    ``car_name`` is decoded with :func:`decode_car_id` so mods come through
    as 6-char lowercase hex instead of garbled latin-1 bytes.
    """

    connection_id: int  # UCID (0 = host)
    car_name: str  # stock short-name or 6-hex mod ID (empty if none)

    @classmethod
    def parse(cls, data: bytes) -> InSimSelectedCar:
        ucid = data[3]
        cname = data[4:8]
        return cls(connection_id=ucid, car_name=decode_car_id(cname))


@dataclass(slots=True)
class InSimPitLane:
    """IS_PLA — pit-lane enter / exit notification. Size = 8."""

    player_id: int
    fact: int  # PITLANE_EXIT / ENTER / NO_PURPOSE / DT / SG

    @classmethod
    def parse(cls, data: bytes) -> InSimPitLane:
        plid = data[3]
        fact, _sp1, _sp2, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(player_id=plid, fact=fact)


@dataclass(slots=True)
class InSimModsAllowed:
    """IS_MAL — list of mods allowed on the host. Variable size.

    Per InSim.txt, ``SkinID`` is a 32-bit unsigned in "compressed format" —
    we surface it as the canonical 6-char lowercase hex string so it can
    be compared directly to the mod IDs we get from IS_SLC / IS_NPL / OutGauge.

    ``num_mods == 0`` means "all mods allowed" (the cleared / unrestricted
    state).
    """

    connection_id: int  # UCID of the connection that updated the list
    flags: int
    mod_ids: tuple[str, ...]  # 6-hex lowercase, one per mod

    @classmethod
    def parse(cls, data: bytes) -> InSimModsAllowed:
        # InSim header: Size, Type, ReqI, NumM. Then UCID, Flags, Sp2, Sp3.
        # Total packet size = 8 + NumM * 4.
        num_mods = data[3]
        ucid, flags, _sp2, _sp3 = struct.unpack_from("<BBBB", data, 4)
        # Clamp to the bytes actually present so a truncated or malformed
        # packet can't synthesise bogus IDs from short/empty slices.
        available = max(0, (len(data) - 8) // 4)
        num_mods = min(num_mods, available)
        ids: list[str] = []
        for i in range(num_mods):
            (u32,) = struct.unpack_from("<I", data, 8 + i * 4)
            ids.append(f"{u32:06x}")
        return cls(connection_id=ucid, flags=flags, mod_ids=tuple(ids))


@dataclass(slots=True)
class InSimSmall:
    """Generic IS_SMALL packet (8 B): SubT + UVal."""

    sub_t: int
    u_val: int

    @classmethod
    def parse(cls, data: bytes) -> InSimSmall:
        sub_t = data[3]
        (u_val,) = struct.unpack_from("<I", data, 4)
        # Specialise on subtype where we have a richer model.
        if sub_t == SMALL_VTA:
            return InSimVoteAction(sub_t=sub_t, u_val=u_val, action=u_val)
        return cls(sub_t=sub_t, u_val=u_val)


@dataclass(slots=True)
class InSimVoteAction(InSimSmall):
    """SMALL_VTA — vote action carried inside IS_SMALL (race end/restart/qualify)."""

    action: int = 0  # VOTE_END / VOTE_RESTART / VOTE_QUALIFY


def build_replay_packet(position_ms: int, paused: bool, req_i: int) -> bytes:
    """Seek in the open MPR. An empty RName cannot load another replay."""
    if (
        type(position_ms) is not int
        or not 0 <= position_ms <= 0xFFFFFFFF
        or type(paused) is not bool
        or type(req_i) is not int
        or not 1 <= req_i <= 255
    ):
        raise ValueError("Invalid replay control")
    # No loop, skin download or full physics search. TTime is reply-only.
    return struct.pack("<8BI68x", 20, ISP_RIP, req_i, 0, 1, int(paused), 0, 0, position_ms)


def build_replay_skins_packet(replay: InSimReplayInfo, req_i: int) -> bytes:
    """Reload the paused MPR by its InSim identifier, with RIPOPT_SKINS."""
    name = replay.identity
    if (
        replay.position_ms is None
        or not replay.paused
        or not 0 < len(name) < 64
        or any(c in name for c in (b"/", b"\\", b":", b"\0"))
        or name in (b".", b"..")
    ):
        raise ValueError("Invalid paused replay")
    return struct.pack("<8BII64s", 20, ISP_RIP, req_i, 0, 1, 1, 2, 0, replay.position_ms, 0, name)


def build_scc_packet(plid: int, view: int = CAMERA_KEEP) -> bytes:
    """Select a car in a standard LFS camera, or in the current view."""
    # Neither a missing driver (0) nor the leave-unchanged sentinel
    # identifies the driver the spectator picked.
    if type(plid) is not int or not 1 <= plid < CAMERA_KEEP:
        raise ValueError("A camera needs a player ID from 1 to 254")
    if type(view) is not int or (view not in SPECTATOR_VIEWS and view != CAMERA_KEEP):
        raise ValueError("Unknown in-game camera")
    return struct.pack("<8B", 8 // 4, ISP_SCC, 0, 0, plid, view, 0, 0)


def build_cpp_packet(
    x_m: float,
    y_m: float,
    z_m: float,
    heading_deg: float,
    pitch_deg: float,
    fov_deg: float,
    time_ms: int,
    *,
    free: bool,
    plid: int = CAMERA_KEEP,
    view: int = CAMERA_KEEP,
) -> bytes:
    """Build an IS_CPP packet (32 B): where the camera goes and how long it takes.

    With ``free`` it is the free view of LFS at an absolute place: "H: heading - 0
    points along Y axis", anticlockwise, and a positive pitch looks down. Without
    it the packet goes back to a car, or to the one it had with ``CAMERA_KEEP``,
    and the place is not used. "A zero Time means instant
    positioning"; any other makes LFS move there smoothly, which is what lets a
    place sent again and again hold a shot.
    """
    if type(plid) is not int or not 1 <= plid <= CAMERA_KEEP:
        raise ValueError("A camera needs a player ID from 1 to 254, or 255 to keep it")
    if type(view) is not int or (view not in SPECTATOR_VIEWS and view != CAMERA_KEEP):
        raise ValueError("Unknown in-game camera")
    if not 0 <= time_ms <= 65535:
        raise ValueError("The camera time must fit in a word of milliseconds")
    turn = int(FIXED_POINT_SCALE)
    return struct.pack(
        "<4B3i3H2BfHH",
        32 // 4,
        ISP_CPP,
        0,
        0,
        round(x_m * turn),
        round(y_m * turn),
        round(z_m * turn),
        round(heading_deg / 360.0 * 65536) % 65536,
        round(pitch_deg / 360.0 * 65536) % 65536,
        0,
        plid,
        view,
        float(fov_deg),
        int(time_ms),
        ISS_SHIFTU if free else 0,
    )


def build_tiny_packet(sub_t: int, req_i: int = 0) -> bytes:
    """Build an IS_TINY packet (4 B). Used for keepalive (TINY_NONE) and queries.

    Since InSim 9 the Size byte holds the size divided by 4 (4 -> 1).
    """
    return struct.pack("<BBBB", 1, ISP_TINY, req_i, sub_t)


@dataclass(slots=True)
class InSimTiny:
    """IS_TINY — general purpose 4 byte packet, as received. Size = 4.

    InSim.txt::

        struct IS_TINY // General purpose 4 byte packet
        {
            byte    Size;       // 4
            byte    Type;       // ISP_TINY
            byte    ReqI;       // 0 unless it is an info request or a reply to an info request
            byte    SubT;       // subtype, from TINY_ enumeration (e.g. TINY_RACE_END)
        };

    LFS sends it as a plain notification: ``TINY_NONE`` (keep-alive, every
    30 seconds), ``TINY_REPLY``, ``TINY_VTC`` (vote cancelled), ``TINY_MPE``
    (multiplayer ended), ``TINY_REN`` (race ended), ``TINY_CLR`` (all
    players cleared from the race) and ``TINY_AXC`` (autocross cleared).
    """

    req_i: int
    sub_t: int  # TINY_*

    @classmethod
    def parse(cls, data: bytes) -> InSimTiny:
        return cls(req_i=data[2], sub_t=data[3])


# ---------------------------------------------------------------------------
# Race-event packets (CON, FIN, RES, TOC, PEN, FLG, PFL, PLP, PLL, CCH, CIM,
# CSC). Each parser quotes or names the InSim.txt struct it follows.
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class CarContact:
    """One side of an IS_CON car-to-car contact (16 B).

    InSim.txt::

        struct CarContact // 16 bytes: one car in a contact - two of these in the IS_CON (below)
        {
            byte    PLID;
            byte    Info;       // like Info byte in CompCar
            byte    Sp2;        // spare
            char    Steer;      // front wheel steer in degrees (right positive)

            byte    ThrBrk;     // high 4 bits: throttle    / low 4 bits: brake (0 to 15)
            byte    CluHan;     // high 4 bits: clutch      / low 4 bits: handbrake (0 to 15)
            byte    GearSp;     // high 4 bits: gear (15=R) / low 4 bits: spare
            byte    Speed;      // m/s

            byte    Direction;  // car's motion if Speed > 0: 0 = world y direction, 128 = 180 deg
            byte    Heading;    // direction of forward axis: 0 = world y direction, 128 = 180 deg
            char    AccelF;     // m/s^2 longitudinal acceleration (forward positive)
            char    AccelR;     // m/s^2 lateral acceleration (right positive)

            short   X;          // position (1 metre = 16)
            short   Y;          // position (1 metre = 16)
        };
    """

    player_id: int
    info: int  # CCI_* bits
    steer: int  # Steer: signed degrees, right positive
    throttle: int  # high nibble of ThrBrk (0..15)
    brake: int  # low nibble of ThrBrk (0..15)
    clutch: int  # high nibble of CluHan
    handbrake: int  # low nibble of CluHan
    gear: int  # high nibble of GearSp (15 = reverse)
    speed_ms: int  # byte (m/s)
    direction_rad: float  # byte (256 = 360°)
    heading_rad: float  # byte (256 = 360°)
    accel_forward: int  # signed byte, m/s²
    accel_right: int  # signed byte, m/s²
    x_m: float  # short / 16
    y_m: float  # short / 16

    _STRUCT: ClassVar[struct.Struct] = struct.Struct("<BBBb BBB BBB bb hh")
    # PLID(B), Info(B), Sp2(B), Steer(b), ThrBrk(B), CluHan(B), GearSp(B),
    # Speed(B), Direction(B), Heading(B), AccelF(b), AccelR(b), X(h), Y(h)
    # -> 12 single-byte fields + 2 shorts = 16 bytes.

    @classmethod
    def parse(cls, data: bytes, off: int) -> CarContact:
        (
            plid,
            info,
            _sp2,
            steer,
            thrbrk,
            cluhan,
            gearsp,
            speed,
            direction,
            heading,
            accel_f,
            accel_r,
            x_s,
            y_s,
        ) = cls._STRUCT.unpack_from(data, off)
        return cls(
            player_id=plid,
            info=info,
            steer=steer,
            throttle=(thrbrk >> 4) & 0x0F,
            brake=thrbrk & 0x0F,
            clutch=(cluhan >> 4) & 0x0F,
            handbrake=cluhan & 0x0F,
            gear=(gearsp >> 4) & 0x0F,
            speed_ms=speed,
            direction_rad=direction * _BYTE_ANGLE_TO_RAD,
            heading_rad=heading * _BYTE_ANGLE_TO_RAD,
            accel_forward=accel_f,
            accel_right=accel_r,
            x_m=x_s / 16.0,
            y_m=y_s / 16.0,
        )


@dataclass(slots=True)
class InSimCarContact:
    """IS_CON — contact between two cars. Size = 44 (InSim 10).

    InSim.txt::

        struct IS_CON // CONtact - between two cars (A and B are sorted by PLID)
        {
            byte    Size;       // 44
            byte    Type;       // ISP_CON
            byte    ReqI;       // 0
            byte    Zero;

            word    SpClose;    // high 4 bits: reserved / low 12 bits: closing speed (10 = 1 m/s)
            word    SpW;

            unsigned    Time;   // time stamp

            CarContact  A;
            CarContact  B;
        };

    Up to InSim 9 the packet was 40 bytes, with a looping ``word Time`` in
    hundredths of a second where ``SpW`` is now, ``A`` at offset 8 and ``B``
    at offset 24.
    """

    closing_speed_ms: float  # SpClose low 12 bits / 10
    time_ms: int  # Time: unsigned milliseconds
    a: CarContact
    b: CarContact

    @classmethod
    def parse(cls, data: bytes) -> InSimCarContact:
        _require_size(data, _IS_CON_SIZE, "IS_CON")
        # Offset 4: SpClose(word), SpW(word); offset 8: Time(unsigned);
        # offset 12: CarContact A; offset 28: CarContact B.
        (sp_close, _spw, time_ms) = struct.unpack_from("<HH I", data, 4)
        return cls(
            closing_speed_ms=(sp_close & 0x0FFF) / 10.0,
            time_ms=time_ms,
            a=CarContact.parse(data, 12),
            b=CarContact.parse(data, 28),
        )


@dataclass(slots=True)
class InSimFinish:
    """IS_FIN — provisional race finish for one player. Size = 20."""

    player_id: int
    total_time_ms: int  # 0 if forfeit
    best_lap_ms: int
    num_stops: int
    confirm: int  # CONF_* bits (mentioned, penalty, disq, ...)
    laps_done: int
    flags: int  # PIF_* at time of finish

    @classmethod
    def parse(cls, data: bytes) -> InSimFinish:
        plid = data[3]
        (ttime, btime, _sp_a, num_stops, confirm, _sp_b, laps_done, flags) = struct.unpack_from(
            "<II BBBB HH", data, 4
        )
        return cls(
            player_id=plid,
            total_time_ms=ttime,
            best_lap_ms=btime,
            num_stops=num_stops,
            confirm=confirm,
            laps_done=laps_done,
            flags=flags,
        )


@dataclass(slots=True)
class InSimResult:
    """IS_RES — confirmed race result for one player. Size = 84."""

    player_id: int
    user_name: str
    player_name: str
    plate: str
    car_name: str
    total_time_ms: int
    best_lap_ms: int
    num_stops: int
    confirm: int
    laps_done: int
    flags: int
    result_num: int  # finishing position (0 = first)
    num_results: int  # total results in this race
    penalty_seconds: int

    @classmethod
    def parse(cls, data: bytes) -> InSimResult:
        plid = data[3]
        (
            uname,
            pname,
            plate,
            cname,
            ttime,
            btime,
            _sp_a,
            num_stops,
            confirm,
            _sp_b,
            laps_done,
            flags,
            result_num,
            num_results,
            pseconds,
        ) = struct.unpack_from("<24s24s8s4s II BBBB HH BBH", data, 4)
        return cls(
            player_id=plid,
            user_name=decode_lfs_text(uname),
            player_name=decode_lfs_text(pname),
            plate=decode_lfs_text(plate),
            car_name=decode_car_id(cname),
            total_time_ms=ttime,
            best_lap_ms=btime,
            num_stops=num_stops,
            confirm=confirm,
            laps_done=laps_done,
            flags=flags,
            result_num=result_num,
            num_results=num_results,
            penalty_seconds=pseconds,
        )


@dataclass(slots=True)
class InSimTakeOverCar:
    """IS_TOC — driver swap (Take Over Car). Size = 8."""

    player_id: int
    old_connection_id: int
    new_connection_id: int

    @classmethod
    def parse(cls, data: bytes) -> InSimTakeOverCar:
        plid = data[3]
        old_ucid, new_ucid, _sp2, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(player_id=plid, old_connection_id=old_ucid, new_connection_id=new_ucid)


@dataclass(slots=True)
class InSimPenalty:
    """IS_PEN — penalty given to or cleared from a player. Size = 8."""

    player_id: int
    old_penalty: int  # PENALTY_*
    new_penalty: int
    reason: int  # PENR_*

    @classmethod
    def parse(cls, data: bytes) -> InSimPenalty:
        plid = data[3]
        old_pen, new_pen, reason, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(player_id=plid, old_penalty=old_pen, new_penalty=new_pen, reason=reason)


@dataclass(slots=True)
class InSimFlag:
    """IS_FLG — flag shown (yellow/blue). Size = 8."""

    player_id: int
    off_on: int  # 0 = off, 1 = on
    flag: int  # FLG_BLUE / FLG_YELLOW
    car_behind: int  # CarBehind: unique id of the obstructed player

    @classmethod
    def parse(cls, data: bytes) -> InSimFlag:
        plid = data[3]
        off_on, flag, car_behind, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(player_id=plid, off_on=off_on, flag=flag, car_behind=car_behind)


@dataclass(slots=True)
class InSimPlayerFlags:
    """IS_PFL — player flags changed mid-stint. Size = 8."""

    player_id: int
    flags: int  # PIF_* bits

    @classmethod
    def parse(cls, data: bytes) -> InSimPlayerFlags:
        plid = data[3]
        (flags, _sp) = struct.unpack_from("<HH", data, 4)
        return cls(player_id=plid, flags=flags)


@dataclass(slots=True)
class InSimPlayerTelepit:
    """IS_PLP — player has teleported to pits (slot kept). Size = 4."""

    player_id: int

    @classmethod
    def parse(cls, data: bytes) -> InSimPlayerTelepit:
        return cls(player_id=data[3])


@dataclass(slots=True)
class InSimPlayerLeaves:
    """IS_PLL — player leaves race (spectates, slot freed). Size = 4."""

    player_id: int

    @classmethod
    def parse(cls, data: bytes) -> InSimPlayerLeaves:
        return cls(player_id=data[3])


@dataclass(slots=True)
class InSimCameraChange:
    """IS_CCH — camera changed for a player. Size = 8."""

    player_id: int
    camera: int  # VIEW_* identifier (0 follow, 1 heli, 2 TV, 3 driver, 4 custom)

    @classmethod
    def parse(cls, data: bytes) -> InSimCameraChange:
        plid = data[3]
        camera, _sp1, _sp2, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(player_id=plid, camera=camera)


@dataclass(slots=True)
class InSimInterfaceMode:
    """IS_CIM — connection interface mode (screen the user is on). Size = 8."""

    connection_id: int  # UCID
    mode: int  # CIM_*
    sub_mode: int  # NRM_* / GRG_* / FVM_* depending on mode
    sel_type: int  # selected object type (AXO_x / MARSH_x), 0 if none

    @classmethod
    def parse(cls, data: bytes) -> InSimInterfaceMode:
        ucid = data[3]
        mode, sub_mode, sel_type, _sp3 = struct.unpack_from("<BBBB", data, 4)
        return cls(connection_id=ucid, mode=mode, sub_mode=sub_mode, sel_type=sel_type)


@dataclass(slots=True)
class InSimCarStateChanged:
    """IS_CSC — a car's state changed (currently: stop or start). Size = 20.

    InSim.txt::

        struct IS_CSC // Car State Changed - reports a change in a car's state (currently start or stop)
        {
            byte    Size;       // 20
            byte    Type;       // ISP_CSC
            byte    ReqI;       // 0
            byte    PLID;       // player's unique id

            byte    Sp0;
            byte    CSCAction;
            byte    Sp2;
            byte    Sp3;

            unsigned    Time;   // ms since start (as in SMALL_RTP)

            CarContOBJ  C;
        };

    ``Time`` is in milliseconds since InSim 10 (hundredths of a second
    before). The trailing ``CarContOBJ`` (where the car was) is not decoded.
    """

    player_id: int
    action: int  # CSC_STOP / CSC_START
    time_ms: int  # Time: unsigned milliseconds since the session started

    @classmethod
    def parse(cls, data: bytes) -> InSimCarStateChanged:
        _require_size(data, _IS_CSC_SIZE, "IS_CSC")
        plid = data[3]
        # Offset 4: Sp0, CSCAction, Sp2, Sp3; offset 8: Time(unsigned).
        _sp0, action, _sp2, _sp3, time_ms = struct.unpack_from("<BBBB I", data, 4)
        return cls(player_id=plid, action=action, time_ms=time_ms)
