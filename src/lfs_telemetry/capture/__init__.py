"""The capture session: from the live sample stream to files and a live snapshot.

The ``capture`` command (:mod:`lfs_telemetry.cli.capture`) opens the
connections and hands every fused sample to a :class:`CaptureSession`. The
session is built from parts that work without sockets, so each can be
tested by feeding it samples. Where a lap begins and ends is decided by
:class:`lfs_telemetry.telemetry.lap_slicer.LapTracker`, which ``reslice``
uses as well:

* :mod:`.status` says what happens (the progress lines of the command);
* :mod:`.store` writes the session file and the per-lap files as the samples
  arrive, on a thread of its own;
* :mod:`.live_feed` keeps the lap clock, the delta, the prediction and the
  fuel estimate, and publishes the live snapshot for the overlay.
"""

from __future__ import annotations

from .live_feed import LiveFeed
from .session import CaptureOptions, CaptureSession, Verdict
from .status import StatusReporter
from .store import CaptureFiles

__all__ = [
    "CaptureFiles",
    "CaptureOptions",
    "CaptureSession",
    "LiveFeed",
    "StatusReporter",
    "Verdict",
]
