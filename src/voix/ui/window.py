"""The main window: one toolbar, the scan, the table and the glossary panel."""

import json
import time
from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QCoreApplication, QObject, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCloseEvent,
    QColor,
    QGuiApplication,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from voix import numbers
from voix.audio import Detector, Listener, microphones
from voix.dictation import Dictation, EngineThread, Microphone, Recognizer
from voix.exchange import formula_like_cells, read, write_csv, write_excel
from voix.learning import Learning
from voix.recognition import HINT_STRENGTH, STRONG_HINTS, Samples, Vocabulary, missing_files
from voix.storage import Storage
from voix.tables import Column, Key, default_columns, new_id
from voix.templates import fresh, ready_made
from voix.ui.columns import ColumnDialog
from voix.ui.dialogs import BackupsDialog, ImportDialog, NewTableDialog, TablesDialog, ask_name, confirm
from voix.ui.glossary import GlossaryPanel
from voix.ui.grid import Grid
from voix.ui.palette import DARK, LIGHT, qt_palette, style
from voix.ui.viewer import STEP, Viewer

CLOSING_SECONDS = 5
TABLE, BESIDE, ABOVE = "table", "beside", "above"  # Where the scan is: nowhere, beside or above the table.


def layout_icon(layout: str, color: str) -> QIcon:
    """A window outline with the part for the scan filled in."""
    picture = QPixmap(36, 36)
    picture.setDevicePixelRatio(2)
    picture.fill(Qt.GlobalColor.transparent)
    painter = QPainter(picture)
    painter.setPen(QPen(QColor(color), 1.5))
    painter.drawRect(QRect(2, 3, 14, 12))
    if layout != TABLE:
        painter.fillRect(QRect(2, 3, 6, 12) if layout == BESIDE else QRect(2, 3, 14, 6), QColor(color))
    painter.end()
    return QIcon(picture)


class Post(QObject):
    """Runs calls from other threads on the main thread, in order."""

    _call = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._call.connect(self._run, Qt.ConnectionType.QueuedConnection)

    def __call__(self, action: Callable[[], None]) -> None:
        self._call.emit(action)

    def _run(self, action: Callable[[], None]) -> None:
        action()


class PostedEvents:
    """Hands what the listening thread notices to the window."""

    def __init__(self, post: Post, window: "Window") -> None:
        self._post, self._window = post, window

    def speech_started(self, session: int, continues: bool) -> None:
        self._post(lambda: self._window.dictation.speech_started(session, continues))

    def speech_ended(self, session: int, samples: Samples) -> None:
        self._post(lambda: self._window.dictation.speech_ended(session, samples))

    def level(self, session: int, level: float) -> None:
        self._post(lambda: self._window.show_level(level))

    def microphone_failed(self, session: int, reason: str) -> None:
        self._post(lambda: self._window.dictation.microphone_failed(session, reason))


class NoMicrophone:
    """Stands in until the speech models are loaded."""

    def start(self, session: int, microphone: str | None) -> None:
        raise RuntimeError("The speech models are not loaded.")

    def stop(self) -> None: ...

    def change_session(self, session: int) -> None: ...


