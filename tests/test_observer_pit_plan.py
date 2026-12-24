"""The engineer can only request a typed, explicit next-stop change."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import observer_pit_access as access
from lfs_telemetry.app.observer_pit_plan import accepted_values, is_pit_line, plan_lines


def test_independent_wheels_and_compounds_have_a_fixed_order():
    fields = {
        "rpressure_r": "1.65",
        "fcamber_l": "-4.5",
        "fpressure_r": "1.25",
        "rtyre": "r3",
        "ftyre": "normal",
        "symmetric": "no",
        "fwing": "8",
        "rwing": "7",
        "rpressure_l": "1.2",
        "fuel": "0",
        "tyres": "27",
        "repair": "no",
    }
    lines = plan_lines(fields)
    assert lines[:6] == (
        "/pitins fuel 0",
        "/pitins tyres 27",
        "/pitins repair no",
        "/pitins symmetric no",
        "/pitins ftyre normal",
        "/pitins rtyre r3",
    )
    assert all(map(is_pit_line, lines))
    assert len(lines) == len(fields)
    assert plan_lines(dict(reversed(fields.items()))) == lines
    assert plan_lines({"symmetric": "yes", "rcamber": "0", "fpressure": "1.10"}) == (
        "/pitins symmetric yes",
        "/pitins fpressure 1.10",
        "/pitins rcamber 0",
    )
    assert plan_lines({"cancel": "yes"}) == ("/pitins cancel",)


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"call": "box"},
        {"call": "stay"},
        {"cancel": "yes", "fuel": "20"},
        {"cancel": True},
        {"fuel": "101"},
        {"fuel": 0},
        {"fuel": "-1"},
        {"fuel": "2.2"},
        {"tyres": "0"},
        {"tyres": "100"},
        {"tyres": "1\n"},
        {"repair": "toggle"},
        {"symmetric": "no", "fpressure": "1.1"},
        {"fpressure_l": "1.20"},
        {"symmetric": "yes", "rpressure_l": "2.0"},
        {"symmetric": "no", "fcamber_r": "-4.6"},
        {"symmetric": "yes", "rcamber": "nan"},
        {"symmetric": "yes", "rpressure": "0"},
        {"symmetric": "no", "fpressure_l": "1e-2"},
        {"symmetric": "no", "fcamber_r": "1.29"},
        {"ftyre_l": "r3"},
        {"fwing": "0.3"},
        {"rwing": "-200"},
        {"ftyre": "r3 /status F9"},
        {"tyres": ["always"]},
        {"repair": None},
        {"symmetric": ""},
        {"plid": "1", "repair": "yes"},
    ],
)
def test_one_unknown_or_ambiguous_value_rejects_the_entire_request(bad):
    assert not plan_lines(bad)


def test_driver_sees_the_game_adjustment_and_no_unrelated_text():
    lines = (
        "/pitins tyres never",
        "/pitins fpressure_l 0.1",
        "/pitins ftyre hybrid",
        "/pitins fwing 88",
    )
    assert accepted_values(
        lines, ("tyres 100", "fpressure_l 0.55 bar", "ftyre super", "fwing 24")
    ) == {
        "tyres": "never",
        "fpressure_l": "0.55 bar",
        "ftyre": "super",
        "fwing": "24",
    }
    assert accepted_values(lines, ("tyres 0", "rpressure_l 1.2 bar", "ftyre unknown", "")) == {
        "tyres": "always"
    }
    assert accepted_values(lines, ()) == {}


@pytest.mark.parametrize(
    ("echo", "shown"),
    [
        ("137 kpa", "1.37 bar"),
        ("20 psi", "1.38 bar"),
        ("1.375 bar", "1.38 bar"),
        ("1.30 bar", "1.30 bar"),
        ("0 kpa", None),
        ("-1 psi", None),
        ("1.3 bar extra", None),
    ],
)
def test_pressure_receipts_use_the_same_unit_and_precision_as_the_form(echo, shown):
    receipt = accepted_values(("/pitins fpressure_l 1.37",), (f"fpressure_l {echo}",))
    assert receipt == ({"fpressure_l": shown} if shown else {})


def test_grant_replaced_during_validation_cannot_reserve_the_new_drivers_slot(monkeypatch):
    pits = access.PitAccess()
    operator = object()
    pits.update(access.PitTarget(29999, 3, "BL1", "race", 0, "FBM"))
    old_auth = "Bearer " + pits.allow(operator)
    send = Mock(return_value=True)
    monkeypatch.setattr(access, "send_plan", send)

    def renew(fields):
        pits.revoke(operator)
        assert pits.allow(operator)
        return plan_lines(fields)

    with monkeypatch.context() as patch:
        patch.setattr(access, "plan_lines", renew)
        assert pits.submit(operator, old_auth, {"cancel": "yes"}, lambda: True)[0] == 403
    send.assert_not_called()
    auth = "Bearer " + pits.grant(operator)
    assert pits.submit(operator, auth, {"fuel": "20"}, lambda: True)[0] == 200
    send.assert_called_once()


def test_pit_access_expires_on_loss_of_fresh_samples_and_cannot_replay(monkeypatch):
    now = [4.0]
    monkeypatch.setattr(access, "time", SimpleNamespace(monotonic=lambda: now[0]))
    send = Mock(return_value=True)
    monkeypatch.setattr(access, "send_plan", send)
    pits = access.PitAccess()
    operator = object()
    assert not pits.allow(operator)
    target = access.PitTarget(29999, 3, "BL1", "race", 0, "FBM")
    pits.update(target)
    grant = pits.allow(operator)
    auth = "Bearer " + grant

    def submit():
        return pits.submit(operator, auth, {"fuel": "12"}, lambda: True)[0]

    assert submit() == 200 and submit() == 429
    send.assert_called_once()
    now[0] += 3
    assert submit() == 403
    pits.update(target)
    assert submit() == 403
    assert pits.allow(operator) != grant
    for new in (replace(target, plid=4), replace(target, generation=2), replace(target, car="XFG")):
        pits.update(target)
        assert pits.allow(operator)
        pits.update(new)
        assert not pits.grant(operator)
    send.assert_called_once()
