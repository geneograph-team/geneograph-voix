"""The panel for choosing lists per column and adding words."""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from voix.storage import Glossary, Storage, read_test_build_glossaries
from voix.tables import Table


class GlossaryPanel(QWidget):
    changed = Signal()
    problem = Signal(str)

    def __init__(self, storage: Storage) -> None:
        super().__init__()
        self.setObjectName("glossary")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedWidth(310)
        self._storage = storage
        self._glossaries: list[Glossary] = []
        title = QLabel(self.tr("Glossary"))
        title.setObjectName("title")
        close = QPushButton(self.tr("Close"))
        close.clicked.connect(self.hide)
        about = QLabel(
            self.tr("Words from the ticked lists help the engine choose between similar names. Text is never replaced.")
        )
        about.setObjectName("small")
        about.setWordWrap(True)
        self.learn = QCheckBox(self.tr("Learn names I approve"))
        self.learn.setToolTip(
            self.tr("Names you type, pick from the guesses or accept with Enter are added to a list for their column.")
        )
        self.learn.setChecked(storage.setting("learn") == "yes")
        self.learn.toggled.connect(self._switch_learning)
        self.column = QComboBox()
        self.column.setAccessibleName(self.tr("Column"))
        self.column.currentIndexChanged.connect(self._show_lists)
        self.lists = QListWidget()
        self.lists.setAccessibleName(self.tr("Lists"))
        self.lists.itemChanged.connect(self._ticked)
        self.lists.currentRowChanged.connect(self._show_words)
        self.words = QListWidget()
        self.words.setAccessibleName(self.tr("Words"))
        self.word = QLineEdit()
        self.word.setPlaceholderText(self.tr("New word"))
        self.word.returnPressed.connect(self._add_word)
        add = QPushButton(self.tr("Add"))
        add.clicked.connect(self._add_word)
        self.remove = QPushButton(self.tr("Remove word"))
        self.remove.clicked.connect(self._remove_word)
        self.new_list = QLineEdit()
        self.new_list.setPlaceholderText(self.tr("New list"))
        self.new_list.returnPressed.connect(self._add_list)
        create = QPushButton(self.tr("Create"))
        create.clicked.connect(self._add_list)
        load = QPushButton(self.tr("Load lists from the earlier VoIx…"))
        load.clicked.connect(self._choose_file)

        layout = QVBoxLayout(self)
        layout.addLayout(self._row(title, close))
        layout.addWidget(about)
        layout.addWidget(self.learn)
        layout.addWidget(self.column)
        layout.addWidget(self.lists, 2)
        layout.addLayout(self._row(self.new_list, create))
        layout.addWidget(self.words, 3)
        layout.addLayout(self._row(self.word, add))
        layout.addWidget(self.remove)
        layout.addWidget(load)

    def _row(self, wide: QWidget, narrow: QWidget) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(wide, 1)
        row.addWidget(narrow)
        return row

    def show_table(self, table: Table) -> None:
        self.column.blockSignals(True)
        self.column.clear()
        for column in table.columns:
            if not column.counter:
                self.column.addItem(self.tr("Column: %s") % column.label, column.id)
        self.column.blockSignals(False)
        self._show_lists()

    def _switch_learning(self, on: bool) -> None:
        self._attempt(lambda: self._storage.set_setting("learn", "yes" if on else "no"))

    def refresh(self) -> None:
        self._show_lists()

    def show_column(self, id: str) -> None:
        index = self.column.findData(id)
        if index >= 0:
            self.column.setCurrentIndex(index)

    def _show_lists(self) -> None:
        chosen = self._current()
        self._glossaries = self._storage.glossaries()
        used = self._storage.column_glossaries(self.column.currentData() or "")
        self.lists.blockSignals(True)
        self.lists.clear()
        for glossary in self._glossaries:
            item = QListWidgetItem(f"{glossary.name} ({len(glossary.terms)})")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if glossary.id in used else Qt.CheckState.Unchecked)
            self.lists.addItem(item)
        ids = [glossary.id for glossary in self._glossaries]
        self.lists.setCurrentRow(ids.index(chosen.id) if chosen and chosen.id in ids else 0)
        self.lists.blockSignals(False)
        self._show_words()

    def _current(self) -> Glossary | None:
        row = self.lists.currentRow()
        return self._glossaries[row] if 0 <= row < len(self._glossaries) else None

    def _show_words(self) -> None:
        glossary = self._current()
        self.words.clear()
        self.words.addItems(glossary.terms if glossary else [])
        self.word.setEnabled(glossary is not None)
        self.remove.setEnabled(bool(glossary and glossary.terms))

    def _attempt(self, action: Callable[[], None]) -> None:
        try:
            action()
        except Exception as error:
            self.problem.emit(str(error))
        self._show_lists()
        self.changed.emit()

    def _ticked(self, item: QListWidgetItem) -> None:
        glossary = self._glossaries[self.lists.row(item)]
        use = item.checkState() == Qt.CheckState.Checked
        self._attempt(lambda: self._storage.use_glossary(self.column.currentData(), glossary.id, use))

    def _add_word(self) -> None:
        glossary, word = self._current(), self.word.text().strip()
        if glossary and word:
            self._attempt(lambda: self._storage.add_glossaries([(glossary.name, [word])]))
            self.word.clear()

    def _remove_word(self) -> None:
        glossary, item = self._current(), self.words.currentItem()
        if glossary and item:  # pyright: ignore[reportUnnecessaryComparison]
            self._attempt(lambda: self._storage.remove_term(glossary.id, item.text()))

    def _add_list(self) -> None:
        if name := self.new_list.text().strip():
            self._attempt(lambda: self._storage.add_glossaries([(name, [])]))
            self.new_list.clear()

    def _choose_file(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, self.tr("Choose glossaries.json"), "", "glossaries.json (*.json)")
        if name:
            self.load(Path(name))

    def load(self, path: Path) -> None:
        self._attempt(lambda: self._storage.add_glossaries(read_test_build_glossaries(path)))
