"""The settings of Crew Chief that Studio shows and changes.

Crew Chief keeps them in one JSON file per profile, made to be read and
edited by hand: ``{"userSettings": {"enable_spotter": true, ...}}``, with a
help text under ``#name`` next to each. It reads the active profile when it
opens and may write it while it is open, so nothing is written here unless
Crew Chief is closed.

Only the lines that change are touched. The result is read back and
compared before it takes the place of the file, and a copy of the file as it
was goes to Studio's data folder.

Volume, voices, buttons and speech recognition are not in the profile. They
stay in the window of Crew Chief. So do the settings that LFS sends no data
for (damage, tyre wear, locked and spinning wheels): they would do nothing.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from ..user_dirs import data_dir, documents_dir

_DEFAULT = "defaultSettings.json"
_BACKUPS = 5
#: Crew Chief hides the games that are not in this list. Empty, it shows them all.
#: The list it is installed with has no LFS.
_GAMES = "limit_available_games"
_LFS_NAMES = frozenset({"lfs", "live for speed", "live_for_speed"})


class ProfileError(Exception):
    """The profile could not be read, or not changed safely."""


@dataclass(frozen=True, slots=True)
class Option:
    """One setting, by the name it has in the profile."""

    key: str
    #: The lowest and the highest number it takes, or ``None`` for yes or no.
    span: tuple[int, int] | None = None

    def accepts(self, value: object) -> bool:
        if self.span is None:
            return isinstance(value, bool)
        if not isinstance(value, int) or isinstance(value, bool):
            return False
        return self.span[0] <= value <= self.span[1]


#: 0 is never and 10 as often as possible, for every "how often" of Crew Chief.
OFTEN = (0, 10)
OPTIONS: dict[str, Option] = {
    option.key: option
    for option in (
        Option("run_immediately"),
        Option("minimize_on_startup"),
        Option("enable_spotter"),
        Option("enable_gap_messages"),
        Option("enable_fuel_messages"),
        Option("enable_yellow_flag_messages"),
        Option("enable_blue_flag_messages"),
        Option("enable_tyre_temp_warnings"),
        Option("frequency_of_gap_ahead_reports", OFTEN),
        Option("frequency_of_gap_behind_reports", OFTEN),
        Option("frequency_of_player_race_lap_time_reports", OFTEN),
        Option("frequency_of_player_prac_and_qual_lap_time_reports", OFTEN),
        Option("frequency_of_race_sector_delta_reports", OFTEN),
        Option("frequency_of_overtaking_messages", OFTEN),
        Option("frequency_of_being_overtaken_messages", OFTEN),
        Option("frequency_of_pearls_of_wisdom", OFTEN),
        Option("use_metric"),
        Option("use_fahrenheit"),
        Option("use_sweary_messages"),
    )
}


def folder() -> Path:
    """Where Crew Chief keeps the profiles of this user."""
    return documents_dir() / "CrewChiefV4" / "Profiles"


def _chosen() -> str:
    """The file name of the profile in use, from the settings of its last version run."""
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        return ""
    try:
        files = list((Path(base) / "Britton_IT_Ltd").glob("CrewChiefV4*/*/user.config"))
        newest = max(files, key=lambda path: path.stat().st_mtime, default=None)
        if newest is None:
            return ""
        for setting in ElementTree.parse(newest).getroot().iter("setting"):
            if setting.get("name") == "current_settings_profile":
                name = (setting.findtext("value") or "").strip()
                return name if re.fullmatch(r'[^\\/:*?"<>|]+\.json', name) else ""
    except (OSError, ElementTree.ParseError):
        pass
    return ""


def active() -> Path | None:
    """The profile Crew Chief opens with. ``None`` until it has been opened once."""
    for name in (_chosen(), _DEFAULT):
        path = folder() / name
        if name and path.is_file():
            return path
    return None


def _settings(text: str) -> dict[str, Any]:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ProfileError(f"not a profile of Crew Chief: {exc}") from exc
    settings = data.get("userSettings") if isinstance(data, dict) else None
    if not isinstance(settings, dict):
        raise ProfileError("not a profile of Crew Chief: no userSettings")
    return settings


def read(path: Path) -> dict[str, Any]:
    """The settings of a profile, without the help texts."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ProfileError(str(exc)) from exc
    return {key: value for key, value in _settings(text).items() if not key.startswith("#")}


def shows_lfs(settings: Mapping[str, Any]) -> bool:
    """Whether LFS is among the games this profile offers."""
    games = [name.strip().lower() for name in str(settings.get(_GAMES) or "").split(",")]
    games = [name for name in games if name]
    return not games or any(name in _LFS_NAMES for name in games)


def _replaced(text: str, key: str, value: object) -> str:
    """``text`` with another value on the line of ``key``, which must be one line."""
    line = re.compile(
        rf'^([ \t]*{re.escape(json.dumps(key))}[ \t]*:[ \t]*)("(?:[^"\\]|\\.)*"|[^\s",]+)(?=[ \t]*,?\r?$)',
        re.MULTILINE,
    )
    written = json.dumps(value, ensure_ascii=False)
    changed, count = line.subn(lambda match: match.group(1) + written, text)
    if count != 1:
        raise ProfileError(f"{key} is not on a line of its own")
    return changed


def _keep(path: Path, original: bytes) -> None:
    """Put a copy of the file as it was aside, and drop the oldest ones."""
    store = data_dir() / "crew-chief"
    store.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (store / f"{path.stem}-{stamp}.json").write_bytes(original)
    # The time stamp sorts by itself. Another profile keeps copies of its own.
    pattern = re.compile(rf"{re.escape(path.stem)}-\d{{8}}-\d{{6}}\.json")
    copies = sorted(copy for copy in store.iterdir() if pattern.fullmatch(copy.name))
    for old in copies[:-_BACKUPS]:
        old.unlink(missing_ok=True)


def write(path: Path, changes: Mapping[str, bool | int]) -> bool:
    """Put ``changes`` in the profile, and LFS in its list of games if it is missing.

    Returns whether the file changed. Only for a Crew Chief that is closed.
    A setting its version does not have is left out.
    """
    try:
        original = path.read_bytes()
        text = original.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise ProfileError(str(exc)) from exc
    before = _settings(text.removeprefix("\ufeff"))
    wanted: dict[str, object] = {}
    for key, value in changes.items():
        option = OPTIONS.get(key)
        if option is None or not option.accepts(value):
            raise ProfileError(f"{key} cannot be set to {value!r}")
        if key in before and (
            before[key] != value or isinstance(before[key], bool) != isinstance(value, bool)
        ):
            wanted[key] = value
    if not shows_lfs(before):
        wanted[_GAMES] = f"{before[_GAMES]},LFS"
    if not wanted:
        return False
    after = text
    for key, new in wanted.items():
        after = _replaced(after, key, new)
    if _settings(after.removeprefix("\ufeff")) != {**before, **wanted}:
        raise ProfileError("the changed profile does not read back as expected")
    draft = path.with_suffix(".lfsre-tmp")  # not .json: Crew Chief lists those as profiles
    try:
        _keep(path, original)
        draft.write_bytes(after.encode("utf-8"))
        os.replace(draft, path)
    except OSError as exc:
        raise ProfileError(str(exc)) from exc
    finally:
        draft.unlink(missing_ok=True)
    return True
