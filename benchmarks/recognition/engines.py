"""Model downloads, phrase splitting and engine runs. Each run is its own process."""

import json
import os
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

RATE = 16_000
SOURCES = {
    "gigaam-v4": (
        "istupakov/gigaam-v4-onnx",
        "8dc5855a69",
        ["config.json", "LICENSE.txt", "v4_rnnt*vocab.txt", "v4_rnnt*.int8.onnx", "v4_rnnt*.fp16.onnx"],
    ),
    "gigaam-multilingual-v2": (
        "istupakov/gigaam-multilingual-v2-onnx",
        "39b9977f67",
        ["config.json", "LICENSE.txt", "multilingual_v2_rnnt_vocab.txt"]
        + [f"multilingual_v2_rnnt_{part}.fp16.onnx" for part in ("encoder", "decoder", "joint")],
    ),
    "whisper-large-v3": ("Systran/faster-whisper-large-v3", "edaa852ec7", ["*.json", "model.bin"]),
    "silero-vad": ("istupakov/silero-vad-onnx", "4eb445749f", ["config.json", "LICENSE.txt", "silero_vad.onnx"]),
}
# name: label, folder, onnx-asr model (None = Whisper), precision, GPU
ENGINES = {
    "v4-cpu": ("GigaAM v4, CPU", "gigaam-v4", "gigaam-v4-rnnt", "int8", False),
    "v4-cpu-punct": ("GigaAM v4 punctuated, CPU", "gigaam-v4", "gigaam-v4-e2e-rnnt", "int8", False),
    "v4-gpu": ("GigaAM v4, GPU", "gigaam-v4", "gigaam-v4-rnnt", "fp16", True),
    "v4-gpu-punct": ("GigaAM v4 punctuated, GPU", "gigaam-v4", "gigaam-v4-e2e-rnnt", "fp16", True),
    "multilingual-gpu": (
        "GigaAM Multilingual v2, GPU",
        "gigaam-multilingual-v2",
        "gigaam-multilingual-v2-rnnt",
        "fp16",
        True,
    ),
    "whisper-gpu": ("Whisper Large v3, GPU", "whisper-large-v3", None, "float16", True),
}


def write_json(path: Path, value: object) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    temporary.replace(path)


