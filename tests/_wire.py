"""Lay out LFS wire packets straight from the C structs in the LFS docs.

``docs/InSim.txt`` and ``docs/OutSimPack.txt`` describe every packet as a C
struct built from seven scalar types, all "PC style - lowest byte first"::

    char      1-byte character
    byte      1-byte unsigned integer
    word      2-byte unsigned integer
    short     2-byte signed integer
    unsigned  4-byte unsigned integer
    int       4-byte signed integer
    float     4-byte float

plus two vector types (``Vector``: 3 floats, ``Vec``: 3 ints) and nested
structs. A test lists the fields of a struct in the order, and with the
types and names, that the document gives; :func:`cstruct` lays them out.

Nothing here comes from the parsers under test, so a parser that reads a
field from the wrong offset cannot be hidden by a fixture that was built
with the same mistake.
"""

from __future__ import annotations

import re
import struct
from collections.abc import Iterable

# C type name -> struct code. ``char`` used as a number (``char Steer``) is a
# signed byte; ``char Name[N]`` arrays are handled separately as raw bytes.
_SCALARS: dict[str, str] = {
    "char": "b",
    "byte": "B",
    "word": "H",
    "short": "h",
    "unsigned": "I",
    "int": "i",
    "float": "f",
}

# Nested structs that appear as a field of another struct, with the size the
# documents state for them. The value of such a field is the bytes of the
# nested struct, built with :func:`cstruct` as well.
_NESTED_SIZES: dict[str, int] = {
    "CarContact": 16,
    "CarContOBJ": 8,
    "CompCar": 28,
    "NodeLap": 6,
    "OutSimMain": 60,
    "OutSimInputs": 20,
    "OutSimWheel": 40,
}

_ARRAY = re.compile(r"^(\w+)\[(\d+)\]$")

Field = tuple[str, str, object]


def _pack_one(ctype: str, name: str, value: object) -> bytes:
    if ctype in _SCALARS:
        return struct.pack("<" + _SCALARS[ctype], value)
    if ctype == "Vector":  # 3 floats
        x, y, z = value  # type: ignore[misc]
        return struct.pack("<3f", x, y, z)
    if ctype == "Vec":  # 3 ints, fixed point
        x, y, z = value  # type: ignore[misc]
        return struct.pack("<3i", x, y, z)
    if ctype in _NESTED_SIZES:
        assert isinstance(value, bytes), f"{name}: a nested {ctype} takes bytes"
        assert len(value) == _NESTED_SIZES[ctype], (
            f"{name}: {ctype} is {_NESTED_SIZES[ctype]} bytes, got {len(value)}"
        )
        return value
    array = _ARRAY.match(ctype)
    if array is None:
        raise AssertionError(f"{name}: unknown C type {ctype!r}")
    base, count = array.group(1), int(array.group(2))
    if base == "char":  # text field: zero padded, never longer than the array
        assert isinstance(value, bytes), f"{name}: char[{count}] takes bytes"
        assert len(value) <= count, f"{name}: {value!r} does not fit in char[{count}]"
        return value.ljust(count, b"\x00")
    items = list(value)  # type: ignore[call-overload]
    assert len(items) == count, f"{name}: {ctype} needs {count} values, got {len(items)}"
    return b"".join(_pack_one(base, name, item) for item in items)


def cstruct(*fields: Field) -> bytes:
    """Return the bytes of a C struct given as ``(ctype, name, value)`` rows.

    ``ctype`` is spelled as in the LFS documents: a scalar (``"word"``), an
    array (``"char[24]"``, ``"byte[4]"``, ``"CompCar[2]"``), a vector
    (``"Vector"``, ``"Vec"``) or the name of a nested struct. ``name`` is the
    field name in the document; it only serves the reader and the error
    messages.
    """
    return b"".join(_pack_one(ctype, name, value) for ctype, name, value in fields)


def insim_packet(*fields: Field) -> bytes:
    """Like :func:`cstruct`, for an InSim packet: also checks the Size byte.

    InSim.txt gives ``Size`` as the total size in bytes and states that it
    is a multiple of 4; since InSim 9 the byte on the wire is that size
    divided by 4. Tests therefore write ``("byte", "Size", 44 // 4)``.
    """
    raw = cstruct(*fields)
    assert fields[0][1] == "Size", "an InSim packet starts with its Size byte"
    assert len(raw) % 4 == 0, f"InSim packets are a multiple of 4 bytes, got {len(raw)}"
    assert raw[0] * 4 == len(raw), f"Size byte says {raw[0] * 4} bytes, packet has {len(raw)}"
    return raw


