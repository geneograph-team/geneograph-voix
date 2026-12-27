"""Dialogs for new tables, all tables, import and backups."""

from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QDateTime, QLocale, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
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
from voix.tables import Column, Row, Table
from voix.templates import Template, ready_made
from voix.ui.parts import Problem, drop_down, icon_button, label, roomy

ID = Qt.ItemDataRole.UserRole
PREVIEW = 30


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


def moment(text: str) -> str:
    usual = QLocale() if current() == "en" else QLocale(current())  # English dates follow Windows.
    return usual.toString(QDateTime.fromString(text[:19], Qt.DateFormat.ISODate), QLocale.FormatType.ShortFormat)


def _buttons(dialog: QDialog, action: str) -> tuple[QDialogButtonBox, QPushButton]:
    box = QDialogButtonBox()
    accept = box.addButton(action, QDialogButtonBox.ButtonRole.AcceptRole)
    accept.setDefault(True)
    accept.setObjectName("primary")
    box.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    return box, accept


class _Attempts(QDialog):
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


class NewTableDialog(_Attempts):
    def __init__(self, parent: QWidget, storage: Storage, last: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("New table"))
        self.setMinimumWidth(480)
        self._storage = storage
        self.name = QLineEdit()
        self.template = drop_down()
        self.about = label("", "small")
        self.about.setMinimumHeight(40)  # Two rows, so that the window seldom changes its height.
        self.about.setAlignment(Qt.AlignmentFlag.AlignTop)
        own = QMenu(self)
        self.rename = own.addAction(tr("Rename template…"), self._rename)
        self.remove = own.addAction(tr("Delete template"), self._remove)
        self._own = icon_button("more", tr("Change this template"), lambda: None)
        self._own.setMenu(own)
        self.problem = Problem()
        box, self._create = _buttons(self, tr("Create"))
        templates = QHBoxLayout()
        templates.setSpacing(6)
        templates.addWidget(self.template, 1)
        templates.addWidget(self._own)
        form = QFormLayout()
        form.setSpacing(12)
        form.addRow(tr("Name"), self.name)
        form.addRow(tr("Template"), templates)
        form.addRow("", self.about)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(form)
        layout.addWidget(self.problem)
        layout.addStretch()
        layout.addWidget(box)
        self.name.textChanged.connect(self._show)
        self.template.currentIndexChanged.connect(self._show)
        self._fill(last)

    def chosen(self) -> Template:
        return self._templates[self.template.currentIndex()]

    def _fill(self, name: str) -> None:
        self._templates = [*self._storage.templates(), *ready_made()]
        self.template.blockSignals(True)
        self.template.clear()
        self.template.addItems([template.name for template in self._templates])
        self.template.setCurrentIndex(max(0, self.template.findText(name)))
        self.template.blockSignals(False)
        self._show()

    def _show(self) -> None:
        template = self.chosen()
        self.about.setText(", ".join(column.label for column in template.columns))
        for action in (self.rename, self.remove, self._own):  # Ready-made templates cannot be changed.
            action.setEnabled(bool(template.id))
        self._create.setEnabled(bool(self.name.text().strip()))

    def _rename(self) -> None:
        template = self.chosen()
        if name := ask_name(self, tr("Rename template"), template.name):
            self.attempt(lambda: self._storage.rename_template(template.id, name))
            self._fill(name)

    def _remove(self) -> None:
        template = self.chosen()
        details = tr("Tables made from it stay as they are.")
        if confirm(self, tr('Delete the template "%s"?') % template.name, details, tr("Delete template")):
            self.attempt(lambda: self._storage.remove_template(template.id))
            self._fill("")


