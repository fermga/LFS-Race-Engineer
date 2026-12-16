"""Which car the capture follows and when it completes a lap.

:class:`PlayerLapWatch` reads the InSim context that comes with each sample
and reports, as events, what changed for the followed car. It holds no
samples and writes nothing: the session decides what each event means for
the recording.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..telemetry.protocol.insim import RaceContext


@dataclass(frozen=True, slots=True)
class Tracking:
    """The capture follows ``plid`` from now on.

    ``previous`` is the car followed until now (``None`` the first time).
    ``guessed`` is set when LFS named no viewed car and the one with most
    laps was taken instead.
    """

    plid: int
    lap_count: int
    previous: int | None = None
    guessed: bool = False


@dataclass(frozen=True, slots=True)
class CounterReset:
    """The lap count of the followed car went back (a restart)."""

    previous: int
    current: int


@dataclass(frozen=True, slots=True)
class LapCompleted:
    """The followed car completed a lap; ``lap_ms`` is LFS's time for it."""

    lap_ms: int | None


LapEvent = Tracking | CounterReset | LapCompleted


class PlayerLapWatch:
    """Follow the viewed car through the InSim context."""

    def __init__(self) -> None:
        self.plid: int | None = None
        self.lap_count = -1

    def poll(self, rc: RaceContext) -> list[LapEvent]:
        """What changed since the last call, in the order it has to be handled."""
        events: list[LapEvent] = []
        selected = self._select(rc)
        if selected is not None:
            events.append(selected)
        if self.plid is None:
            return events
        current = rc.lap_count.get(self.plid, 0)
        if current < self.lap_count:
            # IS_RST clears the lap counters: without this the check below
            # would never fire again for the new run.
            events.append(CounterReset(previous=self.lap_count, current=current))
            self.lap_count = current
        if current > self.lap_count:
            self.lap_count = current
            events.append(LapCompleted(lap_ms=rc.last_lap_ms.get(self.plid)))
        return events

    def _select(self, rc: RaceContext) -> Tracking | None:
        """Pick the car to follow: the viewed one, else the one with most laps.

        The viewed car is taken again whenever it changes (a driver swap, a
        late IS_NPL, spectator to car): latching once left the capture on a
        stale PLID with a lap count of 0 for ever.
        """
        view = rc.view_player_id
        if view is not None and view in rc.players and view != self.plid:
            previous, self.plid = self.plid, view
            self.lap_count = rc.lap_count.get(view, 0)
            return Tracking(plid=view, lap_count=self.lap_count, previous=previous)
        if self.plid is None and rc.lap_count:
            self.plid = max(rc.lap_count, key=lambda plid: rc.lap_count[plid])
            self.lap_count = rc.lap_count.get(self.plid, 0)
            return Tracking(plid=self.plid, lap_count=self.lap_count, guessed=True)
        return None
