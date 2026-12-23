"""Display marks for the current classification, independent of the selected car."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, TypeGuard


@dataclass(frozen=True, slots=True)
class TimingMarks:
    """Keep a completed record independent of the driver's next attempt."""

    best: str = ""
    last: str = ""
    progress: str = ""


def _positive(ms: object) -> TypeGuard[int]:
    return type(ms) is int and ms > 0


def _progress(row: Mapping[str, Any], best: int, count: int | None) -> str:
    """Compare like-for-like elapsed times, never a sum of unrelated best sectors."""
    if any(row.get(k) for k in ("in_pit", "finished", "retired", "off_path")):
        return ""
    parts = row.get("current_sectors_ms")
    ref = row.get("best_lap_sectors_ms")
    if (
        not isinstance(parts, list)
        or not isinstance(ref, list)
        or not 0 < len(parts) < len(ref) <= 4
        or (count is not None and count != len(ref))
        or not all(map(_positive, parts))
        or not all(map(_positive, ref))
        or sum(ref) != best
    ):
        return ""
    delta = sum(parts) - sum(ref[: len(parts)])
    return "pb" if delta < 0 else "bad" if delta > 0 else ""


def timing_marks(
    rows: Sequence[Mapping[str, Any]], mode: str, *, sectors: int | None = None
) -> list[TimingMarks]:
    """Use classification order to break a tie for pole. Never infer a lap from P1."""
    record = min((r["best_lap_ms"] for r in rows if _positive(r.get("best_lap_ms"))), default=None)
    result: list[TimingMarks] = []
    for row in rows:
        best, last = row.get("best_lap_ms"), row.get("last_lap_ms")
        if not _positive(best):
            result.append(TimingMarks())
            continue
        holder = best == record
        if holder and mode == "qualifying":
            record = None
        lap = ""
        if _positive(last):
            if last == best:
                lap = "fastest" if holder else "pb"
            elif last > best:
                lap = "bad"
        result.append(TimingMarks("fastest" if holder else "", lap, _progress(row, best, sectors)))
    return result
