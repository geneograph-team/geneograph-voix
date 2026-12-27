"""Hands-free dictation: which cell each phrase belongs to, and what happens with its text.

Everything here runs on the main thread. The microphone and the engine report through it.
"""

import queue
import re
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from voix import numbers
from voix.language import tr
from voix.punctuation import join
from voix.recognition import Engine, Result, Samples, Vocabulary
from voix.tables import Cell, Key, Table

type Answer = Callable[[Result | Exception], None]


class Microphone(Protocol):
    def start(self, session: int, microphone: str | None) -> None: ...
    def stop(self) -> None: ...
    def change_session(self, session: int) -> None: ...


class Recognizer(Protocol):
    def recognize(self, samples: Samples, vocabulary: Vocabulary, answer: Answer) -> None: ...


class EngineThread:
    """Loads the engine and recognizes one phrase after another, away from the window."""

    def __init__(
        self, post: Callable[[Callable[[], None]], None], load: Callable[[Path, bool], Engine] = Engine
    ) -> None:
        self._post = post
        self._load = load
        self._jobs: queue.Queue[Callable[[], None] | None] = queue.Queue()
        self._engine: Engine | None = None
        self.gpu_failed: Callable[[str], None] = lambda reason: None
        self._thread = threading.Thread(target=self._run, name="recognition", daemon=True)
        self._thread.start()

    def load(self, folder: Path, gpu: bool, done: Callable[[Exception | None], None]) -> None:
        def job() -> None:
            try:
                self._engine = self._load(folder, gpu)
            except Exception as error:
                failure = error
                self._post(lambda: done(failure))
            else:
                self._post(lambda: done(None))

        self._jobs.put(job)

    def recognize(self, samples: Samples, vocabulary: Vocabulary, answer: Answer) -> None:
        def job() -> None:
            result: Result | Exception
            try:
                if self._engine is None:
                    raise RuntimeError(tr("The speech engine is not loaded."))
                result = self._engine.recognize(samples, vocabulary)
            except Exception as error:
                result = error
            self._post(lambda: answer(result))

        self._jobs.put(job)

    def close(self) -> None:
        self._jobs.put(None)
        self._thread.join(timeout=5)

    def _run(self) -> None:
        while job := self._jobs.get():
            job()
            if self._engine and (reason := self._engine.gpu_failure):
                self._engine.gpu_failure = ""
                self._report(reason)

    def _report(self, reason: str) -> None:
        self._post(lambda: self.gpu_failed(reason))


@dataclass(slots=True, eq=False)
class Flow:
    """A run of fields filled one after another. Every move by the user starts a new one."""

    position: Key
    last: Key | None = None
    target: Key | None = None  # Where the latest phrase was to go, entered or not.
    written: dict[Key, int] = field(default_factory=dict[Key, int])  # Our own edits, which are no conflict.


@dataclass(slots=True, eq=False)
class Phrase:
    flow: Flow
    clock: int  # Edits after this moment win over the phrase.
    continues: bool
    samples: Samples | None = None
    sent: bool = False


@dataclass(frozen=True, slots=True)
class Heard:
    key: Key
    text: str
    problem: str = ""  # Why the text was not entered.


@dataclass(frozen=True, slots=True)
class Checking:
    flow: Flow
    listening: bool


