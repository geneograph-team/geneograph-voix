"""Line icons in the style of GeneoGraph. Most are its own; the export, settings and layout icons were drawn here."""

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton, QWidget

from voix.ui.palette import Palette

SIZE = 18
SHAPES = {
    "undo": '<path d="M9 7H5V3"/><path d="M5 7a8 8 0 1 1-1 8"/>',
    "redo": '<path d="M15 7h4V3"/><path d="M19 7a8 8 0 1 0 1 8"/>',
    "find": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
    "new": '<path d="M12 5v14M5 12h14"/>',
    "open": '<path d="M3 7h7l2 2h9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5Z"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m3 17 5-5 4 4 3-3 6 5M15.5 8.5h.01"/>',
    "export": '<path d="M12 15V3M7 8l5-5 5 5M4 16v4h16v-4"/>',
    "glossary": '<path d="M12 6Q6 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14"/>',
    "settings": (
        '<path d="M10.3 5.2L10.4 2.7L13.6 2.7L13.7 5.2L15.6 6.0L17.5 4.3L19.7 6.5L18.0 8.4L'
        "18.8 10.3L21.3 10.4L21.3 13.6L18.8 13.7L18.0 15.6L19.7 17.5L17.5 19.7L15.6 18.0L"
        "13.7 18.8L13.6 21.3L10.4 21.3L10.3 18.8L8.4 18.0L6.5 19.7L4.3 17.5L6.0 15.6L"
        '5.2 13.7L2.7 13.6L2.7 10.4L5.2 10.3L6.0 8.4L4.3 6.5L6.5 4.3L8.4 6.0Z"/>'
        '<circle cx="12" cy="12" r="2.8"/>'
    ),
    "more": '<path stroke-width="3" d="M5 12h.01M12 12h.01M19 12h.01"/>',
    "up": '<path d="m6 15 6-6 6 6"/>',
    "down": '<path d="m6 9 6 6 6-6"/>',
    "templates": (
        '<rect x="3" y="7" width="14" height="14" rx="2"/><path d="M7 3h12a2 2 0 0 1 2 2v12M3 12h14M10 12v9"/>'
    ),
    "doubt": (
        '<circle cx="12" cy="12" r="9"/><path d="M9.4 9.6a2.6 2.6 0 1 1 3.8 2.3c-.8.4-1.2.9-1.2 1.7M12 16.7h.01"/>'
    ),
    "done": '<circle cx="12" cy="12" r="9"/><path d="m8 12.300 2.800 2.800L16 9.500"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "back": '<path d="m15 5-7 7 7 7"/>',
    "forward": '<path d="m9 5 7 7-7 7"/>',
    "smaller": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4M7.5 10.5h6"/>',
    "larger": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4M10.5 7.5v6M7.5 10.5h6"/>',
    "fit": '<path d="M3 4v16M21 4v16M4 12h16M7 9l-3 3 3 3m10-6 3 3-3 3"/>',
    "rotate": '<path d="M17 7h4V3"/><path d="M20.5 7.5A9 9 0 1 0 19 18"/>',
    "beside": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M11 4v16M14.5 9H18M14.5 12H18M14.5 15H18"/>',
    "above": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 11h18M7 14.5h10M7 17h10"/>',
    "delete": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5"/>',
    "microphone": (
        '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M9 21h6"/>'
    ),
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/>',
    "interface": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "about": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    "table": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9.5h18M3 14.5h18M9 9.5V20"/>',
}


def draw(painter: QPainter, name: str, color: str, area: QRectF) -> None:
    shape = SHAPES[name].replace("currentColor", color)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{shape}</svg>'
    )
    QSvgRenderer(QByteArray(svg.encode())).render(painter, area)


def icon(name: str, color: str, selected: str = "") -> QIcon:
    """Selected is the color in the selected row of a list."""
    made = QIcon()
    for mode, tone in ((QIcon.Mode.Normal, color), (QIcon.Mode.Selected, selected or color)):
        picture = QPixmap(SIZE * 3, SIZE * 3)  # Sharp up to a screen scale of 300 %.
        picture.fill(Qt.GlobalColor.transparent)
        painter = QPainter(picture)
        draw(painter, name, tone, QRectF(picture.rect()))
        painter.end()
        made.addPixmap(picture, mode)
    return made


def draw_icons(widget: QWidget, colors: Palette) -> None:
    """Give every button in it with a "symbol" its icon in these colors."""
    for button in widget.findChildren(QPushButton):
        if symbol := button.property("symbol"):
            primary = button.objectName() == "primary"
            button.setIcon(icon(symbol, colors.on_primary if primary else colors.text))
