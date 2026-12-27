from collections import deque
from collections.abc import Callable, Generator
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import numpy as np
import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
)
from pytestqt.qtbot import QtBot

from voix import __main__
from voix.dictation import Answer
from voix.recognition import HINT_STRENGTH, STRONG_HINTS, Result, Samples, Vocabulary
from voix.storage import Storage
from voix.system import MAC, keys
from voix.tables import Cell, Column, Key, default_columns
from voix.ui.columns import ColumnDialog
from voix.ui.dialogs import ImportDialog, NewTableDialog, TablesDialog
from voix.ui.grid import Grid
from voix.ui.parts import Switch
from voix.ui.settings import DEFAULTS, SettingsDialog
from voix.ui.templates import TemplatesDialog
from voix.ui.window import Window

Keys = Qt.Key


class FakeMicrophone:
    def start(self, session: int, microphone: str | None) -> None: ...
    def stop(self) -> None: ...
    def change_session(self, session: int) -> None: ...


class FakeRecognizer:
    def __init__(self) -> None:
        self.jobs: deque[tuple[Vocabulary, Answer]] = deque()

    def recognize(self, samples: Samples, vocabulary: Vocabulary, answer: Answer) -> None:
        self.jobs.append((vocabulary, answer))


def allow(context: Any, answer: Callable[[bool], None]) -> None:
    answer(True)


def always(result: Any) -> Callable[..., Any]:
    def answer(*_: Any) -> Any:
        return result

    return answer


class App:
    def __init__(self, folder: Path) -> None:
        self.storage = Storage(folder / "voix.db")
        self.recognizer = FakeRecognizer()
        self.window = Window(self.storage, self.recognizer)
        self.window.set_microphone(FakeMicrophone())
        self.window.ask_microphone = allow
        self.window.show()

    @property
    def table(self) -> Any:
        return self.window.dictation.table

    def cell(self, row: int, label: str) -> Key:
        return self.table.rows[row].id, next(c.id for c in self.table.columns if c.label == label)

    def go(self, row: int, label: str) -> None:
        self.window.grid.setCurrentIndex(self.window.grid.grid_model.place(self.cell(row, label)))

    def press(self, key: Keys, modifier: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier, text: str = "") -> None:
        target = QApplication.focusWidget() or self.window.grid
        if text:
            QApplication.sendEvent(target, QKeyEvent(QEvent.Type.KeyPress, key, modifier, text))
        else:
            QTest.keyClick(target, key, modifier)

    def say(self, *guesses: str, lead: float = 9.0) -> None:
        dictation = self.window.dictation
        session = dictation._session  # pyright: ignore[reportPrivateUsage]
        dictation.speech_started(session, False)
        dictation.speech_ended(session, np.zeros(1, np.float32))
        self.recognizer.jobs.popleft()[1](Result(guesses, tuple(lead * i for i in range(len(guesses)))))

    def choices(self) -> list[str]:
        """Full names, because the test font is wide and the buttons may cut them."""
        return [button.toolTip().split(keys(" (Alt+"))[0] for button in self.window.guesses if not button.isHidden()]

    def close(self) -> None:
        self.window.close()
        self.storage.close()


@pytest.fixture
def app(qtbot: QtBot, tmp_path: Path) -> Generator[App]:
    app = App(tmp_path)
    app.window.activateWindow()
    app.window.grid.setFocus()
    yield app
    app.close()


def second(app: App) -> str:
    id = app.storage.create_table("Second", default_columns())
    app.storage.copy_glossary_choices(app.table.id, id)
    return id


def editor(app: App) -> QLineEdit | None:
    widget = QApplication.focusWidget()
    return widget if isinstance(widget, QLineEdit) else None


def test_typing_replaces_enter_moves_on_and_everything_is_kept(app: App, tmp_path: Path) -> None:
    app.go(0, "Имя")
    app.press(Keys.Key_A, text="А")
    line = editor(app)
    assert line and line.text() == "А"
    line.insert("нна")
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(0, "Имя")) == "Анна" and app.window.dictation.current == app.cell(0, "Фамилия")
    app.press(Keys.Key_F2)
    app.press(Keys.Key_X, text="х")
    app.press(Keys.Key_Escape)
    assert editor(app) is None and app.table.cell(app.cell(0, "Фамилия")) is None
    app.press(Keys.Key_Backtab)
    app.press(Keys.Key_Delete)
    assert app.table.text(app.cell(0, "Имя")) == ""
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert app.table.text(app.cell(0, "Имя")) == "Анна"
    app.press(Keys.Key_Y, Qt.KeyboardModifier.ControlModifier)
    assert app.table.text(app.cell(0, "Имя")) == ""
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    app.close()

    storage = Storage(tmp_path / "voix.db")
    assert storage.open_table(app.table.id).text(app.cell(0, "Имя")) == "Анна"
    storage.close()


def test_dictation_marks_and_is_fixed_by_keys(app: App) -> None:
    app.press(Keys.Key_F1)
    assert app.window.dictation.listening
    app.go(0, "Фамилия")
    app.say("бережников", "вережников", "вережников а", lead=0.5)
    app.say("авксентий")
    surname = app.cell(0, "Фамилия")
    assert app.table.cell(surname).marked and app.window.check.isEnabled()
    app.press(Keys.Key_F8)
    assert app.window.dictation.current == surname and not app.window.dictation.listening
    assert app.choices() == ["Бережников", "Вережников", "Вережников А"]
    app.press(Keys.Key_2, Qt.KeyboardModifier.AltModifier)
    assert app.table.text(surname) == "Вережников" and not app.table.cell(surname).marked
    assert app.window.dictation.listening and app.window.dictation.current == app.cell(0, "Имя матери")
    assert not app.window.check.isEnabled()


