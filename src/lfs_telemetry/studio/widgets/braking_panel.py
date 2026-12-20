"""How the car brakes on the tyres of LFS, drawn: part of the Set-up tab.

One small chart for each axle: the braking curve of its tyres as the laps
showed it (grip by how much the wheel slips, see
:mod:`lfs_telemetry.telemetry.braking`), with three marks on it. A dashed
line where the tyre peaks; a red line at what the pedal at its end asks
of that tyre now; a green one at what it would ask with the brakes sized
for the tyres. A red line above the curve is an axle that locks; one far
under it, brakes that run out before the tyres do.

Under each chart a bar says where the axle spends the hard braking: under
its peak, at it, past it, locked. Beside the charts, the few figures the
sizing rests on, a line each.

The panel draws what :func:`~lfs_telemetry.telemetry.braking.review_braking`
and :func:`~lfs_telemetry.telemetry.braking.size_brakes` worked out; it
measures nothing itself.
"""

from __future__ import annotations

import math

import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ...telemetry.braking import AxleWork, BrakeBalance, BrakeSizing, BrakingReview, TyreCurve
from ..i18n import tr
from ..theme import (
    GRID_COLOR,
    KPI_LEVEL_COLORS,
    PANEL_COLOR,
    SECONDARY_TEXT_COLOR,
    SECTOR_COLORS,
    TEXT_COLOR,
    TILE_COLOR,
)

#: The slips marked on the axis of a chart (%): it is drawn on a scale of
#: ratios, because the curve does all its work under a tenth and a locked
#: wheel is at a hundred.
_SLIP_TICKS = (1, 2, 5, 10, 20, 50, 100)
_SLIP_RANGE = (0.4, 120.0)
#: Under, at the peak, past it, locked.
_WORK_COLOURS = (
    SECTOR_COLORS[0],
    KPI_LEVEL_COLORS["good"],
    KPI_LEVEL_COLORS["warn"],
    KPI_LEVEL_COLORS["bad"],
)
_NOW_COLOUR = KPI_LEVEL_COLORS["bad"]
_SIZED_COLOUR = KPI_LEVEL_COLORS["good"]
FRONT, REAR = "front", "rear"


def _slip_x(slip: float) -> float:
    """Where a slip ratio goes on the axis of a chart."""
    return math.log10(max(100.0 * slip, _SLIP_RANGE[0]))


