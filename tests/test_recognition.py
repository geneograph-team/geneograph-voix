from typing import Any, cast

import numpy as np

from voix.recognition import Engine, Result, Vocabulary, key

PIECES = [" вере", " бере", "жников", " анна", " anna", "<blank>"]
BLANK = 5


class Session:
    """A tiny model: each frame offers its pieces once and then waits for the next frame."""

    def __init__(self, scores: Any) -> None:
        self.scores = scores

    def run(self, outputs: list[str], inputs: dict[str, Any]) -> tuple[Any, ...]:
        if "x" in inputs:
            last = np.array(inputs["x"], np.float32)[:, :, None]
            state = np.zeros((1, len(last), 1), np.float32)
            return last, state, state
        frames, last = inputs["enc"][:, 0, 0].astype(int), inputs["dec"][:, 0, 0].astype(int)
        rows = self.scores[frames].copy()
        for row, piece in zip(rows, last, strict=True):
            if piece != BLANK and row[piece] > 0.01:
                row[:] = [1e-9] * BLANK + [1.0]
        return (np.log(rows),)


class Model:
    PRED_HIDDEN = 1

    def __init__(self, scores: list[list[float]]) -> None:
        self._decoder = self._joiner = Session(np.array(scores, np.float32))
        self.frames = np.arange(len(scores), dtype=np.float32)[None, :, None]

    def _preprocessor(self, samples: Any, lengths: Any) -> tuple[Any, Any]:
        return samples, lengths

    def _encode(self, *_: Any) -> tuple[Any, Any]:
        return self.frames, np.array([self.frames.shape[1]])


def recognize(scores: list[list[float]], terms: list[str]) -> Result:
    engine = Engine.__new__(Engine)
    parts = cast(Any, engine)
    parts._asr, parts._blank, parts._gpu = Model(scores), BLANK, None
    parts._use_pieces(PIECES[:BLANK])
    return engine.recognize(np.zeros(1, np.float32), Vocabulary(terms))


CLOSE = [[0.38, 0.42, 1e-6, 1e-6, 1e-9, 0.2], [1e-6, 1e-6, 0.6, 1e-6, 1e-9, 0.4], [1e-6, 1e-6, 1e-6, 1e-6, 1e-9, 1.0]]


def test_a_hint_decides_between_close_names_and_keeps_the_other_as_alternative() -> None:
    plain, hinted = recognize(CLOSE, []), recognize(CLOSE, ["Вережников"])
    assert plain.guesses[0].startswith("бере") and "вережников" in plain.guesses
    assert hinted.guesses[0] == "вережников" and "бережников" in hinted.guesses


def test_a_clear_name_outside_the_glossary_is_kept() -> None:
    clear = [
        [1e-6, 0.97, 1e-6, 1e-6, 1e-9, 0.03],
        [1e-6, 1e-6, 0.99, 1e-6, 1e-9, 0.01],
        [1e-9, 1e-9, 1e-9, 1e-9, 1e-9, 1.0],
    ]
    assert recognize(clear, ["Вережников"]).guesses[0] == "бережников"


def test_latin_letters_are_never_offered_and_cause_no_doubt() -> None:
    result = recognize([[1e-9, 1e-9, 1e-9, 0.45, 0.54, 0.01], [1e-9] * 5 + [1.0]], [])
    assert result.guesses[0] == "анна" and not any("anna" in guess for guess in result.guesses)
    assert not result.uncertain(Vocabulary())


def test_silence_gives_no_guess() -> None:
    assert recognize([[1e-6, 1e-6, 1e-6, 1e-6, 1e-9, 1.0]] * 3, []).guesses == ()


def test_marking_needs_close_guesses_and_an_unknown_word() -> None:
    known, unknown = Vocabulary(["Анна Вережникова"]), Vocabulary(["Анна"])
    close, clear = Result(("анна вережникова", "анна бережникова"), (0.0, 1.0)), Result(("анна вережникова",), (0.0,))
    assert close.uncertain(unknown) and close.uncertain(Vocabulary())
    assert not close.uncertain(known) and not clear.uncertain(unknown)


def test_writing_changes_only_case_and_yo() -> None:
    vocabulary = Vocabulary(["крестьянин", "Фёдор", "Семёнов", "Семенов"])
    assert vocabulary.write("крестьянин федор петров-водкин", "text") == "крестьянин Фёдор петров-водкин"
    assert vocabulary.write("федор петров-водкин", "name") == "Фёдор Петров-Водкин"
    assert vocabulary.write("семенов", "name") == "Семенов" and vocabulary.write("семёнов", "name") == "Семёнов"
    assert key("Фёдор  Петров-Водкин.") == "федор петров водкин"


def test_a_failing_graphics_card_costs_no_phrase_and_is_reported() -> None:
    class Card:
        works = True

        def run(self, _: Any, inputs: dict[str, Any]) -> list[Any]:
            if not self.works:
                raise RuntimeError("device removed")
            assert inputs["audio_signal"].shape == (1, 64, 2000)
            return [np.ones((1, 768, 500), np.float32), np.array([300])]

    engine = Engine.__new__(Engine)
    parts = cast(Any, engine)
    parts._asr, parts._gpu, parts.gpu_failure = Model(CLOSE), Card(), ""
    features, lengths = np.ones((1, 64, 1200), np.float32), np.array([1200])
    assert parts._encode(features, lengths)[0].shape == (1, 500, 768) and not parts.gpu_failure
    parts._gpu.works = False
    assert parts._encode(features, lengths)[0] is parts._asr.frames
    assert parts._gpu is None and parts.gpu_failure == "device removed"
