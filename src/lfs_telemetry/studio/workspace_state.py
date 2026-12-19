"""The workspace, as Studio imports it.

Re-exports :class:`lfs_telemetry.app.state.WorkspaceState`, which has no
Qt in it, so that Studio modules take everything from their own package.
"""

from __future__ import annotations

from ..app.state import WorkspaceState

__all__ = ["WorkspaceState"]
