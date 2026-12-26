"""Laps are kept by circuit, car and stint, and nothing is ever lost on the way there."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

from lfs_telemetry.telemetry.catalog import CaptureInfo
from lfs_telemetry.telemetry.csv_meta import KIND_IMPORT, KIND_SESSION, read_preamble
from lfs_telemetry.telemetry.lap_files import LapFileSet, StreamedCsv, recover_unfinished_laps
from lfs_telemetry.telemetry.lap_folders import (
    folders_in,
    is_folder_name,
    lap_folder,
    move_files,
    plan_tidy,
    remove_spent,
    workspace_of,
)
from lfs_telemetry.telemetry.lap_slicer import LapRecord
from tests._capture_sim import data_rows

SCHEMA, HEADER = "# lfs-telemetry telemetry schema=3\n", "time_ms,car,ctx_track\n"


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def _capture(path: Path, **facts) -> CaptureInfo:
    """A capture on disk, and what the catalog says of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(path.name, encoding="utf-8")
    values = {
        "schema_version": "3",
        "car": "XFG",
        "track": "BL1",
        "samples": 10,
        "lap_time_s": 90.0,
        "distance_m": 3000.0,
        "file_size_bytes": 10,
        "mtime": 0.0,
        **facts,
    }
    return CaptureInfo(path=path, **values)


# ---------------------------------------------------------------------------
# Where a lap goes
# ---------------------------------------------------------------------------


def test_a_lap_goes_by_circuit_car_and_the_start_of_its_stint(tmp_path):
    folder = lap_folder(tmp_path, "XFG", "BL1", "20261226-101530")
    assert folder == tmp_path / "BL1" / "XFG" / "2026-12-26 10-15-30"
    # Without InSim nobody knows the circuit; an import has a name and no date.
    assert lap_folder(tmp_path, "FBM", None, "20261226-101530").parts[-3:-1] == ("unknown", "FBM")
    assert lap_folder(tmp_path, "XFG", "BL1", "my replay. ").name == "my replay"


def test_a_workspace_inside_the_folders_does_not_repeat_them(tmp_path):
    circuit, car = tmp_path / "bl1", tmp_path / "BL1" / "XFG"
    now = "2026-12-26 10-15-30"

    def inside(root: Path, track: str = "BL1") -> str:
        return lap_folder(root, "XFG", track, "20261226-101530").relative_to(root).as_posix()

    assert inside(circuit) == f"XFG/{now}"
    assert inside(car) == now
    assert inside(car / "2026-12-20 09-00-00") == now
    # Another circuit gets its own folders, still inside the workspace that is open.
    assert inside(circuit, "SO1") == f"SO1/XFG/{now}"
    assert inside(car, "SO1") == f"SO1/XFG/{now}"


def test_a_capture_file_tells_its_workspace(tmp_path):
    name = "stint_20261226-101530_XFG_BL1_lap01.csv"
    lap = lap_folder(tmp_path, "XFG", "BL1", "20261226-101530") / name
    assert workspace_of(lap) == tmp_path
    # Whatever the user calls the last folder.
    assert workspace_of(tmp_path / "BL1" / "XFG" / "Best" / name) == tmp_path
    for other in (tmp_path / name, tmp_path / "XFG" / "Best" / name, Path("/x/a__b.csv")):
        assert workspace_of(other) == other.parent


@pytest.mark.parametrize("name", ["Race pace", "Sofía 2", "BL1.old", "com", "console", "año"])
def test_names_windows_takes_for_a_folder(name):
    assert is_folder_name(name)


@pytest.mark.parametrize(
    "name",
    ["", " ", " a", "a ", "a.", ".", "..", "a/b", "a\\b", "C:", "a?", "CON", "lpt1.txt", "\t"],
)
def test_names_windows_changes_or_refuses(name):
    assert not is_folder_name(name)


