"""Byte-level tests of the LFS wire protocol against ``docs/InSim.txt``.

Every packet is laid out field by field from the C struct in the LFS
documentation (INSIM_VERSION 10) with :mod:`tests._wire`; no fixture reuses a
format string of the parser it checks. Field values are all different, and
spare fields are filled with noise, so a parser that reads a neighbouring
field gets a visibly wrong number.
"""

from __future__ import annotations

import math

import pytest

from lfs_telemetry.telemetry.protocol import packets
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_BLUE,
    CCI_LAG,
    CCI_YELLOW,
    CSC_START,
    CSC_STOP,
    HLVC_SPEEDING,
    OBH_LAYOUT_OBJECT,
    OBH_WAS_MOVING,
    InSimCarContact,
    InSimCarStateChanged,
    InSimHotLapValid,
    InSimObjectHit,
    decode_host_flags,
    decode_pit_work,
)
from tests._wire import (
    ISP,
    SMALL,
    TINY,
    cstruct,
    enum_masks,
    enum_values,
    insim_packet,
    read_cstruct,
)

# Packet identifiers come from the ISP_ enum of InSim.txt as written out in
# tests/_wire.py, so the fixtures do not depend on the constants under test.
ISP_CON = ISP["ISP_CON"]
ISP_OBH = ISP["ISP_OBH"]
ISP_HLV = ISP["ISP_HLV"]
ISP_CSC = ISP["ISP_CSC"]

BYTE_ANGLE = math.tau / 256.0  # "0 = world y direction, 128 = 180 deg"
WORD_ANGLE = math.tau / 65536.0  # "0 = world y direction, 32768 = 180 deg"
SPARE = 0xEE  # noise for spare bytes: a parser must never read them


def car_cont_obj(*, direction: int, heading: int, speed: int, zbyte: int, x: int, y: int) -> bytes:
    """``struct CarContOBJ // 8 bytes: car in a contact with an object``."""
    raw = cstruct(
        ("byte", "Direction", direction),
        ("byte", "Heading", heading),
        ("byte", "Speed", speed),
        ("byte", "Zbyte", zbyte),
        ("short", "X", x),
        ("short", "Y", y),
    )
    assert len(raw) == 8
    return raw


def car_contact(
    *,
    plid: int,
    info: int,
    steer: int,
    thr_brk: int,
    clu_han: int,
    gear_sp: int,
    speed: int,
    direction: int,
    heading: int,
    accel_f: int,
    accel_r: int,
    x: int,
    y: int,
) -> bytes:
    """``struct CarContact // 16 bytes: one car in a contact``."""
    raw = cstruct(
        ("byte", "PLID", plid),
        ("byte", "Info", info),
        ("byte", "Sp2", 0xEE),
        ("char", "Steer", steer),
        ("byte", "ThrBrk", thr_brk),
        ("byte", "CluHan", clu_han),
        ("byte", "GearSp", gear_sp),
        ("byte", "Speed", speed),
        ("byte", "Direction", direction),
        ("byte", "Heading", heading),
        ("char", "AccelF", accel_f),
        ("char", "AccelR", accel_r),
        ("short", "X", x),
        ("short", "Y", y),
    )
    assert len(raw) == 16
    return raw


# ---------------------------------------------------------------------------
# ERR-16: packets whose layout changed in InSim 10
# ---------------------------------------------------------------------------


def test_is_con_uses_the_insim_10_layout():
    raw = insim_packet(
        ("byte", "Size", 44 // 4),
        ("byte", "Type", ISP_CON),
        ("byte", "ReqI", 0),
        ("byte", "Zero", 0),
        # high 4 bits: reserved / low 12 bits: closing speed (10 = 1 m/s)
        ("word", "SpClose", 0x3000 | 257),
        ("word", "SpW", 0xA5A5),
        ("unsigned", "Time", 3_723_004),
        (
            "CarContact",
            "A",
            car_contact(
                plid=3,
                info=CCI_YELLOW | CCI_LAG,
                steer=-12,
                thr_brk=0xF2,
                clu_han=0x4A,
                gear_sp=0x30,
                speed=41,
                direction=64,
                heading=192,
                accel_f=-7,
                accel_r=5,
                x=-1600,
                y=3210,
            ),
        ),
        (
            "CarContact",
            "B",
            car_contact(
                plid=9,
                info=CCI_BLUE,
                steer=7,
                thr_brk=0x0F,
                clu_han=0xF0,
                gear_sp=0xF0,
                speed=38,
                direction=128,
                heading=32,
                accel_f=3,
                accel_r=-9,
                x=480,
                y=-16,
            ),
        ),
    )
    assert len(raw) == 44

    pkt = InSimCarContact.parse(raw)

    assert pkt.closing_speed_ms == pytest.approx(25.7)
    # A millisecond stamp that does not fit in the 16-bit field of InSim 9.
    assert pkt.time_ms == 3_723_004

    a = pkt.a
    assert a.player_id == 3
    assert a.info == CCI_YELLOW | CCI_LAG
    assert a.steer == -12
    assert (a.throttle, a.brake) == (15, 2)
    assert (a.clutch, a.handbrake) == (4, 10)
    assert a.gear == 3
    assert a.speed_ms == 41
    assert a.direction_rad == pytest.approx(64 * BYTE_ANGLE)
    assert a.heading_rad == pytest.approx(192 * BYTE_ANGLE)
    assert (a.accel_forward, a.accel_right) == (-7, 5)
    assert a.x_m == pytest.approx(-100.0)
    assert a.y_m == pytest.approx(200.625)

    b = pkt.b
    assert b.player_id == 9
    assert b.info == CCI_BLUE
    assert b.steer == 7
    assert (b.throttle, b.brake) == (0, 15)
    assert (b.clutch, b.handbrake) == (15, 0)
    assert b.gear == 15  # "gear (15=R)"
    assert b.speed_ms == 38
    assert b.direction_rad == pytest.approx(128 * BYTE_ANGLE)
    assert b.heading_rad == pytest.approx(32 * BYTE_ANGLE)
    assert (b.accel_forward, b.accel_right) == (3, -9)
    assert b.x_m == pytest.approx(30.0)
    assert b.y_m == pytest.approx(-1.0)


def test_is_obh_uses_the_insim_10_layout():
    raw = insim_packet(
        ("byte", "Size", 28 // 4),
        ("byte", "Type", ISP_OBH),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 7),
        ("word", "SpClose", 0x8000 | 150),
        ("word", "SpW", 0x1234),
        ("unsigned", "Time", 1_234_567),
        (
            "CarContOBJ",
            "C",
            car_cont_obj(direction=128, heading=64, speed=25, zbyte=9, x=100, y=-50),
        ),
        ("short", "X", -4800),  # as in ObjectInfo: signed, 1 metre = 16
        ("short", "Y", 3200),
        ("byte", "Zbyte", 12),  # 1 metre = 4
        ("byte", "Sp1", 0xEE),
        ("byte", "Index", 17),
        ("byte", "OBHFlags", OBH_LAYOUT_OBJECT | OBH_WAS_MOVING),
    )
    assert len(raw) == 28

    pkt = InSimObjectHit.parse(raw)

    assert pkt.player_id == 7
    assert pkt.closing_speed_ms == pytest.approx(15.0)
    assert pkt.time_ms == 1_234_567
    assert pkt.contact_direction_rad == pytest.approx(math.pi)
    assert pkt.contact_heading_rad == pytest.approx(math.pi / 2)
    assert pkt.contact_speed_ms == 25
    assert pkt.contact_x_m == pytest.approx(6.25)
    assert pkt.contact_y_m == pytest.approx(-3.125)
    assert pkt.map_x_m == pytest.approx(-300.0)
    assert pkt.map_y_m == pytest.approx(200.0)
    assert pkt.map_z_m == pytest.approx(3.0)
    assert pkt.object_index == 17
    assert pkt.flags == OBH_LAYOUT_OBJECT | OBH_WAS_MOVING


def test_is_hlv_uses_the_insim_10_layout():
    raw = insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP_HLV),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 11),
        ("byte", "HLVC", 4),  # 0: ground / 1: wall / 4: speeding / 5: out of bounds
        ("byte", "Sp1", 0xEE),
        ("word", "SpW", 0xBEEF),
        ("unsigned", "Time", 987_654),
        (
            "CarContOBJ",
            "C",
            car_cont_obj(direction=32, heading=224, speed=33, zbyte=5, x=-2000, y=1000),
        ),
    )
    assert len(raw) == 20

    pkt = InSimHotLapValid.parse(raw)

    assert pkt.player_id == 11
    assert pkt.hlvc == HLVC_SPEEDING == 4
    assert pkt.time_ms == 987_654
    assert pkt.car_speed_ms == 33.0
    assert pkt.car_direction_rad == pytest.approx(32 * BYTE_ANGLE)
    assert pkt.car_heading_rad == pytest.approx(224 * BYTE_ANGLE)
    assert pkt.car_x_m == pytest.approx(-125.0)
    assert pkt.car_y_m == pytest.approx(62.5)


