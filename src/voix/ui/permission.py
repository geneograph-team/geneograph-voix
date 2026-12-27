"""Whether macOS lets the app hear the microphone. Without permission it sends silence instead of an error."""

import sys
from collections.abc import Callable

from PySide6.QtCore import QCoreApplication, QMicrophonePermission, QObject, Qt

from voix.system import MAC

SETTINGS = "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone"


def ask_microphone(context: QObject, answer: Callable[[bool], None]) -> None:
    """Answers at once, or after the user has decided if macOS has never asked."""
    app = QCoreApplication.instance()
    if not MAC or app is None:
        answer(True)
        return
    permission = QMicrophonePermission()
    # Only the packed app can ask. From a terminal, macOS asks for the terminal when the microphone opens.
    if app.checkPermission(permission) == Qt.PermissionStatus.Undetermined and getattr(sys, "frozen", False):
        app.requestPermission(
            permission, context, lambda *_: answer(app.checkPermission(permission) == Qt.PermissionStatus.Granted)
        )
    else:
        answer(app.checkPermission(permission) != Qt.PermissionStatus.Denied)
