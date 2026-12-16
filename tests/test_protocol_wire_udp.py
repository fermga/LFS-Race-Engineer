"""Byte-level tests of the UDP packets: OutGauge, OutSim and OutSimPack2.

The datagrams are laid out field by field from ``struct OutGaugePack`` and
``struct OutSimPack`` in ``docs/InSim.txt`` and from ``struct OutSimPack2``
in ``docs/OutSimPack.txt``, with :mod:`tests._wire`. Every float used is
exactly representable in 4 bytes, so decoded values are compared with ``==``.
"""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.protocol import packets, packets_outsim
from tests._wire import cstruct

SPARE = 0xEE  # noise for spare bytes: a parser must never read them

# OutSimPack.txt: "Bits for "OutSim Opts" integer in cfg.txt".
OSO_HEADER = 1
OSO_ID = 2
OSO_TIME = 4
OSO_MAIN = 8
OSO_INPUTS = 16
OSO_DRIVE = 32
OSO_DISTANCE = 64
OSO_WHEELS = 128
OSO_EXTRA_1 = 256


# ---------------------------------------------------------------------------
# OutGauge
# ---------------------------------------------------------------------------


def out_gauge_pack(*, with_id: bool) -> bytes:
    """``struct OutGaugePack`` (InSim.txt); ``ID`` only "if OutGauge ID is specified"."""
    fields = [
        ("unsigned", "Time", 123_456),
        ("char[4]", "Car", b"XFG"),
        ("word", "Flags", 8192 | 16384),  # OG_TURBO | OG_KM
        ("byte", "Gear", 3),  # "Reverse:0, Neutral:1, First:2..."
        ("byte", "PLID", 21),
        ("float", "Speed", 33.5),
        ("float", "RPM", 5432.0),
        ("float", "Turbo", -0.25),
        ("float", "EngTemp", 87.5),
        ("float", "Fuel", 0.625),
        ("float", "OilPressure", 3.75),
        ("float", "OilTemp", 96.25),
        ("unsigned", "DashLights", 0x00036FAF),
        ("unsigned", "ShowLights", 0x10000424),
        ("float", "Throttle", 0.75),
        ("float", "Brake", 0.125),
        ("float", "Clutch", 0.5),
        ("char[16]", "Display1", b"Fuel 62.5%"),
        ("char[16]", "Display2", b"Brake Bal Fr 70%"),  # all 16 bytes, no terminator
    ]
    if with_id:
        fields.append(("int", "ID", -123_456))
    return cstruct(*fields)


@pytest.mark.parametrize(
    ("with_id", "size", "packet_id"), [(False, 92, None), (True, 96, -123_456)]
)
def test_outgauge_pack(with_id, size, packet_id):
    raw = out_gauge_pack(with_id=with_id)
    assert len(raw) == size

    assert packets.OutGaugePacket.parse(raw) == packets.OutGaugePacket(
        time_ms=123_456,
        car="XFG",
        flags=24576,
        gear=3,
        player_id=21,
        speed_ms=33.5,
        rpm=5432.0,
        turbo_bar=-0.25,
        eng_temp_c=87.5,
        fuel=0.625,
        oil_pressure_bar=3.75,
        oil_temp_c=96.25,
        dash_lights=0x00036FAF,
        show_lights=0x10000424,
        throttle=0.75,
        brake=0.125,
        clutch=0.5,
        display1="Fuel 62.5%",
        display2="Brake Bal Fr 70%",
        packet_id=packet_id,
    )


def test_outgauge_sizes_are_the_only_ones_accepted():
    assert (packets.OUTGAUGE_SIZE, packets.OUTGAUGE_SIZE_WITH_ID) == (92, 96)
    for size in (91, 93, 95, 97):
        with pytest.raises(ValueError, match=str(size)):
            packets.OutGaugePacket.parse(bytes(size))


# ---------------------------------------------------------------------------
# OutSim, "OutSim Opts 0"
# ---------------------------------------------------------------------------

# struct OutSimMain / the body of struct OutSimPack: 60 bytes.
OS_MAIN = (
    ("Vector", "AngVel", (0.25, -0.5, 1.5)),
    ("float", "Heading", 2.75),
    ("float", "Pitch", -0.125),
    ("float", "Roll", 0.0625),
    ("Vector", "Accel", (-3.5, 9.25, 0.75)),
    ("Vector", "Vel", (12.5, -41.75, 0.375)),
    ("Vec", "Pos", (150 * 65536 + 32768, -75 * 65536, 2 * 65536 + 16384)),  # 1m = 65536
)


