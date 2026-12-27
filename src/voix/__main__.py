"""Starts the app."""

import os
import sys
import traceback
import wave
from datetime import datetime
from pathlib import Path
from types import TracebackType

from PySide6.QtCore import QLocale, QLockFile, QStandardPaths, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from voix import language
from voix.audio import check_microphone, microphones
from voix.language import tr
from voix.storage import DamagedError, Storage, StorageError, copy_of
from voix.system import MAC, installed
from voix.ui.dialogs import moment
from voix.ui.window import Window


def _check(recording: str, answer: str, device: str) -> int:
    """Recognizes a 16 kHz recording without a window. The installer is tested with it."""
    import numpy as np

    from voix.recognition import Engine, Vocabulary

    with wave.open(recording) as file:
        samples = np.frombuffer(file.readframes(file.getnframes()), np.int16).astype(np.float32) / np.float32(32768)
    engine = Engine(installed() / "models", device == "gpu")
    guesses = engine.recognize(samples, Vocabulary([])).guesses
    Path(answer).write_text("\n".join([engine.gpu_failure, *guesses]), encoding="utf-8")
    return 0


def _check_microphones() -> int:
    """Whether the packed app can reach the sound system. Does not turn a microphone on."""
    try:
        if microphones():
            check_microphone()
    except Exception:
        return 1
    return 0


def _log_errors(path: Path) -> None:
    """The installed app has no console, so unexpected errors go to a file beside the records."""

    def write(kind: type[BaseException], error: BaseException, trace: TracebackType | None) -> None:
        with path.open("a", encoding="utf-8") as log:
            log.write(
                f"{datetime.now():%Y-%m-%d %H:%M:%S}\n{''.join(traceback.format_exception(kind, error, trace))}\n"
            )
        if sys.stderr:  # pyright: ignore[reportUnnecessaryComparison]
            sys.__excepthook__(kind, error, trace)

    sys.excepthook = write


def _open(path: Path) -> Storage | None:
    """Offers the copy if the records file is damaged. None: the user would rather close VoIx."""
    try:
        return Storage(path)
    except DamagedError as error:
        copy = copy_of(path)
        if not copy.exists():
            raise
        question = QMessageBox(QMessageBox.Icon.Warning, "GeneoGraph VoIx", str(error))
        made = moment(datetime.fromtimestamp(copy.stat().st_mtime).isoformat())
        question.setInformativeText(
            tr("VoIx has a copy from %s. Later changes would be missing. The damaged file is kept.") % made
        )
        restore = question.addButton(tr("Restore the copy"), QMessageBox.ButtonRole.AcceptRole)
        question.addButton(tr("Close VoIx"), QMessageBox.ButtonRole.RejectRole)
        question.exec()
        if question.clickedButton() is not restore:
            return None
        Storage.recover(path)
        return Storage(path)


def main() -> int:
    if sys.argv[1:2] == ["--check"]:
        return _check(*sys.argv[2:5])
    if sys.argv[1:] == ["--check-microphones"]:
        return _check_microphones()
    app = QApplication(sys.argv)
    if MAC:
        app.styleHints().setTabFocusBehavior(Qt.TabFocusBehavior.TabFocusAllControls)  # Usually only text fields.
    else:  # A Mac takes the icon from the app itself.
        app.setWindowIcon(QIcon(str(Path(__file__).with_name("assets") / "app.ico")))
    app.setStyle("Fusion")  # The Windows style ignores parts of the palette.
    app.setOrganizationName("GeneoGraph")
    app.setApplicationName("VoIx")
    # VOIX_DATA keeps test records apart from real ones.
    standard = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    folder = Path(os.environ.get("VOIX_DATA") or standard)
    language.use(QLocale.system().name()[:2])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        _log_errors(folder / "errors.log")
        lock = QLockFile(str(folder / "voix.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            raise StorageError(tr("VoIx is already open."))
        storage = _open(folder / "voix.db")
        if storage is None:
            return 1
    except (OSError, StorageError) as error:
        QMessageBox.critical(None, "GeneoGraph VoIx", str(error))
        return 1
    language.use(storage.setting("language") or language.current())
    window = Window(storage)
    window.show()
    try:
        return app.exec()
    finally:
        storage.close()


if __name__ == "__main__":
    sys.exit(main())
