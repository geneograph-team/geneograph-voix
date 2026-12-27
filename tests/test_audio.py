import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np

from voix.audio import FRAME, LONGEST, MARGIN, PAUSE, Listener, Splitter
from voix.recognition import Samples


def frame(speech: bool) -> Samples:
    return np.full(FRAME, 0.9 if speech else 0.0, np.float32)


def loudness(samples: Samples) -> float:
    return float(samples[0])


def split(pattern: list[tuple[bool, int]]) -> tuple[list[int], int, int]:
    """Return phrase lengths in frames, number of starts and of continued phrases."""
    splitter = Splitter(loudness)
    lengths, starts, continued = list[int](), 0, 0
    for speech, count in pattern:
        for _ in range(count):
            phrase, started, continues = splitter.add(frame(speech))
            starts, continued = starts + started, continued + continues
            if phrase is not None:
                lengths.append(len(phrase) // FRAME)
    if (phrase := splitter.finish()) is not None:
        lengths.append(len(phrase) // FRAME)
    return lengths, starts, continued


def test_phrases_are_split_at_pauses_with_a_margin() -> None:
    lengths, starts, _ = split([(False, 20), (True, 30), (False, 5), (True, 10), (False, 40), (True, 20)])
    assert lengths == [MARGIN + 30 + 5 + 10 + MARGIN, MARGIN + 20] and starts == 2


def test_clicks_and_silence_are_ignored() -> None:
    assert split([(False, 50), (True, 2), (False, 50)]) == ([], 0, 0)


def test_very_long_speech_is_cut_and_continues() -> None:
    lengths, starts, continued = split([(True, LONGEST + 50), (False, PAUSE)])
    assert len(lengths) == 2 and starts == 1 and continued == 1


def test_a_discarded_phrase_does_not_leave_its_end_behind() -> None:
    splitter = Splitter(loudness)
    for _ in range(20):
        splitter.add(frame(True))
    splitter.discard()
    results = [splitter.add(frame(speech)) for speech in [True] * 20 + [False] * PAUSE + [True] * 10]
    assert [started for _, started, _ in results].index(True) >= 20 + PAUSE
    assert all(phrase is None for phrase, _, _ in results)


class Stream:
    def __init__(self, receive: Callable[[Samples], None], pattern: list[bool], endless: bool) -> None:
        self.closed = False
        self.endless = endless
        self.thread = threading.Thread(target=self.run, args=(receive, pattern))

    def run(self, receive: Callable[[Samples], None], pattern: list[bool]) -> None:
        for speech in pattern:
            receive(frame(speech))
        while self.endless and not self.closed:
            receive(frame(False))
            time.sleep(0.005)

    def start(self) -> None:
        self.thread.start()

    def close(self) -> None:
        self.closed = True


class Log:
    def __init__(self) -> None:
        self.events: list[tuple[Any, ...]] = []

    def speech_started(self, session: int, continues: bool) -> None:
        self.events.append(("start", session))

    def speech_ended(self, session: int, samples: Samples) -> None:
        self.events.append(("end", session))

    def microphone_failed(self, session: int, reason: str) -> None:
        self.events.append(("failed", session))


def listen(pattern: list[bool], endless: bool = True) -> tuple[Listener, Log, list[Stream]]:
    log, streams = Log(), list[Stream]()
    listener = Listener(loudness, log)

    def open_stream(name: str | None, receive: Callable[[Samples], None]) -> Stream:
        streams.append(Stream(receive, pattern, endless))
        return streams[-1]

    listener.open_stream = open_stream
    return listener, log, streams


def test_stopping_finishes_the_phrase_in_progress_and_can_be_repeated() -> None:
    listener, log, streams = listen([True] * 20, endless=False)
    for session in (1, 2):
        listener.start(session, None)
        streams[-1].thread.join()
        listener.stop()
        listener.stop()
    assert log.events == [("start", 1), ("end", 1), ("start", 2), ("end", 2)] and all(s.closed for s in streams)
    assert len(listener.levels) == 40 and min(listener.levels) > 0


def test_a_lost_microphone_is_reported_after_its_last_phrase(monkeypatch: Any) -> None:
    monkeypatch.setattr("voix.audio.NO_SOUND_SECONDS", 0.2)
    listener, log, streams = listen([True] * 20, endless=False)
    listener.start(1, None)
    time.sleep(0.8)
    assert log.events == [("start", 1), ("end", 1), ("failed", 1)] and streams[0].closed
    listener.stop()
