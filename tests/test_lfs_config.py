"""Manual connection instructions and process detection."""

import pytest

from lfs_telemetry import lfs_config


def test_manual_instructions_reflect_capture_ports_without_mutating_defaults():
    defaults = lfs_config.manual_instructions()
    changed = lfs_config.manual_instructions({"OutSim Port": "31002", "OutGauge Port": "31003"})
    assert changed == defaults.replace("30000", "31002").replace("30001", "31003")
    assert len([line for line in changed.splitlines() if line]) == 11
    assert "OutSim Opts 1ff" in changed
    assert "InSim" not in changed
    assert "OutSim Port 31002" in changed
    assert "OutGauge Port 31003" in changed
    assert lfs_config.manual_instructions() == defaults


def test_unknown_keys_are_rejected():
    with pytest.raises(KeyError):
        lfs_config.manual_instructions({"InSim Port": "29999"})


def test_copied_lines_ignore_other_text_and_formatting_but_require_every_key_once():
    overrides = {"OutSim Port": "31700"}
    lines = lfs_config.manual_instructions(overrides).replace("1ff", "1FF").splitlines()
    text = "\r\n".join(reversed(lines)).replace(" ", "\t")
    assert lfs_config.differing_settings(text, overrides) == []
    assert lfs_config.differing_settings(text) == ["OutSim Port"]
    assert lfs_config.differing_settings("Some other setting 23") is None
    assert lfs_config.differing_settings("") is None
    text = text.replace("OutGauge\tPort\t30001", "").replace("OutSim\tID\t0", "OutSim ID")
    text += "\nOutSim Mode 2\nOther setting 1234"
    assert lfs_config.differing_settings(text, overrides) == [
        "OutSim Mode",
        "OutSim ID",
        "OutGauge Port",
    ]


def test_is_lfs_running_survives_undecodable_tasklist_output(monkeypatch):
    """tasklist answers in the OEM code page; a localised message must not crash."""
    import subprocess
    import sys

    monkeypatch.setattr(sys, "platform", "win32")

    class _Done:
        def __init__(self, stdout):
            self.stdout = stdout

    outputs = iter(
        [
            _Done(b"INFORMACI\xa2N: no hay tareas ejecutando.\r\n"),
            _Done(b'"LFS.exe","4321","Console","1","210.000 KB"\r\n'),
            _Done(None),
        ]
    )
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: next(outputs))

    assert lfs_config.is_lfs_running() is False
    assert lfs_config.is_lfs_running() is True
    assert lfs_config.is_lfs_running() is False
