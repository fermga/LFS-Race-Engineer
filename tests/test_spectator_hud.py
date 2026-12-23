"""Local spectator HUD control with in-memory InSim packets only."""

import asyncio
import struct
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.packets import (
    ISS_DIALOG,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_MULTI,
    ISS_PAUSED,
    ISS_REPLAY,
    ISS_SHIFTU,
    ISS_SHOW_2D,
    ISS_TEXT_ENTRY,
    ISS_VIEW_OVERRIDE,
    SPECTATOR_HUD_MODES,
)
from tests._fake_insim import is_mci, is_npl, is_rst, is_sta
from tests._wire import ISP, TINY

_LIVE = ISS_GAME | ISS_MULTI | ISS_SHOW_2D
_F9 = struct.pack("<4B64s", 17, ISP["ISP_MST"], 0, 0, b"/status F9")
_F10 = struct.pack("<4B64s", 17, ISP["ISP_MST"], 0, 0, b"/status F10")
_NONE = struct.pack("<4B64s", 17, ISP["ISP_MST"], 0, 0, b"/status none")
_SHOW = bytes([2, ISP["ISP_SFP"], 0, 0, 128, 0, 1, 0])
_HIDE = bytes([2, ISP["ISP_SFP"], 0, 0, 128, 0, 0, 0])


def _cim(panel, *, mode=0, ucid=0):
    return bytes([2, ISP["ISP_CIM"], 0, ucid, mode, panel, 0, 0])


def _status(client, flags=_LIVE, *, target=7, track=b"BL1"):
    client._dispatch(is_sta(view_plid=target, flags=flags, track=track))
    client._dispatch(is_mci(7))


def _sent(client):
    return [call.args[0] for call in client._writer.write.call_args_list]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=lambda: 100.0))
    client = insim.InSimClient()
    client.context.connected = True
    client._writer = Mock(spec=asyncio.StreamWriter)
    client._writer.get_extra_info.return_value = ("127.0.0.1", 29999)
    client._writer.is_closing.return_value = False
    client._dispatch(is_npl(7, req_i=1, ucid=7, ptype=4))
    _status(client)
    client.poll_spectator(100.0)
    client._writer.write.reset_mock()
    return client


def test_cycle_uses_confirmed_screen_and_absolute_deadlines_without_catch_up(client):
    assert SPECTATOR_HUD_MODES == ("cycle", "tyres", "damage", "off")
    assert client.spectator_hud_status == ""
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100)
    assert client.spectator_hud_status == "cycle"
    client._dispatch(_cim(1))
    client._dispatch(_cim(4, ucid=7))  # Other drivers have independent menus.
    client.update_spectator_hud(True, 111.99)
    assert _sent(client) == [_F9]
    client.update_spectator_hud(True, 112)
    client._dispatch(_cim(2))
    client.update_spectator_hud(True, 117.99)
    assert _sent(client) == [_F9, _F10]
    client.update_spectator_hud(True, 118)
    client._dispatch(_cim(1))
    client.update_spectator_hud(True, 190)
    client._dispatch(_cim(2))
    client.update_spectator_hud(False, 191)
    client.update_spectator_hud(False, 192)
    assert _sent(client) == [_F9, _F10, _F9, _F10, _NONE]
    assert client.spectator_hud_status == ""


def test_unknown_initial_mpr_panel_returns_to_none_and_restores_hidden_hud(client):
    _status(client, ISS_GAME)
    client.update_spectator_hud(True, 100)
    assert _sent(client) == [_SHOW, _F9]
    # The first replay response can arrive after the initial video tick.
    client._dispatch(struct.pack("<8BII64s", 20, ISP["ISP_RIP"], 1, 0, 1, 0, 0, 0, 4, 500, b"race"))
    client._dispatch(_cim(1))
    _status(client, ISS_GAME | ISS_SHOW_2D)
    client.update_spectator_hud(False, 101)
    assert _sent(client) == [_SHOW, _F9, _NONE, _HIDE]


