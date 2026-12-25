"""Studio changes a few settings of Crew Chief, and nothing else in its file."""

from __future__ import annotations

import json
import os

import pytest

from lfs_telemetry.app import crew_chief_profile as profile
from lfs_telemetry.app.crew_chief_profile import OPTIONS, ProfileError, _chosen
from lfs_telemetry.user_dirs import data_dir

_INSTALLED = "ACC,AMS2,IRACING,RF1,RF2"  # the list it comes with has no LFS


def _file(games: str = "") -> str:
    """A profile as Crew Chief writes it: indented, CRLF, a help text after each setting."""
    settings = {
        "enable_spotter": True,
        "#enable_spotter": 'The spotter. "enable_spotter": false turns it off, ok?',
        "frequency_of_gap_ahead_reports": 7,
        "#frequency_of_gap_ahead_reports": "0 (never) to 10",
        "lfs_spotter_car_length": 4.5,
        "limit_available_games": games,
        "nombre_del_piloto": 'Ñandú \\ "Tío"',
        "run_immediately": False,
        "use_metric": True,
    }
    text = json.dumps({"userSettings": settings}, indent=2, ensure_ascii=False)
    return text.replace("\n", "\r\n")


@pytest.fixture
def saved(tmp_path):
    path = tmp_path / "Profiles" / "defaultSettings.json"
    path.parent.mkdir()
    path.write_bytes(_file().encode("utf-8"))
    return path


def test_only_the_lines_of_the_changes_are_touched_and_a_copy_is_kept(saved):
    original = saved.read_bytes()
    changes = {"enable_spotter": False, "frequency_of_gap_ahead_reports": 10, "use_metric": True}
    assert profile.write(saved, changes)

    before, after = original.split(b"\r\n"), saved.read_bytes().split(b"\r\n")
    assert len(before) == len(after)
    assert [new for old, new in zip(before, after, strict=True) if old != new] == [
        b'    "enable_spotter": false,',
        b'    "frequency_of_gap_ahead_reports": 10,',
    ]
    settings = profile.read(saved)
    assert settings["enable_spotter"] is False and settings["frequency_of_gap_ahead_reports"] == 10
    assert not any(key.startswith("#") for key in settings)
    (copy,) = (data_dir() / "crew-chief").iterdir()
    assert copy.read_bytes() == original
    assert [path.name for path in saved.parent.iterdir()] == ["defaultSettings.json"]


def test_nothing_is_written_when_nothing_changes(saved):
    original, stamp = saved.read_bytes(), saved.stat().st_mtime_ns
    assert not profile.write(saved, {"enable_spotter": True, "run_immediately": False})
    assert not profile.write(saved, {})
    assert saved.read_bytes() == original and saved.stat().st_mtime_ns == stamp
    assert not (data_dir() / "crew-chief").exists()


@pytest.mark.parametrize(
    ("games", "shown"),
    [
        ("", True),  # no list: every game, as in an installation of some years
        ("LFS", True),
        ("ACC, lfs ,RF2", True),
        ("ACC,Live For Speed", True),
        (_INSTALLED, False),
        ("ACC,LFSX", False),
    ],
)
def test_lfs_joins_the_list_of_games_only_when_it_is_missing(saved, games, shown):
    saved.write_bytes(_file(games).encode("utf-8"))
    assert profile.shows_lfs(profile.read(saved)) == shown
    assert profile.write(saved, {}) != shown
    after = profile.read(saved)
    assert profile.shows_lfs(after)
    assert after["limit_available_games"] == (games if shown else f"{games},LFS")


def test_a_setting_its_version_does_not_have_is_left_out(saved):
    assert "use_fahrenheit" not in profile.read(saved)
    assert not profile.write(saved, {"use_fahrenheit": True})
    assert "use_fahrenheit" not in profile.read(saved)


