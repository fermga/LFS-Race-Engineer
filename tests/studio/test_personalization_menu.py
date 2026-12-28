"""The Studio menu changes appearance without owning the workspace or original image."""

from __future__ import annotations

import json
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QDialog, QFileDialog, QLabel, QMainWindow, QMessageBox

from lfs_telemetry import user_dirs
from lfs_telemetry.appearance import CUSTOM_SKIN, SKINS, custom_values
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets import personalization as ui
from tests.studio._workbook_fixtures import deliver_laps, dispose, forbid_modal_dialogs, make_lap


@pytest.fixture(scope="module")
def qapp():
    app = create_app([sys.argv[0]])
    theme.install_studio_skin()
    return app


@pytest.fixture
def build_menu(qapp, monkeypatch):
    dialogs = forbid_modal_dialogs(monkeypatch)
    windows = []

    def build(badge=None):
        window = QMainWindow()
        windows.append(window)
        menu = ui.PersonalizationMenu(window.menuBar(), badge)
        window.menuBar().addMenu(menu)
        window.show()
        qapp.processEvents()
        return menu

    yield build
    for window in windows:
        dispose(window)
    assert not dialogs


def test_startup_sound_preference_survives_reopening_the_menu(build_menu, monkeypatch):
    monkeypatch.setattr(ui.startup_sound, "winsound", object())

    def choice():
        return next(a for a in build_menu().actions() if a.text() == tr("Startup sound"))

    sound = choice()
    assert sound.isChecked()
    sound.trigger()
    assert not choice().isChecked()
    choice().trigger()
    assert ui.startup_sound.enabled()


def _choose(menu, monkeypatch, path):
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(path), ""))
    menu._images.actions()[-1].trigger()


def test_window_has_one_studio_menu_and_two_independent_marks(qapp, tmp_path):
    window = MainWindow(tmp_path)
    try:
        window.show()
        qapp.processEvents()
        bar = window.menuBar()
        titles = [action.text() for action in bar.actions()]
        assert titles[titles.index(tr("&View")) + 1 : titles.index(tr("&Help"))] == [
            tr("&Personalization"),
            tr("Configure LFS…"),
        ]
        brand = bar.cornerWidget(Qt.Corner.TopLeftCorner)
        assert brand is not None
        corner = bar.cornerWidget(Qt.Corner.TopRightCorner)
        assert brand.geometry().right() < bar.actionGeometry(bar.actions()[0]).left()
        assert bar.actionGeometry(bar.actions()[-1]).right() < corner.geometry().left()
        image = window._personalization._header
        assert image.accessibleName() == "Live for Speed"
        assert not image.pixmap().isNull()
        window._personalization._images.actions()[1].trigger()
        assert image.isHidden()
        assert bar.cornerWidget(Qt.Corner.TopRightCorner) is corner
        assert bar.cornerWidget(Qt.Corner.TopLeftCorner) is brand
    finally:
        dispose(window)


def test_track_badge_stays_with_the_study_lap_after_image_changes(qapp, tmp_path, monkeypatch):
    window = MainWindow(tmp_path)
    try:
        window.resize(1152, 830)
        window.show()
        qapp.processEvents()
        monkeypatch.setattr(window._loader, "request", lambda *_: None)
        laps = [make_lap(str(tmp_path / f"lap{n}.csv")) for n in (1, 2)]
        for lap in laps:
            lap.meta["track"] = "BL1"
        deliver_laps(window._signals, window._loader, laps)
        qapp.processEvents()
        menu = window._personalization
        header = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
        badge = next(label for label in header.findChildren(QLabel) if label.text() == "BL1")
        for action in (menu._images.actions()[1], menu._images.actions()[0]):
            action.trigger()
            qapp.processEvents()
            assert badge.isVisible()
            assert badge.width() >= badge.sizeHint().width()
            assert header.width() >= header.sizeHint().width()
        window._signals.laps_selected.emit([])
        qapp.processEvents()
        assert not badge.isVisible()
        assert menu._header.isVisible()
    finally:
        dispose(window)


def test_image_choice_and_badge_resize_independently(build_menu, qapp):
    badge = QLabel("BL1")
    menu = build_menu(badge)
    header = badge.parentWidget()
    initial = header.width()
    menu._images.actions()[1].trigger()
    qapp.processEvents()
    assert badge.isVisible()
    assert header.width() < initial
    badge.setText("Blackwood GP · FZR")
    qapp.processEvents()
    assert badge.width() >= badge.sizeHint().width()
    menu._images.actions()[0].trigger()
    qapp.processEvents()
    assert menu._header.isVisible()
    assert header.width() >= header.sizeHint().width()
    assert menu._header.geometry().right() < badge.geometry().left()


