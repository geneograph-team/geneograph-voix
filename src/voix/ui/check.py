"""The button that leads through the doubtful values: how many there are, or that none is left."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton

from voix.language import tr
from voix.system import FONT, keys
from voix.ui.icons import draw
from voix.ui.palette import LIGHT, Palette

KEY = keys("F8")


class CheckButton(QPushButton):
    def __init__(self, scale: float) -> None:
        super().__init__()
        self.setObjectName("check")
        self.colors: Palette = LIGHT
        self.count = 0
        self.short = False  # In a narrow window the guesses need the room more than the words.
        self._scale = scale
        self._bold, self._small = QFont(self.font()), QFont(self.font())
        for font, size in ((self._bold, 14), (self._small, 12)):
            font.setFamily(FONT)
            font.setPixelSize(round(size * scale))
        self._bold.setWeight(QFont.Weight.DemiBold)
        self.setFixedHeight(round(30 * scale))

    def show_count(self, count: int, checking: bool) -> None:
        self.count = count
        text = tr("Skip") if count and checking else tr("To check") if count else tr("All checked")
        self.setText(text)
        self.setAccessibleName(f"{text}: {count}" if count else text)
        self.setToolTip(
            tr("Leave this value for later and show the next one (F8)")
            if count and checking
            else tr("Show the values marked with “?” one after another (F8)")
            if count
            else tr("No value is marked with “?”")
        )
        self.setEnabled(count > 0)
        self.setFixedWidth(round(self._badge_left() + (self._badge_width() + self._key_width() if count else 0)))
        self.update()

    def _badge_left(self) -> float:
        if self.short:
            return 36 * self._scale
        return 36 * self._scale + QFontMetrics(self._bold).horizontalAdvance(self.text()) + 8 * self._scale

    def _badge_width(self) -> float:
        digits = QFontMetrics(self._bold).horizontalAdvance(str(self.count))
        return max(22 * self._scale, digits + 12 * self._scale)

    def _key_width(self) -> float:
        if self.short:
            return 8 * self._scale
        return QFontMetrics(self._small).horizontalAdvance(KEY) + 18 * self._scale

    def paintEvent(self, event: QPaintEvent) -> None:
        colors, scale, waiting = self.colors, self._scale, self.count > 0
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = QRectF(self.rect())
        if waiting:
            line = 2.0 if self.hasFocus() else 1.0
            painter.setPen(QPen(QColor(colors.selected_border if self.hasFocus() else colors.control), line))
            painter.setBrush(QColor(colors.hover if self.underMouse() else colors.raised))
            painter.drawRoundedRect(box.adjusted(line / 2, line / 2, -line / 2, -line / 2), 8, 8)
        size = 18 * scale
        place = QRectF(11 * scale, (box.height() - size) / 2, size, size)
        draw(painter, "doubt" if waiting else "done", colors.warning if waiting else colors.primary, place)
        painter.setFont(self._bold)
        painter.setPen(QColor(colors.text if waiting else colors.muted))
        middle = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        if not self.short:
            painter.drawText(box.adjusted(36 * scale, 0, 0, 0), middle, self.text())
        if not waiting:
            return
        tall = 20 * scale
        badge = QRectF(self._badge_left(), (box.height() - tall) / 2, self._badge_width(), tall)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.warning_box))
        painter.drawRoundedRect(badge, tall / 2, tall / 2)
        painter.setPen(QColor(colors.on_warning))
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(self.count))
        if self.short:
            return
        painter.setFont(self._small)
        painter.setPen(QColor(colors.muted))
        painter.drawText(box.adjusted(badge.right() + 8 * scale, 0, 0, 0), middle, KEY)
