"""Starts the app."""

import os
import sys
import traceback
import wave
from datetime import datetime
from pathlib import Path
from types import TracebackType

from PySide6.QtCore import QLibraryInfo, QLocale, QLockFile, QStandardPaths, QTimer, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from voix import language
from voix.language import tr
from voix.storage import Storage, StorageError
from voix.tables import Table
from voix.ui.window import Window


def _check(recording: str, answer: str, device: str) -> int:
    """Recognizes a 16 kHz recording without a window. The installer is tested with it."""
    import numpy as np

    from voix.recognition import Engine, Vocabulary

    with wave.open(recording) as file:
        samples = np.frombuffer(file.readframes(file.getnframes()), np.int16).astype(np.float32) / np.float32(32768)
    engine = Engine(Path(sys.executable).parent / "models", device == "gpu")
    guesses = engine.recognize(samples, Vocabulary([])).guesses
    Path(answer).write_text("\n".join([engine.gpu_failure, *guesses]), encoding="utf-8")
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


def main() -> int:
    if sys.argv[1:2] == ["--check"]:
        return _check(*sys.argv[2:5])
    app = QApplication(sys.argv)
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
        storage = Storage(folder / "voix.db")
    except (OSError, StorageError) as error:
        QMessageBox.critical(None, "GeneoGraph VoIx", str(error))
        return 1
    windows: list[Window] = []
    opened: dict[str, Table] = {}
    qt_texts = QTranslator()  # Buttons and menus that Qt itself provides.

    def show() -> None:
        """Also replaces the window after a change of language or text size."""
        language.use(storage.setting("language") or QLocale.system().name()[:2])
        app.removeTranslator(qt_texts)
        if qt_texts.load(f"qtbase_{language.current()}", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(qt_texts)
        app.setQuitOnLastWindowClosed(False)
        for old in windows:
            old.close()
            old.deleteLater()
        windows[:] = [Window(storage, opened=opened)]
        windows[0].rebuild.connect(lambda: QTimer.singleShot(0, show))
        windows[0].show()
        app.setQuitOnLastWindowClosed(True)

    show()
    try:
        return app.exec()
    finally:
        storage.close()


if __name__ == "__main__":
    sys.exit(main())