class Window(QMainWindow):
    dictation: Dictation

    def __init__(self, storage: Storage, recognizer: Recognizer | None = None) -> None:
        super().__init__()
        self._storage = storage
        self._post = Post()
        self._engine = None if recognizer else EngineThread(self._post)
        self._recognizer: Recognizer = recognizer or self._engine  # pyright: ignore[reportAttributeAccessIssue]
        self.microphone: Microphone = NoMicrophone()
        self._loading = False
        self._vocabularies: dict[str, Vocabulary] = {}
        self._message = ""
        self._build()
        self._apply_theme()
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._apply_theme)
        self._open_last()
        self.resize(1366, 768)
        self._attempt(self._restore_scan)
        if (folder := storage.setting("models")) and self._engine:
            self.load_models(Path(folder))

    # Building

    def _build(self) -> None:
        self.listen = QPushButton()
        self.listen.setObjectName("listen")
        self.listen.setFixedSize(150, 40)
        self.listen.clicked.connect(self.toggle_listening)
        self.level = QProgressBar()
        self.level.setRange(0, 100)
        self.level.setTextVisible(False)
        self.level.setFixedWidth(150)
        self.level.setAccessibleName(self.tr("Sound level"))
        listening = QVBoxLayout()
        listening.setSpacing(3)
        listening.addWidget(self.listen)
        listening.addWidget(self.level)

        self.where_title, self.where = QLabel(self.tr("Current cell")), QLabel()
        self.where_title.setObjectName("small")
        self.where.setObjectName("title")
        self.where.setMinimumWidth(140)
        self._place_box = QWidget()
        where = QVBoxLayout(self._place_box)
        where.setContentsMargins(0, 0, 0, 0)
        where.setSpacing(2)
        where.addWidget(self.where_title)
        where.addWidget(self.where)

        self.heard = QLabel()
        self.heard.setObjectName("small")
        self.guesses: list[QPushButton] = []
        row = QHBoxLayout()
        for number in range(3):
            button = QPushButton()
            button.setObjectName("guess")
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, n=number: self._choose(n))
            self.guesses.append(button)
            row.addWidget(button)
        row.addStretch()
        self._heard_box = QWidget()
        self._heard_box.setMinimumWidth(300)
        self._heard_box.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        heard = QVBoxLayout(self._heard_box)
        heard.setContentsMargins(0, 0, 0, 0)
        heard.setSpacing(2)
        heard.addWidget(self.heard)
        heard.addLayout(row)

        self.check = QPushButton()
        self.check.setObjectName("check")
        self.check.clicked.connect(self._check)
        self.undo = QPushButton("↶")
        self.undo.setToolTip(self.tr("Undo (Ctrl+Z)"))
        self.undo.setAccessibleName(self.tr("Undo"))
        self.undo.clicked.connect(self._undo)
        self.layouts: dict[str, QPushButton] = {}
        layouts = QHBoxLayout()
        layouts.setSpacing(3)
        for name, tip in (
            (BESIDE, self.tr("Scan beside the table")),
            (ABOVE, self.tr("Scan above the table")),
            (TABLE, self.tr("Table only")),
        ):
            button = QPushButton()
            button.setObjectName("tool")
            button.setCheckable(True)
            button.setIconSize(QSize(18, 18))
            button.setToolTip(tip)
            button.setAccessibleName(tip)
            button.clicked.connect(lambda _=False, n=name: self._choose_layout(n))
            self.layouts[name] = button
            layouts.addWidget(button)
        self.glossary_button = QPushButton(self.tr("Glossary"))
        self.glossary_button.clicked.connect(self._toggle_glossary)
        more = QPushButton("•••")
        more.setAccessibleName(self.tr("More"))
        more.setMenu(self._menu())

        toolbar = QWidget()
        toolbar.setObjectName("toolbar")
        toolbar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        bar = QHBoxLayout(toolbar)
        bar.setContentsMargins(12, 7, 12, 7)
        bar.setSpacing(12)
        bar.addLayout(listening)
        bar.addWidget(self._place_box)
        bar.addWidget(self._heard_box, 1)
        bar.addWidget(self.check)
        bar.addWidget(self.undo)
        bar.addLayout(layouts)
        bar.addWidget(self.glossary_button)
        bar.addWidget(more)
        for button in (
            self.listen,
            self.check,
            self.undo,
            self.glossary_button,
            more,
            *self.guesses,
            *self.layouts.values(),
        ):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # A click leaves the keyboard in the table.

        self.grid = Grid()
        self.grid.problem.connect(self.show_problem)
        self.grid.editing.connect(self._editing)
        self.grid.approved.connect(self._approved)
        self.grid.columns_changed.connect(self._columns_changed)
        header = self.grid.horizontalHeader()
        header.sectionResized.connect(self._resized)
        header.sectionDoubleClicked.connect(self._header_double_clicked)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._header_menu)
        self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self._row_menu)
        self.glossary = GlossaryPanel(self._storage)
        self.glossary.problem.connect(self.show_problem)
        self.glossary.changed.connect(self._vocabularies.clear)
        self.glossary.hide()
        self.viewer = Viewer(self._post)
        self.viewer.setMinimumSize(260, 160)
        self.grid.setMinimumSize(460, 170)
        self.viewer.turned.connect(self._save_scan)
        self.splitter = QSplitter()
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(5)
        self.splitter.addWidget(self.viewer)
        self.splitter.addWidget(self.grid)
        self.splitter.setStretchFactor(0, 2)
        self.splitter.setStretchFactor(1, 3)
        middle = QHBoxLayout()
        middle.setSpacing(0)
        middle.addWidget(self.splitter, 1)
        middle.addWidget(self.glossary)

        footer = QWidget()
        footer.setObjectName("footer")
        footer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.records, self.to_check, self.status = QLabel(), QLabel(), QLabel()
        foot = QHBoxLayout(footer)
        foot.setContentsMargins(14, 4, 14, 4)
        foot.setSpacing(20)
        foot.addWidget(self.records)
        foot.addWidget(self.to_check)
        add = QPushButton(self.tr("+ Row"))
        add.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        add.clicked.connect(
            lambda: self._attempt(lambda: self.dictation.table.insert_rows(len(self.dictation.table.rows)))
        )
        foot.addWidget(add)
        add_column = QPushButton(self.tr("+ Column"))
        add_column.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        add_column.clicked.connect(lambda: self._add_column(len(self.dictation.table.columns)))
        foot.addWidget(add_column)
        foot.addStretch()
        foot.addWidget(self.status)

        everything = QWidget()
        layout = QVBoxLayout(everything)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(toolbar)
        layout.addLayout(middle, 1)
        layout.addWidget(footer)
        self.setCentralWidget(everything)

        for keys, action in (
            ("F1", self.toggle_listening),
            ("F8", self._check),
            ("F6", self._switch_focus),
            ("Esc", self._escape),
            ("Alt+1", lambda: self._choose(0)),
            ("Alt+2", lambda: self._choose(1)),
            ("Alt+3", lambda: self._choose(2)),
        ):
            self._shortcut(keys, action)
        view = self.viewer.view
        for keys, action in (
            ("Ctrl+PgDown", lambda: self.viewer.turn(1)),
            ("Ctrl+PgUp", lambda: self.viewer.turn(-1)),
            ("Ctrl++", lambda: view.zoom_by(STEP)),
            ("Ctrl+=", lambda: view.zoom_by(STEP)),
            ("Ctrl+-", lambda: view.zoom_by(1 / STEP)),
            ("Ctrl+0", view.next_fit),
            ("Ctrl+R", lambda: view.rotate_by(90)),
            ("Ctrl+Shift+R", lambda: view.rotate_by(-90)),
        ):
            self._shortcut(keys, lambda a=action: a() if self.viewer.isVisible() else None)
        self._shortcut(QKeySequence(QKeySequence.StandardKey.Undo), self._undo)
        self._shortcut("Ctrl+Y", self._redo)
        self._shortcut("Ctrl+Shift+Z", self._redo)

    def _shortcut(self, keys: str | QKeySequence, action: Callable[[], None]) -> None:
        shortcut = QAction(self)
        shortcut.setShortcut(keys)
        shortcut.setAutoRepeat(False)
        shortcut.triggered.connect(lambda: action())
        self.addAction(shortcut)

    def _menu(self) -> QMenu:
        menu = QMenu(self)
        menu.addAction(self.tr("New table…"), self._new_table)
        self._tables = menu.addMenu(self.tr("Open table"))
        self._tables.aboutToShow.connect(self._list_tables)
        menu.addAction(self.tr("Tables and projects…"), self._all_tables)
        menu.addAction(self.tr("Rename table…"), self._rename)
        menu.addAction(self.tr("Save columns as template…"), self._save_template)
        menu.addSeparator()
        menu.addAction(self.tr("Import from Excel or CSV…"), self._import)
        menu.addAction(self.tr("Export to Excel or CSV…"), self._export)
        menu.addAction(self.tr("Export only the columns…"), lambda: self._export(records=False))
        menu.addAction(self.tr("Back up everything…"), self._back_up)
        menu.addAction(self.tr("Restore a backup…"), self._restore)
        menu.addSeparator()
        self._microphones = menu.addMenu(self.tr("Microphone"))
        self._microphones.aboutToShow.connect(self._list_microphones)
        menu.addAction(self.tr("Speech models folder…"), self.choose_models)
        menu.addSeparator()
        hints = menu.addMenu(self.tr("Glossary strength"))
        self._add_choices(
            hints,
            (("normal", self.tr("Normal")), ("strong", self.tr("Strong: fixes more names, may change a correct one"))),
            self._storage.setting("hints") or "normal",
            self._choose_hints,
        )
        themes = menu.addMenu(self.tr("Theme"))
        self._add_choices(
            themes,
            (("system", self.tr("System")), ("light", self.tr("Light")), ("dark", self.tr("Dark"))),
            self._storage.setting("theme") or "system",
            self._choose_theme,
        )
        return menu

    def _add_choices(
        self, menu: QMenu, choices: Iterable[tuple[str, str]], chosen: str, choose: Callable[[str], None]
    ) -> None:
        group = QActionGroup(self)
        for value, label in choices:
            action = menu.addAction(label, lambda v=value: choose(v))
            action.setCheckable(True)
            action.setChecked(value == chosen)
            group.addAction(action)

    # Showing

    def show_problem(self, message: str) -> None:
        self._message = message
        self.refresh()

    def show_level(self, level: float) -> None:
        if self.dictation.listening:
            self.level.setValue(round(min(1.0, level * 2) * 100))

    def refresh(self) -> None:
        """Bring everything in line with the table and the dictation."""
        dictation, table = self.dictation, self.dictation.table
        dictation.keep_position()
        listening, checking = dictation.listening, dictation.checking is not None
        if self._loading:
            text = self.tr("Loading speech…")
        elif listening:
            text = self.tr("Hearing you") if dictation.hearing else self.tr("Listening")
        elif checking:
            text = self.tr("Checking")
        else:
            text = self.tr("Start listening")
        self.listen.setText(f"{text}  F1")
        self.listen.setEnabled(not self._loading)
        self.listen.setToolTip(self.tr("Pause") if listening else self.tr("Go on") if checking else "")
        self._mark(self.listen, "start", not listening and not checking)
        if not listening:
            self.level.setValue(0)

        self.where.setText(self._place(dictation.current))
        key, last = dictation.fixing, dictation.last
        cell = table.cell(key) if key else None
        note, choices, warning = self.tr("Last heard"), (), False
        if last and last.problem:
            note = f"{self._place(last.key)}: {last.problem}"
            choices, warning = (last.text,) if last.text else (), True
        elif key and cell:
            note = self.tr("Last heard: %s") % self._place(key)
            choices, warning = cell.alternatives or (cell.text,), cell.marked
            if cell.marked:
                note += self.tr(" · not sure, pick with Alt+number")
        self.heard.setText(note)
        self._mark(self.heard, "warning", warning)
        measure = self.guesses[0].fontMetrics().horizontalAdvance
        widths = [min(300, measure(f"{number + 1}  {text}")) for number, text in enumerate(choices)]
        space = self._heard_box.width() - 30 * len(choices)
        room = 300 if sum(widths) <= space else max(60, space // len(choices))
        for number, button in enumerate(self.guesses):
            button.setVisible(number < len(choices))
            if number < len(choices):
                text = choices[number]
                numbered = f"{number + 1}  {text}" if len(choices) > 1 else text
                button.setText(button.fontMetrics().elidedText(numbered, Qt.TextElideMode.ElideMiddle, room))
                button.setToolTip(f"{text} (Alt+{number + 1})")
                button.setEnabled(not (last and last.problem))
                button.setChecked(bool(cell and not cell.marked and text == cell.text and len(choices) > 1))
                self._mark(button, "warning", bool(cell and cell.marked and number == 0))

        marked = len(table.marked())
        self.check.setEnabled(marked > 0)
        self.check.setText(
            (self.tr("Skip (%d left)  F8") if checking else self.tr("Check %d  F8")) % marked
            if marked
            else self.tr("All checked")
        )
        self.undo.setEnabled(table.can_undo)
        self.records.setText(self.tr("Records: %d of %d rows") % (table.used_rows(), len(table.rows)))
        self.to_check.setText(self.tr("To check: %d") % marked)
        problem = dictation.problem or self._message
        self.status.setText(problem or self.tr("Saved on this computer"))
        self._mark(self.status, "warning", bool(problem))
        self.setWindowTitle(f"{table.name} – GeneoGraph VoIx")
        self.grid.follow()

    def _mark(self, widget: QWidget, name: str, value: bool) -> None:
        text = "true" if value else "false"
        if widget.property(name) != text:
            widget.setProperty(name, text)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def _place(self, key: Key) -> str:
        table = self.dictation.table
        if not table.has_column(key[1]):
            return self.tr("Removed column")
        row = table.row_index(key[0])
        label = table.column(key[1]).label
        return label if row is None else self.tr("%s, row %d") % (label, row + 1)

    def _apply_theme(self, *_: Any) -> None:
        chosen = self._storage.setting("theme") or "system"
        dark = (
            QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
            if chosen == "system"
            else chosen == "dark"
        )
        self.grid.colors = DARK if dark else LIGHT
        QApplication.setPalette(qt_palette(self.grid.colors))
        self.setStyleSheet(style(self.grid.colors))
        for name, button in self.layouts.items():
            button.setIcon(layout_icon(name, self.grid.colors.text))

    def _choose_theme(self, value: str) -> None:
        self._attempt(lambda: self._storage.set_setting("theme", value))
        self._apply_theme()

    def _choose_hints(self, value: str) -> None:
        self._attempt(lambda: self._storage.set_setting("hints", value))
        self._vocabularies.clear()  # Used from the next phrase on.

    # Tables

    def _project(self) -> str:
        """The project of the open table."""
        return next(table.project for table in self._storage.tables() if table.id == self.dictation.table.id)

    def _open_last(self) -> None:
        tables = [table.id for table in self._storage.tables() if not table.deleted]
        last = self._storage.setting("table")
        if last not in tables:
            last = tables[0] if tables else self._storage.create_table(self.tr("Table 1"), default_columns())
        self.open_table(last)

    def open_table(self, id: str) -> None:
        table = self._storage.open_table(id)
        if hasattr(self, "dictation"):
            self._finish_dictation()
        microphone = (
            self.dictation.microphone_name if hasattr(self, "dictation") else self._storage.setting("microphone")
        )
        self._vocabularies.clear()
        self.dictation = Dictation(table, self.vocabulary, self.microphone, self._recognizer)
        self.dictation.microphone_name = microphone or None
        self.dictation.updated = self.refresh
        self._learning = Learning(self._storage, table, self.vocabulary)
        self.grid.show_table(self.dictation)
        self.grid.grid_model.dataChanged.connect(self._table_changed)
        self.glossary.show_table(table)
        self._storage.set_setting("table", id)
        self._message = ""
        self.refresh()
        self.grid.setFocus()

    def _table_changed(self) -> None:
        self._message = ""
        self._attempt(lambda: self._learned(self._learning.forget_corrected()))
        self.refresh()

    def _approved(self, key: Key) -> None:
        if self.glossary.learn.isChecked():
            self._attempt(lambda: self._learned(self._learning.approve(key)))

    def _learned(self, changed: bool) -> None:
        if changed:
            self._vocabularies.clear()
            self.glossary.refresh()

    def vocabulary(self, column: str) -> Vocabulary:
        if column not in self._vocabularies:
            used = self._storage.column_glossaries(column)
            project = self._project()
            words = [
                word
                for list in self._storage.glossaries()
                if list.id in used and list.project in (None, project)
                for word in list.terms
            ]
            table = self.dictation.table
            if table.has_column(column):  # It may have been removed while its phrase waited.
                words.extend(numbers.usual_words(table.column(column).kind))
            self._vocabularies[column] = Vocabulary(
                words,
                STRONG_HINTS if self._storage.setting("hints") == "strong" else HINT_STRENGTH,
            )
        return self._vocabularies[column]

    def _attempt(self, action: Callable[[], object]) -> bool:
        try:
            action()
        except Exception as error:
            self.show_problem(str(error))
            return False
        return True

    def _new_table(self) -> None:
        dialog = NewTableDialog(self, self._storage, self._storage.setting("template") or "")
        if not dialog.exec():
            return
        name, template = dialog.name.text().strip(), dialog.chosen()

        def create() -> None:
            id = self._storage.create_table(
                name, fresh(template.columns), project=self._project(), lists=template.lists
            )
            if not any(template.lists):
                self._storage.copy_glossary_choices(self.dictation.table.id, id)
            self._storage.set_setting("template", template.name)
            self.open_table(id)

        self._attempt(create)

    def _all_tables(self) -> None:
        dialog = TablesDialog(self, self._storage, self.dictation.table.id)
        dialog.exec()

        def go_on() -> None:
            kept = [table for table in self._storage.tables() if not table.deleted]
            table = self.dictation.table
            if dialog.chosen and dialog.chosen != table.id:
                self.open_table(dialog.chosen)
            elif same := next((info for info in kept if info.id == table.id), None):
                table.name = same.name
                self._vocabularies.clear()  # Its project may have other glossary lists.
                self.glossary.show_table(table)
            else:  # The open table went to the trash.
                self.open_table(
                    kept[0].id if kept else self._storage.create_table(self.tr("Table 1"), default_columns())
                )
            self.refresh()

        self._attempt(go_on)

    def _save_template(self) -> None:
        table = self.dictation.table
        name = ask_name(self, self.tr("Save columns as template"), self._storage.setting("template") or table.name)
        if not name:
            return
        if name.casefold() in (template.name.casefold() for template in ready_made()):
            self.show_problem(self.tr("A ready-made template has this name. Choose another one."))
            return
        same = any(template.name.casefold() == name.casefold() for template in self._storage.templates())
        details = self.tr("Tables made from it stay as they are.")
        if same and not confirm(self, self.tr('Replace the template "%s"?') % name, details, self.tr("Replace")):
            return
        if self._attempt(lambda: self._storage.save_template(name, table.columns)):
            self._attempt(lambda: self._storage.set_setting("template", name))
            self.status.setText(self.tr('Template "%s" saved') % name)

    def _import(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, self.tr("Import from Excel or CSV"), "", self.tr("Tables (*.xlsx *.xlsm *.csv *.tsv *.txt)")
        )
        if name:
            self._attempt(lambda: self.import_file(Path(name)))

    def import_file(self, path: Path) -> None:
        known = [*self.dictation.table.columns, *(column for ready in ready_made() for column in ready.columns)]
        dialog = ImportDialog(self, path, read(path), known)
        if dialog.exec():
            found = dialog.result_table
            title = dialog.name.text().strip() or path.stem
            id = self._storage.create_table(title, found.columns, project=self._project(), records=found.records)
            self._storage.copy_glossary_choices(self.dictation.table.id, id)
            self.open_table(id)

    def _back_up(self) -> None:
        proposed = f"VoIx {datetime.now():%Y-%m-%d}.db"
        name, _ = QFileDialog.getSaveFileName(
            self, self.tr("Back up everything"), proposed, self.tr("VoIx backups (*.db)")
        )
        if name and self._attempt(lambda: self._storage.back_up(Path(name))):
            self.status.setText(self.tr("Backed up to %s") % name)

    def _restore(self) -> None:
        dialog = BackupsDialog(self, self._storage)
        if dialog.exec() and dialog.chosen:
            self.restore_backup(dialog.chosen)

    def restore_backup(self, path: Path) -> None:
        self._finish_dictation()  # What was said belongs to the present records, which are backed up.
        if self._attempt(lambda: self._storage.restore(path)):
            self._open_last()
            self.status.setText(self.tr("The backup was restored"))

    def _list_tables(self) -> None:
        self._tables.clear()
        for id, name in ((table.id, table.name) for table in self._storage.tables() if not table.deleted):
            action = self._tables.addAction(
                name.replace("&", "&&"), lambda i=id: self._attempt(lambda: self.open_table(i))
            )
            action.setEnabled(id != self.dictation.table.id)

    def _rename(self) -> None:
        table = self.dictation.table
        name, accepted = QInputDialog.getText(self, self.tr("Rename table"), self.tr("Name"), text=table.name)
        if accepted and name.strip() and self._attempt(lambda: self._storage.rename_table(table.id, name.strip())):
            table.name = name.strip()
            self.refresh()

    def _export(self, records: bool = True) -> None:
        table = self.dictation.table
        safe = "".join("_" if letter in '<>:"/\\|?*' else letter for letter in table.name)
        name, _ = QFileDialog.getSaveFileName(
            self, self.tr("Export to Excel or CSV"), f"{safe}.xlsx", "Excel (*.xlsx);;CSV (*.csv)"
        )
        if not name:
            return
        if Path(name).suffix.casefold() != ".csv":
            if self._attempt(lambda: write_excel(table, Path(name), records)):
                self.status.setText(self.tr("Exported to %s") % name)
            return
        protect = False
        if records and (count := formula_like_cells(table)):
            question = QMessageBox(self)
            question.setText(self.tr("%d cells begin like a spreadsheet formula, for example with = or -.") % count)
            question.setInformativeText(
                self.tr(
                    "Excel may calculate them. Protected cells get an apostrophe in front; exact text stays as it is."
                )
            )
            protected = question.addButton(self.tr("Protect them"), QMessageBox.ButtonRole.AcceptRole)
            exact = question.addButton(self.tr("Exact text"), QMessageBox.ButtonRole.AcceptRole)
            question.addButton(QMessageBox.StandardButton.Cancel)
            question.exec()
            if question.clickedButton() not in (protected, exact):
                return
            protect = question.clickedButton() is protected
        if self._attempt(lambda: write_csv(table, Path(name), protect, records)):
            self.status.setText(self.tr("Exported to %s") % name)

    def _resized(self, index: int, _: int, width: int) -> None:
        table = self.dictation.table
        id = table.columns[index].id
        table.set_width(id, width)
        self._attempt(lambda: self._storage.set_width(id, width))

    def _columns_changed(self) -> None:
        self._vocabularies.clear()
        self.glossary.show_table(self.dictation.table)

    def _header_double_clicked(self, index: int) -> None:
        self._edit_column(self.dictation.table.columns[index])

    def _header_menu(self, position: QPoint) -> None:
        header = self.grid.horizontalHeader()
        index = header.logicalIndexAt(position)
        if index >= 0:
            menu = QMenu(self)
            self._fill_column_menu(menu, self.dictation.table.columns[index])
            menu.exec(header.mapToGlobal(position))

    def _fill_column_menu(self, menu: QMenu, column: Column) -> None:
        table = self.dictation.table
        index = table.columns.index(column)
        menu.addAction(self.tr("Change column…"), lambda: self._edit_column(column))
        menu.addAction(self.tr("Add column to the left…"), lambda: self._add_column(index))
        menu.addAction(self.tr("Add column to the right…"), lambda: self._add_column(index + 1))
        left = menu.addAction(
            self.tr("Move left"), lambda: self._attempt(lambda: table.move_column(column.id, index - 1))
        )
        left.setEnabled(index > 0)
        right = menu.addAction(
            self.tr("Move right"), lambda: self._attempt(lambda: table.move_column(column.id, index + 1))
        )
        right.setEnabled(index < len(table.columns) - 1)
        menu.addSeparator()
        menu.addAction(self.tr("Sort rows ascending"), lambda: self._attempt(lambda: table.sort(column.id)))
        menu.addAction(self.tr("Sort rows descending"), lambda: self._attempt(lambda: table.sort(column.id, True)))
        menu.addSeparator()
        menu.addAction(self.tr("Usual width"), lambda: self.grid.setColumnWidth(index, Column("", "").width))
        menu.addAction(self.tr("Remove column"), lambda: self._remove_column(column))

    def _add_column(self, index: int) -> None:
        def save(column: Column) -> None:
            self.dictation.table.insert_column(index, column)

        ColumnDialog(self, self.tr("New column"), Column(new_id(), ""), save).exec()

    def _edit_column(self, column: Column) -> None:
        ColumnDialog(self, self.tr("Change column"), column, self.dictation.table.change_column).exec()

    def _remove_column(self, column: Column) -> None:
        table = self.dictation.table
        if count := table.filled(column.id):
            text = self.tr('"%s" has values in %d rows.') % (column.label, count)
            details = self.tr("They are removed with it. Ctrl+Z brings them back until you close VoIx.")
            if not confirm(self, text, details, self.tr("Remove column")):
                return
        self._attempt(lambda: table.remove_column(column.id, self._storage.column_glossaries(column.id)))

    def _row_menu(self, position: QPoint) -> None:
        table, rows = self.dictation.table, self.grid.selected_rows()
        if not rows:
            return
        indexes = sorted(index for row in rows if (index := table.row_index(row)) is not None)
        menu = QMenu(self)
        menu.addAction(self.tr("Insert row above"), lambda: self._attempt(lambda: table.insert_rows(indexes[0])))
        menu.addAction(self.tr("Insert row below"), lambda: self._attempt(lambda: table.insert_rows(indexes[-1] + 1)))
        menu.addAction(self.tr("Delete %d rows") % len(rows), lambda: self._attempt(lambda: table.remove_rows(rows)))
        menu.addSeparator()
        column = table.column(self.dictation.current[1])
        self._fill_column_menu(menu.addMenu(self.tr("Column: %s") % column.label.replace("&", "&&")), column)
        menu.exec(self.grid.viewport().mapToGlobal(position))

    # Editing

    def _editing(self, key: Key | None) -> None:
        self.dictation.editing = key

    def _undo(self) -> None:
        self._move(self.dictation.table.undo)

    def _redo(self) -> None:
        self._move(self.dictation.table.redo)

    def _move(self, move: Callable[[], Any]) -> None:
        def action() -> None:
            change = move()
            if change and change.focus and self.dictation.table.row_index(change.focus[0]) is not None:
                self.dictation.select(change.focus)

        self._attempt(action)

    def _choose(self, number: int) -> None:
        key = self.dictation.fixing
        cell = self.dictation.table.cell(key) if key else None
        chosen = cell is not None and number < len(cell.alternatives)
        if self._attempt(lambda: self.dictation.choose(number)) and key and chosen:
            self._approved(key)
        self.refresh()

    def _check(self) -> None:
        self._attempt(self.dictation.check)

    def _escape(self) -> None:
        if self.dictation.checking:
            self.dictation.stop_checking()
        elif self.dictation.busy:
            self.dictation.cancel()

    def _switch_focus(self) -> None:
        places: list[QWidget] = [self.grid, self.listen]
        if not self.viewer.isHidden():
            places.append(self.viewer.view if self.viewer.view.isVisible() else self.viewer.open_button)
        now = next((index for index, place in enumerate(places) if place.hasFocus()), -1)
        places[(now + 1) % len(places)].setFocus()

    def _toggle_glossary(self) -> None:
        self.glossary.setVisible(self.glossary.isHidden())
        self.glossary.show_column(self.dictation.current[1])

    # The scan

    def _restore_scan(self) -> None:
        self._layout, self._sizes = TABLE, dict[str, list[int]]()
        self._show_layout(TABLE)
        saved: dict[str, Any] = json.loads(self._storage.setting("layout") or "{}")
        self._sizes = saved.get("sizes", {})
        self._show_layout(saved.get("layout", TABLE))

    def _show_layout(self, layout: str) -> None:
        if self._layout != TABLE:
            self._sizes[self._layout] = self.splitter.sizes()
        self._layout = layout
        self.viewer.setVisible(layout != TABLE)
        if layout != TABLE:
            self.splitter.setOrientation(Qt.Orientation.Horizontal if layout == BESIDE else Qt.Orientation.Vertical)
            self.splitter.setSizes(self._sizes.get(layout) or [420, 580])
            if not self.viewer.started and (position := self._storage.setting("scan")):
                self.viewer.restore(position)
        for name, button in self.layouts.items():
            button.setChecked(name == layout)

    def _choose_layout(self, layout: str) -> None:
        self._show_layout(layout)
        self._save_layout()

    def _save_layout(self) -> None:
        if self._layout != TABLE:
            self._sizes[self._layout] = self.splitter.sizes()
        saved = json.dumps({"layout": self._layout, "sizes": self._sizes})
        self._attempt(lambda: self._storage.set_setting("layout", saved))

    def _save_scan(self) -> None:
        if position := self.viewer.position():
            self._attempt(lambda: self._storage.set_setting("scan", position))

    # Listening

    def toggle_listening(self) -> None:
        self._message = ""
        if self._loading:
            return
        if self.dictation.checking:
            self.dictation.stop_checking()
        elif self.dictation.listening:
            self.dictation.pause()
        elif isinstance(self.microphone, NoMicrophone):
            self.choose_models()
        else:
            self.dictation.start()

    def choose_models(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, self.tr("Choose the folder that contains gigaam-v4 and silero-vad")
        )
        if folder:
            self.load_models(Path(folder))

    def load_models(self, folder: Path) -> None:
        missing = missing_files(folder)
        if missing:
            self.show_problem(self.tr("Speech models not found: %s is missing.") % (folder / missing[0]))
            return
        assert self._engine
        if self.dictation.listening:
            self.dictation.pause()
        self._loading = True
        self.refresh()

        def loaded(error: Exception | None) -> None:
            self._loading = False
            if error is None and self._attempt(lambda: self._ready(folder)):
                self._message = ""
            elif error:
                self._message = self.tr("The speech models could not be loaded: %s") % error
            self.refresh()

        self._engine.load(folder, loaded)

    def _ready(self, folder: Path) -> None:
        self.set_microphone(Listener(Detector(folder), PostedEvents(self._post, self)))
        self._storage.set_setting("models", str(folder))

    def set_microphone(self, microphone: Microphone) -> None:
        self.microphone = microphone
        self.dictation.use_microphone(microphone)

    def _list_microphones(self) -> None:
        self._microphones.clear()
        try:
            names = microphones()
        except Exception as error:
            self.show_problem(str(error))
            return
        for name, label in [("", self.tr("Windows default")), *((name, name.replace("&", "&&")) for name in names)]:
            action = self._microphones.addAction(label, lambda n=name: self._choose_microphone(n))
            action.setCheckable(True)
            action.setChecked(name == (self.dictation.microphone_name or ""))

    def _choose_microphone(self, name: str) -> None:
        self._attempt(lambda: self._storage.set_setting("microphone", name))
        self.dictation.microphone_name = name or None
        if self.dictation.listening:
            self.dictation.pause()
            self.dictation.start()

    def _finish_dictation(self) -> None:
        """Enter what was already said, but do not wait forever."""
        if self.dictation.listening:
            self.dictation.pause()
        end = time.monotonic() + CLOSING_SECONDS
        QCoreApplication.processEvents()
        while self.dictation.busy and time.monotonic() < end:
            QCoreApplication.processEvents()
            time.sleep(0.01)
        self.dictation.cancel()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._place_box.setVisible(self.width() >= 1250)  # The table highlights the current cell anyway.
        QTimer.singleShot(0, self, self.refresh)  # The guesses are cut to the new width.

    def closeEvent(self, event: QCloseEvent) -> None:
        self.grid.setFocus()  # An open editor saves its text when it loses the focus.
        self._finish_dictation()
        self._save_scan()
        self._save_layout()
        self.viewer.reader.close()
        if self._engine:
            self._engine.close()
        event.accept()
