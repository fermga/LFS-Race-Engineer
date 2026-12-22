"""Unit tests for the workbook data model.

Pure-Python: does not require Qt/PySide6 for the schema-level checks,
but the I/O helpers happen to touch ``QStandardPaths`` only inside
:func:`user_workbooks_dir`, which we cover separately and skip when
PySide6 isn't present.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lfs_telemetry.studio.workbooks import (
    COMPONENT_TYPES,
    SCHEMA_VERSION,
    Component,
    Workbook,
    WorkbookError,
    Worksheet,
    builtin_template,
    builtin_template_names,
    default_workbook,
    is_builtin_template_name,
    load_workbook,
    save_user_workbook,
    save_workbook,
    user_workbook_path,
    workbook_filename,
)

# ---------------------------------------------------------------------------
# Component / Worksheet / Workbook validation
# ---------------------------------------------------------------------------


def test_component_rejects_unknown_type():
    with pytest.raises(ValueError):
        Component(type="not-a-real-type", title="x")


def test_component_rejects_non_str_channels():
    with pytest.raises(TypeError):
        Component(type="graph", title="x", channels=[1, 2, 3])


def test_component_default_id_is_unique():
    a = Component(type="graph", title="a")
    b = Component(type="graph", title="b")
    assert a.id and b.id
    assert a.id != b.id


def test_component_roundtrip():
    c = Component(
        type="graph",
        title="Throttle + Brake",
        channels=["throttle", "brake"],
        options={"overlay": True, "normalize": False},
    )
    restored = Component.from_dict(c.to_dict())
    assert restored == c


def test_worksheet_drops_invalid_components(caplog):
    raw = {
        "title": "Mixed",
        "components": [
            {"type": "graph", "title": "ok", "channels": ["throttle"]},
            {"type": "bogus", "title": "skip me", "channels": []},
        ],
    }
    ws = Worksheet.from_dict(raw)
    assert len(ws.components) == 1
    assert ws.components[0].title == "ok"


def test_workbook_rejects_future_schema():
    raw = {"name": "Future", "schema_version": SCHEMA_VERSION + 99, "worksheets": []}
    with pytest.raises(ValueError):
        Workbook.from_dict(raw)


def test_workbook_roundtrip_json(tmp_path: Path):
    wb = default_workbook()
    target = tmp_path / "wb.json"
    save_workbook(wb, target)
    assert target.exists()
    restored = load_workbook(target)
    assert restored.name == wb.name
    assert [w.title for w in restored.worksheets] == [w.title for w in wb.worksheets]
    # Component ids survive the round-trip.
    for orig_ws, new_ws in zip(wb.worksheets, restored.worksheets, strict=True):
        assert [c.id for c in orig_ws.components] == [c.id for c in new_ws.components]


def test_save_workbook_is_atomic_tmp_cleaned(tmp_path: Path):
    wb = Workbook(name="t", worksheets=[Worksheet(title="t")])
    target = tmp_path / "sub" / "wb.json"
    save_workbook(wb, target)
    # .tmp staging file must have been replaced, not left behind.
    assert not target.with_suffix(target.suffix + ".tmp").exists()
    assert json.loads(target.read_text("utf-8"))["name"] == "t"


# ---------------------------------------------------------------------------
# Built-in templates
# ---------------------------------------------------------------------------


def test_builtin_template_names_non_empty():
    names = builtin_template_names()
    assert names == ["Default", "Blank"]


def test_each_builtin_template_uses_known_types():
    for name in builtin_template_names():
        wb = builtin_template(name)
        for ws in wb.worksheets:
            for comp in ws.components:
                assert comp.type in COMPONENT_TYPES
                assert comp.title
                if name != "Blank":
                    assert comp.channels


def test_blank_view_starts_with_one_editable_graph():
    (sheet,) = builtin_template("Blank").worksheets
    (chart,) = sheet.components
    assert chart.type == "graph"
    assert chart.channels == []


def test_each_builtin_template_uses_real_channel_names():
    # Catches casing mistakes (e.g. wheel_fl_* vs wheel_FL_*) and
    # typos like ``engine_rpm`` instead of ``rpm`` before they reach
    # the GUI, where they would silently degrade to empty plots.
    from lfs_telemetry.telemetry.channels import CHANNELS

    known = set(CHANNELS)
    offenders: list[tuple[str, str, str, str]] = []
    for name in builtin_template_names():
        for ws in builtin_template(name).worksheets:
            for comp in ws.components:
                for ch in comp.channels:
                    if ch not in known:
                        offenders.append((name, ws.title, comp.title, ch))
    assert not offenders, f"Unknown channels in templates: {offenders}"


def test_builtin_template_returns_fresh_instances():
    a = builtin_template("Default")
    b = builtin_template("Default")
    assert a is not b
    a.worksheets[0].title = "MUTATED"
    assert b.worksheets[0].title != "MUTATED"


def test_unknown_template_raises():
    with pytest.raises(KeyError):
        builtin_template("does not exist")


# ---------------------------------------------------------------------------
# User-dir I/O (depends on PySide6 for QStandardPaths)
# ---------------------------------------------------------------------------


def test_save_user_workbook_lands_in_workbooks_dir(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    wb = Workbook(name="My Charts", worksheets=[Worksheet(title="t")])
    path = save_user_workbook(wb)
    assert path.parent == tmp_path
    assert path.name == "My Charts.json"
    assert wb_mod.list_user_workbooks() == [path]


def test_save_user_workbook_sanitises_filename(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    wb = Workbook(name="Brakes/Rear?*", worksheets=[Worksheet(title="t")])
    path = save_user_workbook(wb)
    assert "/" not in path.name
    assert "?" not in path.name
    assert "*" not in path.name


# ---------------------------------------------------------------------------
# ERR-51 (c): file names and identity
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "filename"),
    [
        ("Suspensión", "Suspensión.json"),  # letters of any alphabet are kept
        ("Tyres (wet)", "Tyres (wet).json"),
        ("A/B", "A_B.json"),
        ("A:B", "A_B.json"),
        ("  ..x.. ", "x.json"),
        ("", "workbook.json"),
        ("CON", "_CON.json"),  # device names Windows reserves
        ("nul", "_nul.json"),
        ("com1.backup", "_com1.backup.json"),
    ],
)
def test_workbook_filename(name, filename):
    assert workbook_filename(name) == filename


def test_workbook_filename_has_a_bounded_length():
    assert len(workbook_filename("a" * 500)) <= 130


def test_save_user_workbook_to_an_explicit_file(tmp_path, monkeypatch):
    from lfs_telemetry.studio import workbooks as wb_mod

    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: tmp_path)
    target = tmp_path / "Copy of Mine.json"
    wb = Workbook(name="Mine", worksheets=[Worksheet(title="t")])

    assert save_user_workbook(wb, target) == target

    # The file given wins over the file the name would map to.
    assert [p.name for p in tmp_path.iterdir()] == ["Copy of Mine.json"]
    assert user_workbook_path("Mine") == tmp_path / "Mine.json"


@pytest.mark.parametrize(
    ("name", "reserved"),
    [
        ("Default", True),
        (" default ", True),
        ("Blank", True),
        ("Chassis _ Aero", False),  # the old template no longer occupies the name
        ("Suspensión", False),
        ("My default", False),
    ],
)
def test_builtin_template_names_are_reserved(name, reserved):
    assert is_builtin_template_name(name) is reserved


# ---------------------------------------------------------------------------
# ERR-51 (f): loading validates the shape of the file
# ---------------------------------------------------------------------------


def _component(**fields):
    return {"name": "x", "worksheets": [{"title": "T", "components": [fields]}]}


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ({"name": "x", "worksheets": ["oops"]}, "worksheet 1 must be an object"),
        ({"name": "x", "worksheets": {"a": 1}}, "'worksheets' must be a list"),
        ({"name": "x", "schema_version": None, "worksheets": []}, "'schema_version'"),
        ({"name": "x", "schema_version": "1", "worksheets": []}, "'schema_version'"),
        ({"name": "x", "schema_version": True, "worksheets": []}, "'schema_version'"),
        ({"name": 3, "worksheets": []}, "'name' must be text"),
        (_component(type="graph", title="c", channels="abc"), "'channels' must be a list"),
        (_component(type="graph", title="c", channels=[1, 2]), "'channels' must be a list"),
        (_component(type="graph", title="c", options=[1]), "'options' must be an object"),
        (_component(title="no type"), "'type' must be text"),
        ({"name": "x", "worksheets": [{"title": "T", "components": ["c"]}]}, "must be an object"),
        ({"name": "x", "worksheets": [{"title": "T", "components": 5}]}, "'components'"),
        ([1, 2], "a workbook must be an object"),
    ],
)
def test_a_malformed_workbook_is_rejected_with_a_message(raw, message):
    with pytest.raises(WorkbookError) as excinfo:
        Workbook.from_dict(raw)
    assert message in str(excinfo.value)


def test_text_is_not_taken_for_a_list_of_channels():
    # "abc" used to load as the three channels 'a', 'b' and 'c'.
    with pytest.raises(WorkbookError) as excinfo:
        Workbook.from_dict(_component(type="graph", title="Speed", channels="abc"))
    assert "worksheet 1 'T', component 1" in str(excinfo.value)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("{not json", "is not valid JSON"),
        ("[1, 2]", "is not a workbook"),
        ('{"name": "x", "worksheets": ["oops"]}', "worksheet 1 must be an object"),
    ],
)
def test_load_workbook_names_the_file_and_the_problem(tmp_path: Path, text, message):
    path = tmp_path / "Broken.json"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(WorkbookError) as excinfo:
        load_workbook(path)

    assert "Broken.json" in str(excinfo.value)
    assert message in str(excinfo.value)


def test_load_workbook_reports_a_missing_file(tmp_path: Path):
    with pytest.raises(WorkbookError) as excinfo:
        load_workbook(tmp_path / "gone.json")
    assert "gone.json" in str(excinfo.value)


def test_a_loaded_workbook_carries_the_current_schema_version():
    wb = Workbook.from_dict({"name": "old", "worksheets": []})  # no version: an old file
    assert wb.schema_version == SCHEMA_VERSION
    assert wb.to_dict()["schema_version"] == SCHEMA_VERSION


def test_duplicate_component_ids_are_made_unique():
    block = {"type": "graph", "title": "a", "id": "same"}
    wb = Workbook.from_dict(
        {
            "name": "x",
            "worksheets": [
                {"title": "one", "components": [dict(block), dict(block)]},
                {"title": "two", "components": [dict(block)]},
            ],
        }
    )
    ids = [c.id for ws in wb.worksheets for c in ws.components]
    assert ids[0] == "same"
    assert len(set(ids)) == 3


def test_an_unknown_component_type_is_skipped_not_fatal():
    # A workbook saved by a newer version still opens.
    wb = Workbook.from_dict(_component(type="hologram", title="future", channels=["speed_ms"]))
    assert wb.worksheets[0].components == []


# ---------------------------------------------------------------------------
# MEJ-12: deleting a saved workbook
# ---------------------------------------------------------------------------


def test_delete_user_workbook_removes_only_files_of_the_user_dir(tmp_path, monkeypatch):
    from lfs_telemetry.studio import workbooks as wb_mod

    folder = tmp_path / "workbooks"
    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: folder)
    mine = save_user_workbook(Workbook(name="Mine", worksheets=[Worksheet(title="t")]))
    outside = tmp_path / "elsewhere.json"
    outside.write_text("{}", encoding="utf-8")

    with pytest.raises(WorkbookError):
        wb_mod.delete_user_workbook(outside)
    assert outside.exists()

    wb_mod.delete_user_workbook(mine)
    assert not mine.exists()
    assert wb_mod.list_user_workbooks() == []

    with pytest.raises(OSError):
        wb_mod.delete_user_workbook(mine)  # already gone