@pytest.mark.parametrize(("with_id", "size", "packet_id"), [(False, 64, None), (True, 68, -77)])
def test_outsim_pack(with_id, size, packet_id):
    fields = [("unsigned", "Time", 4_000_000_123), *OS_MAIN]
    if with_id:  # "optional - only if OutSim ID is specified"
        fields.append(("int", "ID", -77))
    raw = cstruct(*fields)
    assert len(raw) == size

    assert packets.OutSimPacket.parse(raw) == packets.OutSimPacket(
        time_ms=4_000_000_123,
        ang_vel=(0.25, -0.5, 1.5),
        heading=2.75,
        pitch=-0.125,
        roll=0.0625,
        accel=(-3.5, 9.25, 0.75),
        vel=(12.5, -41.75, 0.375),
        pos=(150.5, -75.0, 2.25),
        packet_id=packet_id,
    )


def test_outsim_sizes_are_the_only_ones_accepted():
    assert (packets.OUTSIM_SIZE, packets.OUTSIM_SIZE_WITH_ID) == (64, 68)
    for size in (60, 63, 66, 72):
        with pytest.raises(ValueError, match=str(size)):
            packets.OutSimPacket.parse(bytes(size))


# ---------------------------------------------------------------------------
# OutSimPack2, "OutSim Opts" non-zero
# ---------------------------------------------------------------------------


def out_sim_wheel(n: int) -> bytes:
    """``struct OutSimWheel // 10 ints`` with values that depend on ``n``."""
    raw = cstruct(
        ("float", "SuspDeflect", 0.03125 * n),
        ("float", "Steer", -0.0625 * n),
        ("float", "XForce", 100.5 * n),
        ("float", "YForce", -200.25 * n),
        ("float", "VerticalLoad", 1000.0 * n),
        ("float", "AngVel", 50.5 + n),
        ("float", "LeanRelToRoad", 0.015625 * n),
        ("byte", "AirTemp", 60 + n),
        ("byte", "SlipFraction", 50 * n),
        ("byte", "Touching", n % 2),
        ("byte", "Sp3", SPARE),
        ("float", "SlipRatio", 0.125 * n),
        ("float", "TanSlipAngle", -0.25 * n),
    )
    assert len(raw) == 40
    return raw


def expected_wheel(n: int) -> packets_outsim.OutSimWheel:
    return packets_outsim.OutSimWheel(
        susp_deflect_m=0.03125 * n,
        steer_rad=-0.0625 * n,
        x_force_n=100.5 * n,
        y_force_n=-200.25 * n,
        vertical_load_n=1000.0 * n,
        ang_vel_rads=50.5 + n,
        lean_rel_road_rad=0.015625 * n,
        air_temp_c=60 + n,
        slip_fraction_byte=50 * n,
        touching=n % 2,
        slip_ratio=0.125 * n,
        tan_slip_angle=-0.25 * n,
    )


def test_outsim_wheel_block_is_40_bytes():
    assert packets_outsim.OUTSIM_WHEEL_SIZE == len(out_sim_wheel(1)) == 40
    assert expected_wheel(3).slip_fraction == pytest.approx(150 / 255)


def test_outsim_pack2_with_all_options():
    # "for all fields set OutSim Opts to 1ff - The resulting UDP packet size is 280"
    raw = cstruct(
        # if (OSOpts & OSO_HEADER)
        ("char", "L", ord("L")),
        ("char", "F", ord("F")),
        ("char", "S", ord("S")),
        ("char", "T", ord("T")),
        # if (OSOpts & OSO_ID)
        ("int", "ID", -9),
        # if (OSOpts & OSO_TIME)
        ("unsigned", "Time", 4_000_000_123),
        # if (OSOpts & OSO_MAIN)
        ("OutSimMain", "OSMain", cstruct(*OS_MAIN)),
        # if (OSOpts & OSO_INPUTS)
        (
            "OutSimInputs",
            "OSInputs",
            cstruct(
                ("float", "Throttle", 0.875),
                ("float", "Brake", 0.25),
                ("float", "InputSteer", -0.375),
                ("float", "Clutch", 0.5),
                ("float", "Handbrake", 1.0),
            ),
        ),
        # if (OSOpts & OSO_DRIVE)
        ("byte", "Gear", 4),  # "0=R, 1=N, 2=first gear"
        ("byte", "Sp1", SPARE),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
        ("float", "EngineAngVel", 612.5),
        ("float", "MaxTorqueAtVel", 187.25),
        # if (OSOpts & OSO_DISTANCE)
        ("float", "CurrentLapDist", 1234.5),
        ("float", "IndexedDistance", 3210.75),
        # if (OSOpts & OSO_WHEELS)
        ("OutSimWheel[4]", "OSWheels", [out_sim_wheel(n) for n in (1, 2, 3, 4)]),
        # if (OSOpts & OSO_EXTRA_1)
        ("float", "SteerTorque", -14.5),
        ("float", "Spare", 99.0),
    )
    assert len(raw) == 280
    assert packets_outsim.outsim2_size(0x1FF) == packets_outsim.OUTSIMPACK2_FULL_SIZE == 280

    pkt = packets_outsim.OutSimPack2.parse(raw, 0x1FF)

    assert pkt == packets_outsim.OutSimPack2(
        opts=0x1FF,
        header="LFST",
        packet_id=-9,
        time_ms=4_000_000_123,
        ang_vel=(0.25, -0.5, 1.5),
        heading=2.75,
        pitch=-0.125,
        roll=0.0625,
        accel=(-3.5, 9.25, 0.75),
        vel=(12.5, -41.75, 0.375),
        pos=(150.5, -75.0, 2.25),
        throttle=0.875,
        brake=0.25,
        input_steer=-0.375,
        clutch=0.5,
        handbrake=1.0,
        gear=4,
        engine_ang_vel_rads=612.5,
        max_torque_at_vel_nm=187.25,
        current_lap_dist_m=1234.5,
        indexed_distance_m=3210.75,
        wheels=[expected_wheel(n) for n in (1, 2, 3, 4)],
        steer_torque_nm=-14.5,
    )