class TablesDialog(_Attempts):
    """All projects with their tables, and the trash."""

    def __init__(self, parent: QWidget, storage: Storage, current: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Tables and projects"))
        self.resize(860, 560)
        self._storage, self._current = storage, current
        self.chosen = ""  # The table to open afterwards.
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("Name"), tr("Records"), tr("Created")])
        self.tree.setColumnWidth(0, 340)
        self.tree.header().setStretchLastSection(True)
        self.tree.currentItemChanged.connect(self._show)
        self.tree.itemActivated.connect(self._open)
        self.open_button = self._button(tr("Open"), self._open)
        self.open_button.setObjectName("primary")
        self.rename = self._button(tr("Rename…"), self._rename)
        self.move_button = self._button(tr("Move to project…"), self._move)
        self.delete = self._button(tr("Delete"), self._delete)
        self.delete.setObjectName("danger")
        self.restore = self._button(tr("Restore"), self._restore)
        project = self._button(tr("New project…"), self._new_project)
        close = self._button(tr("Close"), self.reject)
        self.problem = Problem()
        side = QVBoxLayout()
        side.setSpacing(8)
        for button in (self.open_button, self.rename, self.move_button, self.delete, self.restore):
            side.addWidget(button)
        side.addSpacing(16)
        side.addWidget(project)
        side.addStretch()
        side.addWidget(close)
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(self.tree, 1)
        row.addLayout(side)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(row)
        layout.addWidget(self.problem)
        self.fill(current)

    def _button(self, text: str, action: Callable[[], object]) -> QPushButton:
        button = QPushButton(text)
        button.setAutoDefault(False)
        button.clicked.connect(lambda: action())
        return button

    def fill(self, select: str) -> None:
        self._projects = dict(self._storage.projects())
        self._tables = {table.id: table for table in self._storage.tables()}
        self.tree.clear()
        parents: dict[str | None, QTreeWidgetItem] = {}
        for id, name in [*self._projects.items(), (None, tr("Trash"))]:
            parent = QTreeWidgetItem(self.tree, [name])
            parent.setData(0, ID, id)
            parent.setExpanded(True)
            parents[id] = parent
        for table in self._tables.values():
            values = [table.name, str(table.records), moment(table.created)]
            item = QTreeWidgetItem(parents[None if table.deleted else table.project], values)
            item.setData(0, ID, table.id)
            if table.id == select:
                self.tree.setCurrentItem(item)
        parents[None].setHidden(parents[None].childCount() == 0)
        if select in parents:
            self.tree.setCurrentItem(parents[select])
        self._show()

    def _selected(self) -> tuple[TableInfo | None, str | None]:
        """The selected table or the selected project."""
        item: QTreeWidgetItem | None = self.tree.currentItem()
        id = str(item.data(0, ID) or "") if item else ""
        return self._tables.get(id), id if id in self._projects else None

    def _show(self) -> None:
        table, project = self._selected()
        kept = table is not None and not table.deleted
        self.open_button.setEnabled(kept)
        self.rename.setEnabled(kept or project is not None)
        self.move_button.setEnabled(kept and len(self._projects) > 1)
        self.delete.setEnabled(table is not None or project is not None)
        self.delete.setText(tr("Delete for good…") if table and table.deleted else tr("Delete"))
        self.restore.setEnabled(table is not None and not kept)

    def _open(self) -> None:
        table, _ = self._selected()
        if table and not table.deleted:
            self.chosen = table.id
            self.accept()

    def _rename(self) -> None:
        table, project = self._selected()
        id = table.id if table else project or ""
        old = table.name if table else self._projects[id]
        if name := ask_name(self, tr("Rename"), old):
            rename = self._storage.rename_table if table else self._storage.rename_project
            self.attempt(lambda: rename(id, name))
            self.fill(id)

    def _move(self) -> None:
        table, _ = self._selected()
        if table:
            others = [(id, name) for id, name in self._projects.items() if id != table.project]
            names = [name for _, name in others]
            name, accepted = QInputDialog.getItem(self, tr("Move to project"), tr("Project"), names, 0, False)
            if accepted:
                self.attempt(lambda: self._storage.move_table(table.id, others[names.index(name)][0]))
                self.fill(table.id)

    def _delete(self) -> None:
        table, project = self._selected()
        if table and table.deleted:
            question = tr('Delete "%s" with %d records for good?') % (table.name, table.records)
            if confirm(self, question, tr("This cannot be undone."), tr("Delete for good")):
                self.attempt(lambda: self._storage.destroy_table(table.id))
        elif table:
            self.attempt(lambda: self._storage.trash_table(table.id))
        elif project:
            self.attempt(lambda: self._storage.remove_project(project))
        message = self.problem.text()
        self.fill(table.id if table else project or "")
        self.problem.setText(message)

    def _restore(self) -> None:
        table, _ = self._selected()
        if table:
            self.attempt(lambda: self._storage.restore_table(table.id))
            self.fill(table.id)

    def _new_project(self) -> None:
        if name := ask_name(self, tr("New project")):
            created: list[str] = []
            self.attempt(lambda: created.append(self._storage.create_project(name)))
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


class BackupsDialog(QDialog):
    def __init__(self, parent: QWidget, storage: Storage) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Restore a backup"))
        self.setMinimumSize(520, 440)
        self.chosen: Path | None = None
        self._files: list[Path] = []
        self.list = QListWidget()
        self.list.setAccessibleName(tr("Backups"))
        self.list.currentRowChanged.connect(self._show)
        about = label(tr("VoIx makes a backup each time it starts and keeps the last ten."), "")
        self._none = label(tr("There are no backups yet. You can choose a file."), "small")
        other = QPushButton(tr("Choose a file…"))
        other.setAutoDefault(False)
        other.clicked.connect(self._choose)
        box, self._restore = _buttons(self, tr("Restore…"))
        ending = QHBoxLayout()
        ending.addWidget(other)
        ending.addWidget(box, 1)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addWidget(about)
        layout.addWidget(self._none)
        layout.addWidget(self.list, 1)
        layout.addLayout(ending)
        for file in storage.automatic_backups():
            self._add(file, len(self._files))
        self.list.setCurrentRow(0)
        self._show()

    def _add(self, file: Path, place: int, name: str = "") -> None:
        made = moment(datetime.fromtimestamp(file.stat().st_mtime).isoformat())
        self._files.insert(place, file)
        self.list.insertItem(place, f"{name or made}   ({f'{made}, ' if name else ''}{file.stat().st_size // 1024} KB)")

    def _show(self) -> None:
        self._none.setHidden(bool(self._files))
        self._restore.setEnabled(self.list.currentRow() >= 0)

    def _choose(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, tr("Restore a backup"), "", tr("VoIx backups (*.db)"))
        if name:
            self._add(Path(name), 0, Path(name).name)
            self.list.setCurrentRow(0)
            self._show()

    def accept(self) -> None:
        """Nothing is restored before the user has confirmed which backup."""
        row = self.list.currentRow()
        if row < 0:
            return
        details = tr("It replaces all tables, glossaries and settings. The present state is backed up first.")
        if confirm(self, tr("Restore this backup? %s") % self.list.item(row).text(), details, tr("Restore")):
            self.chosen = self._files[row]
            super().accept()