def test_menu_skin_and_mode_choices_are_independent(build_menu):
    menu = build_menu()
    original = theme.current_skin()
    skins = {action.data(): action for action in menu._skins.actions()}
    assert list(skins) == [*theme.SKIN_NAMES, CUSTOM_SKIN]
    assert len(theme.SKIN_NAMES) == 13
    assert all(not a.icon().isNull() for a in skins.values())
    try:
        menu._images.actions()[1].trigger()
        skins["aurora"].trigger()
        assert theme.current_skin().key == "aurora"
        assert theme.current_skin().light == original.light
        menu._modes.actions()[int(not original.light)].trigger()
        assert theme.current_skin().light != original.light
        assert theme.current_skin().key == "aurora"
        assert settings().value("studio/skin") == "aurora"
        assert menu._header.isHidden()
        restored = build_menu()
        assert restored._header.isHidden()
        assert restored._skins.checkedAction().data() == "aurora"
        assert restored._modes.checkedAction().data() != original.light
        restored._images.actions()[0].trigger()
        assert restored._header.isVisible()
        assert restored._images.checkedAction().data() == "lfs"
        assert theme.current_skin().key == "aurora"
    finally:
        theme.set_skin(original.key, original.light)


@pytest.mark.parametrize("extension", ["png", "jpg", "webp"])
def test_import_keeps_only_a_bounded_private_copy(
    build_menu, monkeypatch, tmp_path, qapp, extension
):
    source = tmp_path / f"élan équipe.{extension}"
    image = QImage(1024, 128, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.red)
    image.setText("Comment", "Private image metadata")
    assert image.save(str(source))
    original = source.read_bytes()
    menu = build_menu()
    _choose(menu, monkeypatch, source)
    qapp.processEvents()
    assert source.read_bytes() == original
    assert menu._images.checkedAction().data() == "custom"
    assert menu._header.width() >= menu._header.sizeHint().width()
    thumbnail = QImage(str(user_dirs.data_dir() / "studio-header.png"))
    assert not thumbnail.isNull()
    assert thumbnail.width() <= 544 and thumbnail.height() <= 128
    assert thumbnail.width() == 8 * thumbnail.height()
    assert "Comment" not in thumbnail.textKeys()
    assert str(source) not in user_dirs.settings_path().read_text(encoding="utf-8")
    source.rename(tmp_path / "moved")
    restored = build_menu()
    assert restored._header.isVisible()
    assert restored._images.checkedAction().data() == "custom"
    assert restored._header.pixmap().toImage().pixelColor(1, 1).red() > 200


@pytest.mark.parametrize("mode", ["cancel", "broken", "format", "bytes", "pixels", "save"])
def test_rejected_import_keeps_previous_selection(build_menu, monkeypatch, tmp_path, mode):
    source = tmp_path / "image.png"
    menu = build_menu()
    menu._images.actions()[1].trigger()
    image = QImage(50, 50, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.blue)
    assert image.save(str(source))
    if mode == "broken":
        source.write_bytes(b"not an image")
    elif mode == "format":
        other = tmp_path / "image.bmp"
        assert image.save(str(other))
        source.write_bytes(other.read_bytes())
    elif mode == "bytes":
        monkeypatch.setattr(ui, "_MAX_BYTES", source.stat().st_size - 1)
    elif mode == "pixels":
        monkeypatch.setattr(ui, "_MAX_PIXELS", 2499)
    elif mode == "save":
        (user_dirs.data_dir() / "studio-header.png").mkdir()
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))
    _choose(menu, monkeypatch, "" if mode == "cancel" else source)
    assert len(warnings) == (0 if mode == "cancel" else 1)
    assert menu._header.isHidden()
    assert menu._images.checkedAction().data() == "none"
    assert settings().value(ui._IMAGE_KEY) == "none"


def test_selecting_the_profile_image_itself_does_not_overwrite_it(build_menu, monkeypatch):
    source = user_dirs.data_dir() / "studio-header.png"
    image = QImage(60, 60, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.blue)
    assert image.save(str(source))
    original = source.read_bytes()
    menu = build_menu()
    _choose(menu, monkeypatch, source)
    assert source.read_bytes() == original
    assert menu._images.checkedAction().data() == "custom"


