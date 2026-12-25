"""Let the user compose a skin of their own. The built-in skins stay as they are."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...appearance import (
    CUSTOM_COLOURS,
    SKINS,
    contrast,
    custom_skin,
    custom_values,
    dump_custom,
    luminance,
    parse_custom,
)
from .. import theme
from ..i18n import tr
from ._type import display_family

# A shared skin holds seven colours and three names. Anything larger is not one.
_MAX_FILE_BYTES = 65_536
# Each text colour over the surface it is read on.
_PAIRS = (
    ("ink", "panel"),
    ("ink", "bg"),
    ("soft", "panel"),
    ("accent", "panel"),
    ("menu_ink", "menu"),
)


def _colour_labels() -> dict[str, str]:
    return {
        "bg": tr("Background"),
        "panel": tr("Panels"),
        "menu": tr("Menu bar"),
        "accent": tr("Accent"),
        "ink": tr("Text"),
        "soft": tr("Secondary text"),
        "menu_ink": tr("Menu text"),
    }


class CustomSkinDialog(QDialog):
    """Show every choice on the whole application at once. Cancel restores the skin."""

    def __init__(
        self,
        base: str,
        colours: Mapping[str, str],
        fonts: Sequence[str],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Custom skin"))
        self._original = theme.current_skin()
        self._colours = dict(colours)
        self._labels = _colour_labels()
        display_family()  # The bundled typeface must be on offer too.
        layout = QVBoxLayout(self)

        design = QFormLayout()
        self._base = QComboBox()
        for key, name in theme.SKIN_NAMES.items():
            self._base.addItem(tr(name), key)
        self._base.setCurrentIndex(max(0, self._base.findData(base)))
        design.addRow(tr("Based on"), self._base)
        layout.addLayout(design)

        box = QGroupBox(tr("Colours"))
        form = QFormLayout(box)
        self._buttons: dict[str, QPushButton] = {}
        for name in CUSTOM_COLOURS:
            button = QPushButton()
            button.setAccessibleName(self._labels[name])
            button.clicked.connect(lambda _checked=False, chosen=name: self._pick(chosen))
            self._buttons[name] = button
            form.addRow(self._labels[name], button)
        layout.addWidget(box)

        box = QGroupBox(tr("Typefaces"))
        form = QFormLayout(box)
        self._fonts: list[QFontComboBox] = []
        for label, family in zip((tr("Titles"), tr("Text"), tr("Figures")), fonts, strict=True):
            combo = QFontComboBox()
            combo.setAccessibleName(label)
            combo.setCurrentFont(QFont(family or theme.own_family()))
            self._fonts.append(combo)
            form.addRow(label, combo)
        layout.addWidget(box)

        files = QHBoxLayout()
        for label, action in (
            (tr("Open skin file…"), self._open_file),
            (tr("Save skin file…"), self._save_file),
        ):
            button = QPushButton(label)
            button.setAutoDefault(False)
            button.clicked.connect(action)
            files.addWidget(button)
        layout.addLayout(files)

        self._warnings = QLabel()
        self._warnings.setWordWrap(True)
        theme.set_style(self._warnings, "color: @warn; font-weight: 600;")
        layout.addWidget(self._warnings)
        note = QLabel(
            tr(
                "Colours with a meaning, such as faster and slower times or warnings, keep "
                "their hue. Studio only adjusts how light they are so that they stay readable. "
                "The map is never recoloured."
            )
        )
        note.setWordWrap(True)
        theme.set_style(note, "color: @soft;")
        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        again = buttons.addButton(
            tr("Start again from this design"), QDialogButtonBox.ButtonRole.ResetRole
        )
        again.clicked.connect(self._start_again)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._base.currentIndexChanged.connect(self._changed)
        for combo in self._fonts:
            combo.currentFontChanged.connect(self._changed)
        self._changed()

    def values(self) -> tuple[str, dict[str, str], tuple[str, str, str]]:
        """The base design, the seven colours and the three typefaces as chosen."""
        title, text, figures = (combo.currentFont().family() for combo in self._fonts)
        return str(self._base.currentData()), dict(self._colours), (title, text, figures)

    def set_colour(self, name: str, colour: str) -> None:
        self._colours[name] = colour
        self._changed()

    def _pick(self, name: str) -> None:
        chosen = QColorDialog.getColor(QColor(self._colours[name]), self, self._labels[name])
        if chosen.isValid():
            self.set_colour(name, chosen.name())

    def _start_again(self) -> None:
        """Take the colours and typefaces of the chosen design, in the current lightness."""
        base = str(self._base.currentData())
        light = luminance(self._colours["panel"]) > 0.179
        self._show(base, *custom_values(SKINS[base, light]))

    def _show(self, base: str, colours: Mapping[str, str], fonts: Sequence[str]) -> None:
        self._colours = dict(colours)
        for widget in (self._base, *self._fonts):
            widget.blockSignals(True)
        self._base.setCurrentIndex(max(0, self._base.findData(base)))
        for combo, family in zip(self._fonts, fonts, strict=True):
            combo.setCurrentFont(QFont(family or theme.own_family()))
        for widget in (self._base, *self._fonts):
            widget.blockSignals(False)
        self._changed()

    def _folder(self) -> str:
        return QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Open skin file…"), self._folder(), tr("LFS Race Engineer skin (*.lfsre-skin)")
        )
        if not path:
            return
        try:
            source = Path(path)
            if source.stat().st_size > _MAX_FILE_BYTES:
                raise ValueError("too large")
            # Only colours and typeface names are taken from the file.
            saved = parse_custom(json.loads(source.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            QMessageBox.warning(
                self, tr("Custom skin"), tr("This file is not a skin of LFS Race Engineer.")
            )
            return
        self._show(*saved)

    def _save_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            tr("Save skin file…"),
            str(Path(self._folder()) / "skin.lfsre-skin"),
            tr("LFS Race Engineer skin (*.lfsre-skin)"),
        )
        if not path:
            return
        try:
            text = json.dumps(dump_custom(*self.values()), indent=2, ensure_ascii=False)
            Path(path).write_text(text + "\n", encoding="utf-8")
        except OSError:
            QMessageBox.warning(
                self,
                tr("Custom skin"),
                tr("The skin could not be saved. Check your storage space and permissions."),
            )

    def _changed(self) -> None:
        for name, button in self._buttons.items():
            colour = self._colours[name]
            ink = "#101418" if luminance(colour) > 0.179 else "#ffffff"
            button.setText(colour.upper())
            button.setStyleSheet(
                f"background: {colour}; color: {ink}; border: 1px solid {ink};"
                " padding: 5px 14px; font-weight: 600;"
            )
        theme.preview_skin(custom_skin(*self.values()))
        low = [
            tr("Low contrast: {first} on {second} ({ratio}:1)").format(
                first=self._labels[text],
                second=self._labels[ground],
                ratio=f"{contrast(self._colours[text], self._colours[ground]):.1f}",
            )
            for text, ground in _PAIRS
            if contrast(self._colours[text], self._colours[ground]) < 4.5
        ]
        self._warnings.setText("\n".join(low))
        self._warnings.setVisible(bool(low))

    def accept(self) -> None:
        theme.set_custom_skin(*self.values())
        super().accept()

    def reject(self) -> None:
        theme.preview_skin(self._original)
        super().reject()
