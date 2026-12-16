"""LFS text fields: code pages, escaped characters and colours (ERR-30).

The byte strings are written out by hand from the Windows code page tables;
the expected text is what LFS shows. The escape tables are those of the LFS
manual ("LFS Programming", section "LFS strings and escape codes").
"""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.protocol import packets
from lfs_telemetry.telemetry.protocol.packets import decode_lfs_text
from tests._wire import ISP, insim_packet


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        (b"Plain Name", "Plain Name"),
        (b"Jos\xe9 Mu\xf1oz", "José Muñoz"),  # no code: Latin-1
        (b"\x80uro \x8a", "€uro Š"),  # ... which for LFS is CP1252, not ISO 8859-1
        (b"^LJos\xe9", "José"),  # ^L Latin-1 (CP1252)
        (b"^G\xc1\xeb\xdd\xee\xe7\xf2", "Αλέξης"),  # ^G Greek (CP1253)
        (b"^C\xc8\xe2\xe0\xed", "Иван"),  # ^C Cyrillic (CP1251)
        (b"^E\xa3ukasz \x8a\x9dastn\xfd", "Łukasz Šťastný"),  # ^E Central Europe (CP1250)
        (b"^T\xdeahin \xdd\xfe\xfd\xf0", "Şahin İşığ"),  # ^T Turkish (CP1254)
        (b"^BJ\xe2nis \xde\xf0", "Jānis Žš"),  # ^B Baltic (CP1257)
        (b"^J\x83e\x83X\x83g", "テスト"),  # ^J Japanese (CP932)
        (b"^S\xd6\xd0\xce\xc4", "中文"),  # ^S Simplified Chinese (CP936)
        (b"^K\xc7\xd1\xb1\xb9", "한국"),  # ^K Korean (CP949)
        (b"^H\xa4\xa4\xa4\xe5", "中文"),  # ^H Traditional Chinese (CP950)
    ],
)
def test_each_code_page_escape(raw, text):
    assert decode_lfs_text(raw) == text


def test_code_page_can_change_inside_a_string():
    # A Cyrillic team tag, then a Latin-1 name, then Greek.
    raw = b"[^C\xcc\xd1\xca^L] Ren\xe9 ^G\xd9"
    assert decode_lfs_text(raw) == "[МСК] René Ω"


def test_escaped_characters():
    # ^v |   ^a *   ^c :   ^d \   ^s /   ^q ?   ^t "   ^l <   ^r >   ^h #   ^^ ^
    raw = b"a^vb^ac^cd^de^sf^qg^th^li^rj^hk^^l"
    assert decode_lfs_text(raw) == 'a|b*c:d\\e/f?g"h<i>j#k^l'


def test_colour_codes_are_removed():
    assert decode_lfs_text(b"^1Red ^7Baron^8") == "Red Baron"
    assert decode_lfs_text(b"^0^1^2^3^4^5^6^7^8^9x") == "x"
    # An escaped caret followed by a digit is text, not a colour.
    assert decode_lfs_text(b"2^^3 = 8") == "2^3 = 8"


def test_reset_codes_and_the_code_page():
    cyrillic_i = b"\xc8"  # И in CP1251, È in CP1252
    # ^8: original text colour and codepage.
    assert decode_lfs_text(b"^C" + cyrillic_i + b"^8" + cyrillic_i) == "ИÈ"
    # ^9: original text colour (the code page stays).
    assert decode_lfs_text(b"^C" + cyrillic_i + b"^9" + cyrillic_i) == "ИИ"
    # ^: original text colour and Latin-1 codepage.
    assert decode_lfs_text(b"^C" + cyrillic_i + b"^:" + cyrillic_i) == "ИÈ"


def test_second_byte_of_a_two_byte_character_is_never_an_escape():
    # CP932: TA is 0x83 0x5E, and 0x5E is '^'. NA is 0x83 0x69 ('i'), KA 0x83 0x4A.
    assert decode_lfs_text(b"^J\x83\x5e\x83\x69\x83\x4a") == "タナカ"
    # ... while a real escape after a complete character still works.
    assert decode_lfs_text(b"^J\x83\x5e^v\x83\x4a^LA") == "タ|カA"


