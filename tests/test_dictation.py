from collections import deque

import numpy as np

from voix.dictation import Answer, Dictation
from voix.recognition import Result, Samples, Vocabulary
from voix.tables import Cell, Column, Key, Row, Table

COLUMNS = [
    Column("n", "№", "row_number", dictate=False),
    Column("name", "Имя", "name"),
    Column("sur", "Фамилия", "name"),
    Column("long", "Восприемники", append=True),
    Column("note", "Комментарий", dictate=False),
]
SOUND = np.zeros(1, np.float32)


class FakeMicrophone:
    def __init__(self) -> None:
        self.broken = False

    def start(self, session: int, microphone: str | None) -> None:
        if self.broken:
            raise RuntimeError("no microphone")

    def stop(self) -> None: ...

    def change_session(self, session: int) -> None: ...


class FakeRecognizer:
    def __init__(self) -> None:
        self.jobs: deque[tuple[Vocabulary, Answer]] = deque()

    def recognize(self, samples: Samples, vocabulary: Vocabulary, answer: Answer) -> None:
        self.jobs.append((vocabulary, answer))


class Desk:
    """The app without sound, engine or window."""

    def __init__(self, rows: int = 3) -> None:
        self.saves = True
        self.table = Table("t", "Test", COLUMNS, [Row(f"r{i}") for i in range(rows)], self.save)
        self.microphone, self.recognizer = FakeMicrophone(), FakeRecognizer()
        self.dictation = Dictation(self.table, lambda column: Vocabulary([column]), self.microphone, self.recognizer)
        self.dictation.start()

    def save(self, table: str, steps: object) -> None:
        if not self.saves:
            raise OSError("disk full")

    @property
    def session(self) -> int:
        return self.dictation._session  # pyright: ignore[reportPrivateUsage]

    def begin(self, continues: bool = False) -> None:
        self.dictation.speech_started(self.session, continues)

    def end(self) -> None:
        self.dictation.speech_ended(self.session, SOUND)

    def say(self) -> None:
        self.begin()
        self.end()

    def answer(self, *guesses: str, lead: float = 9.0) -> None:
        self.recognizer.jobs.popleft()[1](Result(guesses, tuple(lead * i for i in range(len(guesses)))))

    def texts(self, row: int = 0) -> list[str]:
        return [self.table.text((f"r{row}", column)) for column in ("name", "sur", "long")]


def test_values_fill_the_fields_in_order() -> None:
    desk = Desk()
    for text in ("анна", "зимина", "лука", "марфа"):
        desk.say()
        desk.answer(text)
    assert desk.texts() == ["Анна", "Зимина", "лука марфа"]
    assert desk.dictation.current == ("r0", "long")  # A long field waits for the user.
    desk.dictation.step()
    assert desk.dictation.current == ("r1", "name")


def test_fast_reading_lands_in_consecutive_cells_with_their_own_glossaries() -> None:
    desk = Desk()
    desk.say()
    desk.say()
    desk.begin()
    assert len(desk.recognizer.jobs) == 1
    desk.answer("анна")
    assert desk.recognizer.jobs[0][0].knows("sur")
    desk.answer("зимина")
    desk.end()
    desk.answer("лука")
    assert desk.texts() == ["Анна", "Зимина", "лука"]


def test_noise_between_fast_fields_skips_no_cell() -> None:
    desk = Desk()
    desk.say()
    desk.say()
    desk.answer()
    desk.answer("анна")
    assert desk.texts() == ["Анна", "", ""] and desk.dictation.current == ("r0", "sur")


def test_moving_while_speaking_keeps_the_cell_and_the_selection() -> None:
    desk = Desk()
    desk.begin()
    desk.dictation.select(("r2", "note"))
    desk.end()
    desk.say()
    desk.answer("анна")
    desk.answer("примечание")
    assert desk.texts() == ["Анна", "", ""]
    assert desk.table.text(("r2", "note")) == "примечание"


