"""Helpers shared by the workbook, channels-dock and chart tests.

Everything here is synthetic: no capture file and no LFS install is read.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd
from PySide6.QtCore import QObject, Signal

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.channels import CHANNELS
from lfs_telemetry.telemetry.lap import LapTelemetry


class FakeLoader(QObject):
    """Stands in for ``LapLoader``: records requests, loads nothing.

    A test delivers a lap by emitting ``lap_loaded`` itself, which keeps
    the thread pool (and its timing) out of the picture.
    """

    lap_loaded = Signal(Path, object)
    lap_failed = Signal(Path, str)

    def __init__(self) -> None:
        super().__init__()
        self.requested: list[Path] = []

    def request(self, path: str | Path) -> None:
        self.requested.append(Path(path))


def make_lap(
    name: str = "lap01.csv",
    *,
    n: int = 600,
    duration_s: float = 60.0,
    length_m: float = 3000.0,
    columns: Iterable[str] | None = None,
    extra: dict[str, object] | None = None,
    seed: int = 0,
) -> LapTelemetry:
    """Build a lap with ``n`` samples and the given channel columns.

    ``columns`` defaults to every registered channel. ``extra`` adds
    columns verbatim (arrays or scalars), e.g. a text column or a channel
    with NaN gaps. The enriched frame is preset, so no enrichment runs.
    """
    rng = np.random.default_rng(seed)
    time_ms = np.linspace(0.0, duration_s * 1000.0, n)
    raw = pd.DataFrame(
        {
            "time_ms": time_ms,
            "current_lap_dist_m": np.linspace(0.0, length_m, n),
            "speed_ms": 30.0 + 10.0 * np.sin(time_ms / 4000.0),
        }
    )
    data: dict[str, object] = {column: raw[column].to_numpy() for column in raw.columns}
    for column in CHANNELS if columns is None else columns:
        if column not in data:
            data[column] = rng.normal(size=n).cumsum()
    data.update(extra or {})
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(name))
    lap._enriched_cache = pd.DataFrame(data)
    return lap


def deliver_laps(bus, loader: FakeLoader, laps: Iterable[LapTelemetry]) -> None:
    """Select ``laps`` on the bus and hand them over as the loader would."""
    laps = list(laps)
    bus.laps_selected.emit([lap.source_path for lap in laps])
    for lap in laps:
        loader.lap_loaded.emit(lap.source_path, lap)


def all_cards(tab) -> list:
    """Every component card of the tab, worksheet by worksheet."""
    return [card for _splitter, cards in tab._worksheet_widgets.values() for card in cards]


def channels_snapshot(tab) -> list[list[list[str]]]:
    """The channel lists of the tab's workbook: worksheets > components."""
    return [[list(c.channels) for c in ws.components] for ws in tab._workbook.worksheets]