@pytest.mark.parametrize(
    "changes",
    [
        {"lfs_insim_port": 1},  # not one of ours to change
        {"enable_spotter": 1},
        {"frequency_of_gap_ahead_reports": True},
        {"frequency_of_gap_ahead_reports": 11},
        {"frequency_of_gap_ahead_reports": -1},
        {"frequency_of_gap_ahead_reports": 5.5},
    ],
)
def test_a_value_crew_chief_would_not_take_is_refused(saved, changes):
    original = saved.read_bytes()
    with pytest.raises(ProfileError, match="cannot be set"):
        profile.write(saved, changes)
    assert saved.read_bytes() == original


@pytest.mark.parametrize(
    "text",
    ["", "{", "[]", '{"userSettings": 3}', '{"userSettings": {"enable_spotter": true}}'],
)
def test_a_file_that_is_not_as_expected_stays_as_it_is(saved, text):
    """The last one is a good profile on a single line: not how Crew Chief writes it."""
    saved.write_text(text, encoding="utf-8")
    with pytest.raises(ProfileError):
        profile.write(saved, {"enable_spotter": False})
    assert saved.read_text(encoding="utf-8") == text
    assert not (data_dir() / "crew-chief").exists()


def test_a_disk_that_fails_leaves_the_profile_whole(saved, monkeypatch):
    original = saved.read_bytes()

    def fail(*_args):
        raise PermissionError("locked")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(ProfileError, match="locked"):
        profile.write(saved, {"enable_spotter": False})
    assert saved.read_bytes() == original
    assert [path.name for path in saved.parent.iterdir()] == ["defaultSettings.json"]


def test_the_last_five_copies_of_each_profile_are_kept(saved, monkeypatch):
    other = saved.with_name("defaultSettings-night.json")
    other.write_bytes(saved.read_bytes())
    clock = iter(f"20261225-1900{second:02d}" for second in range(20))
    monkeypatch.setattr(profile.time, "strftime", lambda _format: next(clock))
    for turn in range(7):
        assert profile.write(saved, {"enable_spotter": bool(turn % 2)})
    assert profile.write(other, {"enable_spotter": False})
    names = sorted(path.name for path in (data_dir() / "crew-chief").iterdir())
    assert names == [
        *(f"defaultSettings-20261225-1900{second:02d}.json" for second in range(2, 7)),
        "defaultSettings-night-20261225-190007.json",
    ]


def test_the_profile_in_use_is_the_one_crew_chief_says(saved, tmp_path, monkeypatch):
    monkeypatch.setattr(profile, "folder", lambda: saved.parent)
    monkeypatch.setattr(profile, "_chosen", _chosen)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert profile.active() == saved, "nothing says otherwise"

    mine = saved.with_name("de noche.json")
    mine.write_bytes(saved.read_bytes())
    base = tmp_path / "Britton_IT_Ltd" / "CrewChiefV4.exe_Url_abc"
    for age, version, name in (
        (100, "4.19.1.24", "defaultSettings.json"),
        (0, "4.19.6.2", "de noche.json"),
    ):
        config = base / version / "user.config"
        config.parent.mkdir(parents=True)
        config.write_text(
            "<configuration><userSettings><CrewChiefV4.Properties.Settings>"
            f'<setting name="current_settings_profile"><value>{name}</value></setting>'
            "</CrewChiefV4.Properties.Settings></userSettings></configuration>",
            encoding="utf-8",
        )
        moment = 1_800_000_000 - age
        os.utime(config, (moment, moment))
    assert profile.active() == mine
    mine.unlink()
    assert profile.active() == saved, "as Crew Chief does with a profile that is gone"
    config.write_text(config.read_text("utf-8").replace("de noche", "../otro"), encoding="utf-8")
    assert profile.active() == saved
    saved.unlink()
    assert profile.active() is None, "never opened"


def test_every_setting_on_offer_is_yes_or_no_or_a_whole_number():
    assert len(OPTIONS) == 19
    for option in OPTIONS.values():
        assert option.accepts(True) == (option.span is None)
        assert option.accepts(5) == (option.span is not None)
        assert not option.accepts("5") and not option.accepts(None)
