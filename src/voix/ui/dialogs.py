"""Dialogs for new tables, opening tables, and import."""

from collections.abc import Callable, Sequence
from itertools import count
from pathlib import Path
from typing import cast

from PySide6.QtCore import QDateTime, QLocale, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDropEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from voix.exchange import Imported, Rows, arrange
from voix.language import current, tr
from voix.storage import Storage, TableInfo
from voix.system import MAC
from voix.tables import Column, Row, Table
from voix.templates import Template
from voix.ui.icons import draw_icons, icon
from voix.ui.palette import Palette
from voix.ui.parts import Problem, drop_down, icon_button, label, roomy

ID = Qt.ItemDataRole.UserRole
PREVIEW = 30
TRASH = "trash"  # In the place of a folder ID.


def confirm(parent: QWidget, text: str, details: str, action: str) -> bool:
    question = QMessageBox(parent)
    question.setText(text)
    question.setInformativeText(details)
    yes = question.addButton(action, QMessageBox.ButtonRole.DestructiveRole)
    yes.setObjectName("danger")
    question.setDefaultButton(question.addButton(tr("Cancel"), QMessageBox.ButtonRole.RejectRole))
    question.exec()
    return question.clickedButton() is yes


def ask_name(parent: QWidget, title: str, name: str = "") -> str:
    text, accepted = QInputDialog.getText(parent, title, tr("Name"), text=name)
    return text.strip() if accepted else ""


def _locale() -> QLocale:
    return QLocale() if current() == "en" else QLocale(current())  # English dates follow the system.


def moment(text: str) -> str:
    return _locale().toString(QDateTime.fromString(text[:19], Qt.DateFormat.ISODate), QLocale.FormatType.ShortFormat)


def _buttons(dialog: QDialog, action: str) -> tuple[QDialogButtonBox, QPushButton]:
    box = QDialogButtonBox()
    accept = box.addButton(action, QDialogButtonBox.ButtonRole.AcceptRole)
    accept.setDefault(True)
    accept.setObjectName("primary")
    box.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    return box, accept


class Attempts(QDialog):
    """A dialog that shows what went wrong instead of closing."""

    problem: QLabel

    def attempt(self, action: Callable[[], object]) -> bool:
        try:
            action()
        except Exception as error:
            self.problem.setText(str(error))
            return False
        self.problem.setText("")
        return True


class NewTableDialog(Attempts):
    """The templates window opens from here through "manage", which returns the template to use."""

    def __init__(
        self,
        parent: QWidget,
        storage: Storage,
        template: str,
        folder: str | None,
        manage: Callable[[QWidget, str], str],
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("New table"))
        self.setMinimumWidth(520)
        self._storage, self._manage_templates = storage, manage
        self.name = QLineEdit(self._free_name())
        self.name.selectAll()
        self.template = drop_down()
        self.about = label("", "small")
        self.about.setMinimumHeight(40)  # Two rows, so that the window seldom changes its height.
        self.about.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.manage = QPushButton(tr("Edit templates…"))
        self.manage.setAutoDefault(False)
        self.manage.clicked.connect(self._manage)
        self.folder = drop_down()
        self.folder.addItem(tr("No folder"), None)
        for id, name in storage.folders():
            self.folder.addItem(name, id)
        self.folder.setCurrentIndex(max(0, self.folder.findData(folder)))
        self.problem = Problem()
        box, self._create = _buttons(self, tr("Create"))
        templates = QHBoxLayout()
        templates.setSpacing(6)
        templates.addWidget(self.template, 1)
        templates.addWidget(self.manage)
        form = QFormLayout()
        form.setSpacing(12)
        form.addRow(tr("Name"), self.name)
        form.addRow(tr("Template"), templates)
        form.addRow("", self.about)
        form.addRow(tr("Folder"), self.folder)
        form.setRowVisible(self.folder, self.folder.count() > 1)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(form)
        layout.addWidget(self.problem)
        layout.addStretch()
        layout.addWidget(box)
        self.name.textChanged.connect(self._show)
        self.template.currentIndexChanged.connect(self._show)
        self._fill(template)

    def _free_name(self) -> str:
        taken = {table.name for table in self._storage.tables()}
        return next(name for number in count(1) if (name := tr("Table %d") % number) not in taken)

    def chosen(self) -> Template:
        return self._templates[self.template.currentIndex()]

    def _fill(self, name: str) -> None:
        self._templates = self._storage.templates()
        self.template.blockSignals(True)
        self.template.clear()
        self.template.addItems([template.name for template in self._templates])
        self.template.setCurrentIndex(max(0, self.template.findText(name)) if self._templates else -1)
        self.template.blockSignals(False)
        self._show()

    def _show(self) -> None:
        found = bool(self._templates)
        columns = ", ".join(column.label for column in self.chosen().columns) if found else ""
        self.about.setText(columns or tr("There are no templates yet"))
        self._create.setEnabled(found and bool(self.name.text().strip()))

    def _manage(self) -> None:
        self._fill(self._manage_templates(self, self.template.currentText()) or self.template.currentText())