def test_unavailable_custom_image_falls_back_to_bundled_logo(build_menu):
    settings().setValue(ui._IMAGE_KEY, "custom")
    (user_dirs.data_dir() / "studio-header.png").write_bytes(b"bad")
    menu = build_menu()
    assert menu._images.checkedAction().data() == "lfs"
    assert not menu._header.pixmap().isNull()


def test_custom_skin_is_previewed_kept_and_left_for_a_built_in_one(build_menu, monkeypatch, qapp):
    menu = build_menu()
    original, family = theme.current_skin(), qapp.font().family()
    opened = []

    def answer(dialog):
        opened.append(dialog)
        dialog.set_colour("accent", "#ff8800")
        for combo in dialog._fonts[:2]:
            combo.setCurrentIndex(combo.count() - 1)
        assert theme.current_skin().accent == "#ff8800"  # shown before it is kept
        if len(opened) == 1:
            dialog.reject()
            return QDialog.DialogCode.Rejected
        dialog.accept()
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(ui.CustomSkinDialog, "exec", answer)
    custom = menu._skins.actions()[-1]
    try:
        custom.trigger()  # nothing saved yet: the editor opens and is cancelled
        assert theme.current_skin() is original and not custom.isChecked()
        assert theme.saved_custom_skin() is None and qapp.font().family() == family
        custom.trigger()
        skin = theme.current_skin()
        title, text = (combo.currentFont().family() for combo in opened[1]._fonts[:2])
        assert (skin.key, skin.accent, skin.title, skin.text) == (
            CUSTOM_SKIN,
            "#ff8800",
            title,
            text,
        )
        assert custom.isChecked() and qapp.font().family() == text
        assert settings().value("studio/skin") == CUSTOM_SKIN
        assert theme.saved_custom_skin() == (
            original.key,
            {**custom_values(original)[0], "accent": "#ff8800"},
            skin.fonts,
        )
        # A mode, like a built-in skin, leaves the custom one without forgetting it.
        menu._modes.actions()[int(not skin.light)].trigger()
        assert theme.current_skin() is SKINS[original.key, not skin.light]
        assert qapp.font().family() == family and not custom.isChecked()
        restored = build_menu()
        restored._skins.actions()[-1].trigger()
        assert theme.current_skin() == skin and len(opened) == 2
        assert restored._skins.checkedAction().data() == CUSTOM_SKIN
    finally:
        theme.set_skin(original.key, original.light)
        settings().remove(theme._CUSTOM_KEY)


def test_custom_skin_editor_warns_of_low_contrast_and_starts_again(build_menu, qapp):
    build_menu()
    original = theme.current_skin()
    colours, fonts = custom_values(original)
    dialog = ui.CustomSkinDialog(original.key, colours, fonts)
    try:
        assert dialog._warnings.isHidden()
        assert theme.current_skin().bg == original.bg
        dialog.set_colour("ink", colours["panel"])
        assert not dialog._warnings.isHidden() and "1.0:1" in dialog._warnings.text()
        assert dialog._warnings.text().count("\n") == 1  # over the panels and the background
        dialog._base.setCurrentIndex(dialog._base.findData("rally"))
        assert dialog.values()[1]["ink"] == colours["panel"]  # the design alone changes no colour
        dialog._start_again()
        assert dialog.values()[1] == custom_values(SKINS["rally", original.light])[0]
        assert dialog._warnings.isHidden()
    finally:
        dialog.reject()
        dispose(dialog)
    assert theme.current_skin() is original


def test_a_skin_file_carries_only_colours_and_typefaces_between_computers(
    build_menu, monkeypatch, tmp_path
):
    build_menu()
    original = theme.current_skin()
    colours, fonts = custom_values(original)
    shared = tmp_path / "team.lfsre-skin"
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(shared), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(shared), ""))
    author = ui.CustomSkinDialog(original.key, colours, fonts)
    reader = None
    try:
        author.set_colour("accent", "#12ab34")
        author._base.setCurrentIndex(author._base.findData("voltage"))
        author._save_file()
        document = json.loads(shared.read_text(encoding="utf-8"))
        assert set(document) == {"format", "version", "base", "colours", "fonts"}
        assert str(tmp_path) not in shared.read_text(encoding="utf-8")
        author.reject()
        reader = ui.CustomSkinDialog(original.key, colours, fonts)
        reader._open_file()
        assert reader.values() == ("voltage", {**colours, "accent": "#12ab34"}, author.values()[2])
        assert theme.current_skin().accent == "#12ab34" and not warnings
        # A file that is not a skin changes nothing and says so once.
        for content in ("{}", "not json", json.dumps({**document, "colours": {"bg": "url(x)"}})):
            shared.write_text(content, encoding="utf-8")
            reader._open_file()
        shared.write_text(json.dumps(document) + " " * 70_000, encoding="utf-8")
        reader._open_file()
        monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(tmp_path / "gone"), ""))
        reader._open_file()
        assert len(warnings) == 5 and len(set(warnings)) == 1
        assert reader.values()[1]["accent"] == "#12ab34"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(tmp_path), ""))
        reader._save_file()  # a folder cannot be written as a file
        assert len(warnings) == 6 and warnings[-1] != warnings[0]
    finally:
        for dialog in (author, reader):
            if dialog is not None:
                dialog.reject()
                dispose(dialog)
    assert theme.current_skin() is original


