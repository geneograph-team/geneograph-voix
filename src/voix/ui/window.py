"""The main window: one toolbar, the scan, the table and the glossary panel."""

import itertools
import json
import time
from collections import deque
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QByteArray,
    QCoreApplication,
    QLibraryInfo,
    QObject,
    QPoint,
    QSize,
    Qt,
    QTimer,
    QTranslator,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QCloseEvent,
    QDesktopServices,
    QGuiApplication,
    QIntValidator,
    QKeySequence,
    QPaintEvent,
    QResizeEvent,
    QShowEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from voix import language, numbers, updates
from voix.audio import Detector, Listener, microphones
from voix.dictation import Dictation, EngineThread, Microphone, Recognizer
from voix.exchange import formula_like_cells, read, write_csv, write_excel
from voix.language import tr
from voix.learning import Learning
from voix.punctuation import mark_words
from voix.recognition import GPU_FILE, HINT_STRENGTH, STRONG_HINTS, Samples, Vocabulary, missing_files
from voix.storage import Storage
from voix.system import MAC, installed
from voix.system import keys as shown
from voix.tables import Column, Key, Table, default_columns, new_id
from voix.templates import fresh, ready_made
from voix.ui.check import CheckButton
from voix.ui.columns import ColumnDialog
from voix.ui.dialogs import ImportDialog, NewTableDialog, TablesDialog, ask_name, confirm
from voix.ui.find import FindBar
from voix.ui.glossary import GlossaryPanel
from voix.ui.grid import Grid
from voix.ui.icons import draw_icons
from voix.ui.listen import ListenButton
from voix.ui.palette import DARK, LIGHT, qt_palette, style
from voix.ui.permission import SETTINGS, ask_microphone
from voix.ui.settings import DEFAULTS, SettingsDialog
from voix.ui.templates import TemplatesDialog
from voix.ui.viewer import STEP, Viewer

CLOSING_SECONDS = 5
COPY_MINUTES = 5
SIZES = {"large": 1.15, "very large": 1.3}
TABLE, BESIDE, ABOVE = "table", "beside", "above"  # Where the scan is: nowhere, beside or above the table.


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

    def microphone_failed(self, session: int, reason: str) -> None:
        self._post(lambda: self._window.dictation.microphone_failed(session, reason))


class NoMicrophone:
    """Stands in until the speech models are loaded."""

    def start(self, session: int, microphone: str | None) -> None:
        raise RuntimeError(tr("The speech models are not loaded."))

    def stop(self) -> None: ...

    def change_session(self, session: int) -> None: ...