def test_text_ends_at_the_first_nul_or_fills_the_field():
    assert decode_lfs_text(b"Name\x00\x00garbage^C\x00") == "Name"
    assert decode_lfs_text(b"LFS-1234") == "LFS-1234"  # a plate: "NO ZERO AT END!"
    assert decode_lfs_text(b"") == ""
    assert decode_lfs_text(b"\x00" * 24) == ""


def test_malformed_text_never_raises():
    assert decode_lfs_text(b"50^") == "50^"  # a caret with nothing after it
    assert decode_lfs_text(b"a^xb") == "a^xb"  # not a code LFS defines
    assert decode_lfs_text(b"^J\x83") == "�"  # half a two-byte character
    assert decode_lfs_text(b"\x81\x8d") == "��"  # bytes CP1252 does not define
    for byte in range(256):  # any byte after a caret, in any code page
        for prefix in (b"", b"^J", b"^S", b"^K", b"^H", b"^C"):
            assert isinstance(decode_lfs_text(prefix + b"^" + bytes([byte]) + b"z"), str)


# ---------------------------------------------------------------------------
# The parsers use it for names and number plates
# ---------------------------------------------------------------------------

PNAME = b"^1^C\xc8\xe2\xe0\xed ^7^LP."  # red "Иван", white " P."
PLATE = b"^E\x8a-1^v2"  # "Š-1|2": exactly the 8 bytes of Plate[8], no terminator
assert len(PLATE) == 8


def test_is_npl_decodes_name_and_plate():
    raw = insim_packet(
        ("byte", "Size", 76 // 4),
        ("byte", "Type", ISP["ISP_NPL"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("byte", "UCID", 3),
        ("byte", "PType", 0),
        ("word", "Flags", 0),
        ("char[24]", "PName", PNAME),
        ("char[8]", "Plate", PLATE),
        ("char[4]", "CName", b"XRT"),
        ("char[16]", "SName", b"XRT_DEFAULT"),
        ("byte[4]", "Tyres", (0, 1, 2, 3)),
        ("byte[4]", "H_Mass H_TRes Model Pass", (0, 0, 0, 0)),
        ("byte[4]", "RWAdj FWAdj RIFlags Sp3", (0, 0, 0, 0)),
        ("byte[4]", "SetF NumP Config Fuel", (0, 1, 0, 50)),
    )
    npl = packets.InSimNewPlayer.parse(raw)
    assert npl.player_name == "Иван P."
    assert npl.plate == "Š-1|2"


def test_is_ncn_decodes_user_and_player_name():
    raw = insim_packet(
        ("byte", "Size", 56 // 4),
        ("byte", "Type", ISP["ISP_NCN"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", 3),
        ("char[24]", "UName", b"ivan_p"),
        ("char[24]", "PName", PNAME),
        ("byte[4]", "Admin Total Flags Sp3", (0, 2, 0, 0)),
    )
    ncn = packets.InSimNewConnection.parse(raw)
    assert (ncn.user_name, ncn.player_name) == ("ivan_p", "Иван P.")


def test_is_res_decodes_names_and_plate():
    raw = insim_packet(
        ("byte", "Size", 84 // 4),
        ("byte", "Type", ISP["ISP_RES"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", 21),
        ("char[24]", "UName", b"ivan_p"),
        ("char[24]", "PName", PNAME),
        ("char[8]", "Plate", PLATE),
        ("char[4]", "CName", b"XRT"),
        ("unsigned", "TTime", 1),
        ("unsigned", "BTime", 2),
        ("byte[4]", "SpA NumStops Confirm SpB", (0, 0, 0, 0)),
        ("word", "LapsDone", 3),
        ("word", "Flags", 0),
        ("byte", "ResultNum", 0),
        ("byte", "NumRes", 1),
        ("word", "PSeconds", 0),
    )
    res = packets.InSimResult.parse(raw)
    assert (res.user_name, res.player_name, res.plate) == ("ivan_p", "Иван P.", "Š-1|2")


def test_is_cpr_decodes_name_and_plate():
    raw = insim_packet(
        ("byte", "Size", 36 // 4),
        ("byte", "Type", ISP["ISP_CPR"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", 3),
        ("char[24]", "PName", PNAME),
        ("char[8]", "Plate", PLATE),
    )
    cpr = packets.InSimConnPlayerRename.parse(raw)
    assert (cpr.player_name, cpr.plate) == ("Иван P.", "Š-1|2")