class _TableTree(QTreeWidget):
    """Tables can be dragged into folders, out of them and to the trash."""

    dropped = Signal(object)  # The item it was dropped on, or None beside all items.

    def dropEvent(self, event: QDropEvent) -> None:
        event.setDropAction(Qt.DropAction.IgnoreAction)  # The dialog moves the table and fills the tree again.
        event.accept()
        self.dropped.emit(self.itemAt(event.position().toPoint()))


class TablesDialog(Attempts):
    """Folders with tables, like files. The trash is one more folder."""

    def __init__(
        self,
        parent: QWidget,
        storage: Storage,
        current: str,
        colors: Palette,
        create: Callable[[QWidget, str | None], str],
    ) -> None:
        """Create asks for a new table in a folder and returns its ID, or nothing."""
        super().__init__(parent)
        self.setWindowTitle(tr("Open table"))
        self.resize(620, 560)
        self._storage, self._colors, self._create = storage, colors, create
        self._closed = {TRASH}  # Folders that are not unfolded.
        self.chosen = ""  # The table to open afterwards.
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Find a table"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._find)
        self.tree = _TableTree()
        self.tree.setAccessibleName(tr("Tables"))
        self.tree.setColumnCount(2)
        self.tree.setHeaderHidden(True)
        self.tree.setIconSize(QSize(18, 18))
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._context_menu)
        self.tree.currentItemChanged.connect(self._show)
        self.tree.itemDoubleClicked.connect(self._open)
        self.tree.itemExpanded.connect(lambda item: self._closed.discard(item.data(0, ID)))  # pyright: ignore
        self.tree.itemCollapsed.connect(lambda item: self._closed.add(item.data(0, ID)))  # pyright: ignore
        self.tree.dropped.connect(self._drop)
        self.problem = Problem()
        self.new = QPushButton(tr("New table…"))
        self.new.setAutoDefault(False)
        self.new.clicked.connect(self._new_table)
        folder = QPushButton(tr("New folder…"))
        folder.setAutoDefault(False)
        folder.clicked.connect(self._new_folder)
        self.more = QMenu(self)
        self.more.aboutToShow.connect(lambda: self.fill_menu(self.more))
        self._more_button = icon_button("more", tr("Rename, move or delete"), lambda: None)
        self._more_button.setMenu(self.more)
        box, self.open_button = _buttons(self, tr("Open"))
        ending = QHBoxLayout()
        ending.addWidget(self.new)
        ending.addWidget(folder)
        ending.addWidget(self._more_button)
        ending.addWidget(box, 1)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addWidget(self.search)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.problem)
        layout.addLayout(ending)
        draw_icons(self, colors)
        self._shortcut("F2", self._rename)
        self._shortcut("Delete", self._delete)
        if MAC:
            self._shortcut("Backspace", self._delete)  # What the delete key of a Mac sends.
        self.fill(current)
        self.tree.setFocus()

    def _shortcut(self, keys: str, action: Callable[[], None]) -> None:
        shortcut = QShortcut(QKeySequence(keys), self.tree)
        shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        shortcut.activated.connect(action)

    def fill(self, select: str) -> None:
        self._folders = dict(self._storage.folders())
        self._tables = {table.id: table for table in self._storage.tables()}
        self.tree.blockSignals(True)
        self.tree.clear()
        parents: dict[str | None, QTreeWidgetItem] = {}
        items: dict[str, QTreeWidgetItem] = {}
        for id, name in self._folders.items():
            parents[id] = items[id] = self._item(self.tree, id, name, "open", "")
        trashed = [table for table in self._tables.values() if table.deleted]
        for table in self._tables.values():
            if not table.deleted:
                parent = parents.get(table.folder, self.tree)
                items[table.id] = self._item(parent, table.id, table.name, "table", self._details(table))
        if trashed:
            trash = items[TRASH] = self._item(self.tree, TRASH, tr("Trash"), "delete", str(len(trashed)))
            for table in trashed:
                items[table.id] = self._item(trash, table.id, table.name, "table", self._details(table))
        self.tree.blockSignals(False)
        if select in items:
            self.tree.setCurrentItem(items[select])
        self._find()
        self._show()

    def _item(
        self, parent: QTreeWidget | QTreeWidgetItem, id: str, name: str, symbol: str, more: str
    ) -> QTreeWidgetItem:
        item = QTreeWidgetItem(parent, [name, more])  # pyright: ignore[reportArgumentType, reportCallIssue]
        item.setData(0, ID, id)
        colors, flag = self._colors, Qt.ItemFlag
        item.setIcon(0, icon(symbol, colors.muted if symbol == "table" else colors.primary, colors.on_selected))
        item.setForeground(1, QColor(colors.muted))
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        moves = flag.ItemIsDragEnabled if id in self._tables else flag.ItemIsDropEnabled
        item.setFlags(flag.ItemIsEnabled | flag.ItemIsSelectable | moves)
        return item

    def _details(self, table: TableInfo) -> str:
        day = QDateTime.fromString(table.created, Qt.DateFormat.ISODate).date()
        made = _locale().toString(day, QLocale.FormatType.ShortFormat)
        return tr("Rows: %d · %s") % (table.records, made)

    def _find(self) -> None:
        """Folders without a match are hidden, and the others are unfolded."""
        part = self.search.text().strip().casefold()
        first: QTreeWidgetItem | None = None
        self.tree.blockSignals(True)  # The folders the user unfolded are remembered.
        for i in range(self.tree.topLevelItemCount()):
            top = cast(QTreeWidgetItem, self.tree.topLevelItem(i))
            fits = part in top.text(0).casefold()
            found: list[QTreeWidgetItem] = []
            for j in range(top.childCount()):
                child = cast(QTreeWidgetItem, top.child(j))
                child.setHidden(not fits and part not in child.text(0).casefold())
                if not child.isHidden():
                    found.append(child)
            top.setHidden(not fits and not found)
            top.setExpanded(bool(part) or top.data(0, ID) not in self._closed)
            if part and first is None and not top.isHidden():
                first = found[0] if found else top
        self.tree.blockSignals(False)
        if first:
            self.tree.setCurrentItem(first)

    def _selected(self) -> tuple[TableInfo | None, str | None]:
        """The selected table or the selected folder."""
        item: QTreeWidgetItem | None = self.tree.currentItem()
        id = str(item.data(0, ID)) if item else ""
        return self._tables.get(id), id if id in self._folders else None

    def _show(self) -> None:
        table, folder = self._selected()
        self.open_button.setEnabled(table is not None and not table.deleted)
        self._more_button.setEnabled(table is not None or folder is not None)

    def fill_menu(self, menu: QMenu) -> None:
        """What can be done with the selected table or folder."""
        menu.clear()
        table, folder = self._selected()
        if table and table.deleted:
            menu.addAction(tr("Restore"), self._restore)
            menu.addAction(tr("Delete for good…"), self._delete)
        elif table:
            menu.addAction(tr("Open"), self._open)
            menu.addAction(tr("Rename…"), self._rename)
            if self._folders:
                move = menu.addMenu(tr("Move to"))
                for id, name in [*self._folders.items(), (None, tr("No folder"))]:
                    if id != table.folder:
                        move.addAction(name.replace("&", "&&"), lambda to=id: self.move_to(table.id, to))
            menu.addSeparator()
            menu.addAction(tr("Delete"), self._delete)
        elif folder:
            menu.addAction(tr("New table…"), self._new_table)
            menu.addAction(tr("Rename…"), self._rename)
            menu.addAction(tr("Delete folder…"), self._delete)

    def _context_menu(self, position: QPoint) -> None:
        menu = QMenu(self)
        if self.tree.itemAt(position):  # pyright: ignore[reportUnnecessaryComparison]
            self.fill_menu(menu)
        else:
            menu.addAction(tr("New table…"), self._new_table)
            menu.addAction(tr("New folder…"), self._new_folder)
        if not menu.isEmpty():
            menu.exec(self.tree.viewport().mapToGlobal(position))

    def _open(self) -> None:
        table, _ = self._selected()
        if table and not table.deleted:
            self.chosen = table.id
            super().accept()

    def accept(self) -> None:
        self._open()

    def _rename(self) -> None:
        table, folder = self._selected()
        id = table.id if table else folder or ""
        if not id or (table and table.deleted):
            return
        if name := ask_name(self, tr("Rename"), table.name if table else self._folders[id]):
            rename = self._storage.rename_table if table else self._storage.rename_folder
            self.attempt(lambda: rename(id, name))
            self.fill(id)

    def move_to(self, table: str, folder: str | None) -> None:
        self.attempt(lambda: self._storage.move_table(table, folder))
        self._closed.discard(folder or "")
        self.fill(table)

    def _drop(self, target: QTreeWidgetItem | None) -> None:
        table, _ = self._selected()
        if table is None:
            return
        while target and target.parent():  # pyright: ignore[reportUnnecessaryComparison]
            target = target.parent()
        place = str(target.data(0, ID)) if target else ""
        if place == TRASH:
            if not table.deleted:
                self._delete()
            return
        if table.deleted:
            self.attempt(lambda: self._storage.restore_table(table.id))
        self.move_to(table.id, place if place in self._folders else None)

    def _delete(self) -> None:
        table, folder = self._selected()
        if table and table.deleted:
            question = tr('Delete "%s" with %d rows for good?') % (table.name, table.records)
            if confirm(self, question, tr("This cannot be undone."), tr("Delete for good")):
                self.attempt(lambda: self._storage.destroy_table(table.id))
        elif table:
            self.attempt(lambda: self._storage.trash_table(table.id))
        elif folder:
            inside = any(info.folder == folder for info in self._tables.values())
            question = tr('Delete the folder "%s"?') % self._folders[folder]
            if inside and not confirm(self, question, tr("Its tables go to the trash."), tr("Delete folder")):
                return
            self.attempt(lambda: self._storage.remove_folder(folder))
        self.fill("")

    def _restore(self) -> None:
        table, _ = self._selected()
        if table:
            self.attempt(lambda: self._storage.restore_table(table.id))
            self.fill(table.id)

    def _new_table(self) -> None:
        """In the selected folder, or beside the selected table. It opens at once."""
        table, folder = self._selected()
        if id := self._create(self, folder or (table.folder if table and not table.deleted else None)):
            self.chosen = id
            super().accept()

    def _new_folder(self) -> None:
        if name := ask_name(self, tr("New folder")):
            created: list[str] = []
            self.attempt(lambda: created.append(self._storage.create_folder(name)))
            self.fill(created[0] if created else "")


