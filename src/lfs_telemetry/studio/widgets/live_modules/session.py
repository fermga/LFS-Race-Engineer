"""Session summary overlay: position, lap, times, gaps and leaderboard."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QMouseEvent,
    QPainter,
    QPen,
)

from ....lfs_paths import settings_bool
from ....telemetry.map_markers import penalty_label
from ....telemetry.timing_marks import TimingMarks, timing_marks
from ...i18n import tr, tr_noop
from ...theme import (
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_DRIVER,
    OVERLAY_FASTEST,
    OVERLAY_GOOD,
    OVERLAY_INK,
    OVERLAY_PAST,
    OVERLAY_TEXT,
)
from .._driver_name import NameRuns, draw_name, name_runs
from .._format import (
    NO_VALUE,
    delta_gain,
    format_clock_ms,
    format_delta_ms,
    format_gap_seconds,
    format_lap_number,
    format_position,
    with_unit,
)
from ..live_data_source import (
    LiveDataSource,
    snapshot_car_count,
    snapshot_observed_lap,
)
from ._base import (
    CAPTION_PT,
    NOTE_PT,
    PAD,
    _LiveModuleWindow,
    display_font,
)

# ---------------------------------------------------------------------------
# What the window shows (no painter involved: tested as data)
# ---------------------------------------------------------------------------


_NO_TIMING = TimingMarks()


@dataclass(frozen=True)
class SessionRow:
    """One leaderboard line, including the icons in the name column."""

    pos: str
    name: str
    penalty: str
    retired: bool
    lap: str  # the lap the car is on (a race only)
    time: str  # its last lap in a race, its best lap otherwise
    gap: str  # to the leader
    interval: str  # to the car ahead
    pit: str  # stops made
    is_view: bool
    name_runs: NameRuns = ()
    timing: TimingMarks = _NO_TIMING


@dataclass(frozen=True)
class SessionView:
    """Every text of the session window for one snapshot."""

    mode: str
    is_race: bool
    position: str
    lap: str
    penalty: str
    delta: str
    delta_gain: bool | None
    ahead: str
    behind: str
    current: str
    last: str
    best: str
    leader: str
    rows: tuple[SessionRow, ...]
    leader_runs: NameRuns = ()
    timing: TimingMarks = _NO_TIMING
    record_label: str = ""
    record: str = ""


_MODE_LABELS = {
    "race": tr_noop("RACE"),
    "qualifying": tr_noop("QUALIFYING"),
    "practice": tr_noop("PRACTICE"),
}
_RECORD_LABELS = {
    "race": tr_noop("Fastest lap"),
    "qualifying": tr_noop("Pole"),
    "practice": tr_noop("Session best"),
}


def _gap_text(ms: object, seconds: object) -> str:
    """Keep official timing to the millisecond and estimates at their usual precision."""
    if type(ms) is int and ms >= 0:
        return f"+{ms / 1000:.3f}"
    if (type(seconds) is int or type(seconds) is float) and seconds >= 0:
        return f"+{format_gap_seconds(seconds)}"
    return ""


def _leader_gap_text(row: Mapping[str, Any]) -> str:
    laps_down = int(row.get("laps_down") or 0)
    if laps_down >= 1:
        return f"+{laps_down}L"
    return _gap_text(row.get("gap_to_leader_ms"), row.get("gap_to_leader_s"))


def _lap_text(lap: object, total: int | None) -> str:
    # LFS still counts the slowing-down lap after the chequered flag.
    if total is not None and isinstance(lap, int | float):
        lap = min(lap, total)
    return format_lap_number(lap)


def _row_view(
    row: Mapping[str, Any],
    timing: TimingMarks,
    *,
    place: object,
    is_race: bool,
    total: int | None,
    live: bool,
) -> SessionRow:
    """Leaderboard line for one ``standings`` entry."""
    stops = int(row.get("pit_stops") or 0)
    return SessionRow(
        pos=format_position(place, prefix=""),
        name=str(row.get("name") or "?"),
        penalty=penalty_label(row.get("penalty")) if live else "",
        retired=live and row.get("retired") is True,
        lap=_lap_text(row.get("lap"), total) if is_race else "",
        time=format_clock_ms(row.get("last_lap_ms" if is_race else "best_lap_ms")),
        gap=_leader_gap_text(row),
        interval=_gap_text(row.get("interval_ms"), row.get("interval_s")),
        pit=str(stops) if stops > 0 else "",
        is_view=bool(row.get("view")),
        name_runs=name_runs(row),
        timing=timing,
    )


def build_session_view(snap: Mapping[str, Any], *, compact: bool = False) -> SessionView:
    """The texts of the session window for *snap*.

    Both layouts use the observed car's lap and penalty. Race positions
    come from LFS, with a dash for unknown (0). Practice and qualifying
    use the published best-lap order, as in Observer.
    """
    mode = str(snap.get("session_mode") or "practice")
    traffic = snap.get("traffic")
    if not isinstance(traffic, Mapping):
        traffic = {}
    standings = snap.get("standings")
    if not isinstance(standings, list):
        standings = []
    entries = [row for row in standings if isinstance(row, dict)]
    delta_ms = snap.get("delta_vs_best_ms")
    distance = snap.get("race_laps_total") if mode == "race" else None
    total = distance if type(distance) is int and distance > 0 else None
    lap = _lap_text(snapshot_observed_lap(snap), total)
    live = snap.get("insim_connected") is not False and not snap.get("capture_ended")
    marks = (
        timing_marks(entries, mode, sectors=snap.get("num_sectors"))
        if live
        else [_NO_TIMING] * len(entries)
    )
    is_race = mode == "race"
    ranked = [
        (row, mark, row.get("pos") if is_race else rank)
        for rank, (row, mark) in enumerate(zip(entries, marks, strict=True), 1)
    ]
    # Never attribute one driver's notices or timing to another during a switch.
    views = [entry for entry in ranked if entry[0].get("view") is True]
    position = snap.get("view_position") if is_race else None
    timing = _NO_TIMING
    penalty = ""
    if len(views) == 1:
        observed, timing, place = views[0]
        if not is_race:
            position = place
        if live:
            penalty = penalty_label(observed.get("penalty"))
    record_label = record = ""
    rows: tuple[SessionRow, ...]
    if compact:
        # Hidden rows must not trigger a repaint. Expanding rebuilds the
        # view from the latest snapshot, including changes skipped here.
        first = entries[0] if entries else None
        leader = str(first.get("name") or "?") if first is not None else NO_VALUE
        leader_runs = name_runs(first) if first is not None else ()
        for row, mark, place in ranked:
            if mark.best == "fastest":
                record_label = tr(_RECORD_LABELS.get(mode, _RECORD_LABELS["practice"]))
                pos = format_position(place, fallback="")
                best = format_clock_ms(row.get("best_lap_ms"))
                record = f"{pos} · {best}" if pos else best
                break
        rows = ()
    else:
        rows = tuple(
            _row_view(row, mark, place=place, is_race=is_race, total=total, live=live)
            for row, mark, place in ranked
        )
        leader = rows[0].name if rows else NO_VALUE
        leader_runs = rows[0].name_runs if rows else ()
    return SessionView(
        mode=tr(_MODE_LABELS.get(mode, "PRACTICE")),
        is_race=is_race,
        position=format_position(position, snapshot_car_count(snap)),
        lap=f"{lap}/{total}" if total and lap != NO_VALUE else lap,
        penalty=penalty,
        delta=format_delta_ms(delta_ms),
        delta_gain=delta_gain(delta_ms),
        ahead=with_unit(format_gap_seconds(traffic.get("ahead_gap_s")), "s"),
        behind=with_unit(format_gap_seconds(traffic.get("behind_gap_s")), "s"),
        current=format_clock_ms(snap.get("current_lap_ms")),
        last=format_clock_ms(snap.get("last_lap_ms")),
        best=format_clock_ms(snap.get("best_lap_ms")),
        leader=leader,
        leader_runs=leader_runs,
        rows=rows,
        timing=timing,
        record_label=record_label,
        record=record,
    )


# ---------------------------------------------------------------------------
# Window
# ---------------------------------------------------------------------------

_LEFT = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
_RIGHT = int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
_CENTRE = int(Qt.AlignmentFlag.AlignCenter)

_LAYOUT_COMPACT = "compact"
_LAYOUT_DETAILED = "detailed"
_TIMING_COLOURS = {"fastest": OVERLAY_FASTEST, "pb": OVERLAY_GOOD, "bad": OVERLAY_BAD}


def _fit_cell(metrics: QFontMetricsF, font: QFont, text: str, width: float) -> QFont:
    """Keep long times and translated headings inside their own column."""
    advance = metrics.horizontalAdvance(text)
    if advance <= width:
        return font
    fitted = QFont(font)
    fitted.setStretch(max(1, int(100 * width / advance)))
    return fitted


def _paint_retirement(p: QPainter, box: QRectF) -> None:
    """A grey cross beside the driver's name, independent of installed fonts."""
    p.save()
    p.translate(box.topLeft())
    p.scale(box.width() / 14, box.height() / 14)
    p.setPen(QPen(OVERLAY_INK, 0.7))
    p.setBrush(OVERLAY_CAPTION)
    p.drawEllipse(QRectF(0, 0, 14, 14))
    p.setPen(QPen(OVERLAY_INK, 2))
    p.drawLine(4, 4, 10, 10)
    p.drawLine(4, 10, 10, 4)
    p.restore()


