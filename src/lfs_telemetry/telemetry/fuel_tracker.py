"""Live fuel-consumption tracker and remaining-laps estimator.

Pure logic helper. Give it every fuel reading (:meth:`FuelTracker.observe_fuel`)
and tell it when the car crosses the finish line
(:meth:`FuelTracker.observe_lap`). It keeps the fuel burnt in each of the
last few whole laps and exposes:

* :attr:`FuelTracker.avg_burn_pct_per_lap` — mean fuel burnt per lap over
  the last ``window`` laps (``None`` until one whole lap has been seen);
* :meth:`FuelTracker.laps_remaining` — the laps the fuel on board lasts at
  that rate, as a fraction (``None`` while there is no estimate);
* :meth:`FuelTracker.margin_laps` — in a race over a number of laps, the
  laps of fuel left over at the flag (negative: laps short).

What counts as the burn of a lap is the fuel at one finish crossing minus
the fuel at the next:

* the stretch before the first crossing is not a lap (a capture that joins
  at 70 % of a lap would count the last 30 % as a whole one, and report a
  range three times too long);
* a lap in which fuel went in (a pit stop), or in which the level jumped
  (for example after returning to the garage), says nothing about consumption and
  is left out, instead of entering the mean as a small burn or as none;
* a new session starts from nothing (:meth:`FuelTracker.reset`).

A reading of ``None`` means the level is not known (a host that hides the
fuel): the lap it falls in is left out as well.

Used by the Live overlay's "fuel laps" module.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

#: A reading higher than the one before by more than this (percent of the
#: tank) is fuel going in. The level only falls while driving, and its
#: readings do not jitter upwards.
REFUEL_STEP_PCT = 0.05
#: A fall of more than this between two consecutive readings is not
#: consumption either: the car was given another fuel load. The thirstiest
#: car burns a few percent per *lap*.
JUMP_STEP_PCT = 2.0


@dataclass
class FuelTracker:
    window: int = 3
    # Fuel at the last finish crossing; ``None`` before the first one.
    _reference_pct: float | None = None
    # The newest reading, to notice a step between two of them.
    _last_reading_pct: float | None = None
    # The lap in progress cannot be counted (refuelled, jumped, unknown).
    _lap_void: bool = False
    _per_lap_burn_pct: deque[float] = field(default_factory=deque)

    def reset(self) -> None:
        """Forget everything: a new session, another car."""
        self._reference_pct = None
        self._last_reading_pct = None
        self._lap_void = False
        self._per_lap_burn_pct.clear()

    def observe_fuel(self, fuel_pct: float | None) -> None:
        """Take a fuel reading (any sample, not only at the line).

        Readings are expected often (every sample): between two of them the
        level can only have fallen by a trace.
        """
        self._take(fuel_pct, jump_down_pct=JUMP_STEP_PCT)

    def _take(self, fuel_pct: float | None, *, jump_down_pct: float | None) -> None:
        if fuel_pct is None:
            self._lap_void = True
            self._last_reading_pct = None
            return
        fuel = float(fuel_pct)
        last = self._last_reading_pct
        if last is not None and (
            fuel - last > REFUEL_STEP_PCT
            or (jump_down_pct is not None and last - fuel > jump_down_pct)
        ):
            self._lap_void = True
        self._last_reading_pct = fuel

    def observe_lap(self, fuel_pct: float | None, *, complete: bool = True) -> None:
        """The car is at the finish line with ``fuel_pct`` on board.

        The lap that ends here enters the mean if it began at the line too
        (there is a reading from then), nothing but driving changed the
        level in between, and ``complete`` is true (the caller knows that
        the whole lap was driven). Either way the next lap starts here.

        A caller that only has the level at the line may call nothing
        else: a level above the one of the lap before is then the refuel.
        """
        # The reading at the line may be the only one of the lap: a fall
        # since the last reading is its burn, not a jump.
        self._take(fuel_pct, jump_down_pct=None)
        reference, void = self._reference_pct, self._lap_void
        self._reference_pct = None if fuel_pct is None else float(fuel_pct)
        self._lap_void = False
        if fuel_pct is None or reference is None or void or not complete:
            return
        burn = reference - float(fuel_pct)
        if burn > 0:
            self._per_lap_burn_pct.append(burn)
            while len(self._per_lap_burn_pct) > self.window:
                self._per_lap_burn_pct.popleft()

    @property
    def avg_burn_pct_per_lap(self) -> float | None:
        if not self._per_lap_burn_pct:
            return None
        return sum(self._per_lap_burn_pct) / len(self._per_lap_burn_pct)

    def laps_remaining(self, fuel_pct: float | None) -> float | None:
        """Laps left at the current burn rate (a fraction, not whole laps)."""
        burn = self.avg_burn_pct_per_lap
        if burn is None or burn <= 0 or fuel_pct is None:
            return None
        return float(fuel_pct) / burn

    def margin_laps(self, laps_to_go: float | None) -> float | None:
        """Laps of fuel left over at the end of the race; negative: laps short.

        ``laps_to_go`` counts from the last finish crossing, the lap in
        progress included. It is reckoned with the fuel the car had at that
        crossing, so it stays put along the lap instead of falling with
        every metre and jumping back at the line.

        ``None`` without a burn estimate, before the first crossing, and in
        a lap in which fuel went in or the level jumped: the reading of the
        line no longer says what is on board.
        """
        burn = self.avg_burn_pct_per_lap
        if burn is None or burn <= 0 or laps_to_go is None:
            return None
        if self._reference_pct is None or self._lap_void:
            return None
        return self._reference_pct / burn - float(laps_to_go)


__all__ = ["JUMP_STEP_PCT", "REFUEL_STEP_PCT", "FuelTracker"]