def test_an_edit_or_deletion_after_speech_began_wins() -> None:
    desk = Desk()
    desk.say()
    desk.table.set_cell(("r0", "name"), Cell("Марфа"))
    desk.answer("анна")
    assert desk.texts()[0] == "Марфа" and desk.dictation.last and desk.dictation.last.problem
    assert desk.dictation.last.text == "Анна"

    desk.say()
    desk.table.remove_rows(["r0"])
    desk.answer("анна")
    assert desk.dictation.last.problem and all(not row.cells for row in desk.table.rows)

    desk.dictation.keep_position()
    desk.dictation.editing = desk.dictation.current
    desk.say()
    desk.answer("анна")
    assert desk.dictation.last.problem and all(not row.cells for row in desk.table.rows)


def test_an_earlier_value_can_be_dictated_again() -> None:
    desk = Desk()
    desk.say()
    desk.answer("анна")
    desk.dictation.select(("r0", "name"))
    desk.say()
    desk.answer("марфа")
    assert desk.texts()[0] == "Марфа"
    desk.table.undo()
    assert desk.texts()[0] == "Анна"


def test_cancel_forgets_phrases_and_late_answers_but_not_values() -> None:
    desk = Desk()
    desk.say()
    desk.answer("анна")
    old = desk.session
    desk.say()
    desk.begin()
    desk.dictation.cancel()
    desk.answer("зимина")
    desk.dictation.speech_ended(old, SOUND)
    assert desk.texts() == ["Анна", "", ""] and not desk.dictation.busy and desk.dictation.listening
    desk.say()
    desk.answer("толмачева")
    assert desk.texts() == ["Анна", "Толмачева", ""]


def test_pause_still_enters_the_phrase_in_progress() -> None:
    desk = Desk()
    desk.begin()
    desk.dictation.pause()
    desk.end()
    desk.answer("анна")
    assert desk.texts()[0] == "Анна" and not desk.dictation.listening


def test_speech_cut_at_the_limit_stays_in_one_cell() -> None:
    desk = Desk()
    desk.begin()
    desk.end()
    desk.begin(continues=True)
    desk.end()
    desk.answer("анна")
    desk.answer("мария")
    assert desk.texts() == ["Анна Мария", "", ""] and desk.dictation.current == ("r0", "sur")


def test_a_row_is_added_at_the_end_and_undone_with_the_value() -> None:
    desk = Desk(rows=1)
    table = desk.table
    table.columns = tuple(column for column in table.columns if column.id != "long")
    desk.dictation.select(("r0", "sur"))
    desk.say()
    desk.answer("зимина")
    assert len(table.rows) == 2 and desk.dictation.current == (table.rows[1].id, "name")
    table.undo()
    desk.dictation.keep_position()
    assert len(table.rows) == 1 and desk.dictation.current == ("r0", "sur")


def test_a_failed_save_pauses_without_advancing() -> None:
    desk = Desk()
    desk.saves = False
    desk.say()
    desk.answer("анна")
    dictation = desk.dictation
    assert dictation.current == ("r0", "name") and not dictation.listening and "disk full" in dictation.problem
    assert dictation.last and dictation.last.text == "Анна"


def test_engine_and_microphone_failures_are_shown() -> None:
    desk = Desk()
    desk.say()
    desk.recognizer.jobs.popleft()[1](RuntimeError("broken"))
    assert desk.dictation.last and "broken" in desk.dictation.last.problem and not desk.dictation.busy
    desk.begin()
    desk.dictation.microphone_failed(desk.session, "gone")
    assert not desk.dictation.listening and desk.dictation.problem == "gone" and not desk.dictation.busy
    desk.microphone.broken = True
    desk.dictation.start()
    assert not desk.dictation.listening and "no microphone" in desk.dictation.problem