def read_json(path: Path, default: object = None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def download(models: Path) -> None:
    from huggingface_hub import HfApi, snapshot_download

    for folder, (repo, revision, patterns) in SOURCES.items():
        print(f"Downloading {repo}", flush=True)
        full_revision = HfApi().model_info(repo, revision=revision).sha
        snapshot_download(repo, revision=full_revision, allow_patterns=patterns, local_dir=models / folder)
    (models / "complete").touch()


def load_audio(path: Path) -> np.ndarray:
    with wave.open(str(path)) as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("The recording must be 16 kHz mono 16-bit WAV")
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    return samples.astype(np.float32) / 32768


def split(session: Path, models: Path, pause_ms: int) -> None:
    """Find phrases, plus quieter sounds the detector would have ignored."""
    import onnx_asr

    vad = onnx_asr.load_vad("silero", models / "silero-vad", providers=["CPUExecutionProvider"])
    speech = vad.process(load_audio(session / "audio.wav"))
    common = {"min_silence_duration_ms": pause_ms, "max_speech_duration_s": 24, "speech_pad_ms": 200}
    found = list(speech.segment(threshold=0.5, min_speech_duration_ms=150, **common))
    quiet = [
        (a, b)
        for a, b in speech.segment(threshold=0.2, neg_threshold=0.1, min_speech_duration_ms=150, **common)
        if not any(a < end and start < b for start, end in found)
    ]
    spans = [(a, b, True) for a, b in found] + [(a, b, False) for a, b in quiet]
    phrases = [
        {"id": i, "start": round(a, 3), "end": round(b, 3), "found": ok} for i, (a, b, ok) in enumerate(spans)
    ]
    write_json(session / "phrases.json", {"pause_ms": pause_ms, "phrases": phrases})


def _gpu_memory_mb() -> float | None:
    try:
        command = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
        return float(subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[0])
    except (OSError, subprocess.CalledProcessError, ValueError, IndexError):
        return None


def _use_nvidia_libraries() -> None:
    libraries = [str(p) for p in Path(sys.prefix, "Lib/site-packages/nvidia").glob("*/bin")]
    os.environ["PATH"] = os.pathsep.join([*libraries, os.environ["PATH"]])


def load_gigaam(name: str, models: Path):
    """Load a GigaAM setup. Never fall back to another device."""
    import onnx_asr
    import onnxruntime

    _, folder, model_name, precision, gpu = ENGINES[name]
    onnxruntime.set_default_logger_severity(3)  # Errors only.
    if gpu:
        _use_nvidia_libraries()
        onnxruntime.preload_dlls(directory="")
    provider = "CUDAExecutionProvider" if gpu else "CPUExecutionProvider"
    model = onnx_asr.load_model(model_name, models / folder, quantization=precision, providers=[provider])
    active = model.asr._encoder.get_providers()[0]
    if active != provider:
        raise RuntimeError(f"Expected {provider}, but the engine started with {active}")
    return model


def _load(name: str, models: Path):
    """Return a function from samples to text."""
    _, folder, model_name, precision, _ = ENGINES[name]
    if model_name is None:
        _use_nvidia_libraries()
        from faster_whisper import WhisperModel

        whisper = WhisperModel(str(models / folder), device="cuda", compute_type=precision, local_files_only=True)

        def transcribe(samples: np.ndarray) -> str:
            # Decoding settings of the current test build, without its extra text filters.
            segments, _ = whisper.transcribe(
                samples,
                language="ru",
                beam_size=1,
                temperature=0.0,
                without_timestamps=True,
                condition_on_previous_text=False,
            )
            return " ".join(segment.text.strip() for segment in segments)

        return transcribe

    model = load_gigaam(name, models)
    language = {"language": "ru"} if model_name.startswith("gigaam-multilingual") else {}
    return lambda samples: model.recognize(samples, sample_rate=RATE, **language)


def run(name: str, session: Path, models: Path) -> None:
    import psutil

    audio = load_audio(session / "audio.wav")
    phrases = [p for p in read_json(session / "phrases.json")["phrases"] if p["found"]]
    memory_before = _gpu_memory_mb() if ENGINES[name][4] else None
    started = time.perf_counter()
    transcribe = _load(name, models)
    load_s = time.perf_counter() - started
    clips = [audio[int(p["start"] * RATE) : int(p["end"] * RATE)] for p in phrases]
    for clip in clips[:2]:  # The first runs also allocate memory, so they are not timed.
        transcribe(clip)
    rows = []
    for number, (phrase, clip) in enumerate(zip(phrases, clips, strict=True), 1):
        started = time.perf_counter()
        text = transcribe(clip)
        rows.append({"id": phrase["id"], "text": text, "ms": round((time.perf_counter() - started) * 1000, 1)})
        print(f"{number}/{len(phrases)}", flush=True)
    memory_after = _gpu_memory_mb() if memory_before is not None else None
    result = {
        "rows": rows,
        "load_s": round(load_s, 1),
        "ram_mb": round(psutil.Process().memory_info().peak_wset / 1e6),
        "vram_mb": round(memory_after - memory_before) if memory_after is not None else None,
    }
    (session / "results").mkdir(exist_ok=True)
    write_json(session / "results" / f"{name}.json", result)


if __name__ == "__main__":
    action, *arguments = sys.argv[1:]
    if action == "download":
        download(Path(arguments[0]))
    else:
        os.environ["HF_HUB_OFFLINE"] = "1"
        if action == "split":
            split(Path(arguments[0]), Path(arguments[1]), int(arguments[2]))
        elif action == "run":
            run(arguments[0], Path(arguments[1]), Path(arguments[2]))
        else:
            sys.exit(f"Unknown action: {action}")