@pytest.mark.parametrize(("action", "expected"), [(1, CSC_START), (0, CSC_STOP)])
def test_is_csc_reads_the_action_from_its_own_byte(action, expected):
    raw = insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP_CSC),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 5),
        # Sp0 comes first: a parser that takes it for the action sees 1 - action.
        ("byte", "Sp0", 1 - action),
        ("byte", "CSCAction", action),
        ("byte", "Sp2", 0xEE),
        ("byte", "Sp3", 0xDD),
        ("unsigned", "Time", 654_321),
        ("CarContOBJ", "C", car_cont_obj(direction=1, heading=2, speed=3, zbyte=4, x=5, y=6)),
    )
    assert len(raw) == 20

    pkt = InSimCarStateChanged.parse(raw)

    assert pkt.player_id == 5
    assert pkt.action == expected
    assert pkt.time_ms == 654_321


@pytest.mark.parametrize(
    ("parser", "insim9_size"),
    [
        (InSimCarContact, 40),
        (InSimObjectHit, 24),
        (InSimHotLapValid, 16),
        (InSimCarStateChanged, 12),
    ],
)
def test_layouts_of_older_insim_versions_are_rejected(parser, insim9_size):
    """A packet of the pre-InSim-10 size must fail, not decode as garbage."""
    raw = bytes([insim9_size // 4, 0, 0, 1]) + bytes(insim9_size - 4)
    with pytest.raises(ValueError, match="expected"):
        parser.parse(raw)


# ---------------------------------------------------------------------------
# ERR-16: bit tables
# ---------------------------------------------------------------------------

# InSim.txt, "Pit Work Flags": the enum values are bit indices
# ("PSE_NOTHING, // bit 0 (1)", "PSE_STOP, // bit 1 (2)", "PSE_FR_DAM, // bit 2 (4)").
PSE_ENUM = (
    "PSE_NOTHING",
    "PSE_STOP",
    "PSE_FR_DAM",
    "PSE_FR_WHL",
    "PSE_LE_FR_DAM",
    "PSE_LE_FR_WHL",
    "PSE_RI_FR_DAM",
    "PSE_RI_FR_WHL",
    "PSE_RE_DAM",
    "PSE_RE_WHL",
    "PSE_LE_RE_DAM",
    "PSE_LE_RE_WHL",
    "PSE_RI_RE_DAM",
    "PSE_RI_RE_WHL",
    "PSE_BODY_MINOR",
    "PSE_BODY_MAJOR",
    "PSE_SETUP",
    "PSE_REFUEL",
)


def test_pit_work_flags_are_bit_indices_of_the_pse_enum():
    masks = enum_masks(PSE_ENUM)
    assert (masks["PSE_NOTHING"], masks["PSE_STOP"], masks["PSE_FR_DAM"]) == (1, 2, 4)
    for name, mask in masks.items():
        assert getattr(packets, name) == mask, name


def test_decode_pit_work_names_the_work_done():
    masks = enum_masks(PSE_ENUM)
    # A stop with refuelling used to decode as "front_damage".
    assert decode_pit_work(masks["PSE_STOP"] | masks["PSE_REFUEL"]) == ["stop", "refuel"]
    # Minor body work used to decode as "refuel".
    assert decode_pit_work(masks["PSE_BODY_MINOR"]) == ["body_minor"]
    # The two entries the table lacked.
    assert decode_pit_work(masks["PSE_RE_DAM"] | masks["PSE_RE_WHL"]) == [
        "rear_damage",
        "rear_wheels",
    ]
    assert decode_pit_work(masks["PSE_NOTHING"]) == []
    # Every bit of the enum except PSE_NOTHING has a name of its own.
    every = decode_pit_work(sum(masks.values()))
    assert len(every) == len(set(every)) == len(PSE_ENUM) - 1


# InSim.txt, "Race flags".
HOSTF = {
    "HOSTF_CAN_VOTE": 1,
    "HOSTF_CAN_SELECT": 2,
    "HOSTF_MID_RACE": 32,
    "HOSTF_MUST_PIT": 64,
    "HOSTF_CAN_RESET": 128,
    "HOSTF_FCV": 0x100,
    "HOSTF_CRUISE": 0x200,
    "HOSTF_SHOW_FUEL": 0x400,
    "HOSTF_CAN_REFUEL": 0x800,
    "HOSTF_ALLOW_MODS": 0x1000,
    "HOSTF_UNAPPROVED": 0x2000,
    "HOSTF_TEAMARROWS": 0x4000,
    "HOSTF_NO_FLOOD": 0x8000,
}


def test_host_flags_match_the_race_flags_table():
    for name, value in HOSTF.items():
        assert getattr(packets, name) == value, name


def test_decode_host_flags_names_each_rule():
    # These three used to come out as "force_cockpit_view", "cruise" and nothing.
    assert decode_host_flags(32) == ["mid_race_join"]
    assert decode_host_flags(64) == ["must_pit"]
    assert decode_host_flags(128) == ["can_reset"]
    assert decode_host_flags(0x100 | 0x200) == ["force_cockpit_view", "cruise"]
    every = decode_host_flags(sum(HOSTF.values()))
    assert len(every) == len(set(every)) == len(HOSTF)
    # Bits 2..4 are not assigned by InSim.txt.
    assert decode_host_flags(4 | 8 | 16) == []


def test_garage_submodes_follow_the_grg_enum():
    grg = (
        "GRG_INFO",
        "GRG_COLOURS",
        "GRG_BRAKE_TC",
        "GRG_SUSP",
        "GRG_STEER",
        "GRG_DRIVE",
        "GRG_TYRES",
        "GRG_AERO",
        "GRG_PASS",
    )
    for index, name in enumerate(grg):
        assert getattr(packets, name) == index, name


def test_player_and_car_info_flags_match_insim_txt():
    # "#define PIF_FLEXIBLE_STEER 0x20" replaced a reserved bit in InSim 10.
    assert packets.PIF_FLEXIBLE_STEER == 0x20
    assert packets.PIF_LEFTSIDE == 1
    assert not hasattr(packets, "PIF_RESERVED_20")
    # CompCar / CarContact Info byte: InSim.txt defines exactly these.
    cci = {
        "CCI_BLUE": 1,
        "CCI_YELLOW": 2,
        "CCI_OOB": 4,
        "CCI_RETIRED": 8,
        "CCI_LAG": 32,
        "CCI_FIRST": 64,
        "CCI_LAST": 128,
    }
    for name, value in cci.items():
        assert getattr(packets, name) == value, name
    defined = {name for name in vars(packets) if name.startswith("CCI_")}
    assert defined == set(cci)


# ---------------------------------------------------------------------------
# MEJ-05: constants the review found correct, pinned against the spec
# ---------------------------------------------------------------------------


def _defined(prefix: str) -> dict[str, int]:
    return {name: value for name, value in vars(packets).items() if name.startswith(prefix)}


@pytest.mark.parametrize(("prefix", "table"), [("ISP_", ISP), ("TINY_", TINY), ("SMALL_", SMALL)])
def test_packet_type_and_subtype_constants_follow_the_enums(prefix, table):
    defined = _defined(prefix)
    assert defined, prefix
    for name, value in defined.items():
        assert value == table[name], name


# Plain C enums of InSim.txt (values 0, 1, 2, ...), in document order.
PLAIN_ENUMS = {
    "VOTE_": "VOTE_NONE VOTE_END VOTE_RESTART VOTE_QUALIFY",
    "PITLANE_": "PITLANE_EXIT PITLANE_ENTER PITLANE_NO_PURPOSE PITLANE_DT PITLANE_SG",
    "PENALTY_": (
        "PENALTY_NONE PENALTY_DT PENALTY_DT_VALID PENALTY_SG PENALTY_SG_VALID PENALTY_30 PENALTY_45"
    ),
    "PENR_": (
        "PENR_UNKNOWN PENR_ADMIN PENR_WRONG_WAY PENR_FALSE_START PENR_SPEEDING "
        "PENR_STOP_SHORT PENR_STOP_LATE"
    ),
    "CSC_": "CSC_STOP CSC_START",
}


@pytest.mark.parametrize("prefix", sorted(PLAIN_ENUMS))
def test_plain_enums_follow_insim_txt(prefix):
    table = enum_values(PLAIN_ENUMS[prefix])
    defined = _defined(prefix)
    assert defined, prefix
    for name, value in defined.items():
        assert value == table[name], name


# #define tables and bit-index enums of InSim.txt / OutSimPack.txt, by value.
DEFINED_VALUES = {
    # ISI flags
    "ISF_LOCAL": 4,
    "ISF_NLP": 16,
    "ISF_MCI": 32,
    "ISF_CON": 64,
    "ISF_OBH": 128,
    "ISF_HLV": 256,
    "ISF_AXM_LOAD": 512,
    "ISF_AXM_EDIT": 1024,
    "ISF_REQ_JOIN": 2048,
    # Setup flags (IS_NPL SetF)
    "SETF_SYMM_WHEELS": 1,
    "SETF_TC_ENABLE": 2,
    "SETF_ABS_ENABLE": 4,
    # OBHFlags byte (OBH_LAYOUT is OBH_LAYOUT_OBJECT here)
    "OBH_LAYOUT_OBJECT": 1,
    "OBH_CAN_MOVE": 2,
    "OBH_WAS_MOVING": 4,
    "OBH_ON_SPOT": 8,
    # IS_HLV HLVC: "0: ground / 1: wall / 4: speeding / 5: out of bounds"
    "HLVC_GROUND": 0,
    "HLVC_WALL": 1,
    "HLVC_SPEEDING": 4,
    "HLVC_OUT_OF_BOUNDS": 5,
    # Player flags
    "PIF_LEFTSIDE": 1,
    "PIF_RESERVED_2": 2,
    "PIF_RESERVED_4": 4,
    "PIF_AUTOGEARS": 8,
    "PIF_SHIFTER": 0x10,
    "PIF_FLEXIBLE_STEER": 0x20,
    "PIF_HELP_B": 0x40,
    "PIF_AXIS_CLUTCH": 0x80,
    "PIF_INPITS": 0x0100,
    "PIF_AUTOCLUTCH": 0x0200,
    "PIF_MOUSE": 0x0400,
    "PIF_KB_NO_HELP": 0x0800,
    "PIF_KB_STABILISED": 0x1000,
    "PIF_CUSTOM_VIEW": 0x2000,
    # Connection interface modes (CIM_HOST_OPTIONS is CIM_HOST_OPTS here)
    "CIM_NORMAL": 0,
    "CIM_OPTIONS": 1,
    "CIM_HOST_OPTS": 2,
    "CIM_GARAGE": 3,
    "CIM_CAR_SELECT": 4,
    "CIM_TRACK_SELECT": 5,
    "CIM_SHIFTU": 6,
    # IS_FLG Flag: "1 = given blue / 2 = causing yellow"
    "FLG_BLUE": 1,
    "FLG_YELLOW": 2,
    # ISS state flags (IS_STA Flags)
    "ISS_GAME": 1,
    "ISS_REPLAY": 2,
    "ISS_PAUSED": 4,
    "ISS_SHIFTU": 8,
    "ISS_DIALOG": 16,
    "ISS_SHIFTU_FOLLOW": 32,
    "ISS_SHIFTU_NO_OPT": 64,
    "ISS_SHOW_2D": 128,
    "ISS_FRONT_END": 256,
    "ISS_MULTI": 512,
    "ISS_MPSPEEDUP": 1024,
    "ISS_WINDOWED": 2048,
    "ISS_SOUND_MUTE": 4096,
    "ISS_VIEW_OVERRIDE": 8192,
    "ISS_VISIBLE": 16384,
    "ISS_TEXT_ENTRY": 32768,
    # View identifiers, and "const int VIEW_ANOTHER = 255"
    "VIEW_FOLLOW": 0,
    "VIEW_HELI": 1,
    "VIEW_CAM": 2,
    "VIEW_DRIVER": 3,
    "VIEW_CUSTOM": 4,
    "VIEW_ANOTHER": 255,
    # IS_NPL PType: "bit 0: female / bit 1: AI / bit 2: remote"
    "PTYPE_FEMALE": 1,
    "PTYPE_AI": 2,
    "PTYPE_REMOTE": 4,
    # "bits outside the numerical range above"
    "DLF_ENGINE_SEVERE": 0x10000000,
    # OutSimPack.txt: bits for "OutSim Opts"
    "OSO_HEADER": 1,
    "OSO_ID": 2,
    "OSO_TIME": 4,
    "OSO_MAIN": 8,
    "OSO_INPUTS": 16,
    "OSO_DRIVE": 32,
    "OSO_DISTANCE": 64,
    "OSO_WHEELS": 128,
    "OSO_EXTRA_1": 256,
    "OSO_ALL": 0x1FF,  # "for all fields set OutSim Opts to 1ff"
}


def test_defined_constants_match_the_documents():
    from lfs_telemetry.telemetry.protocol import packets_outsim

    for name, value in DEFINED_VALUES.items():
        module = packets_outsim if name.startswith("OSO_") else packets
        assert getattr(module, name) == value, name
    # Every constant of these families is covered by the table above.
    families = ("ISF_", "SETF_", "OBH_", "HLVC_", "PIF_", "CIM_", "FLG_", "ISS_", "VIEW_", "PTYPE_")
    for prefix in families:
        assert set(_defined(prefix)) == {n for n in DEFINED_VALUES if n.startswith(prefix)}, prefix


def test_dash_light_bits_follow_the_dl_enum():
    # "DL_x - bits for OutGaugePack DashLights and ShowLights": bit indices.
    masks = enum_masks(
        """
        DL_SHIFT DL_FULLBEAM DL_HANDBRAKE DL_PITSPEED DL_TC DL_SIGNAL_L
        DL_SIGNAL_R DL_SIGNAL_ANY DL_OILWARN DL_BATTERY DL_ABS DL_ENGINE
        DL_FOG_REAR DL_FOG_FRONT DL_DIPPED DL_FUELWARN DL_SIDELIGHTS DL_NEUTRAL
        """
    )
    assert masks["DL_NEUTRAL"] == 1 << 17
    defined = _defined("DL_")
    assert set(defined) == set(masks)
    for name, mask in masks.items():
        assert defined[name] == mask, name
    lit = packets.decode_dash_lights(masks["DL_PITSPEED"] | masks["DL_ABS"] | 0x10000000)
    assert lit == ["pit_limiter", "abs", "engine_severe"]


@pytest.mark.parametrize(
    ("race_laps", "expected"),
    [
        (0, ("practice", None)),  # "0 : practice"
        (1, ("laps", 1)),  # "1-99 : number of laps"
        (99, ("laps", 99)),
        (100, ("laps", 100)),  # "100-190 : laps = (rl - 100) * 10 + 100"
        (190, ("laps", 1000)),
        (191, ("hours", 1)),  # "191-238 : hours = rl - 190"
        (238, ("hours", 48)),
        (255, ("no_timing", None)),  # "255 : no lap timing"
        (239, ("unknown", None)),
    ],
)
def test_race_laps_byte_ranges(race_laps, expected):
    assert packets.race_laps_kind(race_laps) == expected


# ---------------------------------------------------------------------------
# MEJ-05: packets the client builds
# ---------------------------------------------------------------------------


IS_ISI = (
    ("byte", "Size"),
    ("byte", "Type"),
    ("byte", "ReqI"),
    ("byte", "Zero"),
    ("word", "UDPPort"),
    ("word", "Flags"),
    ("byte", "InSimVer"),
    ("byte", "Prefix"),
    ("word", "Interval"),
    ("char[16]", "Admin"),
    ("char[16]", "IName"),
)


def test_is_isi_is_built_as_the_spec_struct():
    raw = packets.build_isi_packet(
        udp_port=30123,
        flags=4 | 32 | 64 | 128 | 256,  # ISF_LOCAL | ISF_MCI | ISF_CON | ISF_OBH | ISF_HLV
        prefix="$",
        interval_ms=150,
        admin_password="s3cret",
        iname="unit-test",
        req_i=9,
    )
    assert len(raw) == 44

    isi = read_cstruct(raw, *IS_ISI)

    assert isi == {
        "Size": 44 // 4,
        "Type": ISP["ISP_ISI"],
        "ReqI": 9,  # "If non-zero LFS will send an IS_VER packet"
        "Zero": 0,
        "UDPPort": 30123,
        "Flags": 484,
        "InSimVer": 10,  # const int INSIM_VERSION = 10;
        "Prefix": ord("$"),
        "Interval": 150,
        "Admin": b"s3cret".ljust(16, b"\x00"),
        "IName": b"unit-test".ljust(16, b"\x00"),
    }


def test_is_isi_defaults_hide_no_chat_and_fill_both_text_fields():
    isi = read_cstruct(
        packets.build_isi_packet(admin_password="0123456789abcdef", iname="x" * 40), *IS_ISI
    )
    # "Messages typed with this prefix will be sent to your InSim program on
    # the host (in IS_MSO) and not displayed on anyone's screen": none by default.
    assert isi["Prefix"] == 0
    assert isi["ReqI"] == 0
    assert isi["Admin"] == b"0123456789abcdef"  # all 16 bytes of char Admin[16]
    assert isi["IName"] == b"x" * 16  # a long program name is merely cut


@pytest.mark.parametrize(
    "password",
    ["0123456789abcdefg", "contrase\u00f1a-muy-larga", "\u043f\u0430\u0440\u043e\u043b\u044c"],
    ids=["17 bytes", "17 bytes in CP1252", "not CP1252"],
)
def test_is_isi_refuses_an_admin_password_it_cannot_send(password):
    """A truncated or mangled password is a wrong password: fail before connecting."""
    with pytest.raises(ValueError, match="Admin"):
        packets.build_isi_packet(admin_password=password)


def test_is_tiny_is_built_as_the_spec_struct():
    raw = packets.build_tiny_packet(TINY["TINY_NPL"], req_i=7)
    tiny = read_cstruct(raw, ("byte", "Size"), ("byte", "Type"), ("byte", "ReqI"), ("byte", "SubT"))
    assert tiny == {"Size": 4 // 4, "Type": ISP["ISP_TINY"], "ReqI": 7, "SubT": 14}
    # The keep-alive: "ReqI: 0 / SubT: TINY_NONE".
    assert packets.build_tiny_packet(TINY["TINY_NONE"]) == bytes([1, 3, 0, 0])


# ---------------------------------------------------------------------------
# MEJ-05: packets the client parses
# ---------------------------------------------------------------------------


def test_is_ver():
    raw = insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_VER"]),
        ("byte", "ReqI", 9),
        ("byte", "Zero", 0),
        ("char[8]", "Version", b"0.8B3"),
        ("char[6]", "Product", b"S3"),
        ("byte", "InSimVer", 10),
        ("byte", "Spare", SPARE),
    )
    assert len(raw) == 20
    assert packets.InSimVersion.parse(raw) == packets.InSimVersion(
        req_i=9, version="0.8B3", product="S3", insim_ver=10
    )


def test_is_sta():
    raw = insim_packet(
        ("byte", "Size", 28 // 4),
        ("byte", "Type", ISP["ISP_STA"]),
        ("byte", "ReqI", 1),
        ("byte", "Zero", 0),
        ("float", "ReplaySpeed", 0.5),
        ("word", "Flags", 1 | 512),  # ISS_GAME | ISS_MULTI
        ("byte", "InGameCam", 3),
        ("byte", "ViewPLID", 14),
        ("byte", "NumP", 23),
        ("byte", "NumConns", 31),
        ("byte", "NumFinished", 6),
        ("byte", "RaceInProg", 2),
        ("byte", "QualMins", 45),
        ("byte", "RaceLaps", 110),
        ("byte", "Sp2", SPARE),
        ("byte", "ServerStatus", 1),
        ("char[6]", "Track", b"KY2R"),
        ("byte", "Weather", 2),
        ("byte", "Wind", 1),
    )
    assert len(raw) == 28
    assert packets.InSimState.parse(raw) == packets.InSimState(
        replay_speed=0.5,
        flags=513,
        in_game_cam=3,
        view_plid=14,
        num_players=23,
        num_connections=31,
        num_finished=6,
        race_in_progress=2,
        qual_minutes=45,
        race_laps=110,
        track="KY2R",
        weather=2,
        wind=1,
    )


def test_is_rst():
    raw = insim_packet(
        ("byte", "Size", 28 // 4),
        ("byte", "Type", ISP["ISP_RST"]),
        ("byte", "ReqI", 5),
        ("byte", "Zero", 0),
        ("byte", "RaceLaps", 12),
        ("byte", "QualMins", 30),
        ("byte", "NumP", 18),
        ("byte", "Timing", 0x40 | 2),  # standard lap timing, 2 checkpoints
        ("char[6]", "Track", b"BL1"),
        ("byte", "Weather", 1),
        ("byte", "Wind", 2),
        ("word", "Flags", 64 | 128 | 0x400),  # MUST_PIT | CAN_RESET | SHOW_FUEL
        ("word", "NumNodes", 402),
        ("word", "Finish", 364),
        ("word", "Split1", 120),
        ("word", "Split2", 250),
        ("word", "Split3", 65535),
    )
    assert len(raw) == 28
    assert packets.InSimRaceStart.parse(raw) == packets.InSimRaceStart(
        req_i=5,
        race_laps=12,
        qual_minutes=30,
        num_players=18,
        timing=0x42,
        track="BL1",
        weather=1,
        wind=2,
        flags=0x4C0,
        num_nodes=402,
        finish_node=364,
        split1_node=120,
        split2_node=250,
        split3_node=65535,
    )


def test_is_ncn():
    raw = insim_packet(
        ("byte", "Size", 56 // 4),
        ("byte", "Type", ISP["ISP_NCN"]),
        ("byte", "ReqI", 1),
        ("byte", "UCID", 12),
        ("char[24]", "UName", b"some_user"),
        ("char[24]", "PName", b"Nick Name"),
        ("byte", "Admin", 1),
        ("byte", "Total", 17),
        ("byte", "Flags", 4),  # bit 2: remote
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 56
    assert packets.InSimNewConnection.parse(raw) == packets.InSimNewConnection(
        connection_id=12,
        user_name="some_user",
        player_name="Nick Name",
        admin=1,
        total=17,
        flags=4,
    )


def test_is_cnl():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_CNL"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", 12),
        ("byte", "Reason", 3),  # LEAVR_KICKED
        ("byte", "Total", 16),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimConnectionLeft.parse(raw) == packets.InSimConnectionLeft(
        connection_id=12, reason=3, total=16
    )


def test_is_npl():
    raw = insim_packet(
        ("byte", "Size", 76 // 4),
        ("byte", "Type", ISP["ISP_NPL"]),
        ("byte", "ReqI", 5),  # "0 unless this is a reply to an TINY_NPL request"
        ("byte", "PLID", 21),
        ("byte", "UCID", 12),
        ("byte", "PType", 2 | 4),  # bit 1: AI / bit 2: remote
        ("word", "Flags", 0x2000 | 0x0200 | 0x40 | 8),
        ("char[24]", "PName", b"Nick Name"),
        ("char[8]", "Plate", b"LFS-1234"),  # "NO ZERO AT END!"
        ("char[4]", "CName", b"XRT"),
        ("char[16]", "SName", b"XRT_DEFAULT"),
        ("byte[4]", "Tyres", (0, 1, 2, 3)),  # rear L, rear R, front L, front R
        ("byte", "H_Mass", 40),
        ("byte", "H_TRes", 15),
        ("byte", "Model", 2),
        ("byte", "Pass", 0x51),
        ("byte", "RWAdj", 3),
        ("byte", "FWAdj", 2),
        ("byte", "RIFlags", 0x21),
        ("byte", "Sp3", SPARE),
        ("byte", "SetF", 2 | 4),  # SETF_TC_ENABLE | SETF_ABS_ENABLE
        ("byte", "NumP", 19),
        ("byte", "Config", 1),
        ("byte", "Fuel", 87),
    )
    assert len(raw) == 76
    assert packets.InSimNewPlayer.parse(raw) == packets.InSimNewPlayer(
        player_id=21,
        connection_id=12,
        player_type=6,
        flags=0x2248,
        player_name="Nick Name",
        plate="LFS-1234",
        car_name="XRT",
        skin_name="XRT_DEFAULT",
        tyres=(0, 1, 2, 3),
        handicap_mass_kg=40,
        handicap_t_res=15,
        model=2,
        passengers=0x51,
        rear_wheel_adjust=3,
        front_wheel_adjust=2,
        set_flags=6,
        num_in_race=19,
        config=1,
        fuel_pct=87,
        req_i=5,
    )
    # The compounds are stored in the order of the wire, which is WHEEL_ORDER.
    assert packets.WHEEL_ORDER_WIRE == ("RL", "RR", "FL", "FR")


@pytest.mark.parametrize(
    ("isp", "parser"),
    [("ISP_PLP", "InSimPlayerTelepit"), ("ISP_PLL", "InSimPlayerLeaves")],
)
def test_is_plp_and_is_pll(isp, parser):
    raw = insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP[isp]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 33),
    )
    assert len(raw) == 4
    cls = getattr(packets, parser)
    assert cls.parse(raw) == cls(player_id=33)


def test_is_lap():
    raw = insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_LAP"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "LTime", 93_456),
        ("unsigned", "ETime", 1_234_567),
        ("word", "LapsDone", 300),
        ("word", "Flags", 0x0248),
        ("byte", "Sp0", SPARE),
        ("byte", "Penalty", 3),  # PENALTY_SG
        ("byte", "NumStops", 2),
        ("byte", "Fuel200", 137),
    )
    assert len(raw) == 20
    assert packets.InSimLap.parse(raw) == packets.InSimLap(
        player_id=21,
        laps_done=300,
        lap_time_ms=93_456,
        elapsed_time_ms=1_234_567,
        flags=0x0248,
        penalty=3,
        num_stops=2,
        fuel200=137,
    )


def test_is_spx():
    raw = insim_packet(
        ("byte", "Size", 16 // 4),
        ("byte", "Type", ISP["ISP_SPX"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "STime", 31_415),
        ("unsigned", "ETime", 9_876_543),
        ("byte", "Split", 2),
        ("byte", "Penalty", 1),  # PENALTY_DT
        ("byte", "NumStops", 4),
        ("byte", "Fuel200", 55),
    )
    assert len(raw) == 16
    assert packets.InSimSplit.parse(raw) == packets.InSimSplit(
        player_id=21,
        split_time_ms=31_415,
        elapsed_time_ms=9_876_543,
        split=2,
        penalty=1,
        num_stops=4,
        fuel200=55,
    )


def test_is_pit():
    work = enum_masks(PSE_ENUM)
    raw = insim_packet(
        ("byte", "Size", 24 // 4),
        ("byte", "Type", ISP["ISP_PIT"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("word", "LapsDone", 260),
        ("word", "Flags", 0x0100 | 8),  # PIF_INPITS | PIF_AUTOGEARS
        ("byte", "FuelAdd", 35),
        ("byte", "Penalty", 4),  # PENALTY_SG_VALID
        ("byte", "NumStops", 3),
        ("byte", "Sp3", SPARE),
        ("byte[4]", "Tyres", (255, 255, 1, 1)),  # NOT_CHANGED = 255 on the rears
        ("unsigned", "Work", work["PSE_STOP"] | work["PSE_FR_WHL"] | work["PSE_REFUEL"]),
        ("unsigned", "Spare", 0xDEADBEEF),
    )
    assert len(raw) == 24
    pit = packets.InSimPit.parse(raw)
    assert pit == packets.InSimPit(
        player_id=21,
        laps_done=260,
        flags=0x0108,
        fuel_add=35,
        penalty=4,
        num_stops=3,
        tyres=(255, 255, 1, 1),
        work=0x2000A,
    )
    assert decode_pit_work(pit.work) == ["stop", "front_wheels", "refuel"]


def test_is_psf():
    raw = insim_packet(
        ("byte", "Size", 12 // 4),
        ("byte", "Type", ISP["ISP_PSF"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "STime", 12_345),
        ("unsigned", "Spare", 0xDEADBEEF),
    )
    assert len(raw) == 12
    assert packets.InSimPitStopFinish.parse(raw) == packets.InSimPitStopFinish(
        player_id=21, stop_time_ms=12_345
    )


def test_is_pla():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_PLA"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "Fact", 3),  # PITLANE_DT
        ("byte", "Sp1", SPARE),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimPitLane.parse(raw) == packets.InSimPitLane(player_id=21, fact=3)


def test_is_cch():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_CCH"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "Camera", 4),  # VIEW_CUSTOM
        ("byte", "Sp1", SPARE),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimCameraChange.parse(raw) == packets.InSimCameraChange(player_id=21, camera=4)


def test_is_pen():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_PEN"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "OldPen", 1),  # PENALTY_DT
        ("byte", "NewPen", 2),  # PENALTY_DT_VALID
        ("byte", "Reason", 4),  # PENR_SPEEDING
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimPenalty.parse(raw) == packets.InSimPenalty(
        player_id=21, old_penalty=1, new_penalty=2, reason=4
    )


def test_is_toc():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_TOC"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "OldUCID", 12),
        ("byte", "NewUCID", 13),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimTakeOverCar.parse(raw) == packets.InSimTakeOverCar(
        player_id=21, old_connection_id=12, new_connection_id=13
    )


def test_is_flg():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_FLG"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "OffOn", 1),
        ("byte", "Flag", 2),  # causing yellow
        ("byte", "CarBehind", 9),
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimFlag.parse(raw) == packets.InSimFlag(
        player_id=21, off_on=1, flag=2, car_behind=9
    )


def test_is_pfl():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_PFL"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("word", "Flags", 0x1A08),
        ("word", "Spare", 0xFFFF),
    )
    assert len(raw) == 8
    assert packets.InSimPlayerFlags.parse(raw) == packets.InSimPlayerFlags(
        player_id=21, flags=0x1A08
    )


def test_is_fin():
    raw = insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_FIN"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "TTime", 3_600_123),
        ("unsigned", "BTime", 88_777),
        ("byte", "SpA", SPARE),
        ("byte", "NumStops", 2),
        ("byte", "Confirm", 2 | 64),  # CONF_CONFIRMED | CONF_DID_NOT_PIT
        ("byte", "SpB", SPARE),
        ("word", "LapsDone", 301),
        ("word", "Flags", 0x2000),
    )
    assert len(raw) == 20
    assert packets.InSimFinish.parse(raw) == packets.InSimFinish(
        player_id=21,
        total_time_ms=3_600_123,
        best_lap_ms=88_777,
        num_stops=2,
        confirm=66,
        laps_done=301,
        flags=0x2000,
    )


def test_is_res():
    raw = insim_packet(
        ("byte", "Size", 84 // 4),
        ("byte", "Type", ISP["ISP_RES"]),
        ("byte", "ReqI", 3),
        ("byte", "PLID", 21),
        ("char[24]", "UName", b"some_user"),
        ("char[24]", "PName", b"Nick Name"),
        ("char[8]", "Plate", b"LFS-1234"),  # "NO ZERO AT END!"
        ("char[4]", "CName", b"FZ5"),
        ("unsigned", "TTime", 3_600_123),
        ("unsigned", "BTime", 88_777),
        ("byte", "SpA", SPARE),
        ("byte", "NumStops", 2),
        ("byte", "Confirm", 2 | 16),  # CONF_CONFIRMED | CONF_PENALTY_30
        ("byte", "SpB", SPARE),
        ("word", "LapsDone", 301),
        ("word", "Flags", 0x0A00),
        ("byte", "ResultNum", 4),
        ("byte", "NumRes", 22),
        ("word", "PSeconds", 30),
    )
    assert len(raw) == 84
    assert packets.InSimResult.parse(raw) == packets.InSimResult(
        player_id=21,
        user_name="some_user",
        player_name="Nick Name",
        plate="LFS-1234",
        car_name="FZ5",
        total_time_ms=3_600_123,
        best_lap_ms=88_777,
        num_stops=2,
        confirm=18,
        laps_done=301,
        flags=0x0A00,
        result_num=4,
        num_results=22,
        penalty_seconds=30,
    )


def node_lap(*, node: int, lap: int, plid: int, position: int) -> bytes:
    """``struct NodeLap // Car info in 6 bytes``."""
    raw = cstruct(
        ("word", "Node", node),
        ("word", "Lap", lap),
        ("byte", "PLID", plid),
        ("byte", "Position", position),
    )
    assert len(raw) == 6
    return raw


def test_is_nlp_with_padding():
    # "Size: 4 + NumP * 6 (PLUS 2 if needed to make it a multiple of 4)":
    # three cars are 22 bytes, padded to 24.
    raw = insim_packet(
        ("byte", "Size", 24 // 4),
        ("byte", "Type", ISP["ISP_NLP"]),
        ("byte", "ReqI", 0),
        ("byte", "NumP", 3),
        (
            "NodeLap[3]",
            "Info",
            [
                node_lap(node=310, lap=7, plid=21, position=2),
                node_lap(node=1024, lap=300, plid=4, position=1),
                node_lap(node=5, lap=6, plid=40, position=0),
            ],
        ),
        ("byte[2]", "padding", (SPARE, SPARE)),
    )
    assert len(raw) == 24
    assert packets.InSimNodeLap.parse(raw) == packets.InSimNodeLap(
        entries=[
            packets.NodeLap(node=310, lap=7, player_id=21, position=2),
            packets.NodeLap(node=1024, lap=300, player_id=4, position=1),
            packets.NodeLap(node=5, lap=6, player_id=40, position=0),
        ]
    )


def comp_car(
    *,
    node: int,
    lap: int,
    plid: int,
    position: int,
    info: int,
    x: int,
    y: int,
    z: int,
    speed: int,
    direction: int,
    heading: int,
    ang_vel: int,
) -> bytes:
    """``struct CompCar // Car info in 28 bytes``."""
    raw = cstruct(
        ("word", "Node", node),
        ("word", "Lap", lap),
        ("byte", "PLID", plid),
        ("byte", "Position", position),
        ("byte", "Info", info),
        ("byte", "Sp3", SPARE),
        ("int", "X", x),
        ("int", "Y", y),
        ("int", "Z", z),
        ("word", "Speed", speed),
        ("word", "Direction", direction),
        ("word", "Heading", heading),
        ("short", "AngVel", ang_vel),
    )
    assert len(raw) == 28
    return raw


def test_is_mci_and_compcar_scales():
    raw = insim_packet(
        ("byte", "Size", (4 + 2 * 28) // 4),
        ("byte", "Type", ISP["ISP_MCI"]),
        ("byte", "ReqI", 0),
        ("byte", "NumC", 2),
        (
            "CompCar[2]",
            "Info",
            [
                comp_car(
                    node=301,
                    lap=12,
                    plid=21,
                    position=3,
                    info=64 | 1,  # CCI_FIRST | CCI_BLUE
                    x=150 * 65536 + 32768,  # "65536 = 1 metre"
                    y=-75 * 65536,
                    z=2 * 65536 + 16384,
                    speed=16384,  # "32768 = 100 m/s"
                    direction=16384,  # "32768 = 180 deg"
                    heading=49152,
                    ang_vel=-4096,  # "16384 = 360 deg/s"
                ),
                comp_car(
                    node=17,
                    lap=11,
                    plid=4,
                    position=40,
                    info=128 | 32 | 4,  # CCI_LAST | CCI_LAG | CCI_OOB
                    x=-1,
                    y=65536,
                    z=0,
                    speed=32768,
                    direction=0,
                    heading=32768,
                    ang_vel=8192,
                ),
            ],
        ),
    )
    assert len(raw) == 60

    first, second = packets.InSimMCI.parse(raw).cars

    assert (first.node, first.lap, first.player_id, first.position) == (301, 12, 21, 3)
    assert first.info == 65
    assert (first.x_m, first.y_m, first.z_m) == (150.5, -75.0, 2.25)
    assert first.speed_ms == pytest.approx(50.0)
    assert first.direction_rad == pytest.approx(math.pi / 2)
    assert first.heading_rad == pytest.approx(3 * math.pi / 2)
    assert first.ang_vel_rads == pytest.approx(-math.pi / 2)

    assert (second.node, second.lap, second.player_id, second.position) == (17, 11, 4, 40)
    assert second.info == 164
    assert (second.x_m, second.y_m, second.z_m) == (-1 / 65536, 1.0, 0.0)
    assert second.speed_ms == pytest.approx(100.0)
    assert second.direction_rad == 0.0
    assert second.heading_rad == pytest.approx(math.pi)
    # "8192 = 180 degrees per second anticlockwise"
    assert second.ang_vel_rads == pytest.approx(math.pi)
    assert second.heading_rad == pytest.approx(32768 * WORD_ANGLE)


def test_is_slc():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_SLC"]),
        ("byte", "ReqI", 1),
        ("byte", "UCID", 12),
        ("char[4]", "CName", b"UF1"),
    )
    assert len(raw) == 8
    assert packets.InSimSelectedCar.parse(raw) == packets.InSimSelectedCar(
        connection_id=12, car_name="UF1"
    )


def test_is_cim():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_CIM"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", 12),
        ("byte", "Mode", 3),  # CIM_GARAGE
        ("byte", "SubMode", 6),  # GRG_TYRES
        ("byte", "SelType", 253),  # MARSH_IS_AREA
        ("byte", "Sp3", SPARE),
    )
    assert len(raw) == 8
    assert packets.InSimInterfaceMode.parse(raw) == packets.InSimInterfaceMode(
        connection_id=12, mode=3, sub_mode=6, sel_type=253
    )


def test_is_mal():
    raw = insim_packet(
        ("byte", "Size", (8 + 3 * 4) // 4),
        ("byte", "Type", ISP["ISP_MAL"]),
        ("byte", "ReqI", 1),
        ("byte", "NumM", 3),
        ("byte", "UCID", 12),
        ("byte", "Flags", 0),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
        ("unsigned[3]", "SkinID", (0x56F1FE, 0x7C350B, 0x00000A)),
    )
    assert len(raw) == 20
    assert packets.InSimModsAllowed.parse(raw) == packets.InSimModsAllowed(
        connection_id=12, flags=0, mod_ids=("56f1fe", "7c350b", "00000a")
    )


def test_is_small():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_SMALL"]),
        ("byte", "ReqI", 2),
        ("byte", "SubT", SMALL["SMALL_RTP"]),
        ("unsigned", "UVal", 3_723_004),
    )
    assert len(raw) == 8
    small = packets.InSimSmall.parse(raw)
    assert type(small) is packets.InSimSmall
    assert small == packets.InSimSmall(sub_t=6, u_val=3_723_004)


def test_is_small_vote_action():
    raw = insim_packet(
        ("byte", "Size", 8 // 4),
        ("byte", "Type", ISP["ISP_SMALL"]),
        ("byte", "ReqI", 0),
        ("byte", "SubT", SMALL["SMALL_VTA"]),
        ("unsigned", "UVal", 2),  # VOTE_RESTART
    )
    assert packets.InSimSmall.parse(raw) == packets.InSimVoteAction(sub_t=3, u_val=2, action=2)


def test_is_tiny_received():
    raw = insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP["ISP_TINY"]),
        ("byte", "ReqI", 3),
        ("byte", "SubT", TINY["TINY_REN"]),
    )
    assert len(raw) == 4
    assert packets.InSimTiny.parse(raw) == packets.InSimTiny(req_i=3, sub_t=11)


def test_is_cpr():
    raw = insim_packet(
        ("byte", "Size", 36 // 4),
        ("byte", "Type", ISP["ISP_CPR"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", 12),
        ("char[24]", "PName", b"New Name"),
        ("char[8]", "Plate", b"NEW-0001"),  # "NO ZERO AT END!"
    )
    assert len(raw) == 36
    assert packets.InSimConnPlayerRename.parse(raw) == packets.InSimConnPlayerRename(
        connection_id=12, player_name="New Name", plate="NEW-0001"
    )


# "/showfuel yes: ... / no: 255": the fuel bytes of four packets.


def _lap_packet(fuel200: int) -> bytes:
    return insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_LAP"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "LTime", 93_456),
        ("unsigned", "ETime", 1_234_567),
        ("word", "LapsDone", 3),
        ("word", "Flags", 0),
        ("byte", "Sp0", SPARE),
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 0),
        ("byte", "Fuel200", fuel200),
    )


def _split_packet(fuel200: int) -> bytes:
    return insim_packet(
        ("byte", "Size", 16 // 4),
        ("byte", "Type", ISP["ISP_SPX"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("unsigned", "STime", 31_415),
        ("unsigned", "ETime", 9_876_543),
        ("byte", "Split", 1),
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 0),
        ("byte", "Fuel200", fuel200),
    )


@pytest.mark.parametrize(("fuel200", "percent"), [(137, 68.5), (0, 0.0), (200, 100.0), (255, None)])
def test_fuel200_is_double_percent_or_unknown(fuel200, percent):
    assert packets.InSimLap.parse(_lap_packet(fuel200)).fuel_pct == percent
    assert packets.InSimSplit.parse(_split_packet(fuel200)).fuel_pct == percent


def test_fuel_hidden_by_the_host_is_unknown_in_npl_and_pit():
    npl = insim_packet(
        ("byte", "Size", 76 // 4),
        ("byte", "Type", ISP["ISP_NPL"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "UCID", 0),
        ("byte", "PType", 0),
        ("word", "Flags", 0),
        ("char[24]", "PName", b"Nick Name"),
        ("char[8]", "Plate", b"LFS"),
        ("char[4]", "CName", b"XRT"),
        ("char[16]", "SName", b"XRT_DEFAULT"),
        ("byte[4]", "Tyres", (0, 1, 2, 3)),
        ("byte[4]", "H_Mass H_TRes Model Pass", (0, 0, 0, 0)),
        ("byte[4]", "RWAdj FWAdj RIFlags Sp3", (0, 0, 0, 0)),
        ("byte", "SetF", 0),
        ("byte", "NumP", 1),
        ("byte", "Config", 0),
        ("byte", "Fuel", 255),  # "/showfuel yes: fuel percent / no: 255"
    )
    assert packets.InSimNewPlayer.parse(npl).fuel_pct is None

    pit = insim_packet(
        ("byte", "Size", 24 // 4),
        ("byte", "Type", ISP["ISP_PIT"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("word", "LapsDone", 4),
        ("word", "Flags", 0),
        ("byte", "FuelAdd", 255),  # "/showfuel yes: fuel added percent / no: 255"
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 1),
        ("byte", "Sp3", SPARE),
        ("byte[4]", "Tyres", (255, 255, 255, 255)),
        ("unsigned", "Work", 2),
        ("unsigned", "Spare", 0),
    )
    assert packets.InSimPit.parse(pit).fuel_add is None


def test_is_rip_keeps_the_multiplayer_replay_identity_out_of_logs():
    raw = insim_packet(
        ("byte", "Size", 20),
        ("byte", "Type", ISP["ISP_RIP"]),
        ("byte", "ReqI", 1),
        ("byte", "Error", 0),
        ("byte", "MPR", 1),
        ("byte", "Paused", 1),
        ("byte", "Options", 0),
        ("byte", "Sp3", 0),
        ("unsigned", "CTime", 70000),
        ("unsigned", "TTime", 3092521),
        ("char[64]", "RName", b"private"),
    )
    info = packets.InSimReplayInfo.parse(raw)
    assert info.position_ms == 70000 and info.length_ms == 3092521 and info.paused
    assert "private" not in repr(info)
    for index, value in ((3, 4), (4, 0), (5, 2), (16, 0)):
        other = bytearray(raw)
        other[index] = value
        assert packets.InSimReplayInfo.parse(bytes(other)).position_ms is None


@pytest.mark.parametrize(("ms", "paused"), [(0, True), (2_345_671, False)])
def test_is_rip_uses_only_the_open_mpr_without_reloading_or_downloading(ms, paused):
    assert packets.build_replay_packet(ms, paused, 72) == insim_packet(
        ("byte", "Size", 20),
        ("byte", "Type", ISP["ISP_RIP"]),
        ("byte", "ReqI", 72),
        ("byte", "Error", 0),
        ("byte", "MPR", 1),
        ("byte", "Paused", int(paused)),
        ("byte", "Options", 0),
        ("byte", "Sp3", 0),
        ("unsigned", "CTime", ms),
        ("unsigned", "TTime", 0),
        ("char[64]", "RName", b""),
    )


@pytest.mark.parametrize(
    ("ms", "paused", "req"),
    [
        (-1, True, 1),
        (2**32, False, 1),
        (False, True, 1),
        (50.0, False, 1),
        (0, 1, 1),
        (0, True, 0),
        (0, True, True),
        (0, True, 256),
    ],
)
def test_is_rip_requires_a_valid_position_pause_and_reply_id(ms, paused, req):
    with pytest.raises(ValueError):
        packets.build_replay_packet(ms, paused, req)


def test_every_parser_of_the_client_has_a_wire_test():
    """The dispatch table of the client and this file must not drift apart."""
    from lfs_telemetry.telemetry.protocol import insim

    names = {value: name for name, value in ISP.items()}
    dispatched = {names[ptype] for ptype in insim._PACKET_PARSERS}
    covered = {
        "ISP_VER",
        "ISP_STA",
        "ISP_RST",
        "ISP_NCN",
        "ISP_CNL",
        "ISP_NPL",
        "ISP_PLP",
        "ISP_PLL",
        "ISP_LAP",
        "ISP_SPX",
        "ISP_PIT",
        "ISP_PSF",
        "ISP_PLA",
        "ISP_CCH",
        "ISP_PEN",
        "ISP_TOC",
        "ISP_FLG",
        "ISP_PFL",
        "ISP_FIN",
        "ISP_RES",
        "ISP_NLP",
        "ISP_MCI",
        "ISP_RIP",
        "ISP_CON",
        "ISP_OBH",
        "ISP_HLV",
        "ISP_SLC",
        "ISP_CSC",
        "ISP_CIM",
        "ISP_MAL",
        "ISP_SMALL",
        "ISP_TINY",
        "ISP_CPR",
    }
    assert dispatched == covered