class Dictation:
    def __init__(
        self, table: Table, vocabulary: Callable[[str], Vocabulary], microphone: Microphone, recognizer: Recognizer
    ) -> None:
        self.table = table
        self.vocabulary = vocabulary
        self.updated: Callable[[], None] = lambda: None
        self.microphone_name: str | None = None
        self.editing: Key | None = None  # The cell the user is typing in.
        self.listening = False
        self.problem = ""
        self.last: Heard | None = None
        self.checking: Checking | None = None
        self._microphone = microphone
        self._recognizer = recognizer
        self._session = 0
        self._speaking: Phrase | None = None
        self._latest: Phrase | None = None  # A long phrase comes in parts. The next part belongs to this one.
        self._phrases: deque[Phrase] = deque()
        self._flow = Flow(self._first())

    def _first(self) -> Key:
        columns = [column for column in self.table.columns if column.dictate] or list(self.table.columns)
        return self.table.rows[0].id, columns[0].id

    def use_microphone(self, microphone: Microphone) -> None:
        if self.listening:
            self.pause()
        self._microphone = microphone

    # The user

    @property
    def current(self) -> Key:
        return self._flow.position

    @property
    def hearing(self) -> bool:
        return self._speaking is not None

    @property
    def busy(self) -> bool:
        return bool(self._phrases)

    @property
    def receiving(self) -> Key | None:
        """The cell that the phrase being said or recognized will go to, as far as is known."""
        return self._phrases[0].flow.position if self._phrases else None

    @property
    def fixing(self) -> Key | None:
        """The cell whose alternatives are offered: a marked current cell, or the last one filled."""
        cell = self.table.cell(self.current)
        if cell and cell.marked:
            return self.current
        return self.last.key if self.last and not self.last.problem else None

    def select(self, key: Key) -> None:
        """The user moved. Phrases already begun keep their cells."""
        if key != self.current:
            self._flow = Flow(key)
            self.updated()

    def step(self, backwards: bool = False) -> None:
        """Move to the next field, adding a row at the end of the table."""
        key = self.table.next_field(self.current, backwards)
        if key is None and not backwards:
            self.table.insert_rows(len(self.table.rows))
            key = self.table.next_field(self.current)
        if key:
            self.select(key)

    def start(self) -> None:
        self.problem = ""
        self._session += 1
        try:
            self._microphone.start(self._session, self.microphone_name)
        except Exception as error:
            self.problem = tr("The microphone could not be opened: %s") % error
        else:
            self.listening = True
        self.updated()

    def pause(self) -> None:
        """Accept no new speech. The phrase in progress is still finished and entered."""
        self.listening = False
        self._microphone.stop()
        self.updated()

    def cancel(self) -> None:
        """Forget everything that was said but not entered yet. Listening goes on."""
        self._session += 1
        self._microphone.change_session(self._session)
        self._phrases.clear()
        self._speaking = self._latest = None
        self.updated()

    def choose(self, number: int) -> None:
        key = self.fixing
        if key and self.table.choose(key, number):
            if key in self._flow.written:  # A fix must not make the next phrase of a long field a conflict.
                self._flow.written[key] = self.table.revision(key) or 0
            self.after_fix()

    def after_fix(self) -> None:
        """A marked cell was settled. While checking, go to the next one."""
        if self.checking:
            self.check()
        else:
            self.updated()

    def check(self) -> None:
        """Pause listening and go to the next marked cell. After the last one, return and go on."""
        marked = self.table.marked()
        if not marked:
            self.stop_checking()
            return
        if not self.checking:
            self.checking = Checking(self._flow, self.listening)
            if self.listening:
                self.pause()
        order = {row.id: index for index, row in enumerate(self.table.rows)}
        columns = {column.id: index for index, column in enumerate(self.table.columns)}

        def place(key: Key) -> tuple[int, int]:
            return order.get(key[0], -1), columns.get(key[1], -1)

        here = place(self.current)
        self._flow = Flow(next((key for key in marked if place(key) > here), marked[0]))
        self.updated()

    def stop_checking(self) -> None:
        if checking := self.checking:
            self.checking = None
            self._flow = checking.flow
            self.keep_position()
            if checking.listening:
                self.start()
            self.updated()

    def keep_position(self) -> None:
        """Rows and columns may have been removed, also by undo. Never point to one that is gone."""
        row, column = self._flow.position
        if not self.table.has_column(column):
            self._flow = Flow((row, self.table.beside(column)))
        if self.table.row_index(self._flow.position[0]) is None:
            last = self._flow.last
            keep = last if last and self.table.revision(last) is not None else None
            self._flow = Flow(keep or (self.table.rows[-1].id, self._first()[1]))

    # The microphone

    def speech_started(self, session: int, continues: bool) -> None:
        if session == self._session:
            phrase = Phrase(self._flow, self.table.clock, continues)
            if continues and self._latest:
                phrase.flow, phrase.clock = self._latest.flow, self._latest.clock
            self._speaking = self._latest = phrase
            self._phrases.append(phrase)
            self.updated()

    def speech_ended(self, session: int, samples: Samples) -> None:
        if session == self._session and self._speaking:
            self._speaking.samples = samples
            self._speaking = None
            self._recognize_next()
            self.updated()

    def microphone_failed(self, session: int, reason: str) -> None:
        if session == self._session:
            self.listening = False
            self.problem = reason
            if self._speaking:  # It never got an end, so there is no sound to recognize.
                self._phrases.remove(self._speaking)
                self._speaking = None
            self.updated()

    # The engine. One phrase at a time: the next cell is known only when the one before is settled.

    def _recognize_next(self) -> None:
        if not self._phrases or self._phrases[0].sent or self._phrases[0].samples is None:
            return
        phrase = self._phrases[0]
        phrase.sent = True
        key = phrase.flow.target = self._target(phrase)
        vocabulary = self.vocabulary(key[1])

        def answer(result: Result | Exception) -> None:
            if self._phrases and self._phrases[0] is phrase:  # Otherwise it was cancelled.
                self._phrases.popleft()
                self._enter(phrase, key, vocabulary, result)
                self._recognize_next()
                self.updated()

        assert phrase.samples is not None
        self._recognizer.recognize(phrase.samples, vocabulary, answer)

    def _target(self, phrase: Phrase) -> Key:
        return phrase.flow.target if phrase.continues and phrase.flow.target else phrase.flow.position

    def _enter(self, phrase: Phrase, key: Key, vocabulary: Vocabulary, result: Result | Exception) -> None:
        if isinstance(result, Exception):
            self.last = Heard(key, "", tr("This phrase could not be recognized: %s") % result)
            return
        if not result.guesses:
            return
        table, flow = self.table, phrase.flow
        revision = table.revision(key)
        if revision is None:
            self.last = Heard(key, result.guesses[0], tr("Its row or column was deleted, so it was not entered."))
            return
        column = table.column(key[1])
        guesses, marked = result.written(vocabulary, column.kind)
        if column.counter:
            self.last = Heard(
                key, guesses[0], tr("This column counts by itself. Double-click the cell to change that.")
            )
            return
        if key == self.editing or (revision > phrase.clock and revision != flow.written.get(key)):
            self.last = Heard(key, guesses[0], tr("The cell was edited meanwhile, so it was not entered."))
            return
        old = table.cell(key)
        if old and (column.append or (phrase.continues and flow.last == key)):
            guesses = [join(old.text, guess) for guess in guesses]
            if column.kind == "date":  # Day and month, a pause, and then the year.
                completed = rf"^(\d\d\.\d\d)(?:\.{column.year})? (\d{{4}})$"
                guesses = [re.sub(completed, r"\1.\2", guess) for guess in guesses]
            marked = marked or old.marked
        if column.kind == "date":
            guesses = [numbers.add_year(guess, column.year) for guess in guesses]
        moved_on = phrase.continues and flow.position != key  # By an earlier part of the phrase.
        advance = not column.append and not moved_on
        following = table.next_field(key) if advance else flow.position
        try:
            table.set_cells({key: Cell(guesses[0], marked, tuple(guesses))}, add_row=following is None)
        except Exception as error:
            self.last = Heard(key, guesses[0], tr("Not entered. %s") % error)
            self.problem = str(error)
            if self.listening:
                self.pause()  # Nothing can be saved, so more speech would only be lost.
            return
        flow.last, flow.written[key] = key, table.revision(key) or 0
        flow.position = following or table.next_field(key) or key
        self.last = Heard(key, guesses[0])
