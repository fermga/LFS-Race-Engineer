"""QApplication factory + theme bootstrap."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtWidgets import QApplication

from ..lfs_paths import QSETTINGS_DOMAIN
from ..user_dirs import APP_NAME
from . import __version__
from .i18n import install_translator
from .theme import apply_dark_palette, configure_pyqtgraph


def create_app(argv: Sequence[str] | None = None) -> QApplication:
    """Return a configured :class:`QApplication`.

    Idempotent: if a ``QApplication`` already exists (e.g. inside the
    test runner) we reuse it and just (re-)apply the theme.
    """
    app = QApplication.instance()
    if app is None:
        app = QApplication(list(argv or []))
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName(APP_NAME)
    app.setOrganizationDomain(QSETTINGS_DOMAIN)
    app.setStyle("Fusion")
    apply_dark_palette(app)
    configure_pyqtgraph()
    install_translator(app)
    return app


__all__ = ["create_app"]
