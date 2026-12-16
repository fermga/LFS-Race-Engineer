"""Centred bars against the personal best: time delta and speed delta."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
)

from ..live_data_source import LiveDataSource
from ._base import (
    _LiveModuleWindow,
)

# readout, is it a gain (None without data), bar fill from -1 (left) to +1 (right)
_BarView = tuple[str, bool | None, float]


class _CenteredBarWindow(_LiveModuleWindow):
    """A bar that grows from the centre: green for a gain, red for a loss.

    The raw value jitters from one snapshot to the next, which is
    distracting, so it is low-pass filtered with an EMA and shown with
    one decimal: the readout tells the *trend*, not a false precision.
    """

    #: Snapshot key of the value.
    KEY = ""
    #: Text in front of the readout.
    CAPTION = ""
    #: Sign of a gain: -1 when a smaller value is better (time), +1 when a
    #: larger one is (speed). A gain is drawn green. The bar always grows
    #: to the right for a positive value and to the left for a negative one.
    GAIN_SIGN = 1
    # 10 Hz source → alpha 0.25 ≈ 400 ms time constant.
    _DELTA_ALPHA = 0.25

    def __init__(
        self,
        source: LiveDataSource,
        *,
        size: tuple[int, int],
        title: str,
        opacity: float,
        full_scale: float,
    ) -> None:
        super().__init__(source, size=size, title=title, opacity=opacity)
        self._full_scale = float(full_scale)
        self._delta_smoothed: float | None = None

    def _apply_snapshot(self, snap: dict[str, Any]) -> None:
        raw = snap.get(self.KEY)
        if raw is None:
            # Reset so we don't carry a stale trend across laps/sessions.
            self._delta_smoothed = None
        else:
            x = float(raw)
            if self._delta_smoothed is None:
                self._delta_smoothed = x
            else:
                a = self._DELTA_ALPHA
                self._delta_smoothed = self._delta_smoothed + a * (x - self._delta_smoothed)
        super()._apply_snapshot(snap)

    def _readout(self, value: float | None) -> str:
        """Text of the smoothed value (``None`` = no data)."""
        raise NotImplementedError

    def _build_view(self) -> _BarView:
        delta = self._delta_smoothed
        if delta is None:
            return (self._readout(None), None, 0.0)
        frac = max(-1.0, min(1.0, delta / self._full_scale))
        gain = delta * self.GAIN_SIGN > 0 or (delta == 0 and self.GAIN_SIGN > 0)
        return (self._readout(delta), gain, round(frac, 3))

    def _paint_content(self, p: QPainter, view: _BarView) -> None:
        text, gain, frac = view
        margin = 12
        bar_h = max(14, int(self.height() * 0.32))
        rect = QRectF(margin, self.height() - margin - bar_h - 4, self.width() - 2 * margin, bar_h)
        cx = rect.center().x()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(40, 40, 50))
        p.drawRoundedRect(rect, 4, 4)
        p.setFont(
            QFont(
                "Consolas",
                self._scale_pt(14),
                QFont.Weight.Bold,
            )
        )
        if gain is None:
            p.setPen(QPen(QColor(180, 180, 190)))
        elif gain:
            p.setPen(QPen(QColor(120, 230, 140)))
        else:
            p.setPen(QPen(QColor(255, 120, 120)))
        p.drawText(
            QRectF(margin, 6, self.width() - 2 * margin, self.height() - bar_h - 16),
            int(Qt.AlignmentFlag.AlignCenter),
            text,
        )
        if gain is not None:
            half_w = rect.width() / 2.0
            if frac < 0:
                fill = QRectF(cx + frac * half_w, rect.top(), -frac * half_w, rect.height())
                grad = QLinearGradient(fill.right(), 0, fill.left(), 0)
            else:
                fill = QRectF(cx, rect.top(), frac * half_w, rect.height())
                grad = QLinearGradient(fill.left(), 0, fill.right(), 0)
            if gain:
                grad.setColorAt(0.0, QColor(120, 230, 140))
                grad.setColorAt(1.0, QColor(40, 160, 80))
            else:
                grad.setColorAt(0.0, QColor(255, 120, 120))
                grad.setColorAt(1.0, QColor(200, 40, 40))
            p.setBrush(QBrush(grad))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(fill, 4, 4)
        p.setPen(QPen(QColor(220, 220, 230), 2))
        p.drawLine(int(cx), int(rect.top() - 2), int(cx), int(rect.bottom() + 2))


class DeltaBarWindow(_CenteredBarWindow):
    """Horizontal oscillating bar: green (gaining) <-> red (losing).

    Shows ``delta_vs_best_ms``: negative (ahead of the personal best)
    grows to the left in green, positive to the right in red.
    """

    MODULE_ID = "delta"
    KEY = "delta_vs_best_ms"
    GAIN_SIGN = -1

    def __init__(
        self,
        source: LiveDataSource,
        *,
        full_scale_ms: int = 2000,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(360, 70),
            title="LFS Live - delta",
            opacity=opacity,
            full_scale=max(100, int(full_scale_ms)),
        )

    def set_full_scale_ms(self, ms: int) -> None:
        self._full_scale = float(max(100, int(ms)))
        self.update()

    def _readout(self, value: float | None) -> str:
        return "DELTA  --.-" if value is None else f"DELTA  {value / 1000.0:+.1f}"


class SpeedDeltaBarWindow(_CenteredBarWindow):
    """Speed delta vs PB at the same track node (km/h, bar).

    Companion to :class:`DeltaBarWindow`: instead of comparing time,
    it compares the **speed** you are carrying right now against the
    speed you carried through the same point of the circuit on your
    PB lap. Detect&Monitor exposes a similar gauge; it complements
    the time delta because you can be losing time (positive time
    delta) while still being faster locally (positive speed delta)
    -- typical signature of a different line / wider entry that pays
    off later.

    Positive = faster than PB here (green, to the right). Negative =
    slower (red, to the left). Reads ``speed_delta_kmh_vs_best``.
    """

    MODULE_ID = "speed_delta"
    KEY = "speed_delta_kmh_vs_best"
    GAIN_SIGN = 1

    def __init__(
        self,
        source: LiveDataSource,
        *,
        full_scale_kmh: float = 20.0,
        opacity: float = 0.85,
    ) -> None:
        super().__init__(
            source,
            size=(360, 70),
            title="LFS Live - speed delta",
            opacity=opacity,
            full_scale=max(1.0, float(full_scale_kmh)),
        )

    def set_full_scale_kmh(self, kmh: float) -> None:
        self._full_scale = max(1.0, float(kmh))
        self.update()

    def _readout(self, value: float | None) -> str:
        return "ΔV  --.- km/h" if value is None else f"ΔV  {value:+.1f} km/h"
