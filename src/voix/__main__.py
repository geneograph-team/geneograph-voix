"""Starts the app."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox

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
    try:
        folder.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(folder / "voix.lock"))
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            raise StorageError("VoIx is already open.")
        storage = Storage(folder / "voix.db")
    except (OSError, StorageError) as error:
        QMessageBox.critical(None, "GeneoGraph VoIx", str(error))
        return 1
    window = Window(storage)
    window.show()
    try:
        return app.exec()
    finally:
        storage.close()


if __name__ == "__main__":
    sys.exit(main())