def test_enter_accepts_a_marked_value(app: App) -> None:
    app.window.dictation.start()
    app.go(0, "Имя")
    app.say("анна", "аня", lead=0.5)
    app.go(0, "Имя")
    app.press(Keys.Key_Return)
    assert not app.table.cell(app.cell(0, "Имя")).marked


def test_speech_never_writes_into_an_open_editor(app: App) -> None:
    app.window.dictation.start()
    app.go(0, "Имя")
    app.press(Keys.Key_A, text="Л")
    app.say("анна")
    line = editor(app)
    assert line and line.text() == "Л" and app.choices() == ["Анна"]
    line.insert("ука")
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(0, "Имя")) == "Лука"


def test_rows_can_be_removed_and_restored_under_the_current_cell(app: App) -> None:
    app.go(29, "Имя")
    rows = [row.id for row in app.table.rows]
    app.table.remove_rows(rows[10:])
    assert app.window.grid.grid_model.rowCount() == 10 and app.window.dictation.current[0] == rows[9]
    app.table.remove_rows(rows[:10])
    assert app.window.grid.grid_model.rowCount() == 1
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert [row.id for row in app.table.rows] == rows and app.window.grid.grid_model.rowCount() == 30


def test_glossary_words_apply_to_the_next_phrase_and_to_new_tables(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    panel: Any = app.window.glossary
    names = iter(["Фамилии", "фамилии", "Наши"])
    monkeypatch.setattr("voix.ui.glossary.ask_name", lambda *_: next(names))  # pyright: ignore
    app.go(0, "Дата")
    app.window.glossary_button.click()
    assert panel.heading.text() == "Дата" and not panel.new_list.isHidden()
    app.go(0, "Фамилия")
    assert panel.heading.text() == "Фамилия" and not panel.new_list.isHidden() and not panel.lines
    surname, first_name = (app.cell(0, label)[1] for label in ("Фамилия", "Имя"))

    panel.new_list.click()  # Helps in this column at once and opens for adding words.
    assert panel._pages.currentIndex() == 1 and "Фамилия" in panel._used.text()
    assert not app.window.vocabulary(surname).knows("зимин")
    panel.word.setText("Зимин, Вережников;\nЗорин")
    panel.word.returnPressed.emit()
    assert app.window.vocabulary(surname).knows("зимин вережников зорин")
    assert not app.window.vocabulary(first_name).knows("зимин")

    panel.word.setText("зор")
    assert [panel.words.item(i).text() for i in range(3) if not panel.words.item(i).isHidden()] == ["Зорин"]
    panel.words.item(1).setSelected(True)  # Hidden words are never removed by accident.
    panel.word.setText("зо")
    panel.word.clear()
    panel.words.clearSelection()
    assert not panel.remove.isEnabled()
    panel.words.item(2).setSelected(True)
    panel.remove.click()
    assert not app.window.vocabulary(surname).knows("зорин")

    panel.back.click()
    app.go(0, "Имя")
    assert not panel.lines["Фамилии"].switch.isChecked()
    panel.lines["Фамилии"].switch.click()
    assert app.window.vocabulary(first_name).knows("зимин")
    panel.new_list.click()  # The name is taken.
    assert len(app.storage.glossaries()) == 1 and app.window.status.text()
    panel.lines["Фамилии"].words.click()
    panel._rename_list()
    assert app.storage.glossaries()[0].name == "Наши"

    first = app.table.id
    app.window.open_table(second(app))
    assert app.table.id != first and app.window.vocabulary(app.cell(0, "Фамилия")[1]).knows("вережников")
    answer_boxes(monkeypatch, "Delete list")
    panel._remove_list()
    assert not app.storage.glossaries() and panel._pages.currentIndex() == 0
    assert not app.window.vocabulary(app.cell(0, "Фамилия")[1]).knows("вережников")


def test_glossary_strength_applies_to_the_next_phrase_and_is_kept(app: App, tmp_path: Path) -> None:
    def strength() -> float:
        app.window.dictation.start()
        app.go(0, "Имя")
        session = app.window.dictation._session  # pyright: ignore[reportPrivateUsage]
        app.window.dictation.speech_started(session, False)
        app.window.dictation.speech_ended(session, np.zeros(1, np.float32))
        vocabulary, answer = app.recognizer.jobs.popleft()
        answer(Result((), ()))
        return vocabulary.strength

    assert strength() == HINT_STRENGTH
    app.window.apply_settings({"hints": "strong"})
    assert strength() == STRONG_HINTS
    app.close()
    again = App(tmp_path)
    column = again.cell(0, "Имя")[1]
    assert again.window.vocabulary(column).strength == STRONG_HINTS
    again.close()


def test_only_approved_names_are_learned_and_mistakes_are_forgotten(app: App) -> None:
    def words(label: str) -> tuple[str, ...]:
        return next((g.terms for g in app.storage.glossaries() if g.name == f"Approved: {label}"), ())

    def type_text(row: int, label: str, text: str) -> None:
        app.go(row, label)
        app.press(Keys.Key_F2)
        line = editor(app)
        assert line
        line.selectAll()
        line.insert(text)
        app.press(Keys.Key_Return)

    app.window.apply_settings({"learn": "no"})
    type_text(0, "Имя", "Анна")
    assert not app.storage.glossaries()
    app.storage.set_setting("learn", "")  # Never chosen: on.
    app.window.dictation.start()
    app.go(0, "Имя отца")
    app.say("демьян зимин", "демян зимин", lead=0.5)
    app.say("марфа ильина")
    assert not app.storage.glossaries()  # Neither marked nor unseen values teach anything.

    app.go(0, "Имя отца")
    app.press(Keys.Key_Return)
    father = app.cell(0, "Имя отца")[1]
    assert words("Имя отца") == ("Демьян", "Зимин") and app.window.vocabulary(father).knows("демьян зимин")
    app.go(1, "Имя отца")
    app.say("демьян зимин", "демян зимин", lead=0.5)
    assert not app.table.cell(app.cell(1, "Имя отца")).marked

    app.go(0, "Имя матери")
    app.say("улита зорина", "улита зарина", lead=0.5)
    app.press(Keys.Key_2, Qt.KeyboardModifier.AltModifier)
    assert words("Имя матери") == ("Зарина", "Улита")
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert words("Имя матери") == ()

    type_text(0, "Фамилия", "Чолк")
    type_text(1, "Фамилия", "Anna 12")
    type_text(0, "Фамилия", "Чолак")
    assert words("Фамилия") == ("Чолак",)
    app.table.remove_rows([app.table.rows[0].id])
    assert words("Фамилия") == ("Чолак",)
    type_text(1, "Комментарий", "Неразборчиво")
    assert words("Комментарий") == ()


def test_a_correction_after_a_restart_forgets_the_learned_name(app: App, tmp_path: Path, qtbot: QtBot) -> None:
    def words(storage: Storage) -> tuple[str, ...]:
        return storage.glossaries()[0].terms

    def approve(key: Key, text: str) -> None:
        window: Any = app.window
        app.table.set_cell(key, Cell(text))
        window._approved(key)

    first, second, third = (app.cell(row, "Имя") for row in range(3))
    approve(first, "Анна")
    approve(second, "Анна")
    approve(third, "Пётрр")
    here = app.table.id
    other = app.storage.create_table("Другая", [Column("c", "Имя", "name")])
    app.window.open_table(other)
    approve((app.table.rows[0].id, "c"), "Пётрр")
    assert words(app.storage) == ("Анна", "Пётрр")
    app.close()

    again = App(tmp_path)
    qtbot.addWidget(again.window)
    again.window.open_table(here)
    again.table.set_cell(third, Cell("Пётр"))
    assert words(again.storage) == ("Анна", "Пётрр")  # The other table still has it.
    again.window.open_table(other)
    again.table.set_cell((again.table.rows[0].id, "c"), Cell("Пётр"))
    assert words(again.storage) == ("Анна",)
    again.window.open_table(here)
    again.table.set_cell(first, Cell("Инна"))
    assert words(again.storage) == ("Анна",)
    again.table.set_cell(second, Cell("Инна"))
    assert words(again.storage) == ()
    again.close()


def test_a_problem_is_shown_until_the_next_change(app: App) -> None:
    def fail(table: str, steps: object) -> None:
        raise OSError("disk full")

    save: Callable[..., None] = app.table._save
    app.table._save = fail
    app.go(0, "Имя")
    app.press(Keys.Key_A, text="А")
    app.press(Keys.Key_Return)
    assert "disk full" in app.window.status.text() and app.table.cell(app.cell(0, "Имя")) is None
    app.table._save = save
    app.table.set_cell(app.cell(0, "Имя"), Cell("Анна"))
    assert "disk full" not in app.window.status.text()


def test_missing_models_are_reported(app: App, tmp_path: Path) -> None:
    app.window.load_models(tmp_path)
    assert "is missing" in app.window.status.text()


def test_columns_are_changed_in_the_window(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    window = app.window

    def labels() -> list[str]:
        model = window.grid.grid_model
        shown = [model.headerData(i, Qt.Orientation.Horizontal) for i in range(model.columnCount())]
        assert shown == [column.label for column in app.table.columns]
        return shown

    def answer(label: str, kind: int = 0) -> Callable[[ColumnDialog], int]:
        def run(dialog: ColumnDialog) -> int:
            dialog.label.setText("имя")  # Taken already, so the dialog stays open and says why.
            dialog.accept()
            assert dialog.problem.text() and dialog.result() == 0
            dialog.label.setText(label)
            dialog.kind.setCurrentIndex(kind)
            dialog.accept()
            return dialog.result()

        return run

    before = labels()
    app.go(1, "Имя")
    monkeypatch.setattr(ColumnDialog, "exec", answer("Возраст", 3))
    window._add_column(6)  # pyright: ignore[reportPrivateUsage]
    assert labels()[6] == "Возраст" and app.table.columns[6].kind == "number"
    assert window.dictation.current == app.cell(1, "Имя")
    assert window.grid.currentIndex() == window.grid.grid_model.place(app.cell(1, "Имя"))

    header = window.grid.horizontalHeader()
    header.resizeSection(6, 222)
    header.moveSection(6, 0)
    QTest.qWait(20)
    assert labels()[0] == "Возраст" and header.visualIndex(3) == 3 and header.sectionSize(0) == 222

    age = app.cell(1, "Возраст")
    app.table.set_cell(age, Cell("45"))
    window.dictation.select(age)
    asked: list[str] = []

    def agree(box: QMessageBox) -> int:
        asked.append(box.text())
        box.buttons()[0].click() if box.buttons()[0].text() == "Remove column" else box.buttons()[1].click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", agree)
    window._remove_column(app.table.columns[0])  # pyright: ignore[reportPrivateUsage]
    assert labels() == before and "1 rows" in asked[0]
    assert window.grid.currentIndex().isValid() and window.dictation.current[1] != age[1]
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert labels()[0] == "Возраст" and app.table.text(age) == "45" and header.sectionSize(0) == 222


def answer_boxes(monkeypatch: pytest.MonkeyPatch, wanted: str) -> list[str]:
    """Press the button with this text in every question. Returns the questions."""
    asked: list[str] = []

    def press(box: QMessageBox) -> int:
        asked.append(box.text())
        next(button for button in box.buttons() if button.text() == wanted).click()
        return 0

    monkeypatch.setattr(QMessageBox, "exec", press)
    return asked


def test_new_table_from_own_and_ready_made_templates(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    window: Any = app.window
    app.table.remove_column(app.cell(0, "Восприемники")[1])
    app.table.set_cell(app.cell(0, "Имя"), Cell("Анна"))
    columns = [column.label for column in app.table.columns]
    monkeypatch.setattr("voix.ui.window.ask_name", lambda *_: "Мои крещения")  # pyright: ignore
    window._save_template()

    def make(name: str, template: str) -> None:
        def run(dialog: NewTableDialog) -> int:
            assert dialog.template.currentText() == "Мои крещения"  # The one used last.
            dialog.name.setText(name)
            dialog.template.setCurrentIndex(dialog.template.findText(template))
            assert dialog.name.text() == name
            return 1

        monkeypatch.setattr(NewTableDialog, "exec", run)
        window._new_table()

    make("Приход", "Мои крещения")
    assert app.table.name == "Приход" and [column.label for column in app.table.columns] == columns
    assert app.table.used_rows() == 0
    make("Браки", "Marriages")
    assert "Невеста" in [column.label for column in app.table.columns]
    app.press(Keys.Key_F1)
    app.say("двенадцатое марта тысяча восемьсот сорок седьмого года")
    app.say("иван", "и ван")
    assert app.table.text(app.cell(0, "Дата")) == "12.03.1847" and app.table.text(app.cell(0, "Жених")) == "Иван"
    app.go(0, "Дата")
    app.window.dictation.select(app.cell(0, "Возраст жениха"))
    app.say("сорок пять", "сорок шесть", lead=0.5)
    assert app.choices() == ["45", "46", "сорок пять"] and app.table.cell(app.cell(0, "Возраст жениха")).marked
    app.press(Keys.Key_3, Qt.KeyboardModifier.AltModifier)
    assert app.table.text(app.cell(0, "Возраст жениха")) == "сорок пять"


def test_tables_are_kept_in_folders(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    first = app.table.id
    app.table.set_cell(app.cell(0, "Имя"), Cell("Анна"))
    window: Any = app.window
    other = second(app)
    dialog: Any = TablesDialog(window, app.storage, first, window.grid.colors, lambda *_: "")  # pyright: ignore
    tree: QTreeWidget = dialog.tree

    def shown() -> list[str]:
        found: list[str] = []
        for i in range(tree.topLevelItemCount()):
            top = tree.topLevelItem(i)
            assert top
            if not top.isHidden():
                inside = [cast(QTreeWidgetItem, top.child(j)) for j in range(top.childCount())]
                names = [child.text(0) for child in inside if not child.isHidden()]
                found.append(top.text(0) + (f": {', '.join(names)}" if names else ""))
        return found

    names = iter(["Приход", "Крещения", "Село"])
    monkeypatch.setattr("voix.ui.dialogs.ask_name", lambda *_: next(names))  # pyright: ignore
    assert shown() == ["Second", "Table 1"]
    dialog._new_folder()
    folder = app.storage.folders()[0][0]
    dialog.fill(first)
    dialog._drop(tree.topLevelItem(0))
    assert shown() == ["Приход: Table 1", "Second"]
    dialog._rename()
    dialog.fill(folder)
    assert not dialog.open_button.isEnabled()
    dialog._rename()
    assert shown() == ["Село: Крещения", "Second"]
    dialog.search.setText("крещ")
    assert shown() == ["Село: Крещения"] and dialog.open_button.isEnabled()
    dialog.search.clear()
    dialog.fill(first)
    dialog.fill_menu(dialog.more)
    assert [action.text() for action in dialog.more.actions()] == ["Open", "Rename…", "Move to", "", "Delete"]
    dialog._drop(None)
    assert shown() == ["Село", "Second", "Крещения"]

    dialog.move_to(first, folder)
    dialog.fill(folder)
    asked = answer_boxes(monkeypatch, "Delete folder")
    dialog._delete()
    assert "Село" in asked[0] and shown() == ["Second", "Trash: Крещения"]
    dialog.fill(first)
    assert not dialog.open_button.isEnabled()
    dialog._drop(tree.topLevelItem(0))  # Out of the trash, beside a table that is in no folder.
    assert shown() == ["Second", "Крещения"]
    dialog._delete()
    dialog.fill(first)
    asked = answer_boxes(monkeypatch, "Delete for good")
    dialog._delete()
    assert "1 rows" in asked[0] and [table.name for table in app.storage.tables()] == ["Second"]

    dialog.fill(other)
    dialog.open_button.click()
    assert dialog.chosen == other

    def trash_open(dialog: TablesDialog) -> int:
        window.open_table(other)
        dialog.fill(other)
        cast(Any, dialog)._delete()
        return 0

    monkeypatch.setattr(TablesDialog, "exec", trash_open)
    window._open_table()
    assert app.table.name == "Table 1" and window.isVisible()


def test_a_new_table_goes_into_the_folder_of_the_open_one(app: App, tmp_path: Path, monkeypatch: Any) -> None:
    folder = app.storage.create_folder("Приход")
    app.storage.move_table(app.table.id, folder)
    file = tmp_path / "Ревизия.csv"
    file.write_text("Имя\nМарфа\n", "utf-8")
    monkeypatch.setattr(ImportDialog, "exec", lambda _: 1)  # pyright: ignore
    app.window.import_file(file)
    assert [table.folder for table in app.storage.tables()] == [folder, folder]


def test_import_and_sort_in_the_window(app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    window: Any = app.window
    file = tmp_path / "Ревизия.csv"
    file.write_text("№;Имя;Год\n1;Марфа;1850\n2;Анна;1795\n", "utf-8")
    monkeypatch.setattr(ImportDialog, "exec", lambda _: 1)  # pyright: ignore
    window.import_file(file)
    assert app.table.name == "Ревизия" and [c.kind for c in app.table.columns] == ["row_number", "name", "text"]
    app.go(0, "Имя")
    here = window.dictation.current
    app.table.sort(app.cell(0, "Имя")[1])
    assert [app.table.text(app.cell(row, "Имя")) for row in (0, 1)] == ["Анна", "Марфа"]
    assert window.dictation.current == here == app.cell(1, "Имя")
    assert window.grid.currentIndex().row() == 1 and window.grid.grid_model.data(window.grid.currentIndex()) == "Марфа"
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert window.grid.currentIndex().row() == 0


def typing(app: App, row: int) -> QLineEdit:
    app.go(row, "Имя")
    app.press(Keys.Key_A, text="Л")
    line = editor(app)
    assert line
    line.insert("ука")
    return line


def test_dictation_into_another_cell_keeps_the_text_being_typed(app: App) -> None:
    app.window.dictation.start()
    app.go(0, "Имя")
    dictation = app.window.dictation
    dictation.speech_started(1, False)
    line = typing(app, 3)
    dictation.speech_ended(1, np.zeros(1, np.float32))
    app.recognizer.jobs.popleft()[1](Result(("анна",), (0.0,)))
    assert app.table.text(app.cell(0, "Имя")) == "Анна" and line.text() == "Лука"
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(3, "Имя")) == "Лука"


def test_text_being_typed_is_saved_before_the_table_is_shown_anew(app: App) -> None:
    first, other = app.table.id, second(app)
    typing(app, 0)
    app.window.open_table(other)
    app.window.open_table(first)
    assert app.table.text(app.cell(0, "Имя")) == "Лука"
    typing(app, 1)
    app.window.grid.finish_editing()
    app.table.sort(app.cell(0, "Имя")[1])
    assert app.table.text(app.cell(1, "Имя")) == "Лука" and editor(app) is None


def test_undo_survives_opening_another_table_and_another_language(app: App) -> None:
    key, first = app.cell(0, "Имя"), app.table.id
    app.table.set_cell(key, Cell("Анна"))
    app.table.remove_column(key[1])
    app.window.open_table(second(app))
    app.window.apply_settings({"size": "large"})
    app.window.open_table(first)
    app.table.undo()
    assert app.table.text(key) == "Анна"
    assert app.storage.open_table(first).text(key) == "Анна"


def test_the_language_changes_in_the_same_window_without_stopping_dictation(app: App) -> None:
    window = app.window
    window.dictation.start()
    app.go(2, "Имя")
    window.glossary_button.click()
    try:
        window.apply_settings({"language": "ru"})
        assert (
            window.listen.text() == "Слушаю  " + keys("F1") and window.settings_button.accessibleName() == "Настройки"
        )
        assert window.dictation.listening and window.dictation.current == app.cell(2, "Имя")
        assert window.glossary.isVisible() and app.storage.setting("language") == "ru"
        app.say("анна")
        assert app.table.text(app.cell(2, "Имя")) == "Анна" and len(window.findChildren(Grid)) >= 1
        app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)  # Would do nothing if old shortcuts remained.
        assert app.table.text(app.cell(2, "Имя")) == ""
    finally:
        window.apply_settings({"language": "en"})
    assert window.listen.text() == "Listening  " + keys("F1")


def test_rows_and_columns_are_added_by_number(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    window, columns = app.window, len(app.table.columns)
    window.more_rows.setText("25")
    window.more_rows.returnPressed.emit()
    assert len(app.table.rows) == 55 and window.more_rows.text() == ""
    window.more_rows.returnPressed.emit()
    assert len(app.table.rows) == 56
    window.more_columns.setText("3")
    window.more_columns.returnPressed.emit()
    assert [c.label for c in app.table.columns[columns:]] == [f"Column {columns + i}" for i in (1, 2, 3)]
    window.undo.click()
    assert len(app.table.columns) == columns and window.redo.isEnabled()
    window.redo.click()
    assert len(app.table.columns) == columns + 3
    asked: list[ColumnDialog] = []

    def ask(dialog: ColumnDialog) -> None:
        asked.append(dialog)

    monkeypatch.setattr(ColumnDialog, "exec", ask)
    window.more_columns.returnPressed.emit()
    assert len(asked) == 1


def settings(app: App, microphones: list[str], problem: str = "") -> SettingsDialog:
    window: Any = app.window
    values = DEFAULTS | {"language": "en", "microphone": "Old one"}
    look = lambda: (window.grid.colors, 1.0)  # noqa: E731
    return SettingsDialog(window, values, microphones, problem, window.apply_settings, lambda: None, look)


@pytest.mark.parametrize(
    ("answer", "shown"),
    [
        ("", "✓ You have the latest version"),
        ("99.0.0", "VoIx 99.0.0 is available"),
        (OSError("no internet"), "Updates could not be checked: no internet"),
    ],
)
def test_check_now_always_shows_an_answer(
    app: App, monkeypatch: pytest.MonkeyPatch, answer: str | Exception, shown: str
) -> None:
    window: Any = app.window
    waiting: list[Callable[[Any], None]] = []

    def check(_: object, done: Callable[[Any], None]) -> None:
        waiting.append(done)

    def no_microphones(look_again: bool) -> list[str]:
        return []

    monkeypatch.setattr("voix.updates.check", check)
    monkeypatch.setattr("voix.ui.window.confirm", always(False))
    monkeypatch.setattr("voix.ui.window.microphones", no_microphones)

    def press(dialog: SettingsDialog) -> int:
        dialog.check.click()
        assert not dialog.check.isEnabled() and dialog.lines["found"].hint.text() == "Looking for updates…"
        waiting.pop()(answer)
        assert dialog.check.isEnabled() and dialog.lines["found"].hint.text() == shown
        return 0

    monkeypatch.setattr(SettingsDialog, "exec", press)
    window._settings()


def test_settings_apply_at_once_and_explain_what_cannot_be_used(
    app: App, qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("voix.ui.settings.MAC", False)
    window, dialog = app.window, settings(app, ["Desk"])
    dialog.choose("microphone", "Desk")
    assert window.dictation.microphone_name == "Desk"
    learn = dialog.controls["learn"]
    assert isinstance(learn, Switch)
    learn.click()  # On until the user turns it off.
    assert app.storage.setting("learn") == "no"

    app.storage.set_setting("models", str(tmp_path))
    dialog.choose("device", "gpu")  # Its model is not in that folder.
    device = dialog.controls["device"]
    assert isinstance(device, QComboBox) and device.currentData() == "cpu"
    assert "missing" in dialog.lines["device"].hint.text() and app.storage.setting("device") != "gpu"

    dialog.sections.setCurrentRow(0)
    try:
        dialog.choose("language", "ru")
        qtbot.waitUntil(lambda: dialog.windowTitle() == "Настройки")
        dialog.choose("theme", "dark")
        assert app.storage.setting("theme") == "dark" and window.listen.text().startswith("Слушать")
    finally:
        window.apply_settings({"language": "en"})
    broken = settings(app, [], "no driver")
    assert any("no driver" in label.text() for label in broken.findChildren(QLabel))


def test_a_mac_offers_no_graphics_card_and_reports_loading_at_the_models_folder(
    app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("voix.ui.settings.MAC", True)
    dialog = settings(app, ["Desk"])
    assert "device" not in dialog.controls
    dialog.report("device", "Loading speech…", problem=False)
    assert dialog.lines["models"].hint.text() == "Loading speech…"

    monkeypatch.setattr("voix.ui.settings.QFileDialog.getExistingDirectory", always("/models"))
    monkeypatch.setattr(dialog, "_apply", always(""))
    dialog._choose_models()  # pyright: ignore[reportPrivateUsage]
    dialog.report("device", "Loading speech…", problem=False)
    dialog.report("device", "")
    assert dialog.lines["models"].hint.text() == "/models"
    monkeypatch.setattr(dialog, "_values", {**dialog._values, "models": "/old"})  # pyright: ignore[reportPrivateUsage]
    dialog.lines["models"].usual = "/old"
    monkeypatch.setattr(dialog, "_apply", always("missing"))
    dialog._choose_models()  # pyright: ignore[reportPrivateUsage]
    assert dialog.lines["models"].hint.text() == "missing"
    dialog.report("models", "")
    assert dialog.lines["models"].hint.text() == "/old"


def test_a_graphics_card_chosen_on_another_computer_is_not_used_on_a_mac(
    app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    used: list[bool] = []

    class FakeEngine:
        def load(self, folder: Path, gpu: bool, done: Any) -> None:
            used.append(gpu)

        def close(self) -> None: ...

    window: Any = app.window
    window._engine = FakeEngine()
    monkeypatch.setattr("voix.ui.window.missing_files", always([]))
    app.storage.set_setting("device", "gpu")
    for mac in (True, False):
        monkeypatch.setattr("voix.ui.window.MAC", mac)
        window.load_models(tmp_path)
    window._engine = None
    assert used == [False, True]


def test_listening_waits_for_the_permission_of_macos(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    window, answers, told = app.window, list[Callable[[bool], None]](), list[str]()

    def explain(_: Any, text: str, *more: str) -> bool:
        told.append(text)
        return False

    monkeypatch.setattr("voix.ui.window.confirm", explain)

    def ask(context: Any, answer: Callable[[bool], None]) -> None:
        answers.append(answer)

    window.ask_microphone = ask
    app.press(Keys.Key_F1)
    app.press(Keys.Key_F1)  # Impatient.
    assert not window.dictation.listening and len(answers) == 2
    answers[0](True)
    answers[1](True)
    assert window.dictation.listening and not told
    app.press(Keys.Key_F1)
    app.press(Keys.Key_F1)
    answers[2](False)
    assert not window.dictation.listening and len(told) == 1


@pytest.mark.skipif(not MAC, reason="Only a Mac calls it delete")
def test_the_delete_key_of_a_mac_empties_cells(app: App) -> None:
    key = app.cell(0, "Имя")
    app.table.set_cell(key, Cell("Анна"))
    app.go(0, "Имя")
    app.press(Keys.Key_Backspace)
    assert app.table.cell(key) is None or not app.table.cell(key).text


def test_the_wave_shows_sound_only_while_listening(app: App) -> None:
    window: Any = app.window
    window.dictation.start()
    window.listen.levels.extend([0.0, 0.1])
    window.listen._move()
    window.listen._move()
    assert window.listen.wave[0] > 0.5 and window.listen.wave[1] == 0  # Flat again without new sound.
    assert window.grid.wave == []
    window.dictation.speech_started(window.dictation._session, False)
    window.listen._move()
    assert window.listen.hearing and len(window.grid.wave) == 3
    window.dictation.pause()
    assert not window.listen.live and not window.listen.wave and window.grid.wave == []


def test_speech_loads_only_after_the_window_is_drawn(
    tmp_path: Path, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Loading blocks Python for a while, which left the window blank white."""
    loaded: list[bool] = []

    def load(window: Window) -> None:
        loaded.append(window._drawn and window.windowOpacity() == 1)  # pyright: ignore[reportPrivateUsage]

    monkeypatch.setattr(Window, "_load_speech", load)
    app = App(tmp_path)
    assert not loaded
    qtbot.waitUntil(lambda: loaded == [True])
    app.close()


def test_damaged_records_are_replaced_only_if_the_user_wants(app: App, tmp_path: Path, monkeypatch: Any) -> None:
    name = app.cell(0, "Имя")
    app.table.set_cell(name, Cell("Анна"))
    app.close()
    path = tmp_path / "voix.db"
    path.write_bytes(b"not a database" * 1000)
    ask = cast(Any, __main__)._open
    answer_boxes(monkeypatch, "Close VoIx")
    assert ask(path) is None and path.read_bytes().startswith(b"not a database")
    asked = answer_boxes(monkeypatch, "Restore the copy")
    storage = ask(path)
    assert asked == ["The records file is damaged."]
    assert storage.open_table(storage.tables()[0].id).text(name) == "Анна"
    storage.close()


def test_a_column_can_add_phrases_from_its_menu(app: App) -> None:
    def switch(label: str) -> bool:
        menu = QMenu()
        column = app.table.column(app.cell(0, label)[1])
        app.window._fill_column_menu(menu, column)  # pyright: ignore[reportPrivateUsage]
        found = [action for action in menu.actions() if action.text() == "Add phrases instead of replacing"]
        for action in found:
            action.trigger()
        return bool(found)

    app.window.dictation.start()
    app.go(0, "Комментарий")
    app.say("крестьянин")
    app.go(0, "Комментарий")
    app.say("мещанин")
    assert app.table.text(app.cell(0, "Комментарий")) == "мещанин"
    assert switch("Комментарий") and switch("Пол") and not switch("№")
    app.go(0, "Комментарий")
    app.say("запятая сорок пять лет")
    app.say("вдовец точка")
    assert app.table.text(app.cell(0, "Комментарий")) == "мещанин, 45 лет вдовец."
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert app.table.text(app.cell(0, "Комментарий")) == "мещанин, 45 лет"

    app.window.apply_settings({"digits": "no", "marks": "no"})
    app.go(1, "Комментарий")
    app.say("запятая сорок пять")
    assert app.table.text(app.cell(1, "Комментарий")) == "запятая сорок пять"


def test_long_text_wraps_and_is_edited_in_several_lines(app: App) -> None:
    grid = app.window.grid
    note = app.cell(1, "Комментарий")
    usual = grid.rowHeight(0)
    app.table.set_cell(note, Cell("крестьянин деревни Новой " * 12))
    assert grid.rowHeight(1) == usual
    app.table.change_column(replace(app.table.column(note[1]), wrap=True))
    high = grid.rowHeight(1)
    assert high > 3 * usual and grid.rowHeight(0) == usual
    place = [column.id for column in app.table.columns].index(note[1])
    grid.setColumnWidth(place, 600)
    assert usual < grid.rowHeight(1) < high
    app.go(1, "Комментарий")
    app.press(Keys.Key_F2)
    text = QApplication.focusWidget()
    assert isinstance(text, QPlainTextEdit) and text.textCursor().hasSelection()
    text.insertPlainText("вдова")
    app.press(Keys.Key_Return)
    assert app.table.text(note) == "вдова" and grid.rowHeight(1) == usual
    app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)
    assert grid.rowHeight(1) > usual


def test_a_counter_explains_itself_and_can_be_changed(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    app.table.set_cell(app.cell(0, "Имя"), Cell("Анна"))
    app.go(0, "№")
    changed: list[str] = []

    def number(dialog: ColumnDialog) -> int:
        changed.append(dialog.label.text())
        dialog.kind.setCurrentIndex(3)
        dialog.accept()
        return 1

    monkeypatch.setattr(ColumnDialog, "exec", number)
    asked = answer_boxes(monkeypatch, "Change column…")
    app.press(Keys.Key_7, text="7")
    assert asked == ['"№" counts by itself.'] and changed == ["№"]
    assert app.table.text(app.cell(0, "№")) == "1"
    app.go(0, "№")
    app.press(Keys.Key_7, text="7")
    line = editor(app)
    assert line
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(0, "№")) == "7"


def test_every_column_but_counters_can_use_lists(app: App) -> None:
    app.storage.add_glossaries([("Возрасты", ["младенец"])])
    app.window.glossary.show()
    for label in ("Пол", "Дата", "Имя", "Страница"):
        app.go(0, label)
        app.window.glossary.lines["Возрасты"].switch.click()
        assert app.window.vocabulary(app.cell(0, label)[1]).knows("младенец")


def test_the_year_of_a_date_column_completes_dates(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    def choose(dialog: ColumnDialog) -> int:
        assert not dialog.year.isEnabled()
        dialog.complete.setChecked(True)
        dialog.year.setValue(1847)
        dialog.accept()
        return 1

    monkeypatch.setattr(ColumnDialog, "exec", choose)
    app.go(0, "Дата")
    app.window.glossary.show()
    app.window.glossary.settings.click()
    app.window.dictation.start()
    app.say("двенадцатое марта")
    assert app.table.text(app.cell(0, "Дата")) == "12.03.1847"
    app.go(1, "Дата")
    app.press(Keys.Key_1, text="1")
    line = editor(app)
    assert line
    line.insert("3.03")
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(1, "Дата")) == "13.03.1847"


def test_a_new_table_is_made_from_the_open_window(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    window: Any = app.window
    folder = app.storage.create_folder("Приход")

    def make(dialog: NewTableDialog) -> int:
        assert dialog.name.text() == "Table 2" and dialog.folder.currentData() == folder
        dialog.template.setCurrentIndex(dialog.template.findText("Census"))
        return 1

    def look(dialog: TablesDialog) -> int:
        dialog.fill(folder)
        dialog.new.click()
        assert dialog.result() == 1
        return 1

    monkeypatch.setattr(NewTableDialog, "exec", make)
    monkeypatch.setattr(TablesDialog, "exec", look)
    window.open_button.click()
    assert app.table.name == "Table 2" and "Двор" in [column.label for column in app.table.columns]
    assert app.storage.tables()[0].folder == folder


def test_templates_are_edited_in_their_window(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    app.storage.add_glossaries([("Имена", ["Анна"])])
    (names,) = app.storage.glossaries()
    app.storage.use_glossary(app.cell(0, "Имя")[1], names.id, True)
    typed = iter(["Приход", "births", "Село", "Копия"])
    monkeypatch.setattr("voix.ui.templates.ask_name", lambda *_: next(typed))  # pyright: ignore
    dialog: Any = TemplatesDialog(app.window, app.storage, app.window.grid.colors, app.table, "Deaths")
    assert dialog.heading.text() == "Deaths" and dialog.names.count() == 5

    def saved(name: str) -> list[tuple[str, int]]:
        template = next(template for template in app.storage.templates() if template.name == name)
        return [(c.label, len(lists)) for c, lists in zip(template.columns, template.lists, strict=True)]

    dialog._add_from_table()
    assert dialog.heading.text() == "Приход" and ("Имя", 1) in saved("Приход")
    dialog._rename()  # The name is taken, so it stays.
    assert dialog.problem.text() and dialog.heading.text() == "Приход"
    dialog._rename()
    first = [label for label, _ in saved("Село")]
    place = first.index("Имя")
    dialog._show(place)
    dialog.up.click()
    dialog.up.click()
    assert saved("Село")[place - 2] == ("Имя", 1) and dialog._place() == place - 2  # Its list moved with it.

    def fill(column: ColumnDialog) -> int:
        assert column._year_line.isHidden()  # pyright: ignore[reportPrivateUsage]
        column.label.setText("Дата крещения")
        column.kind.setCurrentIndex(2)
        column.accept()
        return 1

    monkeypatch.setattr(ColumnDialog, "exec", fill)
    dialog.add_column.click()
    assert saved("Село")[place - 1] == ("Дата крещения", 0) and len(saved("Село")) == len(first) + 1
    dialog.drop.click()
    assert len(saved("Село")) == len(first)
    dialog.copy.click()
    assert dialog.heading.text() == "Копия" and saved("Копия") == saved("Село")
    answer_boxes(monkeypatch, "Delete template")
    dialog.remove.click()
    assert "Копия" not in [template.name for template in app.storage.templates()]
    assert "Дата крещения" not in [column.label for column in app.table.columns]

    dialog._fill("Census")
    dialog.remove.click()
    dialog._look_for_missing()
    assert dialog.ready.isEnabled()
    dialog._add_ready_made()
    dialog._fill("Census")
    dialog.use.click()
    assert dialog.chosen == "Census"


def test_deleted_templates_stay_deleted(qtbot: QtBot, tmp_path: Path) -> None:
    first = App(tmp_path)
    for template in first.storage.templates():
        first.storage.remove_template(template.id)
    first.close()
    second = App(tmp_path)
    assert second.storage.templates() == []
    window: Any = second.window
    dialog = cast(Any, NewTableDialog)(window, second.storage, "", None, None)
    assert not dialog._create.isEnabled() and dialog.manage.isEnabled()
    second.close()


def test_find_and_replace_in_the_table(app: App) -> None:
    window, bar, control = app.window, app.window.finder, Qt.KeyboardModifier.ControlModifier
    for row, name in enumerate(("Иван", "Анна", "Иванов", "иван")):
        app.table.insert_rows(len(app.table.rows))
        app.table.set_cell(app.cell(row, "Имя"), Cell(name))
    app.go(1, "Имя")
    app.press(Keys.Key_F, control)
    assert QApplication.focusWidget() is bar.text and not bar.isHidden()
    bar.text.setText("иван")
    assert bar.count.text() == "Cells: 3" and window.dictation.current == app.cell(1, "Имя")
    app.press(Keys.Key_Return)
    assert window.dictation.current == app.cell(2, "Имя") and bar.count.text() == "Cell 2 of 3"
    app.press(Keys.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    assert window.dictation.current == app.cell(0, "Имя")
    bar.words.setChecked(True)
    assert bar.count.text() == "Cell 1 of 2"

    app.go(1, "Имя")
    bar.new.setFocus()
    bar.new.setText("Иоанн")
    app.press(Keys.Key_Return)  # The current cell does not match, so this only shows the next one.
    assert window.dictation.current == app.cell(3, "Имя") and app.table.text(app.cell(3, "Имя")) == "иван"
    app.press(Keys.Key_Return)
    assert app.table.text(app.cell(3, "Имя")) == "Иоанн" and window.dictation.current == app.cell(0, "Имя")
    app.press(Keys.Key_Z, control)
    assert app.table.text(app.cell(3, "Имя")) == "иван" and bar.new.text() == "Иоанн"

    bar.all.click()
    assert [app.table.text(app.cell(row, "Имя")) for row in range(4)] == ["Иоанн", "Анна", "Иванов", "Иоанн"]
    assert bar.count.text() == "Cells changed: 2"
    app.press(Keys.Key_Z, control)
    assert app.table.text(app.cell(0, "Имя")) == "Иван" and app.table.text(app.cell(3, "Имя")) == "иван"

    app.press(Keys.Key_Escape)
    assert bar.isHidden() and QApplication.focusWidget() is window.grid


def test_the_find_bar_follows_the_table(app: App) -> None:
    bar = app.window.finder
    app.table.set_cell(app.cell(0, "Имя"), Cell("Иван"))
    app.window.find_button.click()
    bar.column.setCurrentIndex(bar.column.findText("Имя"))
    bar.text.setText("Иван")
    assert bar.count.text() == "Cells: 1" and bar.column.findText("№") < 0
    app.table.change_column(replace(app.table.column(app.cell(0, "Имя")[1]), label="Имя ребёнка"))
    assert bar.column.currentText() == "Имя ребёнка"
    app.table.set_cell(app.cell(0, "Имя ребёнка"), None)
    assert bar.count.text() == "Not found" and not bar.all.isEnabled()
    app.window.open_table(second(app))
    assert bar.column.currentText() == "All columns" and not bar.isHidden()


def test_only_a_name_replaced_by_hand_is_learned(app: App) -> None:
    bar = app.window.finder

    def learned() -> list[str]:
        return [word for list in app.storage.glossaries() for word in list.terms]

    for row in range(2):
        app.table.insert_rows(len(app.table.rows))
        app.table.set_cell(app.cell(row, "Имя"), Cell("Иоан"))
    app.go(0, "Имя")
    bar.open_bar()
    bar.text.setText("Иоан")
    bar.new.setText("Иона")
    bar.all.click()
    assert learned() == []
    bar.text.setText("Иона")
    bar.new.setText("Иоанн")
    app.go(0, "Имя")
    bar.one.click()
    assert learned() == ["Иоанн"]