def read_cstruct(raw: bytes, *fields: tuple[str, str]) -> dict[str, object]:
    """Split ``raw`` into the fields of a C struct given as ``(ctype, name)``.

    The inverse of :func:`cstruct`, for checking the packets the code
    *builds*. Scalars come back as numbers and ``char[N]`` arrays as their
    ``N`` raw bytes, padding included. The struct must account for every
    byte of ``raw``.
    """
    out: dict[str, object] = {}
    offset = 0
    for ctype, name in fields:
        if ctype in _SCALARS:
            code = "<" + _SCALARS[ctype]
            (out[name],) = struct.unpack_from(code, raw, offset)
            offset += struct.calcsize(code)
            continue
        array = _ARRAY.match(ctype)
        assert array is not None and array.group(1) == "char", f"{name}: cannot read {ctype!r}"
        count = int(array.group(2))
        out[name] = raw[offset : offset + count]
        offset += count
    assert offset == len(raw), f"struct covers {offset} bytes, packet has {len(raw)}"
    return out


def _names(names: str | Iterable[str]) -> list[str]:
    """Enum names in document order, from a list or from whitespace-separated text."""
    return names.split() if isinstance(names, str) else list(names)


def enum_values(names: str | Iterable[str]) -> dict[str, int]:
    """Value of each name of a plain C enum (0, 1, 2, ...)."""
    return {name: index for index, name in enumerate(_names(names))}


def enum_masks(names: str | Iterable[str]) -> dict[str, int]:
    """Bit mask of each name of a C enum whose values are bit indices."""
    return {name: 1 << index for index, name in enumerate(_names(names))}


# "enum // the second byte of any packet is one of these" (InSim.txt).
ISP = enum_values(
    """
    ISP_NONE ISP_ISI ISP_VER ISP_TINY ISP_SMALL ISP_STA ISP_SCH ISP_SFP ISP_SCC
    ISP_CPP ISP_ISM ISP_MSO ISP_III ISP_MST ISP_MTC ISP_MOD ISP_VTN ISP_RST
    ISP_NCN ISP_CNL ISP_CPR ISP_NPL ISP_PLP ISP_PLL ISP_LAP ISP_SPX ISP_PIT
    ISP_PSF ISP_PLA ISP_CCH ISP_PEN ISP_TOC ISP_FLG ISP_PFL ISP_FIN ISP_RES
    ISP_REO ISP_NLP ISP_MCI ISP_MSX ISP_MSL ISP_CRS ISP_BFN ISP_AXI ISP_AXO
    ISP_BTN ISP_BTC ISP_BTT ISP_RIP ISP_SSH ISP_CON ISP_OBH ISP_HLV ISP_PLC
    ISP_AXM ISP_ACR ISP_HCP ISP_NCI ISP_JRR ISP_UCO ISP_OCO ISP_TTC ISP_SLC
    ISP_CSC ISP_CIM ISP_MAL ISP_PLH ISP_IPB ISP_AIC ISP_AII
    """
)

# "enum // the fourth byte of an IS_TINY packet is one of these".
TINY = enum_values(
    """
    TINY_NONE TINY_VER TINY_CLOSE TINY_PING TINY_REPLY TINY_VTC TINY_SCP
    TINY_SST TINY_GTM TINY_MPE TINY_ISM TINY_REN TINY_CLR TINY_NCN TINY_NPL
    TINY_RES TINY_NLP TINY_MCI TINY_REO TINY_RST TINY_AXI TINY_AXC TINY_RIP
    TINY_NCI TINY_ALC TINY_AXM TINY_SLC TINY_MAL TINY_PLH TINY_IPB TINY_LCL
    """
)

# "enum // the fourth byte of an IS_SMALL packet is one of these".
SMALL = enum_values(
    """
    SMALL_NONE SMALL_SSP SMALL_SSG SMALL_VTA SMALL_TMS SMALL_STP SMALL_RTP
    SMALL_NLI SMALL_ALC SMALL_LCS SMALL_LCL SMALL_AII
    """
)
