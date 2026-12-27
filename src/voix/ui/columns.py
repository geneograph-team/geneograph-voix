"""The dialog for one column."""

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QWidget,
)

from voix.tables import Column, Kind


class ColumnDialog(QDialog):
    """Stays open with the reason when the table refuses the column."""

    def __init__(self, parent: QWidget, title: str, column: Column, save: Callable[[Column], None]) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(430)
        self._column, self._save = column, save
        self.label = QLineEdit(column.label)
        self.label.selectAll()
        self.kind = QComboBox()
        kinds: tuple[tuple[Kind, str], ...] = (
            ("text", self.tr("Text")),
            ("name", self.tr("Name")),
            ("date", self.tr("Date")),
            ("number", self.tr("Number")),
            ("sex", self.tr("Sex")),
            ("row_number", self.tr("Counter: all records")),
            ("male_number", self.tr("Counter: men")),
            ("female_number", self.tr("Counter: women")),
        )
        self._kinds = [kind for kind, _ in kinds]
        self.kind.addItems([text for _, text in kinds])
        self.kind.setCurrentIndex(self._kinds.index(column.kind))
        self.start = QSpinBox()
        self.start.setRange(0, 999_999)
        self.start.setValue(column.start)
        self.append = QCheckBox(self.tr("Takes several phrases, until I press Enter"))
        self.append.setChecked(column.append)
        self.dictate = QCheckBox(self.tr("Dictation stops here"))
        self.dictate.setChecked(column.dictate or column.counter)
        self.about = QLabel()
        self.about.setObjectName("small")
        self.about.setWordWrap(True)
        self.about.setMinimumHeight(38)
        self.problem = QLabel()
        self.problem.setObjectName("small")
        self.problem.setProperty("warning", "true")
        self.problem.setWordWrap(True)
        buttons = QDialogButtonBox()
        save_button = buttons.addButton(self.tr("Save"), QDialogButtonBox.ButtonRole.AcceptRole)
        save_button.setDefault(True)
        buttons.addButton(self.tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form = QFormLayout(self)
        form.addRow(self.tr("Name"), self.label)
        form.addRow(self.tr("Type"), self.kind)
        form.addRow("", self.about)
        form.addRow(self.tr("Counts from"), self.start)
        form.addRow("", self.append)
        form.addRow("", self.dictate)
        form.addRow("", self.problem)
        form.addRow(buttons)
        self.kind.currentIndexChanged.connect(self._explain)
        self._explain()

    def column(self) -> Column:
        kind = self._kinds[self.kind.currentIndex()]
        return replace(
            self._column,
            label=self.label.text().strip(),
            kind=kind,
            start=self.start.value() if self.start.isEnabled() else 1,
            append=self.append.isEnabled() and self.append.isChecked(),
            dictate=self.dictate.isEnabled() and self.dictate.isChecked(),
        )

    def _explain(self) -> None:
        kind = self._kinds[self.kind.currentIndex()]
        counter = replace(self._column, kind=kind).counter
        self.append.setEnabled(kind in ("text", "name"))
        self.dictate.setEnabled(not counter)
        self.start.setEnabled(counter)
        self.about.setText(
            {
                "name": self.tr("Every word starts with a capital letter."),
                "date": self.tr("A spoken date is written as 12.03.1847. The words stay among the guesses."),
                "number": self.tr("A spoken number is written in digits. The words stay among the guesses."),
                "sex": self.tr("The counters for men and women count by this column."),
                "row_number": self.tr("Counts the rows by itself."),
                "male_number": self.tr("Counts by the column of the type Sex and stays empty without it."),
                "female_number": self.tr("Counts by the column of the type Sex and stays empty without it."),
            }.get(kind, "")
        )

    def accept(self) -> None:
        try:
            self._save(self.column())
        except Exception as error:
            self.problem.setText(str(error))
            return
        super().accept()