def test_folders_come_after_the_one_that_holds_them(tmp_path):
    for name in ("b/z", "A/x/y", ".git/objects"):
        (tmp_path / name).mkdir(parents=True)
    (tmp_path / "file.csv").write_text("", encoding="utf-8")
    assert [p.relative_to(tmp_path).as_posix() for p in folders_in(tmp_path)] == [
        "A",
        "b",
        "A/x",
        "A/x/y",
        "b/z",
    ]
    assert folders_in(tmp_path / "missing") == []


# ---------------------------------------------------------------------------
# While a capture writes
# ---------------------------------------------------------------------------


def _record(index: int, *, complete: bool = True) -> LapRecord:
    return LapRecord(
        index=index,
        start_row=0,
        begins="crossing",
        rows=2,
        complete=complete,
        lap_time_ms=90_000 if complete else None,
        first_time_ms=1000,
        last_time_ms=1010,
    )


def _writer(root: Path, **options) -> LapFileSet:
    files = LapFileSet(
        root, "stint", schema_line=SCHEMA, header_line=HEADER, in_folders=True, **options
    )
    files.car, files.track = "XFG", "BL1"
    return files


def _drive(files: LapFileSet, index: int, stint: str = "20261226-101530") -> None:
    for time_ms in (1000, 1010):
        files.write(index, f"{time_ms},{files.car},{files.track or ''}\n", stint_started=stint)


def test_each_lap_goes_to_its_folder_when_it_ends(tmp_path):
    files = _writer(tmp_path)
    _drive(files, 1)
    # Until then it is a temporary file of the workspace, which no list shows.
    assert _files(tmp_path) == ["stint_20261226-101530_lap01.csv.part"]
    first = files.seal(_record(1))
    folder = tmp_path / "BL1" / "XFG" / "2026-12-26 10-15-30"
    assert first == folder / "stint_20261226-101530_XFG_BL1_lap01.csv"
    # The user tidied up meanwhile: the folder is made again for the next lap.
    first.unlink()
    folder.rmdir()
    _drive(files, 2)
    second = files.seal(_record(2))
    # Another car in the same capture is another stint, in another folder.
    files.car = "FBM"
    _drive(files, 3, "20261226-104501")
    files.seal(_record(3))
    files.close()
    assert _files(tmp_path) == [
        "BL1/FBM/2026-12-26 10-45-01/stint_20261226-104501_FBM_BL1_lap03.csv",
        second.relative_to(tmp_path).as_posix(),
    ]


def test_two_captures_of_the_same_second_keep_all_their_laps(tmp_path):
    laps = []
    for _ in range(3):
        files = _writer(tmp_path)
        _drive(files, 1)
        laps.append(files.seal(_record(1)))
    assert [lap.parent.name for lap in laps] == [
        "2026-12-26 10-15-30",
        "2026-12-26 10-15-30 (2)",
        "2026-12-26 10-15-30 (3)",
    ]
    assert len({lap.name for lap in laps}) == 1 and all(lap.is_file() for lap in laps)


def test_a_lap_cut_by_a_kill_gets_the_folder_it_was_going_to(tmp_path):
    files = _writer(tmp_path)
    _drive(files, 1)
    done = files.seal(_record(1))
    files.track = None  # the first rows of a lap may come before InSim names the circuit
    files.write(2, "1000,XFG,\n", stint_started="20261226-101530")
    files.write(2, "1010,XFG,BL1\n", stint_started="20261226-101530")
    files.write(2, "1020,XF", stint_started="20261226-101530")  # half a row
    files.close(keep_parts=True)

    (cut,) = recover_unfinished_laps(tmp_path, in_folders=True)
    assert cut == done.with_name("stint_20261226-101530_XFG_BL1_lap02.csv")
    assert _files(tmp_path) == sorted(p.relative_to(tmp_path).as_posix() for p in (done, cut))
    assert len(data_rows(cut)) == 2
    meta = read_preamble(cut).meta
    assert (meta["track"], meta["complete"], meta["samples"]) == ("BL1", False, 2)


