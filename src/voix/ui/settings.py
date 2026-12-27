"""The settings window. Nothing changes until the user saves."""

from collections.abc import Callable, Iterable, Mapping, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from voix import updates
from voix.language import LANGUAGES, tr

DEFAULTS = {
    "theme": "system",
    "size": "usual",
    "microphone": "",
    "device": "cpu",
    "hints": "normal",
    "learn": "no",
    "updates": "no",
    "models": "",
}


class SettingsDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        values: Mapping[str, str],
        microphones: Sequence[str],
        microphone_problem: str,
        check_updates: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Settings"))
        self.setMinimumSize(720, 430)
        self._values = values
        self._choices: dict[str, QComboBox] = {}
        self._ticks: dict[str, QCheckBox] = {}

        look = QFormLayout()
        look.addRow(tr("Language"), self._choice("language", LANGUAGES.items()))
        themes = (("system", tr("System")), ("light", tr("Light")), ("dark", tr("Dark")))
        look.addRow(tr("Theme"), self._choice("theme", themes))
        sizes = (("usual", tr("Usual")), ("large", tr("Large")), ("very large", tr("Very large")))
        look.addRow(tr("Text size"), self._choice("size", sizes))

        dictation = QFormLayout()
        chosen = values["microphone"]
        names = [("", tr("Windows default")), *((name, name) for name in microphones)]
        if chosen and chosen not in microphones:
            names.append((chosen, tr("%s (not connected)") % chosen))
        dictation.addRow(tr("Microphone"), self._choice("microphone", names))
        if microphone_problem or not microphones:
            text = tr("Microphones cannot be listed: %s") % microphone_problem if microphone_problem else ""
            dictation.addRow("", self._note(text or tr("Windows reports no microphone."), warning=True))
        devices = (("cpu", tr("Processor")), ("gpu", tr("Graphics card")))
        dictation.addRow(tr("Recognize speech with"), self._choice("device", devices))
        strengths = (("normal", tr("Normal")), ("strong", tr("Strong")))
        dictation.addRow(tr("Glossary strength"), self._choice("hints", strengths))
        dictation.addRow("", self._note(tr("Strong fixes more names, but may change a correct one.")))
        dictation.addRow("", self._tick("learn", tr("Learn names I approve")))
        self.models = QLineEdit(values["models"])
        self.models.setReadOnly(True)
        change = QPushButton(tr("Change…"))
        change.setAutoDefault(False)
        change.clicked.connect(self._choose_models)
        models = QHBoxLayout()
        models.addWidget(self.models, 1)
        models.addWidget(change)
        dictation.addRow(tr("Speech models folder"), models)

        program = QVBoxLayout()
        name = QLabel(f"GeneoGraph VoIx {updates.current_version()}")
        name.setObjectName("title")
        check = QPushButton(tr("Check for updates now"))
        check.setAutoDefault(False)
        check.clicked.connect(lambda: check_updates())
        self.found = self._note("")
        row = QHBoxLayout()
        row.addWidget(check)
        row.addWidget(self.found, 1)
        texts = (
            tr(
                "Free and open-source software under the GPL-3.0 license. Your records and voice stay on this computer."
            ),
            tr("Speech recognition: GigaAM v4 by Sber. Speech detection: Silero VAD. Window: Qt."),
        )
        program.addWidget(name)
        for text in texts:
            program.addWidget(self._note(text))
        program.addSpacing(10)
        program.addWidget(self._tick("updates", tr("Check for updates at each start")))
        program.addLayout(row)
        program.addStretch()

        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setAccessibleName(tr("Sections"))
        self.sections.setFixedWidth(170)
        pages = QStackedWidget()
        for title, content in ((tr("Interface"), look), (tr("Dictation"), dictation), (tr("Program"), program)):
            page = QWidget()
            page.setLayout(content)
            content.setContentsMargins(18, 4, 4, 4)
            content.setSpacing(12)
            self.sections.addItem(title)
            pages.addWidget(page)
        self.sections.currentRowChanged.connect(pages.setCurrentIndex)
        self.sections.setCurrentRow(0)

        buttons = QDialogButtonBox()
        buttons.addButton(tr("Save"), QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        middle = QHBoxLayout()
        middle.addWidget(self.sections)
        middle.addWidget(pages, 1)
        layout = QVBoxLayout(self)
        layout.addLayout(middle, 1)
        layout.addWidget(buttons)

    def changes(self) -> dict[str, str]:
        """Only what differs from before."""
        now = {name: str(choice.currentData()) for name, choice in self._choices.items()}
        now |= {name: "yes" if tick.isChecked() else "no" for name, tick in self._ticks.items()}
        now["models"] = self.models.text()
        return {name: value for name, value in now.items() if value != self._values[name]}

    def choose(self, name: str, value: str) -> None:
        self._choices[name].setCurrentIndex(self._choices[name].findData(value))

    def _choice(self, name: str, options: Iterable[tuple[str, str]]) -> QComboBox:
        box = QComboBox()
        for value, label in options:
            box.addItem(label, value)
        box.setCurrentIndex(max(0, box.findData(self._values[name])))
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(24)
        self._choices[name] = box
        return box

    def _tick(self, name: str, label: str) -> QCheckBox:
        tick = QCheckBox(label)
        tick.setChecked(self._values[name] == "yes")
        self._ticks[name] = tick
        return tick

    def _note(self, text: str, warning: bool = False) -> QLabel:
        note = QLabel(text)
        note.setObjectName("small")
        note.setProperty("warning", "true" if warning else "false")
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        return note

    def _choose_models(self) -> None:
        title = tr("Choose the folder that contains gigaam-v4 and silero-vad")
        if folder := QFileDialog.getExistingDirectory(self, title, self.models.text()):
            self.models.setText(folder)
