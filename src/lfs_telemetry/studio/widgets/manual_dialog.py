"""User manual dialog: renders the bundled ``MANUAL.<lang>.md`` inside the app.

The manual is package data (``lfs_telemetry/data/docs``), so it is there in
a source checkout, in an installed wheel and in the packaged application.

The file picked depends on the currently active UI language
(``i18n.current_language``):

* ``LANG_SPANISH`` → ``MANUAL.es.md``
* anything else → ``MANUAL.en.md``

If the localised file is missing, the dialog falls back to the English
one, then to a short inline message so the action never fails.
"""

from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCharFormat, QTextCursor, QTextDocument
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ...app_paths import manual_doc_path
from ..i18n import LANG_SPANISH, current_language, tr


def _resolve_manual_path(lang: str) -> Path | None:
    """Find the manual file for ``lang`` (with English fallback)."""
    return manual_doc_path(lang, spanish_code=LANG_SPANISH)


def _format_manual(document: QTextDocument) -> None:
    """Space the sections and give them the same targets as the repository."""
    document.setDocumentMargin(14)
    block = document.begin()
    while block.isValid():
        style = block.blockFormat()
        if style.headingLevel() and block.text():
            name = re.sub(r"[^\w -]", "", block.text()).lower().replace(" ", "-")
            anchor = QTextCharFormat()
            anchor.setAnchor(True)
            anchor.setAnchorNames([name])
            cursor = QTextCursor(block)
            style.setTopMargin(18 if block.position() else 0)
            style.setBottomMargin(8)
            cursor.setBlockFormat(style)
            cursor.movePosition(
                QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor
            )
            cursor.mergeCharFormat(anchor)
        block = block.next()
    document.clearUndoRedoStacks()


class ManualDialog(QDialog):
    """Window that displays the bundled user manual.

    It is not modal: the manual stays open next to the main window while
    the user works.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("User manual"))
        self.setModal(False)
        self.resize(900, 720)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        browser = QTextBrowser(self)
        browser.setOpenExternalLinks(True)
        # Slightly larger reading font.
        font = browser.font()
        if isinstance(font, QFont):
            font.setPointSizeF(max(font.pointSizeF(), 11.0))
            browser.setFont(font)

        lang = current_language()
        path = _resolve_manual_path(lang)
        if path is not None:
            try:
                text = path.read_text(encoding="utf-8")
                browser.setMarkdown(text)
                _format_manual(browser.document())
            except (OSError, UnicodeDecodeError) as exc:
                browser.setPlainText(
                    tr("Could not open user manual: {err}").format(err=exc),
                )
        else:
            browser.setPlainText(
                tr(
                    "User manual file not found: reinstalling the "
                    "application should bring it back.",
                ),
            )

        layout.addWidget(browser, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons, 0, Qt.AlignmentFlag.AlignRight)


__all__ = ["ManualDialog"]
