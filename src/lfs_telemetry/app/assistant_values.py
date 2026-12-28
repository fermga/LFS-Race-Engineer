"""How an answer to an assistant writes its figures: rounded, and ``None`` where there is none."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any

from ..telemetry.finite import finite
from ..telemetry.lap_kpis import Kpi


def rounded(value: Any, digits: int = 2) -> float | int | None:
    number = finite(value)
    if number is None:
        return None
    return round(number) if digits == 0 else round(number, digits) + 0.0  # never -0.0


def less(value: Any, other: Any, digits: int = 2) -> float | int | None:
    """*value* minus *other*, when both are there."""
    one, two = finite(value), finite(other)
    return None if one is None or two is None else rounded(one - two, digits)


def kpi(figures: Mapping[str, Kpi], key: str) -> float | int | None:
    """A figure of a page of Studio, with the decimals that it has there."""
    figure = figures.get(key)
    return None if figure is None else rounded(figure.value, figure.decimals)


def seconds(ms: Any) -> float | None:
    """Milliseconds as seconds."""
    number = finite(ms)
    return None if number is None else round(number / 1000.0, 3)


def moment(at: Any, form: str = "%Y-%m-%d %H:%M:%S") -> str | None:
    """A time of the clock (POSIX) as the user reads it on this computer."""
    number = finite(at)
    return None if not number else time.strftime(form, time.localtime(number))


def table(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> dict[str, Any]:
    return {"columns": list(columns), "rows": [list(row) for row in rows]}


__all__ = ["kpi", "less", "moment", "rounded", "seconds", "table"]