def test_outsim_wheels_arrive_rear_left_first():
    """LFS sends the wheels as RL, RR, FL, FR (checked on a real capture).

    OutSimPack.txt does not state the order; InSim.txt uses the same one for
    tyre compounds ("4 byte order: rear L, rear R, front L, front R").
    """
    assert packets.WHEEL_ORDER_WIRE == ("RL", "RR", "FL", "FR")
    assert packets.WHEEL_ORDER is packets.WHEEL_ORDER_WIRE

    raw = cstruct(("OutSimWheel[4]", "OSWheels", [out_sim_wheel(n) for n in (1, 2, 3, 4)]))
    pkt = packets_outsim.OutSimPack2.parse(raw, OSO_WHEELS)
    assert pkt.wheels is not None
    by_corner = dict(zip(packets.WHEEL_ORDER_WIRE, pkt.wheels, strict=True))

    assert by_corner["RL"].vertical_load_n == 1000.0  # first on the wire
    assert by_corner["RR"].vertical_load_n == 2000.0
    assert by_corner["FL"].vertical_load_n == 3000.0
    assert by_corner["FR"].vertical_load_n == 4000.0  # last on the wire


def test_outsim_pack2_with_some_options_only():
    """Sections that are switched off take no bytes and decode to ``None``."""
    opts = OSO_ID | OSO_TIME | OSO_DRIVE | OSO_EXTRA_1
    raw = cstruct(
        ("int", "ID", 31),
        ("unsigned", "Time", 777),
        ("byte", "Gear", 0),
        ("byte", "Sp1", SPARE),
        ("byte", "Sp2", SPARE),
        ("byte", "Sp3", SPARE),
        ("float", "EngineAngVel", 104.5),
        ("float", "MaxTorqueAtVel", 55.25),
        ("float", "SteerTorque", 3.5),
        ("float", "Spare", 99.0),
    )
    assert len(raw) == 28 == packets_outsim.outsim2_size(opts)

    assert packets_outsim.OutSimPack2.parse(raw, opts) == packets_outsim.OutSimPack2(
        opts=opts,
        packet_id=31,
        time_ms=777,
        gear=0,
        engine_ang_vel_rads=104.5,
        max_torque_at_vel_nm=55.25,
        steer_torque_nm=3.5,
    )


@pytest.mark.parametrize(
    ("opts", "size"),
    [
        (0, 0),
        (OSO_HEADER, 4),
        (OSO_ID, 4),
        (OSO_TIME, 4),
        (OSO_MAIN, 60),
        (OSO_INPUTS, 20),
        (OSO_DRIVE, 12),
        (OSO_DISTANCE, 8),
        (OSO_WHEELS, 160),
        (OSO_EXTRA_1, 8),
        (OSO_TIME | OSO_MAIN, 64),
        (0x1FF, 280),
    ],
)
def test_outsim_pack2_section_sizes(opts, size):
    assert packets_outsim.outsim2_size(opts) == size


def test_outsim_pack2_rejects_a_size_that_does_not_match_the_options():
    with pytest.raises(ValueError, match="280"):
        packets_outsim.OutSimPack2.parse(bytes(279), 0x1FF)
