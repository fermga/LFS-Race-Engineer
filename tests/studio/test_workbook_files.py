"""Saving, reopening and switching workbooks in the Telemetry tab (ERR-51).

A saved workbook is identified by its file. These tests drive the real
tab against a temporary workbooks folder and a per-test settings file,
and "restart" by building a second tab on the same folder and settings.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtWidgets import QInputDialog, QMessageBox

from lfs_telemetry import lfs_paths
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import workbook_tab as wt_mod
from lfs_telemetry.studio.widgets.workbook_tab import WorkbookTab
from lfs_telemetry.studio.workbooks import (
    Workbook,
    Worksheet,
    load_workbook,
    save_user_workbook,
    save_workbook,
)
from tests.studio._workbook_fixtures import (
    FakeLoader,
    all_cards,
    dispose,
    forbid_modal_dialogs,
)

Yes = QMessageBox.StandardButton.Yes
No = QMessageBox.StandardButton.No
Save = QMessageBox.StandardButton.Save
Cancel = QMessageBox.StandardButton.Cancel


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture
def user_dir(tmp_path: Path, monkeypatch) -> Path:
    """An empty folder standing in for the user's workbooks folder."""
    from lfs_telemetry.studio import workbooks as wb_mod

    folder = tmp_path / "workbooks"
    folder.mkdir()
    monkeypatch.setattr(wb_mod, "user_workbooks_dir", lambda: folder)
    return folder


@pytest.fixture
def make_tab(qapp, user_dir):
    """Build workbook tabs that share the folder and the settings."""
    tabs: list[WorkbookTab] = []

    def factory() -> WorkbookTab:
        tab = WorkbookTab(FakeLoader(), SignalBus())
        tabs.append(tab)
        return tab

    yield factory
    for tab in tabs:
        dispose(tab)


class _Dialogs:
    """Scripted answers for the modal dialogs; an unscripted one fails."""

    def __init__(self) -> None:
        self.names: list[tuple[str, bool]] = []  # answers to "Workbook name:"
        self.answers: list[QMessageBox.StandardButton] = []  # answers to questions
        self.name_prompts: list[str] = []  # the text each name prompt suggested
        self.questions: list[str] = []
        self.warnings: list[str] = []


@pytest.fixture
def dialogs(monkeypatch) -> _Dialogs:
    script = _Dialogs()

    def get_text(_parent, _title, _label, *_args, text="", **_kwargs):
        script.name_prompts.append(text)
        if not script.names:
            pytest.fail("a workbook name was asked for, and the test did not expect it")
        return script.names.pop(0)

    def question(_parent, _title, text, *_args, **_kwargs):
        script.questions.append(text)
        if not script.answers:
            pytest.fail(f"unexpected question: {text}")
        return script.answers.pop(0)

    def warning(_parent, _title, text, *_args, **_kwargs):
        script.warnings.append(text)
        return QMessageBox.StandardButton.Ok

    monkeypatch.setattr(QInputDialog, "getText", staticmethod(get_text))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(warning))
    return script


def _pick(tab: WorkbookTab, origin: str) -> None:
    """Choose a workbook in the combo, as the user would."""
    index = tab._wb_combo.findData(origin)
    assert index >= 0, f"{origin} is not listed"
    tab._wb_combo.setCurrentIndex(index)


def _stored_origin() -> str:
    return str(lfs_paths.settings().value("workbooktab/workbook", ""))


# ---------------------------------------------------------------------------
# (b) the origin survives a restart
# ---------------------------------------------------------------------------