def test_a_whole_lap_that_could_not_be_moved_is_still_a_whole_lap(tmp_path, monkeypatch):
    files = _writer(tmp_path)
    _drive(files, 1)
    (tmp_path / "BL1").write_text("in the way", encoding="utf-8")
    with pytest.raises(OSError):
        files.seal(_record(1))
    files.close()
    (tmp_path / "BL1").unlink()

    (lap,) = recover_unfinished_laps(tmp_path, in_folders=True)
    assert lap.parent == tmp_path / "BL1" / "XFG" / "2026-12-26 10-15-30"
    meta = read_preamble(lap).meta
    assert (meta["complete"], meta["lap_time_ms"], meta["samples"]) == (True, 90_000, 2)


@pytest.mark.skipif(sys.platform != "win32", reason="elsewhere an open file can be deleted")
def test_the_lap_of_a_capture_that_is_running_is_left_alone(tmp_path):
    part = tmp_path / "stint_20261226-101530_lap01.csv.part"
    running = StreamedCsv(part, SCHEMA, HEADER, {"kind": "lap", "car": "XFG", "track": "BL1"})
    running.write("1000,XFG,BL1\n")
    running.flush()
    before = part.read_bytes()
    assert recover_unfinished_laps(tmp_path, in_folders=True) == []
    assert part.read_bytes() == before
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == [part]
    running.write("1010,XFG,BL1\n")
    running.close()
    assert len(recover_unfinished_laps(tmp_path, in_folders=True)) == 1


# ---------------------------------------------------------------------------
# Putting earlier captures in order
# ---------------------------------------------------------------------------


def _plan(root: Path, captures: list[CaptureInfo]) -> dict[str, tuple[str, list[str], bool]]:
    return {
        move.source.relative_to(root).as_posix(): (
            move.target.relative_to(root).as_posix(),
            sorted(file.name for file in move.files),
            move.ours,
        )
        for move in plan_tidy(root, captures).moves
    }


def test_the_captures_of_earlier_versions_are_told_where_they_belong(tmp_path):
    old = tmp_path / "stint_20261224-094916"
    captures = [
        # A capture with its whole-session file: it goes with the laps cut from it.
        _capture(old / "stint_20261224-094916.csv", kind=KIND_SESSION, lap_time_s=None),
        _capture(old / "stint_20261224-094916_20261224-094921_XFG_BL1_lap00.csv", complete=False),
        _capture(old / "stint_20261224-094916_20261224-094921_XFG_BL1_lap01.csv"),
        # A folder the user named, with laps that know their date.
        _capture(
            tmp_path / "Level 5" / "race_20261219-235120_FBM_SO1_lap01.csv", car="FBM", track="SO1"
        ),
        # An imported lap goes by the name of its replay.
        _capture(tmp_path / "duel_raf_laps" / "raf_Ana_BL1_XFG_lap01.csv", kind=KIND_IMPORT),
        _capture(tmp_path / "raf_Eva_BL1_XFG_lap01.csv", kind=KIND_IMPORT),
    ]
    assert _plan(tmp_path, captures) == {
        "stint_20261224-094916": (
            "BL1/XFG/2026-12-24 09-49-21",
            [c.path.name for c in captures[:3]],
            True,
        ),
        "Level 5": ("SO1/FBM/2026-12-19 23-51-20", [captures[3].path.name], False),
        "duel_raf_laps": ("BL1/XFG/duel", [captures[4].path.name], True),
        ".": ("BL1/XFG/raf_Eva_BL1_XFG", [captures[5].path.name], True),
    }


def test_laps_without_a_date_in_their_name_go_by_when_they_were_driven(tmp_path):
    began = time.mktime((2026, 7, 5, 10, 59, 53, 0, 0, -1))
    captures = [
        _capture(tmp_path / "x" / f"run_lap{n:02d}.csv", created=began + 90.0 * n, duration_s=90.0)
        for n in (2, 1, 3)
    ]
    # The three are one stint: it began with the first of them.
    assert _plan(tmp_path, captures)["x"][0] == "BL1/XFG/2026-07-05 10-59-53"


