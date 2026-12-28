"""The donation addresses of the About dialog: what is sent to a wrong one is lost."""

from __future__ import annotations

import hashlib
import re

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QLabel, QPushButton

from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets.about_dialog import DONATIONS, AboutDialog
from tests.studio._workbook_fixtures import dispose

_BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _is_bitcoin(address: str) -> bool:
    """A mainnet address with a correct checksum: Base58Check, or Bech32 and Bech32m (BIP 173, 350)."""
    if not address.startswith("bc1"):
        if not address or any(c not in _BASE58 for c in address):
            return False
        number = 0
        for c in address:
            number = number * 58 + _BASE58.index(c)
        if number >= 256**25:
            return False
        raw = number.to_bytes(25, "big")
        body, check = raw[:-4], raw[-4:]
        zeros = len(raw) - len(raw.lstrip(b"\0"))
        ones = len(address) - len(address.lstrip("1"))
        right = hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4]
        return check == right and raw[0] in (0, 5) and zeros == ones
    data = address[3:]
    if not data or any(c not in _BECH32 for c in data):
        return False
    values = [_BECH32.index(c) for c in data]
    check = 1
    for value in [3, 3, 0, 2, 3, *values]:  # "bc", as the checksum reads it
        top = check >> 25
        check = (check & 0x1FFFFFF) << 5 ^ value
        for bit, part in enumerate((0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)):
            check ^= part if top >> bit & 1 else 0
    if values[0] == 0:
        return check == 1 and len(address) in (42, 62)
    return check == 0x2BC830A3 and len(address) == 62


def _keccak256(data: bytes) -> bytes:
    """The hash of Ethereum. hashlib has only the SHA-3 that was standardised later."""
    mask = 2**64 - 1
    padded = bytearray(data + b"\1" + bytes(-(len(data) + 1) % 136))
    padded[-1] |= 0x80
    state = [0] * 25
    for start in range(0, len(padded), 136):
        for i in range(17):
            state[i] ^= int.from_bytes(padded[start + 8 * i : start + 8 * i + 8], "little")
        register = 1
        for _ in range(24):
            columns = [
                state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20]
                for x in range(5)
            ]
            for i in range(25):
                turned = columns[(i + 1) % 5]
                state[i] ^= columns[(i + 4) % 5] ^ ((turned << 1 | turned >> 63) & mask)
            x, y, moved = 1, 0, state[1]
            for step in range(24):
                x, y = y, (2 * x + 3 * y) % 5
                shift = (step + 1) * (step + 2) // 2 % 64
                state[x + 5 * y], moved = (
                    (moved << shift | moved >> (64 - shift)) & mask,
                    state[x + 5 * y],
                )
            for row in range(0, 25, 5):
                kept = state[row : row + 5]
                for i in range(5):
                    state[row + i] = kept[i] ^ (~kept[(i + 1) % 5] & mask & kept[(i + 2) % 5])
            for bit in range(7):
                state[0] ^= (register & 1) << (2**bit - 1)
                register = register << 1 ^ (0x171 if register >> 7 else 0)
    return b"".join(lane.to_bytes(8, "little") for lane in state[:4])


def _is_ethereum(address: str) -> bool:
    """An address whose capitals are the checksum of EIP-55."""
    if not re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
        return False
    digits = address[2:].lower()
    marks = _keccak256(digits.encode()).hex()
    return address[2:] == "".join(
        c.upper() if int(mark, 16) > 7 else c for c, mark in zip(digits, marks, strict=False)
    )


_RIGHT = {"Bitcoin (BTC)": _is_bitcoin, "Ethereum (ETH)": _is_ethereum}


@pytest.mark.parametrize("currency", _RIGHT)
def test_each_address_is_right_and_a_slip_in_it_is_noticed(currency):
    address, right = DONATIONS[currency], _RIGHT[currency]

    assert right(address)
    for place in range(len(address)):
        other = "7" if address[place] != "7" else "8"
        assert not right(address[:place] + other + address[place + 1 :]), place


def test_the_dialog_shows_each_address_whole_and_copies_it(qapp):
    dialog = AboutDialog(insim_port=29999)
    try:
        dialog.show()
        labels = {label.accessibleName(): label for label in dialog.findChildren(QLabel)}
        buttons = {
            button.accessibleName(): button
            for button in dialog.findChildren(QPushButton)
            if button.accessibleName()
        }
        assert set(DONATIONS) == set(_RIGHT)
        for currency, address in DONATIONS.items():
            shown = labels[currency]
            assert shown.text() == address
            assert shown.fontMetrics().horizontalAdvance(address) <= shown.width()
            assert shown.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse
            button = buttons[f"{tr('Copy address')}: {currency}"]
            button.click()
            assert QGuiApplication.clipboard().text() == address
            assert [b.text() == tr("Copied") for b in buttons.values()].count(True) == 1
            assert button.text() == tr("Copied")
        dialog._copy_timer.timeout.emit()
        assert {b.text() for b in buttons.values()} == {tr("Copy address")}
    finally:
        dispose(dialog)
