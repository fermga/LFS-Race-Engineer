"""Session summary overlay: position, lap, times, gaps and leaderboard."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontInfo,
    QFontMetrics,
    QMouseEvent,
    QPainter,
    QPen,
)

from ....lfs_paths import settings_bool
from ...i18n import tr, tr_noop
from .._format import (
    format_clock_ms,
    format_gap_seconds,
    format_lap_number,
    format_position,
    format_signed_delta_ms,
)
from ..live_data_source import (
    LiveDataSource,
    snapshot_car_count,
    snapshot_observed_lap,
)
from ._base import (
    _LiveModuleWindow,
)

# ---------------------------------------------------------------------------
# What the window shows (no painter involved: tested as data)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SessionRow:
    """One leaderboard line."""

    left: str  # marker of the observed car + position
    name: str
    tail: str  # lap or best time, gaps, pit state
    is_view: bool


@dataclass(frozen=True)
class SessionView:
    """Every text of the session window for one snapshot."""

    mode: str
    position: str
    lap: str
    delta: str
    ahead: str
    behind: str
    current: str
    last: str
    best: str
    leader: str
    rows: tuple[SessionRow, ...]


_MODE_LABELS = {
    "race": tr_noop("RACE"),
    "qualifying": tr_noop("QUALIFYING"),
    "practice": tr_noop("PRACTICE"),
}


def _leader_gap_text(row: Mapping[str, Any]) -> str:
    laps_down = int(row.get("laps_down") or 0)
    if laps_down >= 1:
        return f"+{laps_down}L"
    s = row.get("gap_to_leader_s")
    if isinstance(s, int | float):
        return f"+{float(s):.1f}"
    ms = row.get("gap_to_leader_ms")
    if isinstance(ms, int):
        return f"+{ms / 1000:.2f}"
    return ""


def _interval_text(row: Mapping[str, Any]) -> str:
    s = row.get("interval_s")
    if isinstance(s, int | float):
        return f"+{float(s):.1f}"
    ms = row.get("interval_ms")
    if isinstance(ms, int):
        return f"+{ms / 1000:.2f}"
    return ""


def _pit_tag(row: Mapping[str, Any]) -> str:
    # ``P`` = currently in pit lane; trailing digit = total stops
    # so far. Empty when the driver hasn't pitted and isn't in
    # the pits, so the column stays uncluttered for the leader.
    in_pit = bool(row.get("in_pit"))
    n = int(row.get("pit_stops") or 0)
    if in_pit and n > 0:
        return tr("PIT{n}").format(n=n)
    if in_pit:
        return tr("PIT")
    if n > 0:
        return f"P{n}"
    return ""


def _row_view(row: Mapping[str, Any], *, is_race: bool) -> SessionRow:
    """Leaderboard line for one ``standings`` entry.

    Column model: ``[mark][pos] [name]  [tail]`` where the tail is
    ``L{lap} {last lap}`` in a race and ``BEST {best lap}`` otherwise,
    followed by the gap to the leader, the interval and the pit state.
    """
    is_view = bool(row.get("view"))
    mark = ">" if is_view else " "
    left = f"{mark}{format_position(row.get('pos'), prefix=''):>2}"
    if is_race:
        parts = [
            f"L{format_lap_number(row.get('lap')):>2}",
            format_clock_ms(row.get("last_lap_ms")),
        ]
    else:
        parts = [tr("BEST {time}").format(time=format_clock_ms(row.get("best_lap_ms")))]
    parts += [t for t in (_leader_gap_text(row), _interval_text(row), _pit_tag(row)) if t]
    return SessionRow(
        left=left,
        name=str(row.get("name") or "?"),
        tail="  ".join(parts),
        is_view=is_view,
    )


def build_session_view(snap: Mapping[str, Any]) -> SessionView:
    """The texts of the session window for *snap*.

    The lap in the header is the lap of the observed car's own row, so
    the header and the leaderboard cannot disagree; an unknown position
    (0) is a dash, never ``P0``.
    """
    mode = str(snap.get("session_mode") or "practice")
    traffic = snap.get("traffic")
    if not isinstance(traffic, Mapping):
        traffic = {}
    standings_raw = snap.get("standings")
    standings = [
        r for r in (standings_raw if isinstance(standings_raw, list) else []) if isinstance(r, dict)
    ]
    return SessionView(
        mode=tr(_MODE_LABELS.get(mode, "PRACTICE")),
        position=format_position(snap.get("view_position"), snapshot_car_count(snap)),
        lap=format_lap_number(snapshot_observed_lap(snap)),
        delta=format_signed_delta_ms(snap.get("delta_vs_best_ms")),
        ahead=format_gap_seconds(traffic.get("ahead_gap_s")),
        behind=format_gap_seconds(traffic.get("behind_gap_s")),
        current=format_clock_ms(snap.get("current_lap_ms")),
        last=format_clock_ms(snap.get("last_lap_ms")),
        best=format_clock_ms(snap.get("best_lap_ms")),
        leader=str(standings[0].get("name") or "?") if standings else "--",
        rows=tuple(_row_view(r, is_race=mode == "race") for r in standings),
    )


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

_LAYOUT_COMPACT = "compact"
_LAYOUT_DETAILED = "detailed"


class SessionInfoWindow(_LiveModuleWindow):
    """Compact dynamic session summary for the floating overlay.

    Size: in the detailed layout the height follows the number of
    classified cars (it is set when that number changes, not with every
    snapshot) until the user drags the corner; from then on the size is
    theirs, and the fonts shrink to fit instead. Changing the layout, or
    resetting the size from the Live tab, hands the height back to the
    window.
    """

    MODULE_ID = "session_info"

    compact_changed = Signal(bool)
    """Emitted when the layout changes, from the Live tab or by a double click."""

    def __init__(
        self,
        source: LiveDataSource,
        *,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(360, 200),
            title="LFS Live - session info",
            opacity=opacity,
        )
        self._compact = self._load_compact_mode(default=False)
        # Has the user sized the window by hand? Then it is left alone.
        self._user_sized = settings_bool(
            self._settings().value(self._settings_key("user_sized")), False
        )
        # Number of leaderboard rows the height was last fitted to.
        self._fitted_rows: int | None = None
        saved_for = self._settings().value(self._settings_key("geometry_layout"))
        if saved_for is not None and (str(saved_for) == _LAYOUT_COMPACT) != self._compact:
            # The layout was changed from the Live tab while this window
            # did not exist: the size that was restored belongs to the
            # other layout. Start this one at its own size.
            self._set_user_sized(False)
            if self._compact:
                self.resize(self.width(), self._COMPACT_H)

    def _load_compact_mode(self, *, default: bool) -> bool:
        return settings_bool(self._settings().value(self._settings_key("compact")), default)

    def _save_compact_mode(self) -> None:
        self._settings().setValue(
            self._settings_key("compact"),
            bool(self._compact),
        )

    def _save_geometry(self) -> None:
        super()._save_geometry()
        # Which layout the saved size belongs to (see __init__).
        self._settings().setValue(
            self._settings_key("geometry_layout"),
            _LAYOUT_COMPACT if self._compact else _LAYOUT_DETAILED,
        )

    def _set_user_sized(self, value: bool) -> None:
        self._user_sized = bool(value)
        self._settings().setValue(self._settings_key("user_sized"), self._user_sized)

    def set_compact_mode(self, on: bool) -> None:
        """Switch between the compact and the detailed layout.

        Nothing happens when the layout is already *on*: in particular
        the window keeps the size it was restored with (creating the
        window used to force the compact height every time).
        """
        on = bool(on)
        if on == self._compact:
            return
        self._compact = on
        self._save_compact_mode()
        # A new layout starts at its own size; the next drag of the
        # corner makes it the user's again.
        self._set_user_sized(False)
        self._fitted_rows = None
        if on:
            self.resize(self.width(), self._COMPACT_H)
        else:
            self._fit_to_rows(self._row_count(self._snap))
        self._save_geometry()
        self._invalidate()
        self.compact_changed.emit(on)

    def compact_mode(self) -> bool:
        return bool(self._compact)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_compact_mode(not self._compact)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # Heights the window gives itself. The per-element sizing is computed
    # proportionally inside :meth:`_paint_content` from the current size
    # and the number of standings rows, so the overlay reflows to
    # whatever footprint the user gives it (fonts shrink to fit).
    _COMPACT_H = 200
    _DETAILED_MIN_H = 200
    _DETAILED_MAX_H = 720
    # Pixels per leaderboard row, and reserved for the header (SESSION /
    # POS / times / AHEAD-BEHIND / "LEADERBOARD" label) and the footer.
    _ROW_HINT_PX = 14
    _HEADER_HINT_PX = 110
    _FOOTER_HINT_PX = 24

    @staticmethod
    def _row_count(snap: Mapping[str, Any]) -> int:
        standings = snap.get("standings")
        return len(standings) if isinstance(standings, list) else 0

    def _fit_to_rows(self, n: int) -> None:
        """Give the detailed layout the height of *n* leaderboard rows."""
        if n <= 0 or n == self._fitted_rows:
            # No classification (no data, or between sessions) is not a
            # reason to shrink: the rows will be back.
            return
        self._fitted_rows = n
        needed = self._HEADER_HINT_PX + n * self._ROW_HINT_PX + self._FOOTER_HINT_PX
        needed = max(self._DETAILED_MIN_H, min(self._DETAILED_MAX_H, needed))
        if needed != self.height():
            self.resize(self.width(), needed)

    def _ingest(self, snap: dict[str, Any]) -> None:
        # The height follows the grid only when the number of cars
        # changes (it used to be pushed back up with every snapshot,
        # fighting the user's drag ten times a second), and never once
        # the user has chosen a size.
        if not self._compact and not self._user_sized:
            self._fit_to_rows(self._row_count(snap))

    def _on_user_resized(self) -> None:
        self._set_user_sized(True)

    def reset_size(self) -> None:
        self._set_user_sized(False)
        self._fitted_rows = None
        super().reset_size()
        if not self._compact:
            self._fit_to_rows(self._row_count(self._snap))
            self._save_geometry()

    # Results of :meth:`_fit_font_pt` for a fixed-pitch family, by
    # (family, weight, point range, box, number of lines, longest line).
    _fit_cache: ClassVar[dict[tuple, tuple[QFont, QFontMetrics, int]]] = {}
    _fixed_pitch: ClassVar[dict[str, bool]] = {}

    @classmethod
    def _fit_font_pt(
        cls,
        lines: list[str],
        max_w: int,
        max_h: int,
        *,
        family: str = "Consolas",
        weight: QFont.Weight = QFont.Weight.Normal,
        min_pt: int = 6,
        max_pt: int = 22,
    ) -> tuple[QFont, QFontMetrics, int]:
        """Pick the largest font that fits ``lines`` in ``max_w`` x ``max_h``.

        Returns ``(font, metrics, line_height_px)``. Falls back to
        ``min_pt`` when even that doesn't fit (caller can then elide).

        The search builds a font and measures every line for each point
        size it tries; three searches ran on every repaint. In a
        fixed-pitch font the answer only depends on the box and on the
        number and length of the lines, so it is remembered.
        """
        fixed = cls._fixed_pitch.get(family)
        if fixed is None:
            fixed = cls._fixed_pitch[family] = QFontInfo(QFont(family)).fixedPitch()
        if not fixed or not all(t.isascii() for t in lines):
            # A driver name with characters the family lacks is drawn in
            # a fallback font of another width: measure it.
            return cls._search_font_pt(lines, max_w, max_h, family, weight, min_pt, max_pt)
        key = (
            family,
            weight,
            min_pt,
            max_pt,
            int(max_w),
            int(max_h),
            len(lines),
            max((len(t) for t in lines), default=0),
        )
        hit = cls._fit_cache.get(key)
        if hit is None:
            if len(cls._fit_cache) >= 256:
                cls._fit_cache.clear()
            hit = cls._search_font_pt(lines, max_w, max_h, family, weight, min_pt, max_pt)
            cls._fit_cache[key] = hit
        return hit

    @staticmethod
    def _search_font_pt(
        lines: list[str],
        max_w: int,
        max_h: int,
        family: str,
        weight: QFont.Weight,
        min_pt: int,
        max_pt: int,
    ) -> tuple[QFont, QFontMetrics, int]:
        if not lines:
            f = QFont(family, min_pt, weight)
            fm = QFontMetrics(f)
            return f, fm, fm.height()
        for pt in range(max_pt, min_pt - 1, -1):
            f = QFont(family, pt, weight)
            fm = QFontMetrics(f)
            lh = fm.height()
            if lh * len(lines) > max_h:
                continue
            widest = max(fm.horizontalAdvance(t) for t in lines)
            if widest <= max_w:
                return f, fm, lh
        f = QFont(family, min_pt, weight)
        fm = QFontMetrics(f)
        return f, fm, fm.height()

    def _paint_shortcut_hint(self, p: QPainter, area: QRectF) -> None:
        p.setPen(QPen(QColor(130, 130, 140)))
        f = QFont("Segoe UI", max(7, int(area.height() * 0.7)), QFont.Weight.Normal)
        p.setFont(f)
        p.drawText(
            area,
            int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
            tr("double-click: compact / detailed"),
        )

    # ----- View + painting ---------------------------------------------

    def _build_view(self) -> SessionView:
        return build_session_view(self._snap)

    def _paint_content(self, p: QPainter, view: SessionView) -> None:
        if self._compact:
            self._paint_compact(p, view)
        else:
            self._paint_detailed(p, view)

    def _paint_compact(self, p: QPainter, view: SessionView) -> None:
        """Three lines plus the big position/lap line, fonts scale to the widget."""
        w = max(40, self.width())
        h = max(40, self.height())
        margin = max(4, int(w * 0.025))
        inner_w = max(20, w - 2 * margin)

        lines = [
            tr("SESSION  {mode}").format(mode=view.mode),
            tr("{position}   LAP {lap}").format(position=view.position, lap=view.lap),
            tr("DELTA {delta}   A {ahead}   B {behind}").format(
                delta=view.delta, ahead=view.ahead, behind=view.behind
            ),
            tr("LEAD {name}").format(name=view.leader[:24]),
        ]
        avail_h = max(20, h - 2 * margin)
        big_font, _big_fm, big_lh = self._fit_font_pt(
            [lines[1]],
            inner_w,
            max(16, int(avail_h * 0.45)),
            family="Consolas",
            weight=QFont.Weight.Bold,
            min_pt=10,
            max_pt=32,
        )
        small_font, _small_fm, small_lh = self._fit_font_pt(
            [lines[0], lines[2], lines[3]],
            inner_w,
            max(12, avail_h - big_lh),
            family="Consolas",
            weight=QFont.Weight.Normal,
            min_pt=7,
            max_pt=16,
        )
        y = float(margin)
        p.setPen(QPen(QColor(150, 150, 160)))
        p.setFont(small_font)
        p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, lines[0])
        y += small_lh
        p.setPen(QPen(QColor(235, 235, 245)))
        p.setFont(big_font)
        p.drawText(QRectF(margin, y, inner_w, big_lh), _LEFT, lines[1])
        y += big_lh
        p.setPen(QPen(QColor(205, 205, 215)))
        p.setFont(small_font)
        for txt in (lines[2], lines[3]):
            if y + small_lh > h - margin:
                break
            p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, txt)
            y += small_lh
        hint_h = max(12, int(h * 0.08))
        self._paint_shortcut_hint(
            p,
            QRectF(margin, h - hint_h - 2, inner_w, hint_h),
        )

    def _paint_detailed(self, p: QPainter, view: SessionView) -> None:
        """Header band plus a leaderboard that takes the rest of the height."""
        w = max(40, self.width())
        h = max(40, self.height())
        margin = max(4, int(w * 0.025))
        inner_w = max(20, w - 2 * margin)
        rows = view.rows
        n_rows = max(1, len(rows))

        hint_h = max(12, int(h * 0.06))
        footer_y = h - hint_h - 2

        # Header: four small lines plus one big line (~2x a small one),
        # about 45 % of the height; the leaderboard takes the rest.
        big_line = tr("{position}   LAP {lap}").format(position=view.position, lap=view.lap)
        small_lines = [
            tr("SESSION  {mode}").format(mode=view.mode),
            tr("CUR {current}   LAST {last}   BEST {best}").format(
                current=view.current, last=view.last, best=view.best
            ),
            tr("AHEAD {ahead}   BEHIND {behind}").format(ahead=view.ahead, behind=view.behind),
            tr("LEADERBOARD"),
        ]
        avail_h = footer_y - margin
        header_h_target = max(60, int(avail_h * 0.45))
        small_lh_target = max(10, header_h_target // 6)
        small_font, _small_fm, small_lh = self._fit_font_pt(
            small_lines,
            inner_w,
            small_lh_target * len(small_lines) + small_lh_target,  # generous
            family="Consolas",
            weight=QFont.Weight.Normal,
            min_pt=7,
            max_pt=max(8, small_lh_target),
        )
        big_target_pt = max(small_font.pointSize() + 2, int(small_font.pointSize() * 1.6))
        big_font, _big_fm, big_lh = self._fit_font_pt(
            [big_line],
            inner_w,
            big_target_pt * 3,
            family="Consolas",
            weight=QFont.Weight.Bold,
            min_pt=small_font.pointSize() + 1,
            max_pt=max(big_target_pt, small_font.pointSize() + 2),
        )
        header_h = small_lh * 4 + big_lh + max(2, int(small_lh * 0.3))

        # Leaderboard: a monospace font in which the widest line fits
        # the width and every row fits the height that is left.
        lb_top = margin + header_h
        lb_h = max(20, footer_y - lb_top)
        row_h_target = max(8, lb_h // n_rows)
        sample_lines = [f"{r.left} {r.name:<14} {r.tail}" for r in rows]
        if not sample_lines:
            sample_lines = [tr("-- no classification yet --")]
        lb_font, lb_fm, lb_lh = self._fit_font_pt(
            sample_lines,
            inner_w,
            row_h_target * len(sample_lines),
            family="Consolas",
            weight=QFont.Weight.Normal,
            min_pt=6,
            max_pt=max(7, row_h_target),
        )
        # When the leaderboard still doesn't fit horizontally at
        # min_pt the name column is elided instead of the gaps and the
        # lap time: position + gap are the most useful at a glance.
        left_w = (
            max(lb_fm.horizontalAdvance(r.left) for r in rows)
            if rows
            else lb_fm.horizontalAdvance("  P99")
        )
        tail_w = max(lb_fm.horizontalAdvance(r.tail) for r in rows) if rows else 0
        sep_w = lb_fm.horizontalAdvance("  ")
        name_w = max(
            lb_fm.horizontalAdvance("AAA"),
            inner_w - left_w - tail_w - 2 * sep_w,
        )

        # ---- Header band -------------------------------------------------
        y = float(margin)
        p.setPen(QPen(QColor(150, 150, 160)))
        p.setFont(small_font)
        p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, small_lines[0])
        y += small_lh
        p.setPen(QPen(QColor(235, 235, 245)))
        p.setFont(big_font)
        p.drawText(QRectF(margin, y, inner_w, big_lh), _LEFT, big_line)
        y += big_lh
        p.setPen(QPen(QColor(205, 205, 215)))
        p.setFont(small_font)
        p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, small_lines[1])
        y += small_lh
        p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, small_lines[2])
        y += small_lh
        p.setPen(QPen(QColor(150, 150, 160)))
        p.drawText(QRectF(margin, y, inner_w, small_lh), _LEFT, small_lines[3])

        # ---- Leaderboard rows -------------------------------------------
        p.setFont(lb_font)
        if not rows:
            p.setPen(QPen(QColor(180, 180, 190)))
            p.drawText(
                QRectF(margin, lb_top, inner_w, lb_h),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop),
                tr("-- no classification yet --"),
            )
        row_y = float(lb_top)
        for row in rows:
            if row_y + lb_lh > footer_y:
                break
            # Highlight the observed car.
            p.setPen(QPen(QColor(255, 215, 90) if row.is_view else QColor(220, 220, 230)))
            p.drawText(QRectF(margin, row_y, left_w, lb_lh), _LEFT, row.left)
            p.drawText(
                QRectF(margin + left_w + sep_w, row_y, name_w, lb_lh),
                _LEFT,
                lb_fm.elidedText(row.name, Qt.TextElideMode.ElideRight, int(name_w)),
            )
            # Tail starts at a fixed x so gap/interval columns line up.
            p.drawText(QRectF(margin + inner_w - tail_w, row_y, tail_w, lb_lh), _LEFT, row.tail)
            row_y += lb_lh

        # ---- Footer hint ------------------------------------------------
        self._paint_shortcut_hint(
            p,
            QRectF(margin, footer_y, inner_w, hint_h),
        )
