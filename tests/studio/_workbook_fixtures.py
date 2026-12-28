"""Helpers shared by the workbook, channels-dock and chart tests.

Everything here is synthetic: no capture file and no LFS install is read.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd
from PySide6.QtCore import QCoreApplication, QEvent, QObject, Signal
from PySide6.QtWidgets import QDialog, QFileDialog, QInputDialog, QMessageBox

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
    for column in raw.columns.intersection(list(extra or {})):
        raw[column] = (extra or {})[column]  # the enriched table only adds columns to it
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


_MODAL_ENTRY_POINTS = (
    (QDialog, ("exec",)),
    (QInputDialog, ("getText",)),
    (QMessageBox, ("question", "warning", "information", "critical")),
    (QFileDialog, ("getSaveFileName", "getOpenFileName", "getExistingDirectory")),
)


def forbid_modal_dialogs(monkeypatch) -> list[str]:
    """Make every modal dialog raise instead of waiting for an answer.

    Off-screen nobody can answer a dialog, so an unexpected one hangs the
    whole run. A test that expects a dialog patches that entry point
    again with its scripted answer. Returns the list of dialogs that were
    opened without being expected: check it is empty at teardown, because
    an exception raised inside a Qt slot does not reach the test.
    """
    opened: list[str] = []

    def guard(label: str):
        def unexpected(*_args, **_kwargs):
            opened.append(label)
            raise AssertionError(f"unexpected modal dialog: {label}")

        return unexpected

    for cls, names in _MODAL_ENTRY_POINTS:
        for name in names:
            label = f"{cls.__name__}.{name}"
            # ``exec`` is an instance method; the rest are static.
            patched = guard(label) if name == "exec" else staticmethod(guard(label))
            monkeypatch.setattr(cls, name, patched)
    return opened


def dispose(widget) -> None:
    """Close and delete ``widget`` now.

    A test run has no event loop, so ``deleteLater`` alone never runs and
    every widget a test built stays alive until the process ends. They
    are not harmless: ``create_app`` restyles all existing widgets each
    time a test module calls it.
    """
    widget.close()
    widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
