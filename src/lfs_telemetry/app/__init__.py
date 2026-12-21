"""What Studio needs that is not a widget: the capture process and the workspace.

* :mod:`capture_runner` starts, supervises and stops the
  ``lfs-telemetry capture`` process for the Capture and Live tabs.
* :mod:`state` holds the workspace: the captures of a folder and the
  laps loaded from it.
* :mod:`observer_server` serves the page of the observer
  (:mod:`observer_page`) for the Observer tab.

None of them imports Qt.
"""

from __future__ import annotations

from .. import __version__

__all__ = ["__version__"]
