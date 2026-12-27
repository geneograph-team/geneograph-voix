"""GigaAM v4 with glossary hints. Only this module touches the speech engine."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

from voix import numbers
from voix.punctuation import write_marks
from voix.runtime import onnxruntime
from voix.tables import Kind

type Samples = npt.NDArray[np.float32]

RATE = 16_000
MODEL_FILES = [f"gigaam-v4/v4_rnnt_{part}.int8.onnx" for part in ("encoder", "decoder", "joint")]
GPU_FILE = "gigaam-v4/v4_rnnt_encoder.fp16.onnx"  # Optional.
REQUIRED_FILES = [*MODEL_FILES, "gigaam-v4/v4_rnnt_vocab.txt", "gigaam-v4/config.json", "silero-vad/silero_vad.onnx"]

# Measured in docs/technical-research.md. Confirm on new recordings before changing.
HINT_STRENGTH = 0.5  # The user can choose STRONG_HINTS instead.
STRONG_HINTS = 1.0
CLOSE_LEAD = 2.0
BEAM = 8
GPU_FRAMES = 1000  # Every new length makes a graphics card prepare again, so shorter phrases are filled up.
PER_FRAME = 3


def missing_files(folder: Path) -> list[str]:
    return [name for name in REQUIRED_FILES if not (folder / name).is_file()]


def key(text: str) -> str:
    """Compare words without case, punctuation or the difference between ё and е."""
    return " ".join(re.findall(r"\w+", text.casefold().replace("ё", "е")))


class Vocabulary:
    """The glossary words of one column, with the spelling the user gave them."""

    def __init__(
        self, terms: Iterable[str] = (), strength: float = HINT_STRENGTH, digits: bool = False, marks: bool = False
    ) -> None:
        self.strength = strength
        self.digits = digits  # Whether numbers in a text column are written in digits. In their own columns always.
        self.marks = marks  # Whether words like "запятая" are written as marks.
        self.spellings: dict[str, list[str]] = {}
        for term in terms:
            for word in re.findall(r"\w+", term):
                self.spellings.setdefault(key(word), []).append(word)

    def knows(self, text: str) -> bool:
        return all(word in self.spellings for word in key(text).split())

    def write(self, text: str, kind: Kind) -> str:
        """Apply only letter case and ё as the glossary writes them. Names start with a capital."""

        def word(match: re.Match[str]) -> str:
            heard = match[0]
            known = self.spellings.get(key(heard), [])
            if known:
                return next((spelling for spelling in known if spelling.casefold() == heard.casefold()), known[0])
            if kind in ("name", "sex"):
                return heard[:1].upper() + heard[1:]
            return heard

        return re.sub(r"\w+", word, text)


@dataclass(frozen=True, slots=True)
class Result:
    guesses: tuple[str, ...]  # Best first, never the same words twice. Empty if nothing was said.
    behind: tuple[float, ...]  # How far each guess is behind the first. Not a probability.

    @property
    def lead(self) -> float:
        return self.behind[1] if len(self.behind) > 1 else float("inf")

    def uncertain(self, vocabulary: Vocabulary) -> bool:
        return bool(self.guesses) and self.lead < CLOSE_LEAD and not vocabulary.knows(self.guesses[0])

    def written(self, vocabulary: Vocabulary, kind: Kind) -> tuple[list[str], bool]:
        """Up to three texts to choose from, and whether the first one should be checked."""
        words = [vocabulary.write(guess, kind) for guess in self.guesses]
        values = words
        if kind in ("date", "number") or (kind == "text" and vocabulary.digits):
            values = [numbers.write(text, kind) for text in values]
        if kind in ("text", "name") and vocabulary.marks:
            values = [write_marks(text) for text in values]
        # Guesses that end up as the same text do not compete.
        close = any(
            value != values[0] and behind < CLOSE_LEAD for value, behind in zip(values, self.behind, strict=True)
        )
        if kind not in ("date", "number"):  # There all words are known, whatever their value.
            close = close and self.uncertain(vocabulary)
        different = list(dict.fromkeys(values))
        return (different[:3] if values[0] == words[0] else [*different[:2], words[0]]), close


class Hints:
    """Rewards text whose words begin like glossary words, and takes the reward back otherwise."""

    START = (0, True, 0.0)  # Position in the letter tree, still matching, reward not yet earned.

    def __init__(self, words: Iterable[str], strength: float) -> None:
        self.strength = strength
        self.tree: list[dict[str, int]] = [{}]
        self.ends: set[int] = set()
        for word in words:
            node = 0
            for letter in word:
                if letter not in self.tree[node]:
                    self.tree[node][letter] = len(self.tree)
                    self.tree.append({})
                node = self.tree[node][letter]
            self.ends.add(node)

    def add(self, state: tuple[int, bool, float], text: str) -> tuple[tuple[int, bool, float], float]:
        """Return the new state and the change in score."""
        node, matching, pending = state
        change = 0.0
        for letter in text.casefold().replace("ё", "е"):
            if not letter.isalnum():
                change += self.finish((node, matching, pending))
                node, matching, pending = self.START
            elif matching and letter in self.tree[node]:
                node = self.tree[node][letter]
                pending += self.strength
                change += self.strength
            else:
                change -= pending
                matching, pending = False, 0.0
        return (node, matching, pending), change

    def finish(self, state: tuple[int, bool, float]) -> float:
        node, matching, pending = state
        return 0.0 if matching and node in self.ends else -pending


@dataclass(slots=True)
class _Guess:
    tokens: tuple[int, ...]
    score: float
    hint: tuple[int, bool, float]
    memory: list[npt.NDArray[np.float32]] = field(repr=False)  # Decoder state, plus its output once computed.


def _log_softmax(values: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
    values = values - values.max(axis=-1, keepdims=True)
    return values - np.log(np.exp(values).sum(axis=-1, keepdims=True))


def _gpu_encoder(path: Path) -> Any:
    runtime = onnxruntime()
    # DirectML refuses steps that say how to treat empty data, even though this model never has any.
    model = path.read_bytes().replace(b"\n\tallowzero\x18\x01", b"\n\tallowzero\x18\x00")
    options = runtime.SessionOptions()
    options.enable_mem_pattern = False  # Required by DirectML.
    best = {"performance_preference": "high_performance"}  # Not the weak one of a laptop with two.
    return runtime.InferenceSession(model, options, providers=[("DmlExecutionProvider", best)])


class Engine:
    """Beam search over GigaAM v4. onnx-asr loads the model but offers neither hints nor alternatives."""

    def __init__(self, folder: Path, gpu: bool = False) -> None:
        onnxruntime()
        load = import_module("onnx_asr").load_model
        model = load("gigaam-v4-rnnt", folder / "gigaam-v4", quantization="int8", providers=["CPUExecutionProvider"])
        self._model: Any = model  # Dropping its unused parts would block the window for a second.
        self._asr: Any = model.asr
        self._blank: int = self._asr._blank_idx
        self._use_pieces([self._asr._vocab[i].replace("▁", " ") for i in range(self._blank)])
        self._gpu: Any = None
        self.gpu_failure = ""
        if gpu:
            try:
                self._gpu = _gpu_encoder(folder / GPU_FILE)
                self._encode_on_gpu(np.zeros((1, 64, GPU_FRAMES), np.float32), np.array([GPU_FRAMES], np.int64))
            except Exception as error:
                self._gpu, self.gpu_failure = None, str(error)

    def _encode(self, features: Any, lengths: Any) -> tuple[Any, Any]:
        """The same model on the graphics card or the processor. A failing card costs no phrase."""
        if self._gpu:
            try:
                return self._encode_on_gpu(features, lengths)
            except Exception as error:
                self._gpu, self.gpu_failure = None, str(error)
        return self._asr._encode(features, lengths)

    def _encode_on_gpu(self, features: Any, lengths: Any) -> tuple[Any, Any]:
        frames = features.shape[2]
        filled = np.zeros((1, features.shape[1], -(-frames // GPU_FRAMES) * GPU_FRAMES), np.float32)
        filled[:, :, :frames] = features
        encoded, encoded_lengths = self._gpu.run(None, {"audio_signal": filled, "length": lengths.astype(np.int64)})
        return encoded.transpose(0, 2, 1), encoded_lengths

    def _use_pieces(self, pieces: list[str]) -> None:
        self._pieces = pieces
        # The model also knows English and would offer "Anna" beside "Анна".
        self._latin = [i for i, piece in enumerate(pieces) if re.search("[A-Za-z]", piece)]

    def recognize(self, samples: Samples, vocabulary: Vocabulary) -> Result:
        features = self._asr._preprocessor(samples[None], np.array([len(samples)], dtype=np.int64))
        encoded, lengths = self._encode(*features)
        return self._search(encoded[0, : lengths[0]], Hints(vocabulary.spellings, vocabulary.strength))

    def _next(self, guesses: list[_Guess], frame: npt.NDArray[np.float32]) -> npt.NDArray[np.float64]:
        waiting = [guess for guess in guesses if len(guess.memory) == 2]
        if waiting:
            last = [[guess.tokens[-1] if guess.tokens else self._blank] for guess in waiting]
            h, c = (np.concatenate([guess.memory[i] for guess in waiting], axis=1) for i in (0, 1))
            inputs = {"x": np.array(last, dtype=np.int64), "h.1": h, "c.1": c}
            output, h, c = self._asr._decoder.run(["dec", "h", "c"], inputs)
            for i, guess in enumerate(waiting):
                guess.memory[:] = [h[:, i : i + 1], c[:, i : i + 1], output[i : i + 1]]
        decoded = np.concatenate([guess.memory[2] for guess in guesses]).transpose(0, 2, 1)
        encoded = np.repeat(frame[None, :, None], len(guesses), axis=0)
        (joint,) = self._asr._joiner.run(["joint"], {"enc": encoded, "dec": decoded})
        scores = joint.reshape(len(guesses), -1).astype(np.float64)
        scores[:, self._latin] = -np.inf
        return _log_softmax(scores)

    def _search(self, encoded: npt.NDArray[np.float32], hints: Hints) -> Result:
        zeros = [np.zeros((1, 1, self._asr.PRED_HIDDEN), dtype=np.float32) for _ in range(2)]
        guesses = [_Guess((), 0.0, Hints.START, zeros)]
        wide = min(4 * BEAM, self._blank)  # Look beyond the beam so that a hint can lift a less likely piece.
        for frame in encoded:
            done: dict[tuple[int, ...], _Guess] = {}
            active = guesses
            for step in range(PER_FRAME + 1):
                scores = self._next(active, frame)
                for guess, row in zip(active, scores, strict=True):
                    total = guess.score + float(row[self._blank])
                    if same := done.get(guess.tokens):
                        same.score = float(np.logaddexp(same.score, total))
                    else:
                        done[guess.tokens] = _Guess(guess.tokens, total, guess.hint, guess.memory)
                if step == PER_FRAME:
                    break
                longer: list[_Guess] = []
                for guess, row in zip(active, scores, strict=True):
                    candidates: list[int] = np.argpartition(row[: self._blank], -wide)[-wide:].tolist()
                    for token in candidates:
                        hint, change = hints.add(guess.hint, self._pieces[token])
                        score = guess.score + float(row[token]) + change
                        longer.append(_Guess((*guess.tokens, token), score, hint, guess.memory[:2]))
                limit = sorted((guess.score for guess in done.values()), reverse=True)[:BEAM]
                worst = limit[-1] if len(limit) == BEAM else -np.inf
                active = sorted((guess for guess in longer if guess.score > worst), key=lambda g: -g.score)[:BEAM]
                if not active:
                    break
            guesses = sorted(done.values(), key=lambda g: -g.score)[:BEAM]
        best: dict[str, tuple[str, float]] = {}
        for guess in sorted(guesses, key=lambda g: -(g.score + hints.finish(g.hint))):
            text = "".join(self._pieces[token] for token in guess.tokens).strip()
            best.setdefault(key(text), (text, guess.score + hints.finish(guess.hint)))
        ranked = list(best.values())
        if not key(ranked[0][0]):
            return Result((), ())
        ranked = [(text, ranked[0][1] - score) for text, score in ranked if text]
        return Result(tuple(text for text, _ in ranked), tuple(behind for _, behind in ranked))
