"""Starts the app."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, QLockFile, QStandardPaths, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from voix import language
from voix.language import tr
from voix.storage import Storage, StorageError
from voix.ui.window import Window


def main() -> int:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # The Windows style ignores parts of the palette.
    app.setOrganizationName("GeneoGraph")
    app.setApplicationName("VoIx")
    # VOIX_DATA keeps test records apart from real ones.
    standard = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    folder = Path(os.environ.get("VOIX_DATA") or standard)
    language.use(QLocale.system().name()[:2])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(folder / "voix.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            raise StorageError(tr("VoIx is already open."))
        storage = Storage(folder / "voix.db")
    except (OSError, StorageError) as error:
        QMessageBox.critical(None, "GeneoGraph VoIx", str(error))
        return 1
    windows: list[Window] = []

    def show() -> None:
        """Also replaces the window after a change of language or text size."""
        language.use(storage.setting("language") or QLocale.system().name()[:2])
        app.setQuitOnLastWindowClosed(False)
        for old in windows:
            old.close()
            old.deleteLater()
        windows[:] = [Window(storage)]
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
