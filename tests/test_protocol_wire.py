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
from tests._wire import cstruct, enum_masks, insim_packet

# Packet identifiers, from the ISP_ enum of InSim.txt (written out here so the
# tests do not depend on the constants of the module under test).
ISP_CON = 50
ISP_OBH = 51
ISP_HLV = 52
ISP_CSC = 63

BYTE_ANGLE = math.tau / 256.0  # "0 = world y direction, 128 = 180 deg"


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
        "CCI_LAG": 32,
        "CCI_FIRST": 64,
        "CCI_LAST": 128,
    }
    for name, value in cci.items():
        assert getattr(packets, name) == value, name
    defined = {name for name in vars(packets) if name.startswith("CCI_")}
    assert defined == set(cci)
