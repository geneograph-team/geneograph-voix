"""Local web page for recording a session, running the engines and reviewing the results."""

import argparse
import io
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

import scoring
from engines import ENGINES, RATE, load_audio, read_json, write_json

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[1]


class Recorder:
    """Writes the microphone to disk as it arrives, so a crash loses at most a moment."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.stream = None
        self.session = ""
        self.level = 0.0
        self.frames = 0
        self.gaps = 0
        self.error = ""

    def start(self, folder: Path, device: int | None) -> None:
        import sounddevice

        with self.lock:
            if self.stream:
                raise ValueError("Already recording")
            blocks: queue.Queue = queue.Queue()

            def receive(data, count, _time, status) -> None:
                self.gaps += bool(status.input_overflow)
                blocks.put(bytes(data))

            stream = sounddevice.RawInputStream(
                samplerate=RATE, channels=1, dtype="int16", device=device, blocksize=1600, callback=receive
            )
            folder.mkdir(parents=True)
            self.session, self.level, self.frames, self.gaps, self.error = folder.name, 0.0, 0, 0, ""
            self.stream, self.blocks = stream, blocks
            self.writer = threading.Thread(target=self._write, args=(folder / "audio.wav", blocks))
            self.writer.start()
            try:
                stream.start()
            except Exception:
                self._close()
                shutil.rmtree(folder)
                raise

    def _write(self, path: Path, blocks: queue.Queue) -> None:
        try:
            with wave.open(str(path), "wb") as audio:
                audio.setnchannels(1)
                audio.setsampwidth(2)
                audio.setframerate(RATE)
                while True:
                    try:
                        block = blocks.get(timeout=3)
                    except queue.Empty:
                        self.error = "No sound is arriving. Check the microphone. Everything so far is saved."
                        continue
                    if block is None:
                        return
                    self.error = ""
                    audio.writeframes(block)  # Also keeps the WAV header valid.
                    self.frames += len(block) // 2
                    samples = np.frombuffer(block, dtype="<i2").astype(np.float32) / 32768
                    self.level = float(np.sqrt(np.mean(samples**2)))
        except OSError as error:
            self.error = f"The recording could not be saved: {error}"

    def _close(self) -> None:
        self.stream.close()
        self.blocks.put(None)
        self.writer.join()
        self.stream = None

    def stop(self) -> None:
        with self.lock:
            if self.stream:
                self._close()

    def state(self) -> dict:
        return {
            "recording": self.stream is not None,
            "session": self.session,
            "seconds": self.frames / RATE,
            "level": self.level,
            "gaps": self.gaps,
            "error": self.error,
        }


class Processor:
    """Runs one engine at a time so their speeds do not affect each other."""

    def __init__(self, models: Path) -> None:
        self.models = models
        self.lock = threading.Lock()
        self.busy = ""
        self.step = ""
        self.process: subprocess.Popen | None = None
        self.cancelled = False
        self.error = ""

    def start(self, folder: Path, pause_ms: int) -> None:
        with self.lock:
            if self.busy:
                raise ValueError("Another session is being processed")
            self.busy, self.cancelled, self.step, self.error = folder.name, False, "Finding phrases", ""
        threading.Thread(target=self._work, args=(folder, pause_ms), daemon=True).start()

    def _run(self, label: str, *arguments: object) -> str:
        """Return an error message, or an empty string."""
        self.step = label
        with self.lock:
            if self.cancelled:
                return "Cancelled"
            self.process = subprocess.Popen(
                [sys.executable, str(HERE / "engines.py"), *map(str, arguments)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        tail: list[str] = []
        for line in self.process.stdout:
            if re.fullmatch(r"\d+/\d+", line.strip()):
                self.step = f"{label}: phrase {line.strip()}"
            elif text := line.replace("\0", "").strip():
                tail = [*tail, text][-15:]
        return "" if self.process.wait() == 0 else "\n".join(tail) or "The engine stopped unexpectedly"

    def _work(self, folder: Path, pause_ms: int) -> None:
        try:
            if not (folder / "phrases.json").exists():
                self.error = self._run("Finding phrases", "split", folder, self.models, pause_ms)
                if self.error:
                    return
            if not any(p["found"] for p in read_json(folder / "phrases.json")["phrases"]):
                return
            for name, (label, *_) in ENGINES.items():
                path = folder / "results" / f"{name}.json"
                if path.exists() and not read_json(path).get("error"):
                    continue
                error = self._run(label, "run", name, folder, self.models)
                if self.cancelled:
                    return
                if error:
                    path.parent.mkdir(exist_ok=True)
                    write_json(path, {"error": error})
        except Exception as error:  # Shown on the page; the session stays usable.
            self.error = str(error)
        finally:
            self.busy = self.step = ""

    def cancel(self) -> None:
        with self.lock:
            self.cancelled = True
            if self.process and self.process.poll() is None:
                self.process.kill()


class Tool:
    def __init__(self, data: Path) -> None:
        self.sessions = data / "sessions"
        self.sessions.mkdir(parents=True, exist_ok=True)
        self.recorder = Recorder()
        self.processor = Processor(data / "models")
        self.review_lock = threading.Lock()

    def folder(self, name: str) -> Path:
        folder = self.sessions / name
        if not re.fullmatch(r"[\w-]+", name) or not folder.is_dir():
            raise ValueError("Unknown session")
        return folder

    def results(self, folder: Path) -> dict:
        found = {name: read_json(folder / "results" / f"{name}.json") for name in ENGINES}
        return {name: result for name, result in found.items() if result}

    def session(self, folder: Path) -> dict:
        phrases = read_json(folder / "phrases.json")
        reviews = read_json(folder / "review.json", {})
        results = self.results(folder)
        with wave.open(str(folder / "audio.wav")) as audio:
            seconds = audio.getnframes() / RATE
        return {
            "name": folder.name,
            "seconds": seconds,
            "split": phrases is not None,
            "phrases": sum(p["found"] for p in phrases["phrases"]) if phrases else 0,
            "items": len(phrases["phrases"]) if phrases else 0,
            "reviewed": len(reviews),
            "done": [name for name, result in results.items() if not result.get("error")],
            "failed": {ENGINES[name][0]: r["error"] for name, r in results.items() if r.get("error")},
            "engines": len(ENGINES),
        }

    def review(self, folder: Path) -> list[dict]:
        results = [r for r in self.results(folder).values() if not r.get("error")]
        texts: dict[int, list[str]] = {}
        for result in results:
            for row in result["rows"]:
                texts.setdefault(row["id"], []).append(row["text"])
        saved = read_json(folder / "review.json", {})
        return [
            {
                **phrase,
                "options": scoring.options(phrase["id"], texts.get(phrase["id"], [])),
                "category": scoring.guess_category(texts.get(phrase["id"], [])),
                "saved": saved.get(str(phrase["id"])),
            }
            for phrase in read_json(folder / "phrases.json")["phrases"]
        ]

    def save_review(self, folder: Path, body: dict) -> None:
        phrases = {p["id"] for p in read_json(folder / "phrases.json")["phrases"]}
        right, typed = body.get("right", []), body.get("typed", "")
        if (
            body.get("id") not in phrases
            or body.get("status") not in scoring.STATUSES
            or body.get("category") not in scoring.CATEGORIES
            or not isinstance(typed, str)
            or not isinstance(right, list)
            or not all(isinstance(text, str) for text in right)
        ):
            raise ValueError("Invalid review")
        with self.review_lock:
            reviews = read_json(folder / "review.json", {})
            reviews[str(body["id"])] = {key: body.get(key) for key in ("status", "category")} | {
                "right": right,
                "typed": typed.strip(),
            }
            write_json(folder / "review.json", reviews)

    def totals(self, folder: Path) -> dict:
        phrases = read_json(folder / "phrases.json")
        totals = scoring.totals(phrases["phrases"], read_json(folder / "review.json", {}), self.results(folder))
        totals["pause_ms"] = phrases["pause_ms"]
        write_json(folder / "totals.json", totals)
        return totals | {"labels": {name: engine[0] for name, engine in ENGINES.items()}}

    def clip(self, folder: Path, start: float, end: float) -> bytes:
        with wave.open(str(folder / "audio.wav")) as audio:
            first = min(max(0, int(start * RATE)), audio.getnframes())
            audio.setpos(first)
            data = audio.readframes(max(0, min(int(end * RATE) - first, 60 * RATE)))
        output = io.BytesIO()
        with wave.open(output, "wb") as part:
            part.setnchannels(1)
            part.setsampwidth(2)
            part.setframerate(RATE)
            part.writeframes(data)
        return output.getvalue()


def microphones() -> list[dict]:
    import sounddevice

    host = sounddevice.query_hostapis(sounddevice.default.hostapi)
    return [
        {"id": i, "name": sounddevice.query_devices(i)["name"], "default": i == host["default_input_device"]}
        for i in host["devices"]
        if sounddevice.query_devices(i)["max_input_channels"] > 0
    ]


def handler(tool: Tool, port: int) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_: object) -> None:
            pass

        def send(self, body: bytes, kind: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def json(self, value: object, status: int = 200) -> None:
            self.send(json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

        def answer(self, action) -> None:
            # Other websites open in the browser must not reach the recordings.
            if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                self.json({"error": "Not allowed"}, 403)
                return
            try:
                action()
            except Exception as error:
                self.json({"error": str(error)}, 400)

        def do_GET(self) -> None:
            self.answer(self.get)

        def do_POST(self) -> None:
            self.answer(self.post)

        def get(self) -> None:
            url = urlparse(self.path)
            query = {key: values[0] for key, values in parse_qs(url.query).items()}
            if url.path == "/":
                self.send((HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/api/state":
                recorder, processor = tool.recorder.state(), tool.processor
                folders = sorted((f for f in tool.sessions.iterdir() if (f / "audio.wav").exists()), reverse=True)
                self.json(
                    {
                        "recorder": recorder,
                        "processor": {"busy": processor.busy, "step": processor.step, "error": processor.error},
                        "sessions": [
                            tool.session(f)
                            for f in folders
                            if not (recorder["recording"] and f.name == recorder["session"])
                        ],
                    }
                )
            elif url.path == "/api/level":
                self.json(tool.recorder.state())
            elif url.path == "/api/microphones":
                self.json(microphones())
            elif url.path == "/api/review":
                self.json(tool.review(tool.folder(query["session"])))
            elif url.path == "/api/totals":
                self.json(tool.totals(tool.folder(query["session"])))
            elif url.path == "/api/audio":
                folder = tool.folder(query["session"])
                self.send(tool.clip(folder, float(query["start"]), float(query["end"])), "audio/wav")
            else:
                self.json({"error": "Not found"}, 404)

        def post(self) -> None:
            if self.headers.get("X-VoIx") != "1":
                raise ValueError("Not allowed")
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/record":
                if tool.processor.busy:
                    raise ValueError("Wait for processing to finish, or cancel it")
                tool.recorder.start(tool.sessions / time.strftime("%Y-%m-%d_%H-%M-%S"), body.get("device"))
            elif self.path == "/api/stop":
                tool.recorder.stop()
            elif self.path == "/api/process":
                if tool.recorder.stream:
                    raise ValueError("Stop recording first")
                pause = int(body.get("pause_ms", 600))
                if not 200 <= pause <= 3000:
                    raise ValueError("The pause must be between 0.2 and 3 seconds")
                tool.processor.start(tool.folder(body["session"]), pause)
            elif self.path == "/api/cancel":
                tool.processor.cancel()
            elif self.path == "/api/review":
                tool.save_review(tool.folder(body["session"]), body)
            else:
                raise ValueError("Not found")
            self.json({"ok": True})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="folder for models and recordings")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--import-wav", type=Path, help="add a 16 kHz mono 16-bit WAV as a session and exit")
    options = parser.parse_args()
    data = options.data.resolve()
    if data.is_relative_to(REPOSITORY):
        sys.exit("Choose a data folder outside the repository: recordings must never be committed.")
    tool = Tool(data)
    if options.import_wav:
        load_audio(options.import_wav)
        folder = tool.sessions / time.strftime("%Y-%m-%d_%H-%M-%S_import")
        folder.mkdir()
        shutil.copyfile(options.import_wav, folder / "audio.wav")
        print(f"Added {folder.name}")
        return
    # Without this, Windows lets a second copy share the port.
    ThreadingHTTPServer.allow_reuse_address = False
    try:
        server = ThreadingHTTPServer(("127.0.0.1", options.port), handler(tool, options.port))
    except OSError:
        sys.exit(f"Port {options.port} is in use. The tool may already be running: http://127.0.0.1:{options.port}")
    address = f"http://127.0.0.1:{options.port}"
    print(f"Speech test: {address}\nClose this window or press Ctrl+C to stop.", flush=True)
    if not options.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        tool.recorder.stop()
        tool.processor.cancel()


if __name__ == "__main__":
    main()
