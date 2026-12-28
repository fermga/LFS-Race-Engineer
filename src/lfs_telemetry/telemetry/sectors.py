"""Sector slicing for laps and stints, and the theoretical best lap.

A "sector" is a contiguous slice of a lap between two positions of the
lap axis (metres from the finish line along the track ruler, see
:attr:`LapTelemetry.axis <lfs_telemetry.telemetry.lap.LapTelemetry.axis>`).
MoTeC-style apps use sectors for two things:

* per-sector timing (so you can see *where* lap A is gaining/losing on
  lap B), and
* theoretical-best-lap construction (sum of best sector times across
  the stint).

Because the boundaries are positions on the track ruler, the same
boundary is the same point of the track in every lap: sectors of two
laps can be compared whatever line was driven and wherever each file was
cut.

Boundaries source — ranked by reliability for this codebase:

1. **User-supplied** ``boundaries_m`` (list of positions, in metres from
   the finish line). This is what the UI will pass in when the user
   drags sector markers on the track map.
2. **InSim splits** persisted on the CSV (``ctx_view_last_splitN_ms``)
   — only the split *times* are stored, so :func:`insim_split_distances_m`
   turns them into positions with the lap's own position/time relation.
3. **Uniform** division into ``n_equal`` equal-distance sectors
   (default ``n_equal=3`` to match the typical 3-sector layout).

:func:`theoretical_best` is the project's one computation of the
theoretical best lap; the stint summary and the Studio tabs all read it.

Everything in this module depends only on :mod:`numpy` and the
``LapTelemetry`` accessors.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .lap import LAP_TIME_OFFICIAL, LapTelemetry, _last_positive

# Two positions closer than this are the same point of the track.
_SAME_POINT_M: float = 1.0

#: Where a capture keeps the splits of the last lap, as LFS timed them.
SPLIT_COLUMNS: tuple[str, ...] = (
    "ctx_view_last_split1_ms",
    "ctx_view_last_split2_ms",
    "ctx_view_last_split3_ms",
)


@dataclass(frozen=True)
class Sector:
    """One sector of a lap, in distance and time."""

    index: int  # 0-based sector index
    start_d_m: float  # position on the lap axis at sector start (m)
    end_d_m: float  # position on the lap axis at sector end (m)
    start_t_s: float  # lap-clock time at sector start (s)
    end_t_s: float  # lap-clock time at sector end (s)

    def __post_init__(self) -> None:
        if self.end_d_m < self.start_d_m:
            raise ValueError(
                f"Sector {self.index}: end_d_m ({self.end_d_m}) < start_d_m ({self.start_d_m})"
            )
        if self.end_t_s < self.start_t_s:
            raise ValueError(
                f"Sector {self.index}: end_t_s ({self.end_t_s}) < start_t_s ({self.start_t_s})"
            )

    @property
    def time_s(self) -> float:
        """Sector duration (s). Always positive for a well-formed sector."""
        return float(self.end_t_s - self.start_t_s)

    @property
    def length_m(self) -> float:
        """Sector length (m)."""
        return float(self.end_d_m - self.start_d_m)


def _edges(
    span: tuple[float, float], boundaries_m: Sequence[float] | None, n_equal: int
) -> np.ndarray:
    """Sector edges over ``span``: its two ends and the boundaries inside it."""
    d_lo, d_hi = span
    if boundaries_m is None:
        if n_equal < 1:
            raise ValueError("n_equal must be >= 1")
        return np.linspace(d_lo, d_hi, n_equal + 1)
    inner = sorted({float(b) for b in boundaries_m if np.isfinite(b) and d_lo < b < d_hi})
    return np.array([d_lo, *inner, d_hi], dtype=float)


def lap_sectors(
    lap: LapTelemetry,
    *,
    boundaries_m: Sequence[float] | None = None,
    n_equal: int = 3,
) -> list[Sector]:
    """Slice ``lap`` into sectors and return their boundaries / times.

    Parameters
    ----------
    lap
        Source lap.
    boundaries_m
        Interior boundaries (m from the finish line). For a lap of length
        ``L`` and ``boundaries_m=[a, b]`` you get 3 sectors covering
        ``[0, a]``, ``[a, b]``, ``[b, L]``. Boundaries the file does not
        reach are left out. Pass an empty list for a single sector.
    n_equal
        Used only when ``boundaries_m`` is ``None``. Number of equal-
        distance sectors (default 3).

    Returns
    -------
    list[Sector]
        The sectors of the stretch of the lap the file holds
        (:attr:`LapTelemetry.lap_span`), ordered by distance. Empty list
        if the lap has no usable distance/time data.
    """
    span = lap.lap_span
    if span is None:
        return []
    edges = _edges(span, boundaries_m, n_equal)
    times = lap.progress.time_at(edges)
    if not np.isfinite(times).all():
        return []
    return [
        Sector(
            index=i,
            start_d_m=float(edges[i]),
            end_d_m=float(edges[i + 1]),
            start_t_s=float(times[i]),
            end_t_s=float(max(times[i + 1], times[i])),
        )
        for i in range(len(edges) - 1)
    ]


def sector_times_s(
    lap: LapTelemetry,
    *,
    boundaries_m: Sequence[float] | None = None,
    n_equal: int = 3,
) -> list[float]:
    """Convenience: just the per-sector durations (s)."""
    return [s.time_s for s in lap_sectors(lap, boundaries_m=boundaries_m, n_equal=n_equal)]


def insim_split_distances_m(lap: LapTelemetry) -> list[float]:
    """Positions of the track's split lines, from the persisted InSim splits.

    LFS reports each split as a time since its lap clock started
    (``ctx_view_last_splitN_ms``). The file says how far the car was at
    any moment, so each split time becomes a position on the lap axis.
    LFS starts the clock of the first lap of a race at the green light,
    not at the line, so when the lap has the time LFS gave it (see
    :attr:`LapFacts.lap_time_source <lfs_telemetry.telemetry.lap.LapFacts>`)
    and the file reaches the end of the lap, the splits are counted back
    from that end; otherwise forward from the line.

    Returns the positions sorted, in metres from the finish line. Splits
    that fall outside the stretch of the lap the file holds are skipped;
    ``[]`` when the lap has no usable split data.

    The track ruler starts at the finish *node* of the track, a few
    metres before the line where LFS takes the times (7 m at Blackwood),
    and the file does not say how many; the positions are that
    approximate.
    """
    span = lap.lap_span
    if span is None:
        return []
    progress = lap.progress
    facts = lap.facts
    official_s = facts.lap_time_s if facts.lap_time_source == LAP_TIME_OFFICIAL else None
    length = lap.axis.track_length_m
    end_time = float(progress.time_at(length)) if length else float("nan")
    out: set[float] = set()
    for column in SPLIT_COLUMNS:
        split_ms = _last_positive(lap.raw, column)
        if split_ms is None:
            continue
        split_s = split_ms / 1000.0
        if official_s is not None and np.isfinite(end_time) and split_s < official_s:
            at = end_time - (official_s - split_s)
        else:
            at = split_s
        position = float(progress.position_at(at))
        if np.isfinite(position) and span[0] < position < span[1]:
            out.add(position)
    return sorted(out)


def shared_split_distances_m(laps: Sequence[LapTelemetry]) -> list[float] | None:
    """Split positions that most of a set of laps agree on, to use as common boundaries.

    Each lap gives its own estimate of where the track's split lines are
    (:func:`insim_split_distances_m`), and the laps vote with the number
    of splits they have. When the laps with the most common number are
    more than half of ``laps``, the median of their positions is
    returned: a lap cut short, or one without splits, does not decide for
    the others. Otherwise ``None`` (use uniform sectors).
    """
    per_lap = [splits for lap in laps if (splits := insim_split_distances_m(lap))]
    if not per_lap:
        return None
    count = Counter(len(splits) for splits in per_lap).most_common(1)[0][0]
    agreeing = [splits for splits in per_lap if len(splits) == count]
    if 2 * len(agreeing) <= len(laps):
        return None
    return [float(x) for x in np.median(np.array(agreeing, dtype=float), axis=0)]


# ---------------------------------------------------------------------------
# Theoretical best lap
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TheoreticalBest:
    """Best sector of each kind across a set of laps, and what they add up to.

    Attributes
    ----------
    edges_m:
        Sector edges on the lap axis, ``n_sectors + 1`` positions (m from
        the finish line). The same for every lap.
    sector_times_s:
        ``(n_laps, n_sectors)``: time each lap took in each sector, NaN
        where its file does not hold the whole sector. One row per lap
        given, in the order given, whether it took part or not.
    took_part:
        ``(n_laps,)`` bool: laps whose sectors competed.
    best_sector_s:
        ``(n_sectors,)``: fastest time in each sector (NaN if no lap has it).
    best_sector_lap:
        ``(n_sectors,)``: row of the lap that set it, ``-1`` if none.
    actual_best_s:
        Fastest lap actually driven: smallest sum over the laps that took
        part and have every sector. NaN if there is none.
    """

    edges_m: np.ndarray
    sector_times_s: np.ndarray
    took_part: np.ndarray
    best_sector_s: np.ndarray
    best_sector_lap: np.ndarray
    actual_best_s: float

    @property
    def n_sectors(self) -> int:
        return int(self.best_sector_s.size)

    @property
    def n_laps_used(self) -> int:
        return int(self.took_part.sum())

    @property
    def theoretical_best_s(self) -> float:
        """Sum of the best sectors; NaN while any sector has no time."""
        if self.n_sectors == 0 or not np.isfinite(self.best_sector_s).all():
            return float("nan")
        return float(self.best_sector_s.sum())

    @property
    def gap_s(self) -> float:
        """``actual_best_s - theoretical_best_s`` (never negative)."""
        return float(self.actual_best_s - self.theoretical_best_s)

    @property
    def position_m(self) -> np.ndarray:
        """Positions of the trace of the theoretical best lap: the sector edges."""
        return self.edges_m

    @property
    def time_s(self) -> np.ndarray:
        """Time of the theoretical best lap at each of :attr:`position_m`.

        Counted from the first edge (0 at the finish line for whole
        laps): ``[0, s1, s1 + s2, ...]``. Together with
        :attr:`position_m` this is the lap the driver would have done
        with every best sector in one go, on the lap axis.
        """
        return np.concatenate(([0.0], np.cumsum(self.best_sector_s)))

    def gap_to(self, lap_row: int) -> np.ndarray:
        """Theoretical best minus lap ``lap_row``, accumulated, at each edge.

        ``[0, ...]`` ending at minus what that lap loses to the
        theoretical best (never positive): the step trace drawn under a
        delta chart whose reference is that lap.
        """
        own = self.sector_times_s[lap_row]
        return np.concatenate(([0.0], np.cumsum(self.best_sector_s - own)))


def _takes_part(lap: LapTelemetry) -> bool:
    """Whether a lap's sectors may set a best: only those of a flying lap."""
    return bool(lap.is_flying)