class _WorkBar(QWidget):
    """Where an axle spends the hard braking: four shares side by side."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shares: tuple[float, ...] = ()
        self.setFixedHeight(8)

    def set_shares(self, shares: tuple[float, ...]) -> None:
        self._shares = shares
        self.update()

    def shares(self) -> tuple[float, ...]:
        return self._shares

    def paintEvent(self, _event) -> None:
        total = sum(self._shares)
        if total <= 0.0:
            return
        painter = QPainter(self)
        painter.setPen(Qt.PenStyle.NoPen)
        left, width = 0.0, float(self.width())
        for share, colour in zip(self._shares, _WORK_COLOURS, strict=True):
            span = width * share / total
            painter.setBrush(QColor(colour))
            painter.drawRect(QRectF(left, 0.0, span, float(self.height())))
            left += span
        painter.end()


class _AxleChart(QWidget):
    """The curve of the tyres of one axle, the marks on it, and where the axle works."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        self._title = QLabel(title, self)
        self._title.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: 600;")
        layout.addWidget(self._title)
        self._widget = pg.PlotWidget(self)
        self._widget.setBackground(PANEL_COLOR)
        self._widget.setMinimumHeight(170)
        self._plot: pg.PlotItem = self._widget.getPlotItem()
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setMouseEnabled(x=False, y=False)
        self._plot.showGrid(x=False, y=True, alpha=0.15)
        for name in ("left", "bottom"):
            axis = self._plot.getAxis(name)
            axis.setTextPen(SECONDARY_TEXT_COLOR)
            axis.enableAutoSIPrefix(False)
        self._plot.getAxis("bottom").setTicks(
            [[(math.log10(value), f"{value} %") for value in _SLIP_TICKS]]
        )
        self._plot.setXRange(math.log10(_SLIP_RANGE[0]), math.log10(_SLIP_RANGE[1]), padding=0.0)
        layout.addWidget(self._widget, 1)
        self._bar = _WorkBar(self)
        layout.addWidget(self._bar)
        self._caption = QLabel("", self)
        self._caption.setWordWrap(True)
        self._caption.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt;")
        layout.addWidget(self._caption)
        self._points: tuple[list[float], list[float]] = ([], [])
        self._marks: dict[str, float] = {}

    def show_axle(
        self, curve: TyreCurve, work: AxleWork | None, asked_now: float | None, sized: float | None
    ) -> None:
        self._plot.clear()
        slips, grips = [100.0 * slip for slip in curve.slip], list(curve.grip)
        self._points = (slips, grips)
        self._plot.addItem(
            pg.PlotDataItem(
                [_slip_x(slip) for slip in curve.slip],
                grips,
                pen=pg.mkPen(TEXT_COLOR, width=2),
                symbol="o",
                symbolSize=5,
                symbolBrush=TEXT_COLOR,
                symbolPen=None,
            )
        )
        self._marks = {"peak_slip": 100.0 * curve.peak_slip, "peak_grip": curve.peak_grip}
        dashed = pg.mkPen(SECONDARY_TEXT_COLOR, width=1, style=Qt.PenStyle.DashLine)
        self._plot.addItem(pg.InfiniteLine(_slip_x(curve.peak_slip), angle=90, pen=dashed))
        top = curve.peak_grip
        for key, value, colour in (
            ("now", asked_now, _NOW_COLOUR),
            ("sized", sized, _SIZED_COLOUR),
        ):
            if value is None:
                continue
            self._marks[key] = value
            self._plot.addItem(
                pg.InfiniteLine(value, angle=0, pen=pg.mkPen(colour, width=2)),
                ignoreBounds=True,
            )
            top = max(top, value)
        self._plot.setYRange(0.0, min(2.5, 1.1 * top), padding=0.0)

        if curve.peak_seen:
            said = tr("Peak {grip:.2f} at {pct:.1f} % of slip.")
        else:
            said = tr(
                "Not taken to its peak: the most it showed is {grip:.2f} at {pct:.1f} % of slip."
            )
        said = said.format(grip=curve.peak_grip, pct=100.0 * curve.peak_slip)
        if curve.locked_grip is not None:
            said += " " + tr("Locked: {grip:.2f}.").format(grip=curve.locked_grip)
        if work is not None:
            shares = (work.under_pct, work.at_peak_pct, work.past_pct, work.locked_pct)
            self._bar.set_shares(shares)
            said += " " + tr(
                "Braking hard: {under:.0f} % under the peak, {at:.0f} % at it, {past:.0f} % "
                "past it, {locked:.0f} % locked; {used:.2f} of the load in use."
            ).format(
                under=shares[0], at=shares[1], past=shares[2], locked=shares[3], used=work.grip_used
            )
        else:
            self._bar.set_shares(())
        self._caption.setText(said)

    # What the chart shows (read by the tests).
    def points(self) -> tuple[list[float], list[float]]:
        return self._points

    def marks(self) -> dict[str, float]:
        return dict(self._marks)

    def shares(self) -> tuple[float, ...]:
        return self._bar.shares()

    def caption(self) -> str:
        return self._caption.text()


def _asked_now(sizing: BrakeSizing) -> tuple[float, float]:
    """What the pedal at its end asks of the tyres of each axle now: force over their load."""
    front = (sizing.front_static_pct + sizing.transfer_pct_per_g * sizing.full_pedal_g) / 100.0
    front = min(0.95, max(0.05, front))
    return sizing.front_gain / front, sizing.rear_gain / (1.0 - front)


def figure_lines(
    review: BrakingReview, sizing: BrakeSizing | None, balance: BrakeBalance | None = None
) -> list[str]:
    """The figures the sizing of the brakes and their balance rest on, a line each."""
    lines = []
    if sizing is not None:
        lines.append(
            tr(
                "Pedal at its end: {now:.2f} g. With the brakes sized for these tyres: "
                "{best:.2f} g ({gain:+.0f} %)."
            ).format(now=sizing.full_pedal_g, best=sizing.best_g, gain=sizing.gain_pct)
        )
    if balance is not None:
        lines.append(
            tr(
                "Brake balance: in the hard braking in a straight line the front tyres make "
                "{now:.0f} % of the force. With the load each wheel carries there, both axles "
                "are as near their limit with {even:.0f} %."
            ).format(now=balance.front_now_pct, even=balance.even_front_pct)
        )
        lines.append(
            tr(
                "That even balance is the one for a race and for a base: neither axle gives "
                "up first. For one qualifying lap it can go a few points further to the rear. "
                "Measured with the LFS AI in three cars: 3 to 4 points further back gained it "
                "up to a tenth of a second a lap, with its rear tyres past their grip for half "
                "of the hard braking. In these laps the rear tyres are past it {rear:.0f} % of "
                "that braking and the front ones {front:.0f} %."
            ).format(rear=balance.rear_past_pct, front=balance.front_past_pct)
        )
    if sizing is not None:
        lines.append(
            tr(
                "Weight on the front axle: {static:.0f} % at rest, {transfer:.0f} points more "
                "for each g. The air and the slope add {other:.2f} g."
            ).format(
                static=sizing.front_static_pct,
                transfer=sizing.transfer_pct_per_g,
                other=sizing.other_g,
            )
        )
    hard = review.hard
    if hard is not None:
        lines.append(
            tr(
                "Hard braking in a straight line: {seconds:.1f} s a lap at {decel:.2f} g (the "
                "hardest, {peak:.2f} g). The front axle carries {load:.0f} % of the weight "
                "there and makes {force:.0f} % of the force."
            ).format(
                seconds=hard.seconds,
                decel=hard.decel_g,
                peak=review.peak_decel_g,
                load=hard.front_load_pct,
                force=hard.front_force_pct,
            )
        )
    entry = review.entry
    if entry is not None:
        lines.append(
            tr(
                "Into the corners: {seconds:.1f} s a lap braking and turning, the rear axle "
                "locked {locked:.1f} s of them."
            ).format(seconds=entry.seconds, locked=entry.rear_locked_s)
        )
    for side, sentence in (
        (
            review.rear_side,
            tr(
                "A rear tyre that is braking gives {braked:.2f} of its load sideways, against "
                "{free:.2f} when it is not."
            ),
        ),
        (
            review.front_side,
            tr(
                "A front tyre that is braking gives {braked:.2f} of its load sideways, against "
                "{free:.2f} when it is not."
            ),
        ),
    ):
        if side is not None and len(side.grip) >= 2:
            lines.append(sentence.format(braked=side.grip[-1], free=side.grip[0]))
    if sizing is not None and sizing.pedal_held:
        lines.append(
            tr(
                "You hold the pedal at its end: the brakes are sized for what the tyres give "
                "past their peak, so that a wheel that slips comes back instead of locking."
            )
        )
    return lines