class SessionInfoWindow(_LiveModuleWindow):
    """Compact dynamic session summary for the floating overlay.

    Size: in the detailed layout the height follows the number of
    classified cars (it is set when that number changes, not with every
    snapshot) until the user drags the corner; from then on the size is
    theirs, and the whole picture shrinks to fit instead. Changing the
    layout (a double click on the window does, and so does the Overlay
    tab), or resetting the size from the tab, hands the height back to
    the window.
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
            size=(self._DESIGN_W, self._DETAILED_MIN_H),
            title="LFS Live - session info",
            opacity=opacity,
        )
        self._compact = self._load_compact_mode(default=False)
        # Has the user sized the window by hand? Then it is left alone.
        self._user_sized = not self._example and settings_bool(
            self._settings().value(self._settings_key("user_sized")), False
        )
        # Number of leaderboard rows the height was last fitted to.
        self._fitted_rows: int | None = None
        saved_for = self._settings().value(self._settings_key("geometry_layout"))
        if (
            not self._example
            and saved_for is not None
            and (str(saved_for) == _LAYOUT_COMPACT) != self._compact
        ):
            # The layout was changed from the Live tab while this window
            # did not exist: the size that was restored belongs to the
            # other layout. Start this one at its own size.
            self._set_user_sized(False)
        if self._compact and not self._user_sized:
            # The compact layout has one height, unless the user chose another.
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

    # The window is designed 360 wide. Its header (session, position and
    # lap, the three lap times, delta and gaps) is the same in both
    # layouts; the compact one adds the name of the leader and the
    # detailed one the leaderboard, a row per car, so its height follows
    # the grid. Everything is drawn at one scale (:meth:`_unit`): a window
    # the user made smaller than its content shrinks the whole picture,
    # and a long name is cut, it does not make the rest smaller.
    _DESIGN_W = 360
    _COMPACT_H = 118
    # Pixels per leaderboard row, and reserved for the header (with the
    # headings of the columns) and under the last row.
    _ROW_HINT_PX = 15
    _HEADER_HINT_PX = 110
    _FOOTER_HINT_PX = 8
    # The detailed layout is never shorter than with one row, which is
    # also its height before there is a classification.
    _DETAILED_MIN_H = _HEADER_HINT_PX + _ROW_HINT_PX + _FOOTER_HINT_PX
    _DETAILED_MAX_H = 720

    @staticmethod
    def _row_count(snap: Mapping[str, Any]) -> int:
        standings = snap.get("standings")
        return len(standings) if isinstance(standings, list) else 0

    def _fit_to_rows(self, n: int) -> None:
        """Fit the grid below the chosen top edge without losing the resize grip."""
        if n <= 0 or n == self._fitted_rows:
            # No classification (no data, or between sessions) is not a
            # reason to shrink: the rows will be back.
            return
        self._fitted_rows = n
        needed = self._HEADER_HINT_PX + n * self._ROW_HINT_PX + self._FOOTER_HINT_PX
        needed = max(self._DETAILED_MIN_H, min(self._DETAILED_MAX_H, needed))
        if not self._example and (screen := self.screen()) is not None:
            available = screen.availableGeometry().bottom() + 1 - self.y()
            needed = min(needed, max(self.minimumHeight(), available))
        if needed != self.height():
            self.resize(self.width(), needed)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        # A move changes the available height even when the grid is unchanged.
        # Refit once before saving, never while the user is dragging.
        if self._drag_offset is not None and not self._compact and not self._user_sized:
            self._fitted_rows = None
            self._fit_to_rows(self._row_count(self._snap))
        super().mouseReleaseEvent(event)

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
        if self._compact:
            self.resize(self.width(), self._COMPACT_H)
        else:
            self._fit_to_rows(self._row_count(self._snap))
        self._save_geometry()

    # ----- Scale -------------------------------------------------------------

    def _minimum_size(self) -> tuple[int, int]:
        # A little over half the design, for either layout. (A long
        # leaderboard squeezed into it is smaller still: that is the
        # user's choice, and the tab gives the size back.)
        return (200, 74)

    def _design_height(self) -> float:
        """Height of what the window shows now, at the scale of the design."""
        if self._compact:
            return float(self._COMPACT_H)
        rows = max(1, self._row_count(self._snap))
        return float(self._HEADER_HINT_PX + rows * self._ROW_HINT_PX + self._FOOTER_HINT_PX)

    def _unit(self) -> float:
        return min(self.width() / self._DESIGN_W, self.height() / self._design_height())

    # ----- View + painting ---------------------------------------------

    def _build_view(self) -> SessionView:
        return build_session_view(self._snap, compact=self._compact)

    def _paint_content(self, p: QPainter, view: SessionView) -> None:
        px = self._px
        pad = self._px(PAD)
        inner_w = self.width() - 2 * pad
        third = inner_w / 3.0
        delta_colour = OVERLAY_TEXT
        if view.delta_gain is not None:
            delta_colour = OVERLAY_GOOD if view.delta_gain else OVERLAY_BAD

        # A fixed place for the three values the driver reads at a glance.
        # Changes in the number of cars never move the lap or the delta.
        caption = self._caption_font()
        fields = (
            (view.mode, view.position, _LEFT, OVERLAY_DRIVER),
            (tr("LAP"), view.lap, _CENTRE, OVERLAY_TEXT),
            ("DELTA", view.delta, _RIGHT, delta_colour),
        )
        for i, (label, value, flags, colour) in enumerate(fields):
            left = pad + i * third
            self._draw_text(
                p, QRectF(left, px(4), third, px(14)), flags, label, caption, OVERLAY_CAPTION
            )
            self._draw_text(
                p,
                QRectF(left, px(17), third, px(31)),
                flags,
                value,
                display_font(self._font(21), value, third),
                OVERLAY_CAPTION if value == NO_VALUE else colour,
            )

        # Right-align the clocks. Their milliseconds and the gaps below
        # stay put when the number of whole minutes or seconds changes.
        clocks = (
            (tr("CUR"), view.current, ""),
            (tr("LAST"), view.last, view.timing.last),
            (tr("BEST"), view.best, view.timing.best),
        )
        self._paint_progress(p, pad - px(3.5), px(58), view.timing.progress)
        for i, (label, value, mark) in enumerate(clocks):
            area = QRectF(pad + i * third, px(48), third, px(20))
            self._paint_pair(
                p,
                area,
                label,
                value,
                template="88:88.888",
                colour=_TIMING_COLOURS.get(mark, OVERLAY_TEXT),
            )
        # The gap between intervals leaves space for a single penalty in both layouts.
        width = px(112)
        offset = inner_w / 4
        for i, (label, value) in enumerate(
            ((tr("AHEAD"), view.ahead), (tr("BEHIND"), view.behind))
        ):
            centre = self.width() - pad - offset if i else pad + offset
            area = QRectF(centre - width / 2, px(68), width, px(20))
            self._paint_pair(p, area, label, value, template="888 s")

        if view.penalty:
            badge = QRectF(self.width() / 2 - px(25), px(69), px(50), px(18))
            self._paint_penalty(p, badge, view.penalty, NOTE_PT)

        if self._compact:
            leader = QRectF(pad, px(91), inner_w, px(20))
            self._stripe(p, leader)
            if view.record:
                # Keep the leader's own LFS colours. A record may belong to a lapped car.
                label = view.record_label
                metrics = QFontMetricsF(caption)
                if metrics.horizontalAdvance(label) > px(100):
                    label = tr("BEST")
                width = metrics.horizontalAdvance(label) + px(108)
                record = QRectF(leader.right() - width, leader.top(), width, leader.height())
                leader.setRight(record.left() - px(4))
                self._paint_pair(
                    p,
                    record,
                    label,
                    view.record,
                    template="P88 · 88:88.888",
                    colour=OVERLAY_FASTEST,
                )
            self._paint_pair(p, leader, tr("LEADER"), view.leader, runs=view.leader_runs)
        else:
            self._paint_leaderboard(p, view, pad, inner_w)

    def _paint_progress(self, p: QPainter, x: float, y: float, mark: str) -> None:
        """A narrow split indicator, independent of lap times and traffic gaps."""
        if not mark:
            return
        half = self._px(1.25)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_TIMING_COLOURS[mark])
        p.drawRoundedRect(QRectF(x - half, y - self._px(4.5), 2 * half, self._px(9)), half, half)

    def _paint_penalty(self, p: QPainter, badge: QRectF, text: str, size: float) -> None:
        font = self._font(size)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(OVERLAY_PAST)
        p.drawRoundedRect(badge, self._px(3), self._px(3))
        p.setFont(_fit_cell(QFontMetricsF(font), font, text, badge.width() - self._px(6)))
        p.setPen(OVERLAY_INK)
        p.drawText(badge, _CENTRE, text)

    def _stripe(self, p: QPainter, area: QRectF) -> None:
        """Separate the classification from the timing panel in both layouts."""
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._inset())
        margin = self._px(5)
        p.drawRoundedRect(area.adjusted(-margin, 0, margin, 0), self._px(3), self._px(3))

    def _paint_pair(
        self,
        p: QPainter,
        row: QRectF,
        label: str,
        value: str,
        *,
        template: str = "",
        runs: NameRuns = (),
        colour: QColor = OVERLAY_TEXT,
    ) -> None:
        """A caption and a value in a stable slot. Only names may be elided."""
        caption_font = self._caption_font()
        label_w = QFontMetricsF(caption_font).horizontalAdvance(label)
        font = self._font(NOTE_PT + 0.5)
        metrics = QFontMetricsF(font)
        offset = label_w + self._px(6)
        if template:
            width = min(row.width() - self._px(6), offset + metrics.horizontalAdvance(template))
            row = QRectF(row.center().x() - width / 2, row.top(), width, row.height())
        available = row.adjusted(offset, 0, 0, 0)
        if template:
            font = _fit_cell(metrics, font, value, available.width())
        else:
            value = metrics.elidedText(value, Qt.TextElideMode.ElideRight, available.width())
        self._draw_text(p, row, _LEFT, label, caption_font, OVERLAY_CAPTION)
        if runs:
            draw_name(p, available, value, runs, font, OVERLAY_TEXT, edged=self._edged())
            return
        self._draw_text(
            p,
            available,
            _RIGHT if template else _LEFT,
            value,
            font,
            OVERLAY_CAPTION if value in (NO_VALUE, "--:--.---") else colour,
        )

    def _paint_leaderboard(
        self, p: QPainter, view: SessionView, pad: float, inner_w: float
    ) -> None:
        """The headings of the columns and a row per classified car.

        Every column has its heading and its own place, so a number is
        never read for another: position, driver, lap (in a race), last
        or best lap, gap to the leader, interval to the car ahead, pit
        stops. The name takes the room that is left and is cut to it.
        """
        px = self._px
        # (heading, width, flags); the name column is the one without a width.
        time_head = tr("LAST") if view.is_race else tr("BEST")
        time_column = 3 if view.is_race else 2
        columns: list[tuple[str, float, int]] = [
            ("#", px(16.0), _RIGHT),
            (tr("DRIVER"), 0.0, _LEFT),
            *([(tr("LAP"), px(34.0), _RIGHT)] if view.is_race else []),
            (time_head, px(58.0), _RIGHT),
            # Timed sessions leave the lap column free for thousandths.
            (tr("GAP"), px(34.0 if view.is_race else 43.0), _RIGHT),
            (tr("INT"), px(32.0 if view.is_race else 43.0), _RIGHT),
            (tr("PIT"), px(39.0), _RIGHT),
        ]
        spacing = px(5.0)
        fixed = sum(width for _head, width, _flags in columns) + spacing * (len(columns) - 1)
        name_w = max(px(30.0), inner_w - fixed)
        lefts: list[tuple[float, float, int]] = []
        x = pad
        for _head, width, flags in columns:
            width = width or name_w
            lefts.append((x, width, flags))
            x += width + spacing

        head_font = self._font(CAPTION_PT - 1.0, QFont.Weight.DemiBold)
        head_metrics = QFontMetricsF(head_font)
        head = QRectF(pad, px(90), inner_w, px(18))
        self._stripe(p, head)
        for (heading, _w, _f), (left, width, flags) in zip(columns, lefts, strict=True):
            self._draw_text(
                p,
                QRectF(left, head.top(), width, head.height()),
                flags,
                heading,
                _fit_cell(head_metrics, head_font, heading, width),
                OVERLAY_CAPTION,
            )

        top = px(float(self._HEADER_HINT_PX))
        row_h = px(float(self._ROW_HINT_PX))
        if not view.rows:
            self._draw_text(
                p,
                QRectF(pad, top, inner_w, row_h),
                _LEFT,
                tr("-- no classification yet --"),
                self._font(NOTE_PT - 0.5, QFont.Weight.Normal),
                OVERLAY_CAPTION,
            )
            return
        plain = self._font(9.5, QFont.Weight.Normal)
        own = self._font(9.5, QFont.Weight.Bold)
        row_metrics = (QFontMetricsF(plain), QFontMetricsF(own))
        band = QColor(OVERLAY_DRIVER)
        band.setAlphaF(0.16)
        # Snap row boundaries in device pixels. Font overhang and antialiased
        # badges must not bleed into a neighbour on fractional scales.
        ratio = p.device().devicePixelRatioF()
        header_px = round(top * ratio)
        stride = row_h * ratio
        for index_in_table, line in enumerate(view.rows):
            y = (header_px + round(index_in_table * stride)) / ratio
            row_h = (round((index_in_table + 1) * stride) - round(index_in_table * stride)) / ratio
            if y + row_h > self.height() + 0.5:
                break
            p.save()
            p.setClipRect(QRectF(0, y, self.width(), row_h), Qt.ClipOperation.IntersectClip)
            font = own if line.is_view else plain
            metrics = row_metrics[1 if line.is_view else 0]
            if line.is_view:
                # The bright rail still points out the observed car when
                # the background is transparent or colours are hard to tell.
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(band)
                p.drawRoundedRect(QRectF(pad - px(5), y, inner_w + px(10), row_h), px(3), px(3))
                p.setBrush(OVERLAY_DRIVER)
                p.drawRoundedRect(QRectF(pad - px(5), y, px(3), row_h), px(1), px(1))
            self._paint_progress(p, lefts[1][0] - spacing / 2, y + row_h / 2, line.timing.progress)
            available = name_w
            if line.penalty:
                # With several badges, also use free space before the right-aligned lap.
                # Keep the lap and every timing column in its normal position.
                if view.is_race and line.retired:
                    spare = lefts[2][1] - metrics.horizontalAdvance(line.lap)
                    available += min(px(14), max(0.0, spare))
                width = px(24 if line.penalty in ("DT", "SG") else 35)
                badge = QRectF(lefts[1][0] + available - width, y + px(1), width, row_h - px(2))
                self._paint_penalty(p, badge, line.penalty, CAPTION_PT)
                available -= width + px(2)
            if line.retired:
                available -= px(15)
                box = QRectF(lefts[1][0] + available, y + row_h / 2 - px(6.5), px(13), px(13))
                _paint_retirement(p, box)
                available -= px(2)
            name = metrics.elidedText(line.name, Qt.TextElideMode.ElideRight, available)
            cells = [line.pos, name]
            if view.is_race:
                cells.append(line.lap)
            cells += [line.time, line.gap, line.interval, line.pit]
            for index, (text, (left, width, flags)) in enumerate(zip(cells, lefts, strict=True)):
                if text:
                    colour = OVERLAY_DRIVER if line.is_view and index < 2 else OVERLAY_TEXT
                    if index == 0 and line.timing.best == "fastest":
                        colour = OVERLAY_FASTEST
                    elif index == time_column:
                        mark = line.timing.last if view.is_race else line.timing.best
                        colour = _TIMING_COLOURS.get(mark, OVERLAY_TEXT)
                    elif index == 1:
                        width = available
                    rect = QRectF(left, y, width, row_h)
                    fitted = _fit_cell(metrics, font, text, width)
                    if index == 1 and line.name_runs:
                        draw_name(
                            p, rect, text, line.name_runs, fitted, colour, edged=self._edged()
                        )
                        continue
                    self._draw_text(
                        p,
                        rect,
                        flags,
                        text,
                        fitted,
                        OVERLAY_CAPTION if text in (NO_VALUE, "--:--.---") else colour,
                    )
            p.restore()