@pytest.mark.parametrize(("mode", "panel", "wire"), [("tyres", 1, _F9), ("damage", 2, _F10)])
def test_fixed_panels_persist_across_time_and_switch_to_off_without_forcing_2d(
    client, mode, panel, wire
):
    _status(client, ISS_GAME)
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100, mode)
    client._dispatch(_cim(panel))
    _status(client, ISS_GAME | ISS_SHOW_2D)
    client.update_spectator_hud(True, 200, mode)
    assert client.spectator_hud_status == mode
    assert _sent(client) == [_SHOW, wire]
    client.update_spectator_hud(True, 201, "off")
    client._dispatch(_cim(0))
    _status(client, ISS_GAME)
    client.update_spectator_hud(True, 220, "off")
    assert client.spectator_hud_status == "off"
    client.update_spectator_hud(False, 221)
    assert _sent(client) == [_SHOW, wire, _NONE, _HIDE]


def test_off_never_shows_hidden_hud_and_restores_only_previous_panel(client):
    _status(client, ISS_GAME)
    client._dispatch(_cim(2))
    client.update_spectator_hud(True, 100, "off")
    client._dispatch(_cim(0))
    client.update_spectator_hud(False, 101)
    assert _sent(client) == [_NONE, _F10]


def test_existing_panel_is_not_written_or_restored_unnecessarily(client):
    client._dispatch(_cim(1))
    client.update_spectator_hud(True, 100)
    client.update_spectator_hud(False, 101)
    assert not _sent(client)
    client.update_spectator_hud(True, 102, "damage")
    client._dispatch(_cim(2))
    client.update_spectator_hud(False, 103)
    assert _sent(client) == [_F10, _F9]


@pytest.mark.parametrize("manual", [0, 2, 3, 4])
def test_local_override_yields_even_if_the_user_changes_back_between_ticks(client, manual):
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100)
    client._dispatch(_cim(1))
    client._dispatch(_cim(manual))
    client._dispatch(_cim(1))
    client.update_spectator_hud(True, 120)
    assert client.spectator_hud_status == ""
    assert _sent(client) == [_F9]
    client.update_spectator_hud(True, 121, "damage")
    assert client.spectator_hud_status == "damage"
    assert _sent(client) == [_F9, _F10]


@pytest.mark.parametrize("paused", [True, False])
def test_playback_reset_reselects_the_panel_only_after_resume(client, paused):
    flags = ISS_GAME | ISS_SHOW_2D
    _status(client, flags)
    client.update_spectator_hud(True, 100, "damage")
    client._dispatch(_cim(2))
    client._playback = SimpleNamespace(sent=True)
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 101, "damage")
    client._playback = None
    if paused:
        _status(client, flags | ISS_PAUSED)
        client.update_spectator_hud(True, 102, "damage")
    assert _sent(client) == [_F10]
    _status(client, flags)
    client.update_spectator_hud(True, 103, "damage")
    assert _sent(client) == [_F10, _F10]
    assert client.spectator_hud_status == "damage"


@pytest.mark.parametrize(("sent", "panels"), [(False, [0]), (True, [2]), (True, [0, 2])])
def test_local_override_during_playback_still_wins(client, sent, panels):
    _status(client, ISS_GAME | ISS_SHOW_2D)
    client.update_spectator_hud(True, 100)
    client._dispatch(_cim(1))
    client._playback = SimpleNamespace(sent=sent)
    for panel in panels:
        client._dispatch(_cim(panel))
    client._playback = None
    client.update_spectator_hud(True, 101)
    assert client.spectator_hud_status == ""
    assert _sent(client) == [_F9]


def test_manual_hide_never_reopens_without_explicit_reactivation(client):
    client.update_spectator_hud(True, 100, "damage")
    client._dispatch(_cim(2))
    _status(client, ISS_GAME | ISS_MULTI)
    client.update_spectator_hud(True, 200, "damage")
    assert client.spectator_hud_status == ""
    assert _sent(client) == [_F10]
    client.update_spectator_hud(False, 201)
    client.update_spectator_hud(True, 201, "damage")
    assert client.spectator_hud_status == "damage"
    assert _sent(client) == [_F10, _SHOW]


@pytest.mark.parametrize("panel", [3, 4, 255])
@pytest.mark.parametrize("mode", SPECTATOR_HUD_MODES)
def test_interactive_and_unknown_panels_are_never_overwritten(client, panel, mode):
    client._dispatch(_cim(panel))
    client.update_spectator_hud(True, 100, mode)
    assert not _sent(client)
    assert client.spectator_hud_status == ""