def theoretical_best(
    laps: Sequence[LapTelemetry],
    *,
    boundaries_m: Sequence[float] | None = None,
    n_equal: int = 3,
    include: Sequence[bool] | None = None,
) -> TheoreticalBest | None:
    """Best sector of each kind across ``laps`` on common boundaries.

    The sectors are cut at the same positions of the lap axis for every
    lap, so a sector time always means the same piece of track: the lap
    (from the finish line to the next crossing, as far as the files hold
    it) is divided at ``boundaries_m``, the interior boundaries, or in
    ``n_equal`` equal parts when they are ``None``.

    ``include`` says, lap by lap, whose sectors compete; by default the
    flying laps (:attr:`LapTelemetry.is_flying`: not a session file, not
    a lap cut short, not a launch from the grid). A lap whose file does
    not hold a sector completely has no time for it and cannot win it.

    Returns ``None`` when no lap has usable position/time data.
    """
    laps = list(laps)
    if include is None:
        took_part = np.array([_takes_part(lap) for lap in laps], dtype=bool)
    else:
        took_part = np.array([bool(flag) for flag in include], dtype=bool)
        if took_part.size != len(laps):
            raise ValueError("include must have one entry per lap")
    spans = [lap.lap_span for lap in laps]
    took_part &= np.array([span is not None for span in spans], dtype=bool)
    usable = [span for span in spans if span is not None]
    if not usable:
        return None
    # The stretch that is divided in sectors is the lap as far as the laps
    # that compete (else all of them) know it: a file that holds less of it
    # does not shrink the sectors of the others, it just has no time for
    # the ones it does not cover.
    basis = [span for span, used in zip(spans, took_part, strict=True) if used and span] or usable
    d_lo = min(span[0] for span in basis)
    d_hi = max(span[1] for span in basis)
    if not d_hi > d_lo:
        return None
    edges = _edges((d_lo, d_hi), boundaries_m, n_equal)
    n_sectors = edges.size - 1

    times = np.full((len(laps), n_sectors), np.nan)
    for row, (lap, span) in enumerate(zip(laps, spans, strict=True)):
        if span is None:
            continue
        at = lap.progress.time_at(edges)
        # An edge outside what the file holds has no time, even if the
        # position/time relation could be carried on that far. (Two files
        # can disagree on the length of the lap by centimetres when each
        # measured it from its own data.)
        outside = (edges < span[0] - _SAME_POINT_M) | (edges > span[1] + _SAME_POINT_M)
        at[outside] = np.nan
        times[row] = np.diff(at)

    competing = np.where(took_part[:, None], times, np.nan)
    best = np.full(n_sectors, np.nan)
    best_lap = np.full(n_sectors, -1, dtype=int)
    for k in range(n_sectors):
        column = competing[:, k]
        if np.isfinite(column).any():
            best_lap[k] = int(np.nanargmin(column))
            best[k] = float(column[best_lap[k]])
    whole = competing[np.isfinite(competing).all(axis=1)]
    actual = float(whole.sum(axis=1).min()) if whole.size else float("nan")
    return TheoreticalBest(
        edges_m=edges,
        sector_times_s=times,
        took_part=took_part,
        best_sector_s=best,
        best_sector_lap=best_lap,
        actual_best_s=actual,
    )


__all__ = [
    "SPLIT_COLUMNS",
    "Sector",
    "TheoreticalBest",
    "insim_split_distances_m",
    "lap_sectors",
    "sector_times_s",
    "shared_split_distances_m",
    "theoretical_best",
]