def test_a_saved_workbook_is_reopened_and_saved_without_asking(make_tab, dialogs, user_dir):
    tab = make_tab()
    assert tab._origin == "builtin:Default"
    dialogs.names = [("Mine", True)]
    # A template has no file yet: the first Save asks for a name.
    assert tab._save_workbook(prompt_name=False) is True
    assert (user_dir / "Mine.json").is_file()
    assert tab._origin == "user:Mine.json"
    assert tab._wb_combo.currentData() == "user:Mine.json"
    assert _stored_origin() == "user:Mine.json"

    again = make_tab()  # the next launch
    assert again._origin == "user:Mine.json"
    assert again._workbook.name == "Mine"
    assert again._wb_combo.currentData() == "user:Mine.json"
    assert again._dirty is False

    again._workbook.worksheets[0].title = "edited"
    again._mark_dirty()
    # No name is scripted: asking for one would fail the test.
    assert again._save_workbook(prompt_name=False) is True
    assert again._dirty is False
    assert load_workbook(user_dir / "Mine.json").worksheets[0].title == "edited"
    assert sorted(p.name for p in user_dir.iterdir()) == ["Mine.json"]


def test_the_save_choice_of_the_exit_prompt_does_not_ask_for_a_name(make_tab, dialogs, user_dir):
    save_user_workbook(Workbook(name="Mine", worksheets=[Worksheet(title="before")]))
    lfs_paths.settings().setValue("workbooktab/workbook", "user:Mine.json")
    tab = make_tab()
    tab._workbook.worksheets[0].title = "after"
    tab._mark_dirty()
    dialogs.answers = [Save]

    assert tab.flush_on_close(None) is True

    assert dialogs.name_prompts == []
    assert load_workbook(user_dir / "Mine.json").worksheets[0].title == "after"


# ---------------------------------------------------------------------------
# (c) workbooks are identified by file
# ---------------------------------------------------------------------------


def test_an_accented_name_is_saved_under_that_name_and_restored(make_tab, dialogs, user_dir):
    tab = make_tab()
    dialogs.names = [("Suspensión", True)]

    assert tab._save_workbook(prompt_name=True) is True

    assert [p.name for p in user_dir.iterdir()] == ["Suspensión.json"]
    again = make_tab()
    assert again._origin == "user:Suspensión.json"
    assert again._workbook.name == "Suspensión"
    assert again._wb_combo.currentText() == "Suspensión"


def test_a_name_that_is_not_a_file_name_is_adjusted_everywhere(make_tab, dialogs, user_dir):
    tab = make_tab()
    dialogs.names = [("Tyres: wet/dry", True)]

    assert tab._save_workbook(prompt_name=True) is True

    # One name, on disk and on screen: no hidden second identity.
    assert [p.name for p in user_dir.iterdir()] == ["Tyres_ wet_dry.json"]
    assert tab._workbook.name == "Tyres_ wet_dry"
    assert tab._wb_combo.currentText() == "Tyres_ wet_dry"
    assert make_tab()._origin == "user:Tyres_ wet_dry.json"


def test_save_as_asks_before_replacing_another_workbook(make_tab, dialogs, user_dir):
    other = save_user_workbook(Workbook(name="Other", worksheets=[Worksheet(title="theirs")]))
    tab = make_tab()

    # "No" asks for the name again; the user then gives up.
    dialogs.names = [("Other", True), ("", False)]
    dialogs.answers = [No]
    assert tab._save_workbook(prompt_name=True) is False
    assert len(dialogs.questions) == 1
    assert load_workbook(other).worksheets[0].title == "theirs"
    assert tab._origin == "builtin:Default"
    assert tab._workbook.name == tr("Standard view")

    # "Yes" replaces it.
    dialogs.names = [("Other", True)]
    dialogs.answers = [Yes]
    assert tab._save_workbook(prompt_name=True) is True
    assert len(dialogs.questions) == 2
    assert load_workbook(other).worksheets[0].title == tr("Pedals")
    assert tab._origin == "user:Other.json"
    assert [p.name for p in user_dir.iterdir()] == ["Other.json"]


def test_saving_a_workbook_over_itself_needs_no_confirmation(make_tab, dialogs, user_dir):
    save_user_workbook(Workbook(name="Mine", worksheets=[Worksheet(title="w")]))
    tab = make_tab()
    _pick(tab, "user:Mine.json")
    dialogs.names = [("Mine", True)]

    assert tab._save_workbook(prompt_name=True) is True  # "Save as…", same name

    assert dialogs.questions == []
    assert dialogs.name_prompts == ["Mine"]