@pytest.mark.parametrize("mode", ["", "F11", "F12", "names", "/status next", "/entry", 1, None, {}])
def test_no_arbitrary_commands_or_truthy_activation(client, mode):
    client.update_spectator_hud(True, 100, mode)
    client.update_spectator_hud(1, 100)
    assert not _sent(client)


@pytest.mark.parametrize(
    "flag",
    [
        ISS_DIALOG,
        ISS_FRONT_END,
        ISS_PAUSED,
        ISS_REPLAY,
        ISS_SHIFTU,
        ISS_VIEW_OVERRIDE,
        ISS_TEXT_ENTRY,
    ],
)
def test_only_running_in_game_cameras_can_start_rotation(client, flag):
    _status(client, _LIVE | flag)
    client.update_spectator_hud(True, 100)
    assert not _sent(client)
    assert client.spectator_hud_status == ""


@pytest.mark.parametrize("mode", [1, 2, 3, 4, 5, 6, 255])
def test_no_writes_in_menus_or_free_view_even_with_normal_state_flags(client, mode):
    client._dispatch(_cim(0, mode=mode))
    client.update_spectator_hud(True, 100)
    assert not _sent(client)


@pytest.mark.parametrize(
    "reason",
    ["driver", "missing", "stale", "disconnect", "target", "remote", "restart", "track", "closing"],
)
def test_never_rotate_or_replay_a_restoration_after_losing_authority(client, reason):
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100)
    client._dispatch(_cim(1))
    if reason == "driver":
        client._dispatch(is_npl(7, ptype=0))
    elif reason == "missing":
        client._dispatch(is_mci(7, 9))
    elif reason == "stale":
        client.context._state_at = 0.0
    elif reason == "disconnect":
        client.context.mark_disconnected()
    elif reason == "target":
        _status(client, target=0)
    elif reason == "remote":
        client._writer.get_extra_info.return_value = ("192.0.2.1", 29999)
    elif reason == "closing":
        client._writer.is_closing.return_value = True
    elif reason == "restart":
        client._dispatch(is_rst())
    else:
        _status(client, track=b"SO4")
    client._writer.write.reset_mock()
    client.update_spectator_hud(True, 112)
    client.update_spectator_hud(False, 113)
    assert not _sent(client)
    assert client.spectator_hud_status == ""


def test_pause_restores_once_without_cycling_while_paused(client):
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100)
    client._dispatch(_cim(1))
    _status(client, _LIVE | ISS_PAUSED)
    client.update_spectator_hud(True, 101)
    client.update_spectator_hud(True, 121)
    assert _sent(client) == [_F9, _NONE]
    assert client.spectator_hud_status == ""


def test_unconfirmed_panel_or_visibility_cannot_rotate_or_restore(client):
    _status(client, ISS_GAME)
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100)
    client.update_spectator_hud(True, 120)
    client.update_spectator_hud(False, 130)
    assert _sent(client) == [_SHOW, _F9]


def test_rapid_selection_waits_for_the_previous_panel_before_switching(client):
    client._dispatch(_cim(0))
    client.update_spectator_hud(True, 100, "tyres")
    client.update_spectator_hud(True, 100.1, "damage")
    assert _sent(client) == [_F9]
    client._dispatch(_cim(1))
    client.update_spectator_hud(True, 100.2, "damage")
    client._dispatch(_cim(2))
    assert client.spectator_hud_status == "damage"
    client.update_spectator_hud(False, 100.3)
    assert _sent(client) == [_F9, _F10, _NONE]


def test_a_failed_write_cannot_replay_commands_or_restore_on_a_new_connection(client):
    client._writer.write.side_effect = BrokenPipeError()
    client.update_spectator_hud(True, 100)
    assert client.spectator_hud_status == ""
    client._writer.write.side_effect = None
    client._dispatch(_cim(1))
    client.update_spectator_hud(True, 120)
    client.update_spectator_hud(False, 121)
    assert _sent(client) == [_F9]


async def test_orderly_shutdown_restores_owned_display_before_closing_insim(client):
    client.update_spectator_hud(True, 100)
    client._dispatch(_cim(1))
    writer = client._writer
    await client.stop()
    assert [c.args[0] for c in writer.write.call_args_list] == [
        _F9,
        _NONE,
        bytes([1, ISP["ISP_TINY"], 0, TINY["TINY_CLOSE"]]),
    ]
    assert client.spectator_hud_status == ""