def mark(desk: Desk, *keys: Key) -> None:
    desk.table.set_cells({key: Cell("а", True, ("а", "б", "в")) for key in keys})


def test_checking_visits_marked_cells_and_returns() -> None:
    desk = Desk()
    mark(desk, ("r0", "sur"), ("r1", "name"))
    dictation = desk.dictation
    dictation.select(("r2", "sur"))
    dictation.check()
    assert dictation.current == ("r0", "sur") and not dictation.listening
    dictation.choose(1)
    assert dictation.current == ("r1", "name") and desk.table.text(("r0", "sur")) == "б"
    dictation.check()  # Skipping the only one left stays on it.
    assert dictation.current == ("r1", "name")
    dictation.choose(0)
    assert dictation.current == ("r2", "sur") and dictation.listening and not dictation.checking


def test_fixing_a_long_field_does_not_lose_its_next_phrase() -> None:
    desk = Desk()
    desk.dictation.select(("r0", "long"))
    desk.say()
    desk.answer("лука", "луша", lead=0.5)
    assert desk.dictation.fixing == ("r0", "long")
    desk.begin()
    desk.dictation.choose(1)
    desk.end()
    desk.answer("марфа")
    assert desk.texts()[2] == "луша марфа"


def test_column_changes_never_redirect_a_phrase() -> None:
    desk = Desk()
    desk.say()
    desk.table.move_column("name", 3)
    desk.answer("анна")
    assert desk.table.text(("r0", "name")) == "Анна"

    desk.dictation.select(("r0", "sur"))
    desk.say()
    desk.table.remove_column("sur")
    desk.dictation.keep_position()
    assert desk.dictation.current == ("r0", "long")
    desk.answer("зимина")
    last = desk.dictation.last
    assert last and last.text == "зимина" and "deleted" in last.problem and desk.dictation.listening
    desk.say()
    desk.answer("лука")
    assert desk.table.text(("r0", "long")) == "лука"
    desk.dictation.select(("r0", "n"))
    desk.say()
    desk.answer("пять")
    assert desk.dictation.last and desk.dictation.last.problem and desk.dictation.listening


def test_the_rest_of_a_long_phrase_stays_with_its_cell_when_the_first_part_was_not_entered() -> None:
    desk = Desk()
    desk.say()
    desk.answer("анна")
    desk.say()
    desk.begin(continues=True)
    desk.answer()  # Nothing was understood.
    desk.end()
    desk.answer("зимина")
    assert desk.texts() == ["Анна", "Зимина", ""] and desk.dictation.current == ("r0", "long")


def test_the_rest_of_a_long_phrase_does_not_overwrite_an_edit_made_meanwhile() -> None:
    desk = Desk()
    desk.begin()
    desk.table.set_cell(("r0", "name"), Cell("Вера"))
    desk.end()
    desk.begin(continues=True)
    desk.answer("анна")
    desk.end()
    desk.answer("мария")
    assert desk.texts() == ["Вера", "", ""]


def test_a_date_said_in_two_parts_becomes_one() -> None:
    desk = Desk()
    desk.table.insert_columns(1, Column("date", "Дата", "date", append=True))
    desk.dictation.select(("r0", "date"))
    for said in ("двенадцатое марта", "тысяча восемьсот сорок седьмого года"):
        desk.say()
        desk.answer(said)
    assert desk.table.text(("r0", "date")) == "12.03.1847"


def test_a_said_year_wins_over_the_usual_one() -> None:
    desk = Desk()
    desk.table.insert_columns(1, Column("date", "Дата", "date", append=True, year=1847))
    desk.dictation.select(("r0", "date"))
    desk.say()
    desk.answer("двенадцатое марта")
    assert desk.table.text(("r0", "date")) == "12.03.1847"
    desk.say()
    desk.answer("тысяча восемьсот сорок восьмого года")
    assert desk.table.text(("r0", "date")) == "12.03.1848"