def test_save_as_refuses_the_name_of_a_template(make_tab, dialogs, user_dir):
    tab = make_tab()
    dialogs.names = [("Default", True), (tr("Blank view"), True), ("My default", True)]

    assert tab._save_workbook(prompt_name=True) is True

    assert len(dialogs.warnings) == 2
    assert [p.name for p in user_dir.iterdir()] == ["My default.json"]
    # The name suggested for a template is not the template's own.
    assert dialogs.name_prompts[0] != tr("Standard view")
    assert tr("Standard view") in dialogs.name_prompts[0]
    labels = [tab._wb_combo.itemText(i) for i in range(tab._wb_combo.count())]
    assert len(labels) == len(set(labels))


def test_save_writes_to_the_file_the_workbook_was_opened_from(make_tab, dialogs, user_dir):
    # A copy made in the file manager: two files with the same name inside.
    original = save_user_workbook(Workbook(name="Mine", worksheets=[Worksheet(title="w")]))
    copy = user_dir / "Copy of Mine.json"
    copy.write_text(original.read_text(encoding="utf-8"), encoding="utf-8")
    tab = make_tab()
    _pick(tab, "user:Copy of Mine.json")
    assert tab._workbook.name == "Copy of Mine"

    tab._workbook.worksheets[0].title = "changed"
    tab._mark_dirty()
    assert tab._save_workbook(prompt_name=False) is True

    assert load_workbook(copy).worksheets[0].title == "changed"
    assert load_workbook(original).worksheets[0].title == "w"


def test_a_user_workbook_named_like_a_template_is_told_apart(make_tab, dialogs, user_dir):
    # Older versions let the first save create a user "Default.json".
    save_workbook(
        Workbook(name="Default", worksheets=[Worksheet(title="mine")]), user_dir / "Default.json"
    )
    tab = make_tab()

    _pick(tab, "user:Default.json")

    assert tab._origin == "user:Default.json"
    assert tab._workbook.worksheets[0].title == "mine"
    assert tab._wb_combo.currentData() == "user:Default.json"
    assert make_tab()._origin == "user:Default.json"


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        ("Suspensión", "user:Suspensi_n.json"),  # found by the name inside the file
        ("Suspensi_n", "user:Suspensi_n.json"),  # found by the file name
        ("Tyres", "builtin:Default"),
        ("gone", "builtin:Default"),
    ],
)
def test_a_setting_written_by_an_older_version_is_understood(make_tab, user_dir, stored, expected):
    # Up to 0.5.2 the setting held the display name, and "Suspensión" was
    # written to Suspensi_n.json, so it was never found again.
    save_workbook(
        Workbook(name="Suspensión", worksheets=[Worksheet(title="mine")]),
        user_dir / "Suspensi_n.json",
    )
    lfs_paths.settings().setValue("workbooktab/workbook", stored)

    tab = make_tab()

    assert tab._origin == expected
    assert tab._wb_combo.currentData() == expected
    assert tab._notice.isHidden()


@pytest.mark.parametrize(
    ("name", "index"),
    [
        ("Driver Inputs", 0),
        ("Tyres", 1),
        ("Suspension", 2),
        ("Brakes", 0),
        ("Chassis / Aero", 4),
        ("Engine", 5),
    ],
)
def test_legacy_template_reopens_on_the_matching_standard_tab(make_tab, name, index):
    lfs_paths.settings().setValue("workbooktab/workbook", f"builtin:{name}")

    for _ in range(2):
        tab = make_tab()
        assert tab._origin == _stored_origin() == "builtin:Default"
        assert tab._ws_tabs.currentIndex() == index
        assert not tab._dirty


@pytest.mark.parametrize("origin", [None, "Default", "builtin:Default"])
def test_old_default_brakes_moves_to_pedals_only_once(make_tab, origin):
    settings = lfs_paths.settings()
    if origin is not None:
        settings.setValue("workbooktab/workbook", origin)
    settings.setValue("workbooktab/worksheet_index", 3)

    tab = make_tab()
    assert tab._ws_tabs.currentIndex() == 0
    tab._ws_tabs.setCurrentIndex(3)  # Steering in the specialist view
    assert make_tab()._ws_tabs.currentIndex() == 3