def test_the_image_of_the_menu_bar_is_shared_as_it_is_shown(build_menu, monkeypatch, tmp_path):
    """Whoever shows it elsewhere (the pages of Observer) gets the pixels, and nothing else."""
    from PySide6.QtCore import QObject

    class Listener(QObject):
        def __init__(self) -> None:
            super().__init__()
            self.heard = 0

        def changed(self) -> None:
            self.heard += 1

    def shared() -> QImage:
        png = ui.header_image_png()
        assert png is not None and png.startswith(b"\x89PNG\r\n\x1a\n")
        return QImage.fromData(png, "PNG")

    menu = build_menu()
    listener = Listener()
    ui.on_header_image_change(listener.changed)
    logo = shared()
    largest = ui._HEADER_SIZE * ui._PIXEL_RATIO
    assert 0 < logo.width() <= largest.width() and 0 < logo.height() <= largest.height()
    assert len(ui.header_image_png()) < 512 * 1024
    # No image is none to share.
    menu._images.actions()[1].trigger()
    assert ui.header_image_png() is None and listener.heard == 1
    # An image of the user's own: reduced to the header, without what its file said besides.
    source = tmp_path / "team photograph.png"
    picture = QImage(1200, 300, QImage.Format.Format_ARGB32)
    picture.fill(Qt.GlobalColor.red)
    picture.setText("Author", "somebody")
    picture.setText("Comment", "taken at home")
    assert picture.save(str(source))
    assert b"somebody" in source.read_bytes()
    _choose(menu, monkeypatch, source)
    own = shared()
    assert listener.heard == 2 and own != logo
    assert (own.width(), own.height()) == (512, largest.height()) == (512, 128)
    assert own.textKeys() == [] and own.pixelColor(10, 10).red() == 255
    png = ui.header_image_png()
    assert b"somebody" not in png and b"taken at home" not in png and b"team photograph" not in png
    # The same image again changes nothing; the logo of Live for Speed comes back as it was.
    menu._show_image("custom")
    assert listener.heard == 2
    menu._images.actions()[0].trigger()
    assert shared() == logo and listener.heard == 3
    # A listener that is gone is no longer told.
    import shiboken6

    shiboken6.delete(listener)
    menu._images.actions()[1].trigger()
    assert ui.header_image_png() is None


def test_track_badge_follows_the_laps_loaded_from_a_tab_other_than_summary(
    qapp, tmp_path, monkeypatch
):
    """The badge read the laps that the Summary page keeps, and a page out of sight keeps none.

    Ticking other laps from Stint or Sectors took the circuit off the menu
    bar until Summary was opened again. Crew Chief is no place for it either.
    """
    window = MainWindow(tmp_path)
    try:
        window.resize(1152, 830)
        window.show()
        qapp.processEvents()
        monkeypatch.setattr(window._loader, "request", lambda *_: None)
        laps = [make_lap(str(tmp_path / f"lap{n}.csv")) for n in (1, 2, 3)]
        for lap in laps:
            lap.meta["track"] = "BL1"
        deliver_laps(window._signals, window._loader, laps[:2])
        qapp.processEvents()
        header = window.menuBar().cornerWidget(Qt.Corner.TopRightCorner)
        badge = next(label for label in header.findChildren(QLabel) if label.text() == "BL1")
        centre = window._center
        centre.setCurrentWidget(centre.stint)
        qapp.processEvents()
        deliver_laps(window._signals, window._loader, laps[1:])
        qapp.processEvents()
        assert badge.text() == "BL1" and badge.isVisible()
        centre.setCurrentWidget(centre.crew_chief)
        qapp.processEvents()
        assert not badge.isVisible()
    finally:
        dispose(window)
