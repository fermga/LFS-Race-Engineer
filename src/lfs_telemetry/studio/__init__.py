"""Studio: the desktop application (PySide6 + pyqtgraph).

Everything that reads, computes or stores telemetry lives in
:mod:`lfs_telemetry.telemetry`; this package only shows it.

Start it with::

    python -m lfs_telemetry.studio [folder or capture.csv]

or, once installed, with the ``lfs-race-engineer`` command.

* :mod:`lfs_telemetry.studio.app`         — the :class:`QApplication`, the theme,
  and the garbage collector kept on the GUI thread.
* :mod:`lfs_telemetry.studio.main_window` — the window, its docks and menus.
* :mod:`lfs_telemetry.studio.signals`     — the :class:`SignalBus` the panels share.
* :mod:`lfs_telemetry.studio.models`      — Qt models and the lap loader.
* :mod:`lfs_telemetry.studio.widgets`     — tabs and docks.
* :mod:`lfs_telemetry.studio.charts`      — chart widgets and their lap arrays.
* :mod:`lfs_telemetry.studio.workbooks`   — workbooks: worksheets of chart cards.
* :mod:`lfs_telemetry.studio.vr`          — mirror of the overlay in SteamVR.
"""

from __future__ import annotations

from .. import __version__

__all__ = ["__version__"]
