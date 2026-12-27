from collections import deque
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any, cast
from unittest.mock import Mock

import numpy as np
import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QFileDialog, QInputDialog, QLabel, QLineEdit, QMessageBox
from pytestqt.qtbot import QtBot

from voix.dictation import Answer
from voix.recognition import HINT_STRENGTH, STRONG_HINTS, Result, Samples, Vocabulary
from voix.storage import Storage
from voix.tables import Cell, Key, default_columns
from voix.ui.columns import ColumnDialog
from voix.ui.dialogs import BackupsDialog, ImportDialog, NewTableDialog, TablesDialog
from voix.ui.grid import Grid
from voix.ui.parts import Switch
from voix.ui.settings import DEFAULTS, SettingsDialog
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


class App:
    def __init__(self, folder: Path) -> None:
        self.storage = Storage(folder / "voix.db")
        self.recognizer = FakeRecognizer()
        self.window = Window(self.storage, self.recognizer)
        self.window.set_microphone(FakeMicrophone())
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
        return [button.toolTip().split(" (Alt")[0] for button in self.window.guesses if not button.isHidden()]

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


def test_glossary_words_apply_to_the_next_phrase_and_to_new_tables(app: App, tmp_path: Path) -> None:
    panel = app.window.glossary
    app.go(0, "Фамилия")
    app.window.glossary_button.click()
    file = tmp_path / "glossaries.json"
    file.write_text('{"lists": {"a": {"name": "Фамилии", "terms": ["Зимин"]}}}', "utf-8")
    panel.load(file)
    surname = app.cell(0, "Фамилия")[1]
    assert not app.window.vocabulary(surname).knows("зимин")
    panel.lists.item(0).setCheckState(Qt.CheckState.Checked)
    assert app.window.vocabulary(surname).knows("зимин")
    panel.word.setText("Вережников")
    panel.word.returnPressed.emit()
    assert app.window.vocabulary(surname).knows("вережников")

    first = app.table.id
    app.window.open_table(second(app))
    assert app.table.id != first and app.window.vocabulary(app.cell(0, "Фамилия")[1]).knows("вережников")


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

    type_text(0, "Имя", "Анна")
    assert not app.storage.glossaries()  # Off until the user turns it on.
    app.window.glossary.learn.setChecked(True)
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
    assert window.glossary.column.findText("Возраст") >= 0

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
    monkeypatch.setattr("voix.ui.window.ask_name", lambda *_: "births")  # pyright: ignore
    window._save_template()
    assert app.storage.templates() == [] and "ready-made" in window.status.text()
    monkeypatch.setattr("voix.ui.window.ask_name", lambda *_: "Мои крещения")  # pyright: ignore
    window._save_template()

    def make(name: str, template: str) -> None:
        def run(dialog: NewTableDialog) -> int:
            assert dialog.template.currentText() == "Мои крещения"  # The one used last.
            dialog.name.setText(name)
            dialog.template.setCurrentIndex(dialog.template.findText(template))
            assert dialog.remove.isEnabled() == (template == "Мои крещения")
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


def test_tables_dialog_moves_deletes_and_restores(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    first = app.table.id
    app.table.set_cell(app.cell(0, "Имя"), Cell("Анна"))
    window: Any = app.window
    window.open_table(second(app))
    dialog = TablesDialog(window, app.storage, first)
    parts: Any = dialog
    names = iter(["Приход", "Прихожане"])
    monkeypatch.setattr("voix.ui.dialogs.ask_name", lambda *_: next(names))  # pyright: ignore
    parts._new_project()
    dialog.fill(first)
    monkeypatch.setattr(QInputDialog, "getItem", lambda *_: ("Приход", True))  # pyright: ignore
    parts._move()
    parts._rename()
    info = next(table for table in app.storage.tables() if table.id == first)
    assert info.name == "Прихожане" and info.project == app.storage.projects()[1][0]
    dialog.fill(info.project)
    parts._delete()
    assert dialog.problem.text() and len(app.storage.projects()) == 2

    dialog.fill(first)
    parts._delete()
    assert not dialog.open_button.isEnabled() and dialog.restore.isEnabled()
    parts._restore()
    parts._delete()
    asked = answer_boxes(monkeypatch, "Delete for good")
    parts._delete()
    assert "1 records" in asked[0] and [table.name for table in app.storage.tables()] == ["Second"]

    def trash_open(dialog: TablesDialog) -> int:
        cast(Any, dialog)._delete()
        return 0

    monkeypatch.setattr(TablesDialog, "exec", trash_open)
    window._all_tables()
    assert app.table.name == "Table 1" and window.isVisible()


def test_import_sort_and_restore_in_the_window(app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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

    app.storage.back_up(tmp_path / "mine.db")
    app.table.set_cell(here, Cell("Лука"))
    window.restore_backup(tmp_path / "mine.db")
    assert app.table.name == "Ревизия" and app.table.text(app.cell(0, "Имя")) == "Марфа"
    window.restore_backup(tmp_path / "missing.db")
    assert "backup" in window.status.text() and app.table.text(app.cell(0, "Имя")) == "Марфа"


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
        assert window.listen.text() == "Слушаю  F1" and window.settings_button.accessibleName() == "Настройки"
        assert window.dictation.listening and window.dictation.current == app.cell(2, "Имя")
        assert window.glossary.isVisible() and app.storage.setting("language") == "ru"
        app.say("анна")
        assert app.table.text(app.cell(2, "Имя")) == "Анна" and len(window.findChildren(Grid)) >= 1
        app.press(Keys.Key_Z, Qt.KeyboardModifier.ControlModifier)  # Would do nothing if old shortcuts remained.
        assert app.table.text(app.cell(2, "Имя")) == ""
    finally:
        window.apply_settings({"language": "en"})
    assert window.listen.text() == "Listening  F1"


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


def test_settings_apply_at_once_and_explain_what_cannot_be_used(app: App, qtbot: QtBot, tmp_path: Path) -> None:
    window, dialog = app.window, settings(app, ["Desk"])
    dialog.choose("microphone", "Desk")
    assert window.dictation.microphone_name == "Desk"
    learn = dialog.controls["learn"]
    assert isinstance(learn, Switch)
    learn.click()
    assert window.glossary.learn.isChecked()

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


def test_a_backup_is_restored_only_after_confirming(app: App, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "mine.db"
    app.storage.back_up(file)
    dialog: Any = BackupsDialog(app.window, app.storage)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", Mock(return_value=(str(file), "")))
    dialog._choose()
    assert dialog.chosen is None and "mine.db" in dialog.list.item(0).text()
    answers = Mock(side_effect=[False, True])
    monkeypatch.setattr("voix.ui.dialogs.confirm", answers)
    dialog.accept()
    assert dialog.chosen is None
    dialog.accept()
    assert dialog.chosen == file and dialog.result() == 1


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
