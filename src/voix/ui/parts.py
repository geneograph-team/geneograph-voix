"""Controls and layouts that several windows share."""

from collections.abc import Callable

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)


def drop_down() -> QComboBox:
    box = QComboBox()
    box.setItemDelegate(QStyledItemDelegate(box))  # The usual one ignores the style of the list.
    return box


def label(text: str, name: str) -> QLabel:
    made = QLabel(text)
    made.setObjectName(name)
    made.setWordWrap(True)
    return made


class Problem(QLabel):
    """Takes no room while there is none."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("small")
        self.setProperty("warning", "true")
        self.setWordWrap(True)
        self.hide()

    def setText(self, text: str) -> None:
        super().setText(text)
        self.setVisible(bool(text))


def icon_button(symbol: str, name: str, action: Callable[[], object]) -> QPushButton:
    """The window draws the icon in the colors of the theme."""
    button = QPushButton()
    button.setObjectName("tool")
    button.setProperty("symbol", symbol)
    button.setIconSize(QSize(18, 18))
    button.setToolTip(name)
    button.setAccessibleName(name)
    button.setAutoDefault(False)
    button.clicked.connect(lambda: action())
    return button


def roomy(layout: QLayout) -> None:
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(12)


class Switch(QCheckBox):
    """A tick box drawn as a switch."""

    def __init__(self, name: str) -> None:
        super().__init__()
        self.setAccessibleName(name)
        self.setFixedSize(44, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, event: QPaintEvent) -> None:
        palette, role = QApplication.palette(), QPalette.ColorRole
        on = self.isChecked()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        painter.setPen(QPen(palette.color(role.Highlight if on else role.Dark), 1))
        painter.setBrush(palette.color(role.Highlight if on else role.Base))
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(palette.color(role.HighlightedText if on else role.Dark))
        x = track.right() - track.height() / 2 if on else track.left() + track.height() / 2
        painter.drawEllipse(QPointF(x, track.center().y()), 6, 6)
        if self.hasFocus():
            painter.setPen(QPen(QColor(palette.color(role.Text)), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)


class Line(QWidget):
    """One setting: its name and an explanation on the left, the control on the right."""

    def __init__(self, name: str, hint: str, control: QWidget | None) -> None:
        super().__init__()
        self._control = control
        self.usual = hint
        self.hint = label("", "small")
        words = QVBoxLayout()
        words.setSpacing(2)
        words.addWidget(label(name, "title"))
        words.addWidget(self.hint)
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 11, 16, 11)
        row.setSpacing(16)
        row.addLayout(words, 1)
        if control:
            row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        self.say("")

    def say(self, text: str, problem: bool = False, good: bool = False) -> None:
        """Show this below the name, or the usual explanation if empty."""
        self.hint.setText(text or self.usual)
        self.hint.setVisible(bool(text or self.usual))
        self.hint.setProperty("warning", "true" if problem and text else "false")
        self.hint.setProperty("good", "true" if good and text else "false")
        self.hint.style().unpolish(self.hint)
        self.hint.style().polish(self.hint)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if isinstance(self._control, Switch) and self.rect().contains(event.position().toPoint()):
            self._control.toggle()


def card(*lines: QWidget) -> QFrame:
    """Lines in one rounded box, with rules between them."""
    box = QFrame()
    box.setObjectName("card")
    layout = QVBoxLayout(box)
    layout.setContentsMargins(1, 1, 1, 1)
    layout.setSpacing(0)
    for number, line in enumerate(lines):
        if number:
            rule = QFrame()
            rule.setObjectName("rule")
            rule.setFixedHeight(1)
            layout.addWidget(rule)
        layout.addWidget(line)
    return box