def test_legacy_user_file_takes_precedence_over_a_retired_template(make_tab, user_dir):
    path = user_dir / "Tyres.json"
    sheets = [Worksheet(title=f"Personal {i}") for i in range(4)]
    save_workbook(Workbook(name="Tyres", worksheets=sheets), path)
    original = path.read_bytes()
    settings = lfs_paths.settings()
    settings.setValue("workbooktab/workbook", "Tyres")
    settings.setValue("workbooktab/worksheet_index", 3)

    for _ in range(2):
        tab = make_tab()
        assert tab._origin == "user:Tyres.json"
        assert tab._ws_tabs.currentIndex() == 3
        assert tab._ws_tabs.tabText(3) == "Personal 3"
        assert not tab._dirty
        assert path.read_bytes() == original


def test_a_saved_view_matching_a_translated_builtin_has_a_distinct_label(make_tab, user_dir):
    name = tr("Standard view")
    path = user_dir / f"{name}.json"
    save_workbook(Workbook(name=name, worksheets=[Worksheet(title="mine")]), path)
    original = path.read_bytes()
    tab = make_tab()
    assert tab._wb_combo.currentText() == name

    _pick(tab, f"user:{path.name}")
    assert tab._wb_combo.currentText() == tr("{name} (saved)").format(name=name)
    assert tab._ws_tabs.tabText(0) == "mine"
    assert make_tab()._origin == f"user:{path.name}"
    assert path.read_bytes() == original


def test_a_failed_save_changes_nothing(make_tab, dialogs, monkeypatch):
    tab = make_tab()
    tab._mark_dirty()
    dialogs.names = [("Mine", True)]

    def refuse(_workbook, _path=None):
        raise OSError("disk full")

    monkeypatch.setattr(wt_mod, "save_user_workbook", refuse)

    assert tab._save_workbook(prompt_name=True) is False

    assert "disk full" in dialogs.warnings[0]
    assert tab._workbook.name == tr("Standard view")
    assert tab._origin == "builtin:Default"
    assert tab._dirty is True


def test_saving_from_the_switch_prompt_ends_on_the_workbook_picked(make_tab, dialogs, user_dir):
    tab = make_tab()
    tab._mark_dirty()
    dialogs.answers = [Save]
    dialogs.names = [("Mine", True)]

    _pick(tab, "builtin:Blank")

    assert (user_dir / "Mine.json").is_file()
    assert tab._origin == "builtin:Blank"
    assert tab._workbook.name == tr("Blank view")
    assert tab._wb_combo.currentData() == "builtin:Blank"
    assert tab._dirty is False
    assert _stored_origin() == "builtin:Blank"


def test_cancelling_a_switch_keeps_workbook_and_selection(make_tab, dialogs):
    tab = make_tab()
    tab._mark_dirty()
    dialogs.answers = [Cancel]

    _pick(tab, "builtin:Blank")

    assert tab._origin == "builtin:Default"
    assert tab._workbook.name == tr("Standard view")
    assert tab._wb_combo.currentData() == "builtin:Default"
    assert tab._dirty is True


# ---------------------------------------------------------------------------
# (d) the option boxes on the card header are part of the workbook
# ---------------------------------------------------------------------------


def test_options_changed_on_a_card_header_are_saved(make_tab, dialogs, user_dir):
    tab = make_tab()
    card = all_cards(tab)[0]
    assert card.component.options == {"overlay": True, "normalize": False}
    assert tab._dirty is False

    card._chk_normalize.setChecked(True)
    assert tab._dirty is True, "ticking Norm. is an edit of the workbook"
    card._chk_overlay.setChecked(False)

    dialogs.names = [("Mine", True)]
    assert tab._save_workbook(prompt_name=False) is True
    saved = load_workbook(user_dir / "Mine.json").worksheets[0].components[0]
    assert saved.options == {"overlay": False, "normalize": True}
    # ... and they come back on the card after a restart.
    restored = all_cards(make_tab())[0]
    assert restored._chk_overlay.isChecked() is False
    assert restored._chk_normalize.isChecked() is True