class BrakingPanel(QFrame):
    """The braking of the stint on the tyres of LFS: a chart for each axle and the figures."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("brakingPanel")
        self.setStyleSheet(
            f"#brakingPanel {{ background: {TILE_COLOR}; border: 1px solid {GRID_COLOR};"
            " border-radius: 5px; }"
        )
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 10, 14, 12)
        outer.setSpacing(6)
        title = QLabel(tr("How the car brakes on the tyres of LFS"), self)
        title.setStyleSheet(f"color: {TEXT_COLOR}; font-size: 11pt; font-weight: 600;")
        outer.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(14)
        self._charts = {
            FRONT: _AxleChart(tr("Front tyres: grip by slip"), self),
            REAR: _AxleChart(tr("Rear tyres: grip by slip"), self),
        }
        row.addWidget(self._charts[FRONT], 2)
        row.addWidget(self._charts[REAR], 2)
        self._figures = QLabel("", self)
        self._figures.setWordWrap(True)
        self._figures.setTextFormat(Qt.TextFormat.RichText)
        self._figures.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._figures.setStyleSheet(f"color: {TEXT_COLOR};")
        row.addWidget(self._figures, 3)
        outer.addLayout(row)
        legend = QLabel(
            tr(
                "Dashed: where the tyre peaks. <span style='color:{now}'>Red</span>: what the "
                "pedal at its end asks of it now. <span style='color:{sized}'>Green</span>: what "
                "it would ask with the brakes sized. Bar: <span style='color:{under}'>under "
                "the peak</span>, <span style='color:{at}'>at it</span>, "
                "<span style='color:{past}'>past it</span>, "
                "<span style='color:{locked}'>locked</span>."
            ).format(
                now=_NOW_COLOUR,
                sized=_SIZED_COLOUR,
                under=_WORK_COLOURS[0],
                at=_WORK_COLOURS[1],
                past=_WORK_COLOURS[2],
                locked=_WORK_COLOURS[3],
            ),
            self,
        )
        legend.setTextFormat(Qt.TextFormat.RichText)
        legend.setWordWrap(True)
        legend.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt;")
        outer.addWidget(legend)
        self._lines: list[str] = []

    def show_braking(
        self,
        review: BrakingReview,
        sizing: BrakeSizing | None,
        balance: BrakeBalance | None = None,
    ) -> None:
        """Draw ``review``, with the marks of ``sizing`` when the laps sized the brakes.

        ``balance`` is the split of the braking that evens the axles, when the laps say it.
        """
        now = _asked_now(sizing) if sizing is not None else (None, None)
        sized = (sizing.front_aim, sizing.rear_aim) if sizing is not None else (None, None)
        hard = review.hard
        self._charts[FRONT].show_axle(
            review.front_curve, hard.front if hard is not None else None, now[0], sized[0]
        )
        self._charts[REAR].show_axle(
            review.rear_curve, hard.rear if hard is not None else None, now[1], sized[1]
        )
        self._lines = figure_lines(review, sizing, balance)
        self._figures.setText("<br><br>".join(self._lines))

    # What the panel shows (read by the tests).
    def chart(self, axle: str) -> _AxleChart:
        return self._charts[axle]

    def lines(self) -> list[str]:
        return list(self._lines)


__all__ = ["FRONT", "REAR", "BrakingPanel", "figure_lines"]