def test_what_is_in_its_folder_or_unknown_or_unread_stays(tmp_path):
    captures = [
        _capture(tmp_path / "BL1" / "XFG" / "Best laps" / "a_20261224-094921_XFG_BL1_lap01.csv"),
        _capture(tmp_path / "old" / "nobody_lap01.csv", car=None),
        _capture(tmp_path / "old" / "nowhere_lap01.csv", track=None),
        _capture(tmp_path / "old" / "later_lap01.csv", car=None, track=None, pending=True),
    ]
    plan = plan_tidy(tmp_path, captures)
    assert plan.moves == [] and plan.leftovers == []
    assert plan.unknown == [captures[1].path, captures[2].path]


def test_folders_left_with_nothing_recorded_are_found_and_removed(tmp_path):
    for name in ("stint_20261224-094916", "_overlay", "mine", "race_20261224-094916_2"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "live.json").write_text("{}", encoding="utf-8")
        (tmp_path / name / ".stop").write_text("stop", encoding="utf-8")
    note = tmp_path / "race_20261224-094916_2" / "notes.txt"
    note.write_text("keep", encoding="utf-8")
    plan = plan_tidy(tmp_path, [])
    # Not the folder the user made, nor the one with something of the user in it.
    assert [folder.name for folder in plan.leftovers] == ["_overlay", "stint_20261224-094916"]
    assert all(remove_spent(tmp_path, folder) for folder in plan.leftovers)
    assert not remove_spent(tmp_path, note.parent) and not remove_spent(tmp_path, tmp_path / "mine")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["mine", "race_20261224-094916_2"]
    assert note.exists() and (tmp_path / "mine" / "live.json").exists()


def test_moving_never_replaces_a_file_and_cleans_up_after_itself(tmp_path):
    old = tmp_path / "stint_20261224-094916"
    laps = [_capture(old / f"stint_20261224-094921_XFG_BL1_lap{n:02d}.csv").path for n in (1, 2)]
    (old / "live.json").write_text("{}", encoding="utf-8")
    (move,) = plan_tidy(tmp_path, [_capture(lap) for lap in laps]).moves
    taken = move.target / laps[1].name
    taken.parent.mkdir(parents=True)
    taken.write_text("already there", encoding="utf-8")

    result = move_files(tmp_path, [*move.moves(), (tmp_path / "gone.csv", tmp_path / "x.csv")])
    assert result.moved == {laps[0]: move.target / laps[0].name}
    assert isinstance(result.failed[laps[1]], FileExistsError)
    assert isinstance(result.failed[tmp_path / "gone.csv"], FileNotFoundError)
    assert taken.read_text(encoding="utf-8") == "already there" and laps[1].exists()
    assert old.is_dir(), "a lap is still in it"

    taken.unlink()
    assert not move_files(tmp_path, [(laps[1], taken)]).failed
    assert not old.exists() and len(_files(tmp_path)) == 2


def test_an_emptied_stint_takes_its_car_and_circuit_with_it(tmp_path):
    laps = [
        _capture(tmp_path / track / "XFG" / "2026-12-24 09-49-21" / f"{track}_lap01.csv").path
        for track in ("BL1", "SO1")
    ]
    other = _capture(tmp_path / "SO1" / "FBM" / "2026-12-24 09-49-21" / "x_lap01.csv").path
    best = tmp_path / "Best"
    result = move_files(tmp_path, [(lap, best / lap.name) for lap in laps])
    assert len(result.moved) == 2
    assert _files(tmp_path) == [
        "Best/BL1_lap01.csv",
        "Best/SO1_lap01.csv",
        other.relative_to(tmp_path).as_posix(),
    ]
    assert not (tmp_path / "BL1").exists() and not (tmp_path / "SO1" / "XFG").exists()
    # A folder of the user's own stays, empty or not, and so does the workspace.
    move_files(tmp_path, [(best / lap.name, tmp_path / lap.name) for lap in laps])
    assert best.is_dir() and os.listdir(best) == []
    move_files(tmp_path / "SO1", [(other, tmp_path / "SO1" / other.name)])
    assert (tmp_path / "SO1").is_dir() and not (tmp_path / "SO1" / "FBM").exists()