# ---------------------------------------------------------------------------
# (f) a saved workbook that cannot be opened
# ---------------------------------------------------------------------------


def test_a_saved_workbook_that_cannot_be_opened_is_reported_and_kept(make_tab, user_dir):
    broken = user_dir / "Broken.json"
    text = '{"name": "Broken", "worksheets": ["oops"]}'
    broken.write_text(text, encoding="utf-8")
    lfs_paths.settings().setValue("workbooktab/workbook", "user:Broken.json")

    tab = make_tab()

    # The Default template is shown, and the user is told why.
    assert tab._origin == "builtin:Default"
    assert tab._wb_combo.currentData() == "builtin:Default"
    assert not tab._notice.isHidden()
    assert "Broken.json" in tab._notice_lbl.text()
    assert "worksheet 1 must be an object" in tab._notice_lbl.text()
    assert tab._dirty is False
    # Nothing was replaced: the file and the setting are as they were.
    assert broken.read_text(encoding="utf-8") == text
    assert _stored_origin() == "user:Broken.json"


def test_picking_a_workbook_that_cannot_be_opened_keeps_the_current_one(
    make_tab, dialogs, user_dir
):
    (user_dir / "Broken.json").write_text("{not json", encoding="utf-8")
    tab = make_tab()

    _pick(tab, "user:Broken.json")

    assert len(dialogs.warnings) == 1
    assert "Broken.json" in dialogs.warnings[0]
    assert tab._origin == "builtin:Default"
    assert tab._wb_combo.currentData() == "builtin:Default"
    assert _stored_origin() != "user:Broken.json"


# ---------------------------------------------------------------------------
# MEJ-12: deleting a saved workbook
# ---------------------------------------------------------------------------


def test_a_saved_workbook_can_be_deleted(make_tab, dialogs, user_dir):
    tab = make_tab()
    assert not tab._delete_action.isEnabled(), "a template cannot be deleted"
    tab._delete_workbook()  # ... and asking anyway does nothing
    assert dialogs.questions == []

    dialogs.names = [("Mine", True)]
    assert tab._save_workbook(prompt_name=True) is True
    assert tab._delete_action.isEnabled()
    tab._persist_splitter_sizes(0, [120, 240, 100, 100])
    sizes_key = tab._sizes_key(0)
    assert lfs_paths.settings().contains(sizes_key)

    # "No" keeps everything.
    dialogs.answers = [No]
    tab._delete_action.trigger()
    assert (user_dir / "Mine.json").is_file()
    assert tab._origin == "user:Mine.json"

    dialogs.answers = [Yes]
    tab._delete_action.trigger()

    assert "Mine" in dialogs.questions[-1]
    assert list(user_dir.iterdir()) == []
    assert tab._origin == "builtin:Default"
    assert tab._workbook.name == tr("Standard view")
    assert tab._wb_combo.currentData() == "builtin:Default"
    assert tab._wb_combo.findData("user:Mine.json") == -1
    assert _stored_origin() == "builtin:Default"
    assert not lfs_paths.settings().contains(sizes_key), "its stored heights go with it"
    assert not tab._delete_action.isEnabled()
    assert tab._dirty is False
    assert make_tab()._origin == "builtin:Default"


def test_a_workbook_that_cannot_be_deleted_stays_open(make_tab, dialogs, monkeypatch):
    tab = make_tab()
    dialogs.names = [("Mine", True)]
    tab._save_workbook(prompt_name=True)

    def refuse(_path):
        raise PermissionError("in use")

    monkeypatch.setattr(wt_mod, "delete_user_workbook", refuse)
    dialogs.answers = [Yes]
    tab._delete_workbook()

    assert "in use" in dialogs.warnings[-1]
    assert tab._origin == "user:Mine.json"