class ImportDialog(QDialog):
    """Shows what a file would become before anything is saved."""

    def __init__(self, parent: QWidget, file: Path, sheets: dict[str, Rows], known: Sequence[Column]) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Import %s") % file.name)
        self.resize(820, 560)
        self._sheets, self._known = sheets, known
        self.name = QLineEdit(file.stem)
        self.sheet = drop_down()
        self.sheet.addItems(list(sheets))
        self.header = QCheckBox(tr("The first row holds the column names"))
        self.header.setChecked(True)
        self.only_columns = QCheckBox(tr("Only the columns, without records"))
        self.preview = QTableWidget()
        self.preview.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.preview.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.about = label("", "small")
        box, _ = _buttons(self, tr("Import"))
        form = QFormLayout()
        form.setSpacing(12)
        form.addRow(tr("New table"), self.name)
        if len(sheets) > 1:
            form.addRow(tr("Sheet"), self.sheet)
        form.addRow("", self.header)
        form.addRow("", self.only_columns)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(form)
        layout.addWidget(self.preview, 1)
        layout.addWidget(self.about)
        layout.addWidget(box)
        self.sheet.currentIndexChanged.connect(self._show)
        self.header.toggled.connect(self._show)
        self.only_columns.toggled.connect(self._show)
        self._show()

    def _show(self) -> None:
        rows = self._sheets[self.sheet.currentText()]
        self.result_table = arrange(rows, self.header.isChecked(), self._known)
        columns, records = self.result_table.columns, self.result_table.records
        if self.only_columns.isChecked():
            records = []
        shown = records[:PREVIEW]
        self.preview.clear()
        self.preview.setColumnCount(len(columns))
        self.preview.setRowCount(len(shown))
        self.preview.setHorizontalHeaderLabels([column.label for column in columns])
        table = Table(
            "", "", columns, [Row(str(i), record) for i, record in enumerate(shown)], lambda table, steps: None
        )
        for i in range(len(shown)):
            for j, column in enumerate(columns):
                self.preview.setItem(i, j, QTableWidgetItem(table.text((str(i), column.id))))
        text = tr("Columns: %d. Records: %d.") % (len(columns), len(records))
        if len(shown) < len(records):
            text += " " + tr("The first %d are shown.") % len(shown)
        self.about.setText(text)
        self.result_table = Imported(columns, records)