class Window(QMainWindow):
    dictation: Dictation

    def __init__(self, storage: Storage, recognizer: Recognizer | None = None) -> None:
        super().__init__()
        if storage.setting("ready-made") != "added":  # Once. Deleted ones do not come back by themselves.
            storage.add_ready_made()
            storage.set_setting("ready-made", "added")
        self._opened: dict[str, Table] = {}  # With their undo steps, until VoIx closes.
        self._storage = storage
        self._post = Post()
        self._engine = None if recognizer else EngineThread(self._post)
        self._recognizer: Recognizer = recognizer or self._engine  # pyright: ignore[reportAttributeAccessIssue]
        self.microphone: Microphone = NoMicrophone()
        self.ask_microphone = ask_microphone
        self._loading = False
        self._settings_open: SettingsDialog | None = None
        self._vocabularies: dict[str, Vocabulary] = {}
        self._message = ""
        self._scale = SIZES.get(storage.setting("size") or "", 1.0)
        self._qt_texts = QTranslator(self)  # Buttons and menus that Qt itself provides.
        self._load_qt_texts()
        self.viewer = Viewer(self._post)
        self.viewer.setMinimumSize(260, 160)
        self.viewer.turned.connect(self._save_scan)
        self._build()
        self._apply_theme()
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._apply_theme)
        self._open_last()
        self.resize(1366, 768)
        if place := storage.setting("window"):
            self.restoreGeometry(QByteArray.fromBase64(place.encode()))
        self._attempt(self._restore_scan)
        self._copying = QTimer(self)  # The copy for emergencies is never much older than this.
        self._copying.timeout.connect(lambda: self._attempt(self._storage.update_copy))
        self._copying.start(COPY_MINUTES * 60_000)
        self._drawn = False
        self.setWindowOpacity(0)  # Windows would show an empty white window until the first drawing.
        if storage.setting("updates") == "yes":
            updates.check(self._post, self._show_update)

    # Building

    def _build(self) -> None:
        self.listen = ListenButton(self._scale)
        self.listen.moved.connect(self._show_wave)
        self.listen.clicked.connect(self.toggle_listening)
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
        self._heard_box.setMinimumWidth(240)
        self._heard_box.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        heard = QVBoxLayout(self._heard_box)
        heard.setContentsMargins(0, 0, 0, 0)
        heard.setSpacing(2)
        heard.addWidget(self.heard)
        heard.addLayout(row)

        self.check = CheckButton(self._scale)
        self.check.clicked.connect(self._check)
        self.undo = self._tool("undo", tr("Undo"), "Ctrl+Z", self._undo)
        self.redo = self._tool("redo", tr("Redo"), "Ctrl+Shift+Z" if MAC else "Ctrl+Y", self._redo)
        self.find_button = self._tool("find", tr("Find and replace"), "Ctrl+F", lambda: self.finder.open_bar())
        self.new_button = self._tool("new", tr("New table"), "Ctrl+N", lambda: self._new_table())
        self.open_button = self._tool("open", tr("Open table"), "Ctrl+O", self._open_table)
        self.export_button = self._tool("export", tr("Export to Excel or CSV"), "Ctrl+E", self._export)
        # Labels that are shown when the window is wide enough.
        self.templates_button = self._tool("templates", tr("Templates"), "", self._manage_templates)
        self._labels = {
            self.new_button: tr("New"),
            self.open_button: tr("Open"),
            self.templates_button: tr("Templates"),
            self.export_button: tr("Export"),
        }
        self.layouts: dict[str, QPushButton] = {}
        layouts = QHBoxLayout()
        layouts.setSpacing(3)
        for name, tip in (
            (BESIDE, tr("Scan beside the table")),
            (ABOVE, tr("Scan above the table")),
            (TABLE, tr("Table only")),
        ):
            button = QPushButton()
            button.setObjectName("tool")
            button.setProperty("symbol", name)
            button.setCheckable(True)
            button.setIconSize(QSize(18, 18))
            button.setToolTip(tip)
            button.setAccessibleName(tip)
            button.clicked.connect(lambda _=False, n=name: self._choose_layout(n))
            self.layouts[name] = button
            layouts.addWidget(button)
        self.glossary_button = self._tool("glossary", tr("Glossary"), "", self._toggle_glossary)
        self._labels[self.glossary_button] = tr("Glossary")
        self.settings_button = self._tool("settings", tr("Settings"), "Ctrl+,", self._settings)
        more = self._tool("more", tr("More"), "", None)
        more.setMenu(self._menu(more))

        toolbar = QWidget()
        toolbar.setObjectName("toolbar")
        toolbar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        bar = QHBoxLayout(toolbar)
        bar.setContentsMargins(12, 7, 12, 7)
        bar.setSpacing(12)
        bar.addWidget(self.listen)
        divider = QWidget()
        divider.setObjectName("rule")
        divider.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        divider.setFixedSize(1, round(40 * self._scale))
        bar.addWidget(divider)
        bar.addWidget(self._heard_box, 1)
        bar.addWidget(self.check)
        files = (self.new_button, self.open_button, self.templates_button, self.export_button)
        for group in ((self.undo, self.redo, self.find_button), files):
            buttons = QHBoxLayout()
            buttons.setSpacing(3)
            for button in group:
                buttons.addWidget(button)
            bar.addLayout(buttons)
        bar.addLayout(layouts)
        last = QHBoxLayout()
        last.setSpacing(3)
        for button in (self.glossary_button, self.settings_button, more):
            last.addWidget(button)
        bar.addLayout(last)
        for button in (self.listen, self.check, *self.guesses, *self.layouts.values()):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # A click leaves the keyboard in the table.

        self.grid = Grid()
        self.grid.verticalHeader().setDefaultSectionSize(round(33 * self._scale))
        self.grid.problem.connect(self.show_problem)
        self.grid.editing.connect(self._editing)
        self.grid.approved.connect(self._approved)
        self.grid.columns_changed.connect(self._columns_changed)
        self.grid.counter_edited.connect(self._explain_counter)
        header = self.grid.horizontalHeader()
        header.sectionResized.connect(self._resized)
        header.sectionDoubleClicked.connect(self._header_double_clicked)
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._header_menu)
        self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self._row_menu)
        self.finder = FindBar(self.grid, self._attempt)
        self.finder.replaced.connect(self._approved)
        self.glossary = GlossaryPanel(self._storage)
        self.glossary.setFixedWidth(round(310 * self._scale))
        self.glossary.problem.connect(self.show_problem)
        self.glossary.changed.connect(self._vocabularies.clear)
        self.glossary.edit_column.connect(self._edit_column)
        self.glossary.hide()
        self._connect_levels()
        self.grid.setMinimumSize(460, 170)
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
        self.records, self.status = QLabel(), QLabel()
        self.records.setToolTip(tr("Rows that have at least one value. The others are still empty."))
        foot = QHBoxLayout(footer)
        foot.setContentsMargins(14, 4, 14, 4)
        foot.setSpacing(6)
        foot.addWidget(self.records)
        foot.addSpacing(18)
        self.more_rows = self._count(foot, tr("How many rows to add"), 1000, tr("+ Row"), self._add_rows)
        foot.addSpacing(12)
        self.more_columns = self._count(foot, tr("How many columns to add"), 50, tr("+ Column"), self._add_columns)
        foot.addStretch()
        foot.addWidget(self.status)

        everything = QWidget()
        layout = QVBoxLayout(everything)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(toolbar)
        layout.addWidget(self.finder)
        layout.addLayout(middle, 1)
        layout.addWidget(footer)
        self.setCentralWidget(everything)
        everything.show()  # At once, also when it replaces another one.

        for keys, action in (
            ("F1", self.toggle_listening),
            ("F8", self._check),
            ("Ctrl+N", lambda: self._new_table()),
            ("Ctrl+E", self._export),
            ("Ctrl+F", self.finder.open_bar),
            *(() if MAC else (("Ctrl+,", self._settings), ("Ctrl+H", self.finder.open_bar))),  # Cmd+H hides an app.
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
        if MAC:  # The usual place in the menu of the app. Its item takes Cmd+Comma even while nothing uses it.
            bar = self.menuBar()
            bar.clear()
            settings = bar.addMenu("VoIx").addAction(tr("Settings"), "Ctrl+,", self._settings)
            settings.setMenuRole(QAction.MenuRole.PreferencesRole)

    def _tool(self, symbol: str, name: str, keys: str, action: Callable[[], None] | None) -> QPushButton:
        button = QPushButton()
        button.setObjectName("tool")
        button.setProperty("symbol", symbol)
        button.setIconSize(QSize(18, 18))
        button.setToolTip(f"{name} ({shown(keys)})" if keys else name)
        button.setAccessibleName(name)
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)  # A click leaves the keyboard in the table.
        if action:
            button.clicked.connect(lambda: action())
        return button

    def _count(self, bar: QHBoxLayout, name: str, most: int, label: str, add: Callable[[int], None]) -> QLineEdit:
        """A number, one if left empty, and the button that adds as many."""
        number = QLineEdit()
        number.setPlaceholderText("1")
        number.setValidator(QIntValidator(1, most, number))
        number.setFixedWidth(round(48 * self._scale))
        number.setAlignment(Qt.AlignmentFlag.AlignRight)
        number.setToolTip(name)
        number.setAccessibleName(name)

        def run() -> None:
            count = min(most, max(1, int(number.text() or 1)))
            number.clear()
            self.grid.finish_editing()
            self._attempt(lambda: add(count))
            self.grid.setFocus()

        button = QPushButton(label)
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        button.clicked.connect(lambda: run())
        number.returnPressed.connect(run)
        bar.addWidget(number)
        bar.addWidget(button)
        return number

    def _shortcut(self, keys: str | QKeySequence, action: Callable[[], None]) -> None:
        shortcut = QAction(self)
        shortcut.setShortcut(keys)
        shortcut.setAutoRepeat(False)
        shortcut.triggered.connect(lambda: action())
        self.addAction(shortcut)

    def _menu(self, button: QWidget) -> QMenu:
        menu = QMenu(button)
        menu.addAction(tr("Rename table…"), self._rename)
        menu.addAction(tr("Save columns as template…"), self._save_template)
        menu.addSeparator()
        menu.addAction(tr("Import from Excel or CSV…"), self._import)
        return menu

    # Showing

    def show_problem(self, message: str) -> None:
        self._message = message
        self.refresh()

    def refresh(self) -> None:
        """Bring everything in line with the table and the dictation."""
        dictation, table = self.dictation, self.dictation.table
        dictation.keep_position()
        self.glossary.show_column(dictation.current[1])
        listening, checking = dictation.listening, dictation.checking is not None
        if self._loading:
            text = tr("Loading speech…")
        elif listening:
            text = tr("Hearing you") if dictation.hearing else tr("Listening")
        elif checking:
            text = tr("Checking")
        else:
            text = tr("Start listening")
        self.listen.show_state(text, shown("F1"), listening, listening and dictation.hearing)
        self.listen.setEnabled(not self._loading)
        name = dictation.microphone_name or (tr("macOS default") if MAC else tr("Windows default"))
        tip = tr("Pause") if listening else tr("Go on") if checking else tr("Start listening")
        self.listen.setToolTip(f"{tip} ({shown('F1')})\n{tr('Microphone')}: {name}")
        if not self.listen.hearing:
            self.grid.show_wave([])

        key, last = dictation.fixing, dictation.last
        cell = table.cell(key) if key else None
        note, choices, warning = tr("Last heard"), (), False
        if last and last.problem:
            note = f"{self._place(last.key)}: {last.problem}"
            choices, warning = (last.text,) if last.text else (), True
        elif key and cell:
            note = tr("Last heard: %s") % self._place(key)
            choices, warning = cell.alternatives or (cell.text,), cell.marked
            if cell.marked:
                note += tr(" · not sure, pick with Alt+number")
        self.heard.setText(note)
        self._mark(self.heard, "warning", warning)
        measure = self.guesses[0].fontMetrics().horizontalAdvance
        widths = [min(300, measure(f"{number + 1}  {text}")) for number, text in enumerate(choices)]
        # Names matter more than a wide wave.
        both = self._heard_box.width() + self.listen.width()
        fits = sum(widths) + 30 * len(choices) <= both - self.listen.widest
        self.listen.setFixedWidth(self.listen.widest if fits else self.listen.narrowest)
        space = both - self.listen.width() - 30 * len(choices)
        room = 300 if sum(widths) <= space else max(60, space // len(choices))
        for number, button in enumerate(self.guesses):
            button.setVisible(number < len(choices))
            if number < len(choices):
                text = choices[number]
                numbered = f"{number + 1}  {text}" if len(choices) > 1 else text
                button.setText(button.fontMetrics().elidedText(numbered, Qt.TextElideMode.ElideMiddle, room))
                button.setToolTip(f"{text} ({shown(f'Alt+{number + 1}')})")
                button.setEnabled(not (last and last.problem))
                button.setChecked(bool(cell and not cell.marked and text == cell.text and len(choices) > 1))
                self._mark(button, "warning", bool(cell and cell.marked and number == 0))

        marked = len(table.marked())
        self.check.show_count(marked, checking)
        self.undo.setEnabled(table.can_undo)
        self.redo.setEnabled(table.can_redo)
        self.records.setText(tr("Filled rows: %d of %d") % (table.used_rows(), len(table.rows)))
        problem = dictation.problem or self._message
        self.status.setText(problem or tr("Saved on this computer"))
        self._mark(self.status, "warning", bool(problem))
        self.setWindowTitle(f"{table.name} – GeneoGraph VoIx")
        self.grid.follow()
        self.finder.refresh()

    def _mark(self, widget: QWidget, name: str, value: bool) -> None:
        text = "true" if value else "false"
        if widget.property(name) != text:
            widget.setProperty(name, text)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def _place(self, key: Key) -> str:
        table = self.dictation.table
        if not table.has_column(key[1]):
            return tr("Removed column")
        row = table.row_index(key[0])
        label = table.column(key[1]).label
        return label if row is None else tr("%s, row %d") % (label, row + 1)

    def _apply_theme(self, *_: Any) -> None:
        chosen = self._storage.setting("theme") or "system"
        dark = (
            QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
            if chosen == "system"
            else chosen == "dark"
        )
        self.grid.colors = DARK if dark else LIGHT
        QApplication.setPalette(qt_palette(self.grid.colors))
        self.setStyleSheet(style(self.grid.colors, self._scale))
        self.listen.colors = self.grid.colors
        self.listen.update()
        self.check.colors = self.grid.colors
        self.check.update()
        self.glossary.colors = self.grid.colors
        draw_icons(self, self.grid.colors)

    def _load_qt_texts(self) -> None:
        QCoreApplication.removeTranslator(self._qt_texts)
        folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if self._qt_texts.load(f"qtbase_{language.current()}", folder):
            QCoreApplication.installTranslator(self._qt_texts)

    def _rebuild(self) -> None:
        """Show everything in another language or text size. Speech, tables and the scan stay loaded."""
        self.grid.finish_editing()
        self._save_layout()
        glossary, table_left = not self.glossary.isHidden(), self.grid.horizontalScrollBar().value()
        self.setUpdatesEnabled(False)  # The old picture stays until the new one is complete.
        try:
            self._load_qt_texts()
            for action in self.actions():
                self.removeAction(action)
                action.deleteLater()
            old = self.takeCentralWidget()
            self._build()
            if old:
                old.deleteLater()
            self.viewer.show_texts()
            self._apply_theme()
            self._show_table()
            layout, self._layout = self._layout, TABLE
            self._show_layout(layout)
            self.glossary.setVisible(glossary)
            self._show_labels()
            self.grid.horizontalScrollBar().setValue(table_left)
        finally:
            self.setUpdatesEnabled(True)
        QTimer.singleShot(0, self, self.refresh)  # The guesses are cut to the new width.

    # Settings

    def _settings(self) -> None:
        names, problem = list[str](), ""
        try:
            names = microphones(look_again=not self.dictation.listening)
        except Exception as error:
            problem = str(error)
        values = {name: self._storage.setting(name) or usual for name, usual in DEFAULTS.items()}
        values["language"] = language.current()
        values["models"] = str(self._models_folder() or "")
        dialog = SettingsDialog(
            self,
            values,
            names,
            problem,
            self.apply_settings,
            lambda: updates.check(self._post, show),
            lambda: (self.grid.colors, self._scale),
        )

        def show(found: str | Exception) -> None:
            if isinstance(found, str) and not updates.is_newer(found, updates.current_version()):
                dialog.show_updates("✓ " + tr("You have the latest version"), good=True)
            elif isinstance(found, str):
                dialog.show_updates(tr("VoIx %s is available") % found, good=True)
                self._show_update(found)
            else:
                dialog.show_updates(tr("Updates could not be checked: %s") % found, problem=True)

        self._settings_open = dialog
        dialog.exec()
        self._settings_open = None

    def apply_settings(self, changes: dict[str, str]) -> str:
        """Returns why they cannot be used, or nothing."""
        folder = Path(changes["models"]) if "models" in changes else self._models_folder()
        if changes.get("device") == "gpu" and folder and not (folder / GPU_FILE).is_file():
            return tr("The model for graphics cards is missing: %s") % (folder / GPU_FILE)
        if "models" in changes and folder and (missing := missing_files(folder)):
            return tr("Speech models not found: %s is missing.") % (folder / missing[0])
        for name, value in changes.items():
            if name != "models" and not self._attempt(lambda n=name, v=value: self._storage.set_setting(n, v)):
                return self._message
        if "microphone" in changes:
            self._use_microphone(changes["microphone"])
        if changes.keys() & {"hints", "digits", "marks"}:
            self._vocabularies.clear()  # Used from the next phrase on.
        if changes.keys() & {"language", "size"}:
            language.use(changes.get("language", language.current()))
            self._scale = SIZES.get(self._storage.setting("size") or "", 1.0)
            self._rebuild()
        elif "theme" in changes:
            self._apply_theme()
        if changes.keys() & {"models", "device"} and folder and self._engine:
            self.load_models(folder)  # Remembers the folder once it works.
        return ""

    def _show_update(self, found: str | Exception) -> None:
        if (
            isinstance(found, str)
            and updates.is_newer(found, updates.current_version())
            and confirm(
                self,
                tr("VoIx %s is available. Open its download page?") % found,
                tr("Nothing is downloaded or installed by itself."),
                tr("Open the page"),
            )
        ):
            QDesktopServices.openUrl(QUrl(updates.PAGE))

    # Tables

    def _open_last(self) -> None:
        tables = [table.id for table in self._storage.tables() if not table.deleted]
        last = self._storage.setting("table")
        if last not in tables:
            last = tables[0] if tables else self._storage.create_table(tr("Table 1"), default_columns())
        self.open_table(last)

    def open_table(self, id: str) -> None:
        if hasattr(self, "dictation"):
            self.grid.finish_editing()
            self._finish_dictation()
        table = self._opened.get(id) or self._storage.open_table(id)
        table.name = next(info.name for info in self._storage.tables() if info.id == id)
        self._opened[id] = table
        microphone = (
            self.dictation.microphone_name if hasattr(self, "dictation") else self._storage.setting("microphone")
        )
        self._vocabularies.clear()
        self.dictation = Dictation(table, self.vocabulary, self.microphone, self._recognizer)
        self.dictation.microphone_name = microphone or None
        self.dictation.updated = self.refresh
        self._learning = Learning(self._storage, table, self.vocabulary)
        self._storage.set_setting("table", id)
        self._message = ""
        self._show_table()

    def _show_table(self) -> None:
        self.grid.show_table(self.dictation)
        self.grid.grid_model.dataChanged.connect(self._table_changed)
        self.glossary.show_table(self.dictation.table)
        self.finder.show_columns()
        self.refresh()
        self.grid.setFocus()

    def _table_changed(self) -> None:
        self._message = ""
        self._attempt(lambda: self._learned(self._learning.forget_corrected()))
        self.refresh()

    def _approved(self, key: Key) -> None:
        if (self._storage.setting("learn") or DEFAULTS["learn"]) == "yes":
            self._attempt(lambda: self._learned(self._learning.approve(key)))

    def _learned(self, changed: bool) -> None:
        if changed:
            self._vocabularies.clear()
            self.glossary.refresh()

    def vocabulary(self, column: str) -> Vocabulary:
        if column not in self._vocabularies:
            table, words = self.dictation.table, list[str]()
            digits, marks = ((self._storage.setting(name) or DEFAULTS[name]) == "yes" for name in ("digits", "marks"))
            if table.has_column(column):  # It may have been removed while its phrase waited.
                words.extend(numbers.usual_words(table.column(column).kind))
                if marks and table.column(column).kind == "text":
                    words.extend(mark_words())
                if not table.column(column).counter:
                    used = self._storage.column_glossaries(column)
                    words.extend(word for list in self._storage.glossaries() if list.id in used for word in list.terms)
            self._vocabularies[column] = Vocabulary(
                words,
                STRONG_HINTS if self._storage.setting("hints") == "strong" else HINT_STRENGTH,
                digits,
                marks,
            )
        return self._vocabularies[column]

    def _attempt(self, action: Callable[[], object]) -> bool:
        try:
            action()
        except Exception as error:
            self.show_problem(str(error))
            return False
        return True

    def _new_table(self, template: str = "") -> None:
        self.grid.finish_editing()
        if id := self._create_table(self, self._folder(), template):
            self._attempt(lambda: self.open_table(id))

    def _create_table(self, parent: QWidget, folder: str | None, template: str = "") -> str:
        """Ask for the name and the template. Returns the ID of the new table, or nothing."""
        used = template or self._storage.setting("template") or tr("Births")
        dialog = NewTableDialog(parent, self._storage, used, folder, self._edit_templates)
        if not dialog.exec():
            return ""
        name, chosen = dialog.name.text().strip(), dialog.chosen()
        created: list[str] = []

        def create() -> None:
            place = dialog.folder.currentData()
            id = self._storage.create_table(name, fresh(chosen.columns), folder=place, lists=chosen.lists)
            if not any(chosen.lists):
                self._storage.copy_glossary_choices(self.dictation.table.id, id)
            self._storage.set_setting("template", chosen.name)
            created.append(id)

        self._attempt(create)
        return created[0] if created else ""

    def _edit_templates(self, parent: QWidget, select: str) -> str:
        """Returns the name of the template that the user wants to use, or nothing."""
        dialog = TemplatesDialog(parent, self._storage, self.grid.colors, self.dictation.table, select)
        dialog.exec()
        return dialog.chosen

    def _manage_templates(self) -> None:
        self.grid.finish_editing()
        if name := self._edit_templates(self, self._storage.setting("template") or ""):
            self._new_table(name)

    def _folder(self) -> str | None:
        """New tables go where the open one is."""
        return next((info.folder for info in self._storage.tables() if info.id == self.dictation.table.id), None)

    def _open_table(self) -> None:
        self.grid.finish_editing()
        dialog = TablesDialog(self, self._storage, self.dictation.table.id, self.grid.colors, self._create_table)
        dialog.exec()

        def go_on() -> None:
            kept = [table for table in self._storage.tables() if not table.deleted]
            table = self.dictation.table
            if dialog.chosen and dialog.chosen != table.id:
                self.open_table(dialog.chosen)
            elif same := next((info for info in kept if info.id == table.id), None):
                table.name = same.name
            else:  # The open table went to the trash.
                self.open_table(kept[0].id if kept else self._storage.create_table(tr("Table 1"), default_columns()))
            self.refresh()

        self._attempt(go_on)

    def _save_template(self) -> None:
        table = self.dictation.table
        name = ask_name(self, tr("Save columns as template"), self._storage.setting("template") or table.name)
        if not name:
            return
        same = any(template.name.casefold() == name.casefold() for template in self._storage.templates())
        details = tr("Tables made from it stay as they are.")
        if same and not confirm(self, tr('Replace the template "%s"?') % name, details, tr("Replace")):
            return
        if self._attempt(lambda: self._storage.save_template(name, table.columns)):
            self._attempt(lambda: self._storage.set_setting("template", name))
            self.status.setText(tr('Template "%s" saved') % name)

    def _import(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, tr("Import from Excel or CSV"), "", tr("Tables (*.xlsx *.xlsm *.csv *.tsv *.txt)")
        )
        if name:
            self._attempt(lambda: self.import_file(Path(name)))

    def import_file(self, path: Path) -> None:
        saved = (column for template in self._storage.templates() for column in template.columns)
        known = [*self.dictation.table.columns, *saved, *(c for ready in ready_made() for c in ready.columns)]
        dialog = ImportDialog(self, path, read(path), known)
        if dialog.exec():
            found = dialog.result_table
            title = dialog.name.text().strip() or path.stem
            id = self._storage.create_table(title, found.columns, folder=self._folder(), records=found.records)
            self._storage.copy_glossary_choices(self.dictation.table.id, id)
            self.open_table(id)

    def _rename(self) -> None:
        table = self.dictation.table
        name, accepted = QInputDialog.getText(self, tr("Rename table"), tr("Name"), text=table.name)
        if accepted and name.strip() and self._attempt(lambda: self._storage.rename_table(table.id, name.strip())):
            table.name = name.strip()
            self.refresh()

    def _export(self) -> None:
        self.grid.finish_editing()
        table = self.dictation.table
        safe = "".join("_" if letter in '<>:"/\\|?*' else letter for letter in table.name)
        name, _ = QFileDialog.getSaveFileName(
            self, tr("Export to Excel or CSV"), f"{safe}.xlsx", "Excel (*.xlsx);;CSV (*.csv)"
        )
        if not name:
            return
        if Path(name).suffix.casefold() != ".csv":
            if self._attempt(lambda: write_excel(table, Path(name))):
                self.status.setText(tr("Exported to %s") % name)
            return
        protect = False
        if count := formula_like_cells(table):
            question = QMessageBox(self)
            question.setText(tr("%d cells begin like a spreadsheet formula, for example with = or -.") % count)
            question.setInformativeText(
                tr("Excel may calculate them. Protected cells get an apostrophe in front; exact text stays as it is.")
            )
            protected = question.addButton(tr("Protect them"), QMessageBox.ButtonRole.AcceptRole)
            exact = question.addButton(tr("Exact text"), QMessageBox.ButtonRole.AcceptRole)
            question.addButton(QMessageBox.StandardButton.Cancel)
            question.exec()
            if question.clickedButton() not in (protected, exact):
                return
            protect = question.clickedButton() is protected
        if self._attempt(lambda: write_csv(table, Path(name), protect)):
            self.status.setText(tr("Exported to %s") % name)

    def _resized(self, index: int, _: int, width: int) -> None:
        table = self.dictation.table
        id = table.columns[index].id
        table.set_width(id, width)
        self._attempt(lambda: self._storage.set_width(id, width))

    def _columns_changed(self) -> None:
        self._vocabularies.clear()
        self.glossary.show_table(self.dictation.table)
        self.finder.show_columns()

    def _header_double_clicked(self, index: int) -> None:
        self._edit_column(self.dictation.table.columns[index])

    def _header_menu(self, position: QPoint) -> None:
        self.grid.finish_editing()
        header = self.grid.horizontalHeader()
        index = header.logicalIndexAt(position)
        if index >= 0:
            menu = QMenu(self)
            self._fill_column_menu(menu, self.dictation.table.columns[index])
            menu.exec(header.mapToGlobal(position))

    def _fill_column_menu(self, menu: QMenu, column: Column) -> None:
        table = self.dictation.table
        index = table.columns.index(column)
        menu.addAction(tr("Change column…"), lambda: self._edit_column(column))
        if not column.counter:
            changed = replace(column, append=not column.append)
            joining = menu.addAction(
                tr("Add phrases instead of replacing"), lambda: self._attempt(lambda: table.change_column(changed))
            )
            joining.setCheckable(True)
            joining.setChecked(column.append)
        if not column.counter:
            other = replace(column, wrap=not column.wrap)
            wrapping = menu.addAction(tr("Wrap long text"), lambda: self._attempt(lambda: table.change_column(other)))
            wrapping.setCheckable(True)
            wrapping.setChecked(column.wrap)
        menu.addAction(tr("Add column to the left…"), lambda: self._add_column(index))
        menu.addAction(tr("Add column to the right…"), lambda: self._add_column(index + 1))
        left = menu.addAction(tr("Move left"), lambda: self._attempt(lambda: table.move_column(column.id, index - 1)))
        left.setEnabled(index > 0)
        right = menu.addAction(tr("Move right"), lambda: self._attempt(lambda: table.move_column(column.id, index + 1)))
        right.setEnabled(index < len(table.columns) - 1)
        menu.addSeparator()
        menu.addAction(tr("Sort rows ascending"), lambda: self._attempt(lambda: table.sort(column.id)))
        menu.addAction(tr("Sort rows descending"), lambda: self._attempt(lambda: table.sort(column.id, True)))
        menu.addSeparator()
        menu.addAction(tr("Usual width"), lambda: self.grid.setColumnWidth(index, Column("", "").width))
        menu.addAction(tr("Remove column"), lambda: self._remove_column(column))

    def _add_rows(self, count: int) -> None:
        self.dictation.table.insert_rows(len(self.dictation.table.rows), count)
        self.grid.scrollToBottom()

    def _add_columns(self, count: int) -> None:
        """One is described in a dialog. Several get numbered names, to be changed later."""
        table = self.dictation.table
        if count == 1:
            self._add_column(len(table.columns))
            return
        taken = {column.label for column in table.columns}
        numbered = (tr("Column %d") % number for number in itertools.count(len(table.columns) + 1))
        names = itertools.islice((name for name in numbered if name not in taken), count)
        table.insert_columns(len(table.columns), *(Column(new_id(), name) for name in names))
        self.grid.horizontalScrollBar().setValue(self.grid.horizontalScrollBar().maximum())

    def _add_column(self, index: int) -> None:
        self.grid.finish_editing()

        def save(column: Column) -> None:
            self.dictation.table.insert_columns(index, column)

        ColumnDialog(self, tr("New column"), Column(new_id(), ""), save).exec()

    def _edit_column(self, column: Column) -> None:
        ColumnDialog(self, tr("Change column"), column, self.dictation.table.change_column).exec()

    def _explain_counter(self, column: Column) -> None:
        text = tr('"%s" counts by itself.') % column.label
        details = tr("To type or dictate here, choose another type, such as Number. The numbers so far stay.")
        if confirm(self, text, details, tr("Change column…")):
            self._edit_column(column)

    def _remove_column(self, column: Column) -> None:
        table = self.dictation.table
        if count := table.filled(column.id):
            text = tr('"%s" has values in %d rows.') % (column.label, count)
            details = tr("They are removed with it. Ctrl+Z brings them back until you close VoIx.")
            if not confirm(self, text, details, tr("Remove column")):
                return
        self._attempt(lambda: table.remove_column(column.id, self._storage.column_glossaries(column.id)))

    def _row_menu(self, position: QPoint) -> None:
        self.grid.finish_editing()
        table, rows = self.dictation.table, self.grid.selected_rows()
        if not rows:
            return
        indexes = sorted(index for row in rows if (index := table.row_index(row)) is not None)
        menu = QMenu(self)
        menu.addAction(tr("Insert row above"), lambda: self._attempt(lambda: table.insert_rows(indexes[0])))
        menu.addAction(tr("Insert row below"), lambda: self._attempt(lambda: table.insert_rows(indexes[-1] + 1)))
        menu.addAction(tr("Delete %d rows") % len(rows), lambda: self._attempt(lambda: table.remove_rows(rows)))
        menu.addSeparator()
        column = table.column(self.dictation.current[1])
        self._fill_column_menu(menu.addMenu(tr("Column: %s") % column.label.replace("&", "&&")), column)
        menu.exec(self.grid.viewport().mapToGlobal(position))

    # Editing

    def _editing(self, key: Key | None) -> None:
        self.dictation.editing = key

    def _undo(self) -> None:
        self._move(self.dictation.table.undo)

    def _redo(self) -> None:
        self._move(self.dictation.table.redo)

    def _move(self, move: Callable[[], Any]) -> None:
        self.grid.finish_editing()

        def action() -> None:
            change = move()
            if change and change.focus and self.dictation.table.row_index(change.focus[0]) is not None:
                self.dictation.select(change.focus)

        self._attempt(action)
        self.refresh()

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
        elif not self.finder.isHidden():
            self.finder.close_bar()

    def _switch_focus(self) -> None:
        places: list[QWidget] = [self.grid, self.listen]
        if not self.viewer.isHidden():
            places.append(self.viewer.view if self.viewer.view.isVisible() else self.viewer.open_folder)
        now = next((index for index, place in enumerate(places) if place.hasFocus()), -1)
        places[(now + 1) % len(places)].setFocus()

    def _toggle_glossary(self) -> None:
        self.glossary.setVisible(self.glossary.isHidden())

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
            self.ask_microphone(self, self._start_if_allowed)

    def _start_if_allowed(self, allowed: bool) -> None:
        if allowed:
            if not self.dictation.listening and not self.dictation.checking:  # The user may have taken a while.
                self.dictation.start()
        elif confirm(
            self,
            tr("macOS does not let VoIx use the microphone."),
            tr("Turn on GeneoGraph VoIx in System Settings under Privacy & Security, Microphone. Then start it again."),
            tr("Open System Settings"),
        ):
            QDesktopServices.openUrl(QUrl(SETTINGS))

    def _models_folder(self) -> Path | None:
        """The folder the user chose, or the models that came with the installed app."""
        chosen = self._storage.setting("models")
        folders = [*([Path(chosen)] if chosen else []), installed() / "models"]
        return next((folder for folder in folders if not missing_files(folder)), Path(chosen) if chosen else None)

    def choose_models(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("Choose the folder that contains gigaam-v4 and silero-vad"))
        if folder:
            self.load_models(Path(folder))

    def load_models(self, folder: Path) -> None:
        missing = missing_files(folder)
        if missing:
            self.show_problem(tr("Speech models not found: %s is missing.") % (folder / missing[0]))
            return
        assert self._engine
        if self.dictation.listening:
            self.dictation.pause()
        self._loading = True
        self._tell_settings(tr("Loading speech…"), problem=False)
        self.refresh()

        def loaded(error: Exception | None) -> None:
            self._loading = False
            if error is None and self._attempt(lambda: self._ready(folder)):
                self._message = ""
            elif error:
                self._message = tr("The speech models could not be loaded: %s") % error
            self._tell_settings(self._message)
            self.refresh()

        self._engine.gpu_failed = self._gpu_failed
        self._engine.load(folder, not MAC and self._storage.setting("device") == "gpu", loaded)

    def _gpu_failed(self, reason: str) -> None:
        self.show_problem(tr("The graphics card failed, so the processor is used until the next start: %s") % reason)
        self._tell_settings(self._message)

    def _tell_settings(self, news: str, problem: bool = True) -> None:
        if self._settings_open:
            self._settings_open.report("device", news, problem)

    def _ready(self, folder: Path) -> None:
        self.set_microphone(Listener(Detector(folder), PostedEvents(self._post, self)))
        # The models of the app itself are found anyway, also after the app was moved.
        self._storage.set_setting("models", "" if folder == installed() / "models" else str(folder))

    def set_microphone(self, microphone: Microphone) -> None:
        self.microphone = microphone
        self._connect_levels()
        self.dictation.use_microphone(microphone)

    def _connect_levels(self) -> None:
        self.listen.levels = self.microphone.levels if isinstance(self.microphone, Listener) else deque[float]()

    def _show_wave(self) -> None:
        if self.listen.hearing:
            self.grid.show_wave(list(self.listen.wave))

    def _use_microphone(self, name: str) -> None:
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

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if not self._drawn:
            self._drawn = True
            QTimer.singleShot(0, self, self._after_drawing)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._drawn:
            QTimer.singleShot(1000, self, self._after_drawing)  # Never stay invisible, whatever Windows does.

    def _after_drawing(self) -> None:
        if self.windowOpacity() == 1:
            return
        self.setWindowOpacity(1)
        # Creating the speech engine blocks Python for a second, so the window must be complete before.
        QTimer.singleShot(100, self, self._load_speech)

    def _load_speech(self) -> None:
        if self._engine and (folder := self._models_folder()):
            self.load_models(folder)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._show_labels()
        QTimer.singleShot(0, self, self.refresh)  # The guesses are cut to the new width.

    def _show_labels(self) -> None:
        wide = self.width() >= 1700 * self._scale
        for button, label in self._labels.items():
            button.setText(f" {label}" if wide else "")
        self.check.short = self.width() < 1300 * self._scale

    def closeEvent(self, event: QCloseEvent) -> None:
        self.grid.finish_editing()
        self._finish_dictation()
        self._save_scan()
        self._save_layout()
        place = bytes(self.saveGeometry().toBase64().data()).decode()
        self._attempt(lambda: self._storage.set_setting("window", place))
        self.viewer.reader.close()
        if self._engine:
            self._engine.close()
        event.accept()
