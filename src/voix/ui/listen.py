"""The listening button: start or stop, what VoIx is doing, and the sound it hears as a moving wave."""

from collections import deque
from math import log10

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton

from voix.ui.icons import draw
from voix.ui.palette import LIGHT, Palette

BAR, GAP, TICK = 2, 2, 64  # Pixels, pixels, milliseconds.
QUIET, LOUD = -58.0, -22.0  # Decibels shown as an empty and as a full bar, from real dictation.


def height(loudness: float) -> float:
    """How tall the bar for a loudness is, from 0 to 1."""
    if loudness <= 0:
        return 0.0
    return min(1.0, max(0.0, (20 * log10(loudness) - QUIET) / (LOUD - QUIET)))


class ListenButton(QPushButton):
    moved = Signal()  # The wave has a new bar.

    def __init__(self, scale: float) -> None:
        super().__init__()
        self.setObjectName("listen")
        self.colors: Palette = LIGHT
        self.levels: deque[float] = deque()  # Filled by the listening thread.
        self.wave: deque[float] = deque(maxlen=120)
        self.live = self.hearing = False
        self._scale = scale
        self._timer = QTimer(self)
        self._timer.setInterval(TICK)
        self._timer.timeout.connect(self._move)
        self.widest, self.narrowest = round(216 * scale), round(170 * scale)
        self.setFixedSize(self.widest, round(56 * scale))

    def show_state(self, text: str, keys: str, live: bool, hearing: bool) -> None:
        self.setText(f"{text}  {keys}")
        self.hearing = hearing
        if live != self.live:
            self.live = live
            self.wave.clear()
            self.levels.clear()
            if live:
                self._timer.start()
            else:
                self._timer.stop()
        self.update()

    def _move(self) -> None:
        loudest = 0.0  # Without new sound the wave goes flat, so a silent microphone is noticed.
        while self.levels:
            loudest = max(loudest, self.levels.popleft())
        self.wave.append(height(loudest))
        self.update()
        self.moved.emit()

    def paintEvent(self, event: QPaintEvent) -> None:
        colors, scale, live = self.colors, self._scale, self.live
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect())
        over = self.underMouse() and self.isEnabled()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.selected if live else colors.border if over else colors.hover))
        painter.drawRoundedRect(box, 10, 10)

        size = box.height() - 18 * scale
        ring = QRectF(box.left() + 9 * scale, box.top() + 9 * scale, size, size)
        if self.hearing or self.hasFocus():  # Only the keyboard gives it the focus.
            halo = QColor(colors.selected_border if self.hasFocus() else colors.primary)
            halo.setAlphaF(1.0 if self.hasFocus() else 0.4)
            painter.setPen(QPen(halo, 2.5 * scale))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(ring.adjusted(-3 * scale, -3 * scale, 3 * scale, 3 * scale))
            painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.primary if self.isEnabled() else colors.control))
        painter.drawEllipse(ring)
        front = colors.on_selected if live else colors.text if self.isEnabled() else colors.muted
        half = 10 * scale
        middle = ring.center()
        draw(
            painter,
            "stop" if live else "microphone",
            colors.on_primary if self.isEnabled() else colors.raised,
            QRectF(middle.x() - half, middle.y() - half, 2 * half, 2 * half),
        )

        left, right = ring.right() + 12 * scale, box.right() - 12 * scale
        text, keys = self.text().rsplit("  ", 1)
        top = QRectF(left, box.top() + 6 * scale, right - left, 20 * scale)
        small = QFont(self.font())
        small.setPixelSize(round(12 * scale))
        painter.setFont(small)
        painter.setPen(QColor(front if live else colors.muted))
        painter.drawText(top, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, keys)
        top.setRight(right - painter.fontMetrics().horizontalAdvance(keys) - 6 * scale)
        if live:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors.primary))
            dot = 4.5 * scale
            painter.drawEllipse(QPointF(left + dot, top.center().y() + 1), dot, dot)
            top.setLeft(left + 15 * scale)
        bold = QFont(self.font())
        bold.setPixelSize(round(14 * scale))
        bold.setWeight(QFont.Weight.DemiBold)
        painter.setFont(bold)
        painter.setPen(QColor(front))
        text = painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, round(top.width()))
        painter.drawText(top, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        area = QRectF(left, top.bottom() + 1, right - left, box.bottom() - 6 * scale - top.bottom())
        draw_wave(painter, area, list(self.wave), QColor(colors.primary if live else colors.control), scale)


def draw_wave(painter: QPainter, area: QRectF, wave: list[float], color: QColor, scale: float = 1.0) -> None:
    """The newest bar is on the right. The oldest fade out, and places without sound are dots."""
    step = (BAR + GAP) * scale
    count = int(area.width() / step)
    shown = [0.0] * max(0, count - len(wave)) + wave[-count:]
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    for place, level in enumerate(shown):
        faded = QColor(color)
        faded.setAlphaF(min(1.0, 0.25 + place / 10))
        painter.setBrush(faded)
        tall = max(BAR * scale, level * area.height())
        x = area.right() - (count - place) * step
        painter.drawRoundedRect(QRectF(x, area.center().y() - tall / 2, BAR * scale, tall), 1, 1)
    painter.restore()
