"""The microphone and splitting speech into phrases."""

import queue
import threading
import time
from collections import deque
from collections.abc import Callable
from importlib import import_module
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from voix.language import tr
from voix.recognition import RATE, Samples
from voix.runtime import onnxruntime

FRAME = 512  # The detector works on 32 ms at a time.


def _frames(milliseconds: int) -> int:
    return round(milliseconds * RATE / 1000 / FRAME)


SPEECH, SILENCE = 0.5, 0.35  # Between the two, the detector keeps its last opinion.
SHORTEST, PAUSE, MARGIN = _frames(150), _frames(600), _frames(200)
LONGEST = _frames(24_000)
NO_SOUND_SECONDS = 3


class Events(Protocol):
    """Called from the listening thread. The session tells a restarted or cancelled stream apart."""

    def speech_started(self, session: int, continues: bool) -> None: ...
    def speech_ended(self, session: int, samples: Samples) -> None: ...
    def microphone_failed(self, session: int, reason: str) -> None: ...


class Detector:
    """Silero speech detection, one frame at a time."""

    def __init__(self, folder: Path) -> None:
        options = onnxruntime().SessionOptions()
        options.intra_op_num_threads = 1
        model = str(folder / "silero-vad" / "silero_vad.onnx")
        self._model: Any = onnxruntime().InferenceSession(model, options, providers=["CPUExecutionProvider"])
        self.reset()

    def reset(self) -> None:
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, FRAME // 8), dtype=np.float32)

    def __call__(self, frame: Samples) -> float:
        inputs = {
            "input": np.concatenate((self._context, frame[None]), axis=1),
            "state": self._state,
            "sr": np.array([RATE], dtype=np.int64),
        }
        output, self._state = self._model.run(["output", "stateN"], inputs)
        self._context = frame[None, -FRAME // 8 :].copy()
        return float(output.reshape(-1)[0])


class Splitter:
    """Turns frames into phrases. Reports a start once it is long enough to be speech."""

    def __init__(self, detect: Callable[[Samples], float]) -> None:
        self._detect = detect
        self._before: deque[Samples] = deque(maxlen=MARGIN)
        self._phrase: list[Samples] = []
        self._spoken = self._silent = 0
        self._announced = False
        self._ignore = 0  # Silent frames still needed before listening again.

    def discard(self) -> None:
        """Drop the phrase in progress, including the rest of it that is still to come."""
        if self._phrase:
            self.finish()
            self._before.clear()
            self._ignore = PAUSE // 2

    def add(self, frame: Samples) -> tuple[Samples | None, bool, bool]:
        """Return a finished phrase, whether a phrase just started, and whether it continues the finished one."""
        chance = self._detect(frame)
        if self._ignore:
            self._ignore = PAUSE // 2 if chance >= SPEECH else self._ignore - 1
            return None, False, False
        if not self._phrase:
            if chance < SPEECH:
                self._before.append(frame)
                return None, False, False
            self._phrase = [*self._before, frame]
            self._before.clear()
            self._spoken = 1
            return None, False, False
        self._phrase.append(frame)
        if chance >= SPEECH:
            self._silent = 0
            self._spoken += 1
        elif chance < SILENCE or self._silent:
            self._silent += 1
        started = not self._announced and self._spoken >= SHORTEST
        self._announced |= started
        if self._silent >= PAUSE:
            return self.finish(), started, False
        if len(self._phrase) >= LONGEST:
            phrase = np.concatenate(self._phrase)
            self._phrase = [frame]
            self._spoken, self._silent = SHORTEST, 0
            return phrase, False, True
        return None, started, False

    def finish(self) -> Samples | None:
        """End the current phrase now. None if there was none or it was too short."""
        frames, announced = self._phrase, self._announced
        extra = max(0, self._silent - MARGIN)
        self._phrase, self._spoken, self._silent, self._announced = [], 0, 0, False
        self._before.extend(frames[-MARGIN:])
        return np.concatenate(frames[: len(frames) - extra]) if announced else None


def _sound_library(look_again: bool) -> Any:
    """It lists devices only once, so one connected later is found only by starting it anew."""
    sound = import_module("sounddevice")
    if look_again:  # Never while a stream is open.
        sound._terminate()
        sound._initialize()
    return sound


def microphones(look_again: bool = False) -> list[str]:
    """Input devices of the standard sound system of Windows or macOS, which converts the sample rate for us."""
    sound = _sound_library(look_again)
    api = sound.default.hostapi
    return [d["name"] for d in sound.query_devices() if d["max_input_channels"] > 0 and d["hostapi"] == api]


def check_microphone() -> None:
    """Raises if the usual microphone would not open. Does not turn it on."""
    _sound_library(False).check_input_settings(samplerate=RATE, channels=1, dtype="float32")


def _open_microphone(name: str | None, receive: Callable[[Samples], None]) -> Any:
    sound = _sound_library(True)

    def callback(data: Any, *_: Any) -> None:
        receive(data[:, 0].copy())

    device = None
    if name is not None:
        api = sound.default.hostapi
        found = [
            d["index"]
            for d in sound.query_devices()
            if d["name"] == name and d["hostapi"] == api and d["max_input_channels"] > 0
        ]
        if not found:
            raise RuntimeError(tr("“%s” is not connected.") % name)
        device = found[0]
    return sound.InputStream(
        samplerate=RATE, channels=1, dtype="float32", device=device, blocksize=FRAME, callback=callback
    )


type OpenStream = Callable[[str | None, Callable[[Samples], None]], Any]


class Listener:
    """Listens on its own thread, so slow recognition never delays or loses sound."""

    def __init__(self, detector: Detector | Callable[[Samples], float], events: Events) -> None:
        self._detector = detector
        self._events = events
        self.open_stream: OpenStream = _open_microphone
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._session = 0
        self.levels: deque[float] = deque(maxlen=64)  # How loud the latest blocks were, for the window to show.

    def start(self, session: int, microphone: str | None) -> None:
        """Raises if the microphone cannot be opened."""
        self.stop()
        blocks: queue.Queue[Samples] = queue.Queue(maxsize=_frames(30_000))
        full = threading.Event()

        def receive(block: Samples) -> None:
            self.levels.append(float(np.sqrt(np.mean(block * block))))
            try:
                blocks.put_nowait(block)
            except queue.Full:
                full.set()

        stream = self.open_stream(microphone, receive)
        try:
            stream.start()
        except BaseException:
            stream.close()
            raise
        self._session, self._stop = session, threading.Event()
        self._thread = threading.Thread(target=self._run, args=(stream, blocks, full, self._stop), name="listening")
        self._thread.start()

    def stop(self) -> None:
        """Finish the phrase in progress and close the microphone."""
        if self._thread:
            self._stop.set()
            self._thread.join()
            self._thread = None

    def change_session(self, session: int) -> None:
        """Keep listening, but let the owner recognize and refuse everything said before."""
        self._session = session

    def _run(self, stream: Any, blocks: queue.Queue[Samples], full: threading.Event, stop: threading.Event) -> None:
        session = self._session
        failure = ""
        if isinstance(self._detector, Detector):
            self._detector.reset()
        splitter = Splitter(self._detector)
        last_sound = time.monotonic()
        try:
            while not (stop.is_set() and blocks.empty()):
                try:
                    block = blocks.get(timeout=0.1)
                except queue.Empty:
                    if stop.is_set() or time.monotonic() - last_sound < NO_SOUND_SECONDS:
                        continue
                    failure = tr("The microphone stopped sending sound.")
                    break
                last_sound = time.monotonic()
                if full.is_set():
                    failure = tr("The computer could not keep up with the microphone.")
                    break
                if stop.is_set() and stream is not None:
                    stream.close()
                    stream = None
                if session != self._session:
                    session = self._session
                    splitter.discard()
                phrase, started, continues = splitter.add(block)
                if started:
                    self._events.speech_started(session, False)
                if phrase is not None:
                    self._events.speech_ended(session, phrase)
                if continues:
                    self._events.speech_started(session, True)
        except Exception as error:
            failure = tr("Listening failed: %s") % error
        finally:
            if stream is not None:
                stream.close()
        if (phrase := splitter.finish()) is not None:
            self._events.speech_ended(session, phrase)
        if failure:
            self._events.microphone_failed(session, failure)
