"""Checks a packed app with its speech models: uv run --locked packaging/check.py <program>.

It has to recognize speech made by the voice of the system, and to start with an empty records folder.
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SAID, HEARD = "Ivan Petrov", "иван петров"  # Every system has an English voice, but not always a Russian one.
SPEAK_ON_WINDOWS = """
Add-Type -AssemblyName System.Speech
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, 'Sixteen', 'Mono')
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.SetOutputToWaveFile($env:RECORDING, $format)
$voice.Speak($env:SAID)
$voice.Dispose()
"""


def speak(recording: Path) -> None:
    if sys.platform == "darwin":
        voice = ["say", "-o", str(recording), "--file-format=WAVE", "--data-format=LEI16@16000", SAID]
    else:
        voice = ["powershell", "-NoProfile", "-Command", SPEAK_ON_WINDOWS]
    subprocess.run(voice, check=True, timeout=60, env={**os.environ, "RECORDING": str(recording), "SAID": SAID})


def check_speech(program: Path, folder: Path) -> None:
    recording, answer = folder / "speech.wav", folder / "answer.txt"
    speak(recording)
    subprocess.run([str(program), "--check", str(recording), str(answer), "cpu"], check=True, timeout=120)
    guesses = answer.read_text("utf-8").split("\n")[1:]
    print("Heard:", ", ".join(guesses).encode("unicode_escape").decode())
    if HEARD not in guesses:
        sys.exit("The packed app does not recognize the test speech")


def check_start(program: Path, folder: Path) -> None:
    process = subprocess.Popen([str(program)], env={**os.environ, "VOIX_DATA": str(folder)})
    try:
        time.sleep(20)
        if process.poll() is not None:
            sys.exit(f"The packed app closed by itself: {process.returncode}")
    finally:
        process.kill()
        process.wait()
    if (log := folder / "errors.log").exists():
        sys.exit(log.read_text("utf-8"))
    if not (folder / "voix.db").exists():
        sys.exit("The packed app did not create its records")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    program: Path = parser.parse_args().program.resolve()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        check_speech(program, Path(folder))
        check_start(program, Path(folder))


if __name__ == "__main__":
    main()
