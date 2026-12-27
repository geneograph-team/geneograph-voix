"""The settings window. Every change applies at once."""

from collections.abc import Callable, Iterable, Sequence

from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from voix import updates
from voix.language import LANGUAGES, tr
from voix.system import MAC, installed
from voix.ui.icons import icon
from voix.ui.palette import Palette
from voix.ui.parts import Line, Switch, card, drop_down, label

DEFAULTS = {
    "theme": "system",
    "size": "usual",
    "microphone": "",
    "device": "cpu",
    "hints": "normal",
    "learn": "yes",
    "digits": "yes",
    "marks": "yes",
    "updates": "no",
    "models": "",
}
REDRAWN = ("language", "size", "theme")  # Changing these shows the window anew.


class SettingsDialog(QDialog):
    def __init__(
        self,
        parent: QWidget,
        values: dict[str, str],
        microphones: Sequence[str],
        microphone_problem: str,
        apply: Callable[[dict[str, str]], str],
        check_updates: Callable[[], None],
        look: Callable[[], tuple[Palette, float]],
    ) -> None:
        """Applying returns why a value cannot be used, or nothing. The look is the colors and the text scale."""
        super().__init__(parent)
        self._values = values
        self._microphones, self._microphone_problem = microphones, microphone_problem
        self._apply, self._check_updates, self._look = apply, check_updates, look
        self.controls: dict[str, QWidget] = {}
        self.lines: dict[str, Line] = {}
        self._outside = QVBoxLayout(self)
        self._outside.setContentsMargins(0, 0, 0, 0)
        self._body = QWidget()
        self._build(0)
        scale = look()[1]
        self.resize(round(820 * scale), round(640 * scale))
        self.setMinimumSize(round(700 * scale), 420)

    def _build(self, section: int) -> None:
        colors, scale = self._look()
        self.setWindowTitle(tr("Settings"))
        old, self._body = self._body, QWidget()
        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setAccessibleName(tr("Sections"))
        self.sections.setFixedWidth(round(200 * scale))
        self.sections.setIconSize(QSize(18, 18))
        pages = QStackedWidget()
        for symbol, title, groups in (
            ("interface", tr("Interface"), self._interface()),
            ("microphone", tr("Dictation"), self._dictation()),
            ("about", tr("About"), self._about()),
        ):
            self.sections.addItem(QListWidgetItem(icon(symbol, colors.text_secondary, colors.on_selected), title))
            pages.addWidget(self._page(title, groups))
        self.sections.currentRowChanged.connect(pages.setCurrentIndex)
        self.sections.setCurrentRow(section)

        close = QPushButton(tr("Close"))
        close.setObjectName("primary")
        close.setDefault(True)
        close.clicked.connect(self.accept)
        ending = QWidget()
        ending.setObjectName("ending")
        ending.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        foot = QHBoxLayout(ending)
        foot.setContentsMargins(20, 12, 20, 12)
        foot.addWidget(label(tr("Changes apply at once"), "small"), 1)
        foot.addWidget(close)
        middle = QHBoxLayout()
        middle.setSpacing(0)
        middle.addWidget(self.sections)
        middle.addWidget(pages, 1)
        layout = QVBoxLayout(self._body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(middle, 1)
        layout.addWidget(ending)
        self._outside.addWidget(self._body)
        old.hide()
        old.deleteLater()

    def _page(self, title: str, groups: Iterable[tuple[str, Sequence[Line]]]) -> QScrollArea:
        page = QWidget()
        page.setObjectName("page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(8)
        layout.addWidget(label(title, "heading"))
        for name, lines in groups:
            layout.addSpacing(6)
            layout.addWidget(label(name, "group"))
            layout.addWidget(card(*lines))
        layout.addStretch()
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        area.setWidget(page)
        return area

    # The three pages

    def _interface(self) -> list[tuple[str, list[Line]]]:
        themes = (("system", tr("System")), ("light", tr("Light")), ("dark", tr("Dark")))
        sizes = (("usual", tr("Usual")), ("large", tr("Large")), ("very large", tr("Very large")))
        follows = tr("System follows macOS.") if MAC else tr("System follows Windows.")
        spoken = tr("Your records and the dictation stay in Russian.")
        return [
            (tr("Language"), [self._choice("language", tr("Interface language"), spoken, LANGUAGES.items())]),
            (
                tr("Appearance"),
                [
                    self._choice("theme", tr("Theme"), follows, themes),
                    self._choice("size", tr("Text size"), tr("Also changes the table and the guesses."), sizes),
                ],
            ),
        ]

    def _dictation(self) -> list[tuple[str, list[Line]]]:
        chosen = self._values["microphone"]
        names = [
            ("", tr("macOS default") if MAC else tr("Windows default")),
            *((name, name) for name in self._microphones),
        ]
        if chosen and chosen not in self._microphones:
            names.append((chosen, tr("%s (not connected)") % chosen))
        usual = (
            tr("macOS default follows the sound settings of macOS.")
            if MAC
            else tr("Windows default follows the sound settings of Windows.")
        )
        microphone = self._choice("microphone", tr("Input"), usual, names)
        if self._microphone_problem:
            microphone.say(tr("Microphones cannot be listed: %s") % self._microphone_problem, problem=True)
        elif not self._microphones:
            nothing = tr("macOS reports no microphone.") if MAC else tr("Windows reports no microphone.")
            microphone.say(nothing, problem=True)
        strengths = (("normal", tr("Normal")), ("strong", tr("Strong")))
        strong = tr("Strong fixes more names, but may change a correct one.")
        approved = tr(
            "Names you type, pick from the guesses or accept with Enter are added to a list for their column."
        )
        digits = tr("Columns of the type Date or Number always do.")
        marks = tr("Say запятая, точка, двоеточие, тире, дефис, открыть скобку, закрыть скобку. Also in names.")
        devices = (("cpu", tr("Processor")), ("gpu", tr("Graphics card")))
        faster = tr("A graphics card can be about twice as fast, with about the same accuracy.")
        change = QPushButton(tr("Change…"))
        change.setAutoDefault(False)
        change.clicked.connect(self._choose_models)
        folder = Line(tr("Speech models folder"), self._values["models"] or tr("Not chosen yet"), change)
        self.lines["models"] = folder
        if MAC:  # Speech runs on the processor only, so there is nothing to choose.
            recognition = [folder]
            self.lines["device"] = folder  # News about loading the speech models.
        else:
            recognition = [self._choice("device", tr("Recognize speech with"), faster, devices), folder]
        return [
            (tr("Microphone"), [microphone]),
            (
                tr("Names"),
                [
                    self._choice("hints", tr("Glossary strength"), strong, strengths),
                    self._switch("learn", tr("Learn names I approve"), approved),
                ],
            ),
            (
                tr("Text columns"),
                [
                    self._switch("digits", tr("Write numbers and dates in digits"), digits),
                    self._switch("marks", tr("Write spoken punctuation as marks"), marks),
                ],
            ),
            (tr("Recognition"), recognition),
        ]

    def _about(self) -> list[tuple[str, list[Line]]]:
        self.check = QPushButton(tr("Check now"))
        self.check.setAutoDefault(False)
        self.check.clicked.connect(self._look_for_updates)
        version = tr("Version %s") % updates.current_version()
        self.lines["found"] = Line(version, tr("VoIx uses the internet only to check for updates."), self.check)
        page = QPushButton(tr("Open the page"))
        page.setAutoDefault(False)
        page.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(updates.PROJECT)))
        nothing = tr("Nothing is downloaded or installed by itself.")
        licenses = installed() / "licenses"  # Only the installed app has them.
        show = None
        if licenses.is_dir():
            show = QPushButton(tr("Licenses"))
            show.setAutoDefault(False)
            show.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(licenses))))
        built = tr("GPL-3.0 license. Built with GigaAM v4 by Sber, Silero VAD and Qt.")
        return [
            (tr("Updates"), [self.lines["found"], self._switch("updates", tr("Check at each start"), nothing)]),
            (
                "GeneoGraph VoIx",
                [
                    Line(tr("Private by design"), tr("Your records and voice stay on this computer."), None),
                    Line(tr("Free and open source"), built, show),
                    Line(tr("VoIx on GitHub"), tr("Downloads, source code and reporting problems."), page),
                ],
            ),
        ]

    # Changes

    def report(self, name: str, text: str, problem: bool = True) -> None:
        """Show news about a setting below its name."""
        self.lines[name].say(text, problem)

    def _look_for_updates(self) -> None:
        self.check.setEnabled(False)  # Until the answer is shown.
        self.report("found", tr("Looking for updates…"), problem=False)
        self._check_updates()

    def show_updates(self, text: str, problem: bool = False, good: bool = False) -> None:
        self.check.setEnabled(True)
        self.lines["found"].say(text, problem, good)

    def choose(self, name: str, value: str) -> None:
        box = self.controls[name]
        assert isinstance(box, QComboBox)
        box.setCurrentIndex(box.findData(value))

    def _change(self, name: str, value: str) -> None:
        if value == self._values[name]:
            return
        self.report(name, "")
        problem = self._apply({name: value})
        if problem:
            self.report(name, problem)
            control = self.controls.get(name)
            if isinstance(control, QComboBox):
                self.choose(name, self._values[name])
            elif isinstance(control, Switch):
                control.setChecked(self._values[name] == "yes")
            return
        self._values[name] = value
        if name in REDRAWN:
            QTimer.singleShot(0, self, lambda: self._redraw(name))  # Not while its control still handles the click.

    def _redraw(self, name: str) -> None:
        self._build(self.sections.currentRow())
        self.controls[name].setFocus()

    def _choice(self, name: str, title: str, hint: str, options: Iterable[tuple[str, str]]) -> Line:
        box = drop_down()
        for value, text in options:
            box.addItem(text, value)
        box.setCurrentIndex(max(0, box.findData(self._values[name])))
        box.setAccessibleName(title)
        box.setFixedWidth(round((260 if name == "microphone" else 210) * self._look()[1]))
        box.setToolTip(box.currentText() if name == "microphone" else "")  # Long names are cut.

        def chosen(_: int) -> None:
            self._change(name, str(box.currentData()))

        box.currentIndexChanged.connect(chosen)
        return self._line(name, title, hint, box)

    def _switch(self, name: str, title: str, hint: str) -> Line:
        switch = Switch(title)
        switch.setChecked(self._values[name] == "yes")

        def switched(on: bool) -> None:
            self._change(name, "yes" if on else "no")

        switch.toggled.connect(switched)
        return self._line(name, title, hint, switch)

    def _line(self, name: str, title: str, hint: str, control: QWidget) -> Line:
        self.controls[name] = control
        self.lines[name] = Line(title, hint, control)
        return self.lines[name]

    def _choose_models(self) -> None:
        title = tr("Choose the folder that contains gigaam-v4 and silero-vad")
        if folder := QFileDialog.getExistingDirectory(self, title, self._values["models"]):
            line = self.lines["models"]
            before, line.usual = line.usual, folder
            self._change("models", folder)
            if self._values["models"] != folder:
                line.usual = before
