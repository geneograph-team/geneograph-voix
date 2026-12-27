"""Shows scans beside the table. Knows nothing about tables or dictation."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QResizeEvent, QTransform, QWheelEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedLayout,
    QStyleOptionGraphicsItem,
    QVBoxLayout,
    QWidget,
)

from voix.language import tr
from voix.scans import EXTENSIONS, Scan, ScanReader

SMALLEST, LARGEST, STEP = 0.02, 8.0, 1.25


class PageItem(QGraphicsItem):
    """Draws the smallest prepared size that is sharp enough for the current zoom."""

    def __init__(self, scan: Scan) -> None:
        super().__init__()
        self._sizes = scan.sizes
        self._area = QRectF(scan.sizes[0].rect())

    def boundingRect(self) -> QRectF:
        return self._area

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None) -> None:
        turn = painter.deviceTransform()
        needed = self._area.width() * (turn.m11() ** 2 + turn.m12() ** 2) ** 0.5
        image = next((image for image in reversed(self._sizes) if image.width() >= needed), self._sizes[0])
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(self._area, image)


class PageView(QGraphicsView):
    """Zoom, fit and rotation stay when the page changes."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("scan")
        self.setScene(QGraphicsScene(self))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # A click leaves the keyboard in the table.
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)  # Or fitting to width could flicker.
        self.setAccessibleName(tr("Scan"))
        self.fit = "width"  # "width", "page" or "" for a fixed zoom.
        self.zoom = 1.0
        self.rotation = 0

    def show_page(self, scan: Scan) -> None:
        self.scene().clear()
        if scan.sizes:
            item = PageItem(scan)
            self.scene().addItem(item)
            self.setSceneRect(item.boundingRect())
        self._apply()
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().minimum())
        self.verticalScrollBar().setValue(self.verticalScrollBar().minimum())

    def corner(self) -> QPointF:
        return self.mapToScene(QPoint(0, 0))

    def hold(self, spot: QPointF, at: QPoint) -> None:
        """Scroll until a spot of the page is at a point of the view."""
        moved = self.mapFromScene(spot) - at
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() + moved.x())
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() + moved.y())

    def zoom_by(self, factor: float, at: QPoint | None = None) -> None:
        self.fit = ""
        self.zoom = min(LARGEST, max(SMALLEST, self.zoom * factor))
        self._keep(at or self.viewport().rect().center())

    def next_fit(self) -> None:
        self.fit = "page" if self.fit == "width" else "width"
        self._keep(QPoint(0, 0))

    def rotate_by(self, degrees: int) -> None:
        self.rotation = (self.rotation + degrees) % 360
        self._keep(self.viewport().rect().center())

    def _keep(self, at: QPoint) -> None:
        spot = self.mapToScene(at)
        self._apply()
        self.hold(spot, at)

    def _apply(self) -> None:
        page, view = self.sceneRect().size(), self.viewport().size()
        if self.rotation % 180:
            page.transpose()
        if self.fit and self.scene().items() and page.width() and view.width() and view.height():
            # Two pixels less, or rounding would bring up a scroll bar.
            wide, high = (view.width() - 2) / page.width(), (view.height() - 2) / page.height()
            self.zoom = wide if self.fit == "width" else min(wide, high)
        self.setTransform(QTransform().rotate(self.rotation).scale(self.zoom, self.zoom))

    def resizeEvent(self, event: QResizeEvent) -> None:
        corner = self.corner()
        super().resizeEvent(event)
        self._apply()
        self.hold(corner, QPoint(0, 0))

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Zoom at the pointer. With Shift it scrolls."""
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            super().wheelEvent(event)
            return
        if turned := event.angleDelta().y():
            self.zoom_by(STEP ** (turned / 120), event.position().toPoint())
        event.accept()


class PageArea(QWidget):
    """Keeps the arrows at the left and right edge, over the scan or the note why it cannot be shown."""

    def __init__(self, back: QPushButton, forward: QPushButton) -> None:
        super().__init__()
        self._arrows = back, forward
        for arrow in self._arrows:
            arrow.setObjectName("page-arrow")
            arrow.setFixedSize(40, 40)
            arrow.setIconSize(QSize(22, 22))
            arrow.setParent(self)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.place()

    def place(self) -> None:
        back, forward = self._arrows
        top = (self.height() - back.height()) // 2
        back.move(10, top)
        forward.move(self.width() - forward.width() - 24, top)  # Beside the scroll bar.
        for arrow in self._arrows:
            arrow.raise_()


class Viewer(QWidget):
    turned = Signal()  # Another page is shown, so the position is worth saving.

    def __init__(self, post: Callable[[Callable[[], None]], None]) -> None:
        super().__init__()
        self.setObjectName("viewer")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.reader = ScanReader(post)
        self.scan: Scan | None = None
        self.started = False  # Whether a scan was opened since the app started.
        self._moves = 0  # Pages asked for since the one on screen.
        self._corner: QPointF | None = None  # Where to continue on a page that is being reopened.
        self.view = PageView()
        self.note = QLabel()  # Why no scan is shown.
        self.note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.note.setWordWrap(True)
        self.note.setMargin(20)

        menu = QMenu(self)
        self._image = menu.addAction("", self._choose_image)
        self._images = menu.addAction("", self._choose_folder)
        self.open_button = self._button("open", None)
        self.open_button.setMenu(menu)
        self.back = self._button("back", lambda: self.turn(-1))
        self.forward = self._button("forward", lambda: self.turn(1))
        self.label = QLabel()
        self.label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._view_buttons = [
            self._button("smaller", lambda: self.view.zoom_by(1 / STEP)),
            self._button("larger", lambda: self.view.zoom_by(STEP)),
            self._button("fit", self.view.next_fit),
            self._button("rotate", lambda: self.view.rotate_by(90)),
        ]
        self.open_image = self._button("image", self._choose_image)
        self.open_folder = self._button("open", self._choose_folder)
        self.open_folder.setObjectName("primary")  # Most records are folders of pages.
        self._tools = QWidget()
        tools = QHBoxLayout(self._tools)
        tools.setContentsMargins(8, 6, 8, 6)
        tools.setSpacing(5)
        tools.addWidget(self.open_button)
        tools.addWidget(self.label, 1)
        for part in self._view_buttons:
            tools.addWidget(part)
        self._area = PageArea(self.back, self.forward)
        self._pages = QStackedLayout(self._area)
        self._empty = QWidget()
        choices = QHBoxLayout()
        choices.setSpacing(8)
        choices.addStretch()
        choices.addWidget(self.open_folder)
        choices.addWidget(self.open_image)
        choices.addStretch()
        empty = QVBoxLayout(self._empty)
        empty.addStretch()
        empty.addLayout(choices)
        empty.addWidget(self.note)
        empty.addStretch()
        self._pages.addWidget(self._empty)
        self._pages.addWidget(self.view)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._tools)
        layout.addWidget(self._area, 1)
        self._area.place()
        self.show_texts()

    def show_texts(self) -> None:
        """In the current language, which may change while a scan is open."""
        self._image.setText(tr("Open image…"))
        self._images.setText(tr("Open folder…"))
        self.open_image.setText(" " + tr("Open image…"))
        self.open_folder.setText(" " + tr("Open folder…"))
        self._show_label()
        smaller, larger, fit, rotate = self._view_buttons
        for button, tip in (
            (self.open_button, tr("Open an image or a folder")),
            (self.back, tr("Previous page (Ctrl+Page Up)")),
            (self.forward, tr("Next page (Ctrl+Page Down)")),
            (smaller, tr("Zoom out (Ctrl+Minus)")),
            (larger, tr("Zoom in (Ctrl+Plus)")),
            (fit, tr("Fit to width, again for the whole page (Ctrl+0)")),
            (rotate, tr("Rotate right (Ctrl+R), left (Ctrl+Shift+R)")),
        ):
            button.setToolTip(tip)
            button.setAccessibleName(tip)
        if self.scan is None:
            self.note.setText(tr("Read the scan and fill the table in one window. Files are never changed."))
        self._refresh()

    def _show_label(self) -> None:
        """Only if the page number has room beside it."""
        text = " " + tr("Open scan")
        narrow = self.width() < 26 * self.fontMetrics().height()
        self.open_button.setText("" if narrow else text)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._show_label()

    def _button(self, symbol: str, action: Callable[[], None] | None) -> QPushButton:
        button = QPushButton()
        button.setObjectName("tool")
        button.setProperty("symbol", symbol)  # The window draws it in the colors of the theme.
        button.setIconSize(QSize(18, 18))
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        if action:
            button.clicked.connect(lambda: action())
        return button

    # Opening and turning pages

    def _choose_image(self) -> None:
        kinds = " ".join(f"*{extension}" for extension in EXTENSIONS)
        name, _ = QFileDialog.getOpenFileName(self, tr("Open an image"), self._folder(), f"{tr('Images')} ({kinds})")
        if name:
            self.open(Path(name))

    def _choose_folder(self) -> None:
        if name := QFileDialog.getExistingDirectory(self, tr("Open a folder with scans"), self._folder()):
            self.open(Path(name))

    def _folder(self) -> str:
        return str(self.scan.place.path.parent) if self.scan else ""

    def open(self, path: Path, page: int = 0) -> None:
        self._moves, self._corner, self.started = 0, None, True
        self.label.setText(tr("Opening…"))
        if self.scan is None:
            self.note.setText(tr("Opening…"))
        self.reader.open(path, page, self._show)

    def turn(self, by: int) -> None:
        scan = self.scan
        if scan and scan.files and not (scan.last if self._moves + by > 0 else scan.first and self._moves + by < 0):
            self._moves += by
            self.label.setText(tr("Opening…"))
            self.reader.move(scan, self._moves, self._show)

    def _show(self, scan: Scan) -> None:
        self.scan, self._moves = scan, 0
        self._pages.setCurrentWidget(self.view if scan.sizes else self._empty)
        self.view.show_page(scan)
        if self._corner is not None:
            self.view.hold(self._corner, QPoint(0, 0))
            self._corner = None
        self.note.setText(f"{scan.place.path.name}\n\n{scan.problem}")
        self._refresh()
        self.turned.emit()

    def _refresh(self) -> None:
        scan = self.scan
        self._tools.setVisible(scan is not None)
        self.back.setVisible(bool(scan and scan.files and not scan.first))
        self.forward.setVisible(bool(scan and scan.files and not scan.last))
        for button in self._view_buttons:
            button.setEnabled(bool(scan and scan.sizes))
        text = ""
        if scan and scan.files:
            text = tr("%d of %d") % (scan.number + 1, len(scan.files))
            if scan.pages > 1:
                text += tr(" · page %d of %d") % (scan.place.page + 1, scan.pages)
            if scan.reduced:
                text += tr(" · reduced")
        self.label.setText(text)
        self.label.setToolTip(f"{text}\n{scan.place.path}" if scan else "")

    # Remembering the position

    def position(self) -> str:
        """The last page and view as text for the settings, or nothing if no scan is shown."""
        if not self.scan or not self.scan.sizes:
            return ""
        view, corner = self.view, self.view.corner()
        if self._corner is not None:
            corner = self._corner
        return json.dumps(
            {
                "path": str(self.scan.place.path),
                "page": self.scan.place.page,
                "fit": view.fit,
                "zoom": view.zoom,
                "rotation": view.rotation,
                "corner": [corner.x(), corner.y()],
            },
            ensure_ascii=False,
        )

    def restore(self, position: str) -> None:
        saved: dict[str, Any] = json.loads(position)
        self.view.fit, self.view.zoom, self.view.rotation = saved["fit"], saved["zoom"], saved["rotation"]
        self.open(Path(saved["path"]), saved["page"])
        self._corner = QPointF(*saved["corner"])
