"""Modal dialog that helps the user configure LFS for the capture.

It can either patch ``cfg.txt`` automatically once the user points us to
their LFS install folder, or simply display the manual snippet to paste
into the file by hand.

``cfg.txt`` only holds the OutSim and OutGauge settings. InSim has no
entry there: it is switched on inside LFS with ``/insim <port>``, and the
dialog says so before and after patching.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...lfs_config import (
    LfsRunningError,
    PatchResult,
    cfg_path_for,
    disable_insim_autostart,
    enable_insim_autostart,
    insim_autostart_port,
    is_valid_lfs_dir,
    manual_instructions,
    patch_cfg,
)
from ...lfs_paths import KEY_LFS_DIR as _KEY_LFS_DIR
from ...lfs_paths import autodetect_lfs_dir
from ...lfs_paths import settings as app_settings
from ..i18n import tr


def _patch_summary(result: PatchResult) -> str:
    """What the patch did, in the language of the interface.

    The same lines as ``PatchResult.summary_text`` (which the command
    line prints, in English).
    """
    lines = [tr("Patched {path}").format(path=result.cfg_path)]
    if result.backup_path is not None:
        lines.append(tr("Backup: {path}").format(path=result.backup_path))
    lines.append("")
    for key, value in result.final_values.items():
        if key in result.updated:
            tag = tr("updated")
        elif key in result.added:
            tag = tr("added")
        else:
            tag = tr("already set")
        lines.append(f"  {key} {value}  ({tag})")
    return "\n".join(lines)


class LfsConfigDialog(QDialog):
    """Configure LFS dialog (LFS path picker + auto-patch + manual block)."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        outsim_port: int | None = None,
        outgauge_port: int | None = None,
        insim_port: int = 29999,
    ) -> None:
        super().__init__(parent)
        # Ports chosen in the capture settings: cfg.txt must send to the ports
        # the capture actually listens on.
        self._overrides: dict[str, str] = {}
        if outsim_port is not None:
            self._overrides["OutSim Port"] = str(int(outsim_port))
        if outgauge_port is not None:
            self._overrides["OutGauge Port"] = str(int(outgauge_port))
        self._insim_port = int(insim_port)
        self.setWindowTitle(tr("Configure LFS for telemetry"))
        self.setModal(True)
        self.resize(640, 520)

        root = QVBoxLayout(self)

        intro = QLabel(
            tr(
                "The capture needs a few <b>OutSim</b> and <b>OutGauge</b> "
                "entries in your LFS <code>cfg.txt</code>. Point the app at "
                "your LFS install folder and click "
                "<i>Patch cfg.txt automatically</i>, or copy the block below "
                "into the file by hand.<br><br>"
                "<b>LFS must be closed</b> while the file is patched, "
                "otherwise it will overwrite your changes on exit.<br><br>"
                "<b>InSim</b> has no entry in cfg.txt: switch it on inside "
                "LFS by typing <code>/insim {port}</code> each time you start "
                "it (or start LFS with <code>/insim={port}</code>).",
            ).format(port=self._insim_port),
            self,
        )
        intro.setWordWrap(True)
        intro.setTextFormat(Qt.TextFormat.RichText)
        root.addWidget(intro)

        # ---- Path row -------------------------------------------------
        path_row = QHBoxLayout()
        path_row.addWidget(QLabel(tr("LFS folder:"), self))
        self._path_edit = QLineEdit(self)
        self._path_edit.setPlaceholderText(tr(r"e.g. C:\LFS"))
        path_row.addWidget(self._path_edit, 1)
        browse_btn = QPushButton(tr("Browse\u2026"), self)
        browse_btn.clicked.connect(self._on_browse)
        path_row.addWidget(browse_btn)
        root.addLayout(path_row)

        self._status_label = QLabel("", self)
        self._status_label.setWordWrap(True)
        root.addWidget(self._status_label)

        # ---- Action row ----------------------------------------------
        actions_row = QHBoxLayout()
        self._patch_btn = QPushButton(
            tr("Patch cfg.txt automatically"),
            self,
        )
        self._patch_btn.clicked.connect(self._on_patch)
        actions_row.addWidget(self._patch_btn)
        copy_btn = QPushButton(tr("Copy snippet"), self)
        copy_btn.clicked.connect(self._on_copy_snippet)
        actions_row.addWidget(copy_btn)
        actions_row.addStretch(1)
        root.addLayout(actions_row)

        # ---- InSim at every start --------------------------------------
        # Not part of the patch above: LFS reads its start-up script when
        # it starts and never writes it, so this can be done with LFS open.
        # The port is in the tool tip and in the text above: a caption with
        # a number in it could not be quoted by the manual.
        self._insim_auto = QCheckBox(tr("Open InSim every time LFS starts"), self)
        self._insim_auto.setToolTip(
            tr(
                "Adds the line /insim {port} to LFS's start-up script "
                "(data\\script\\autoexec.lfs), so that you do not have to type it in "
                "every session. The script is copied to autoexec.lfs.bak first. "
                "LFS can be open: it takes effect the next time it starts."
            ).format(port=self._insim_port)
        )
        self._insim_auto.clicked.connect(self._on_insim_autostart)
        root.addWidget(self._insim_auto)

        # ---- Manual block --------------------------------------------
        root.addWidget(
            QLabel(tr("Manual snippet (paste at the end of cfg.txt):"), self),
        )
        self._snippet = QPlainTextEdit(self)
        self._snippet.setReadOnly(True)
        self._snippet.setPlainText(manual_instructions())
        font = self._snippet.font()
        font.setFamily("Consolas")
        self._snippet.setFont(font)
        root.addWidget(self._snippet, 1)

        # ---- Close button --------------------------------------------
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        root.addWidget(buttons)

        # Restore last-known LFS folder, otherwise probe defaults.
        self._settings = app_settings()
        saved = self._settings.value(_KEY_LFS_DIR, "", type=str)
        if saved:
            self._path_edit.setText(str(saved))
        else:
            guess = autodetect_lfs_dir()
            if guess is not None:
                self._path_edit.setText(str(guess))

        self._path_edit.textChanged.connect(self._refresh_status)
        self._refresh_status()

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_browse(self) -> None:
        start = self._path_edit.text().strip() or str(Path.home())
        chosen = QFileDialog.getExistingDirectory(
            self,
            tr("Select LFS install folder"),
            start,
        )
        if chosen:
            self._path_edit.setText(chosen)

    def _on_copy_snippet(self) -> None:
        QGuiApplication.clipboard().setText(self._snippet.toPlainText())
        self._status_label.setText(
            tr("Snippet copied to clipboard. Paste it at the end of cfg.txt."),
        )

    def _on_insim_autostart(self, checked: bool) -> None:
        lfs_dir = Path(self._path_edit.text().strip())
        try:
            if checked:
                enable_insim_autostart(lfs_dir, self._insim_port)
            else:
                disable_insim_autostart(lfs_dir)
        except OSError as exc:
            QMessageBox.critical(
                self,
                tr("Configure LFS"),
                tr("Could not write LFS's start-up script:\n\n{error}").format(error=exc),
            )
            self._refresh_status()
            return
        self._settings.setValue(_KEY_LFS_DIR, str(lfs_dir))
        self._refresh_status()
        self._status_label.setText(
            tr("LFS will open InSim on port {port} the next time it starts.").format(
                port=self._insim_port
            )
            if checked
            else tr("LFS will no longer open InSim by itself.")
        )

    def _on_patch(self) -> None:
        text = self._path_edit.text().strip()
        if not text:
            QMessageBox.warning(
                self,
                tr("Configure LFS"),
                tr("Please choose your LFS install folder first."),
            )
            return
        lfs_dir = Path(text)
        if not is_valid_lfs_dir(lfs_dir):
            QMessageBox.warning(
                self,
                tr("Configure LFS"),
                tr(
                    "{path}\n\nDoes not look like an LFS install folder "
                    "(no LFS.exe or cfg.txt found).",
                ).format(path=lfs_dir),
            )
            return

        try:
            result = patch_cfg(lfs_dir, self._overrides)
        except FileNotFoundError as exc:
            QMessageBox.warning(self, tr("Configure LFS"), str(exc))
            return
        except LfsRunningError:
            QMessageBox.warning(
                self,
                tr("Configure LFS"),
                tr(
                    "LFS is running. It rewrites cfg.txt when it exits, which "
                    "would undo the changes.\n\nClose LFS and press the button again."
                ),
            )
            return
        except OSError as exc:
            QMessageBox.critical(
                self,
                tr("Configure LFS"),
                tr(
                    "Could not write cfg.txt:\n\n{error}\n\n"
                    "Make sure LFS is closed and that the file is not "
                    "read-only.",
                ).format(error=exc),
            )
            return

        # Persist the chosen folder for next time.
        self._settings.setValue(_KEY_LFS_DIR, str(lfs_dir))

        if self._insim_auto.isChecked():
            next_step = tr(
                "\n\nDone. Launch LFS and enter a session: it opens InSim on port {port} by itself."
            )
        else:
            next_step = tr(
                "\n\nDone. Launch LFS, type /insim {port} in the chat (or start LFS "
                "with /insim={port}) and enter a session."
            )
        QMessageBox.information(
            self,
            tr("Configure LFS"),
            _patch_summary(result) + next_step.format(port=self._insim_port),
        )
        self._refresh_status()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _show_insim_autostart(self, lfs_dir: Path | None) -> None:
        """The box as LFS's start-up script is; disabled without an LFS folder."""
        self._insim_auto.setEnabled(lfs_dir is not None)
        self._insim_auto.setChecked(
            lfs_dir is not None and insim_autostart_port(lfs_dir) == self._insim_port
        )

    def _refresh_status(self) -> None:
        text = self._path_edit.text().strip()
        valid = bool(text) and is_valid_lfs_dir(Path(text))
        self._show_insim_autostart(Path(text) if valid else None)
        if not text:
            self._status_label.setText(
                tr("<i>No folder selected.</i>"),
            )
            self._patch_btn.setEnabled(False)
            return
        path = Path(text)
        if not is_valid_lfs_dir(path):
            self._status_label.setText(
                "<span style='color:#c0392b'>"
                + tr(
                    "Folder does not look like an LFS install: {path}",
                ).format(path=path)
                + "</span>",
            )
            self._patch_btn.setEnabled(False)
            return
        cfg = cfg_path_for(path)
        if not cfg.exists():
            self._status_label.setText(
                "<span style='color:#c0392b'>"
                + tr(
                    "{cfg} does not exist yet \u2014 launch LFS once to "
                    "generate cfg.txt, then quit and try again.",
                ).format(cfg=cfg)
                + "</span>",
            )
            self._patch_btn.setEnabled(False)
            return
        self._status_label.setText(
            "<span style='color:#27ae60'>" + tr("Ready: {cfg}").format(cfg=cfg) + "</span>",
        )
        self._patch_btn.setEnabled(True)


__all__ = ["LfsConfigDialog"]
