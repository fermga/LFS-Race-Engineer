"""Tabs, panels and the capture bar of the Studio main window."""

from __future__ import annotations

from .capture_bar import CaptureBar, CaptureLogPanel
from .captures_dock import CapturesDock
from .center_tabs import CenterTabs
from .channels_dock import ChannelsDock
from .dampers_tab import DampersTab
from .race_dashboard_dock import RaceDashboardDock
from .sectors_tab import SectorsTab
from .stint_tab import StintTab
from .track_elevation_dock import TrackElevationDock
from .track_map_dock import TrackMapDock
from .workbook_tab import WorkbookTab

__all__ = [
    "CaptureBar",
    "CaptureLogPanel",
    "CapturesDock",
    "CenterTabs",
    "ChannelsDock",
    "DampersTab",
    "RaceDashboardDock",
    "SectorsTab",
    "StintTab",
    "TrackElevationDock",
    "TrackMapDock",
    "WorkbookTab",
]
