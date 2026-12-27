"""The dialog for one column."""

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from voix.language import tr
from voix.tables import Column, Kind
from voix.ui.parts import Problem, drop_down, label, roomy


class ColumnDialog(QDialog):
    """Stays open with the reason when the table refuses the column."""

    def __init__(self, parent: QWidget, title: str, column: Column, save: Callable[[Column], None]) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(480)
        self._column, self._save = column, save
        self.label = QLineEdit(column.label)
        self.label.selectAll()
        self.kind = drop_down()
        kinds: tuple[tuple[Kind, str], ...] = (
            ("text", tr("Text")),
            ("name", tr("Personal name")),
            ("date", tr("Date")),
            ("number", tr("Number")),
            ("sex", tr("Sex")),
            ("row_number", tr("Counter: all records")),
            ("male_number", tr("Counter: men")),
            ("female_number", tr("Counter: women")),
        )
        self._kinds = [kind for kind, _ in kinds]
        self.kind.addItems([text for _, text in kinds])
        self.kind.setCurrentIndex(self._kinds.index(column.kind))
        self.start = QSpinBox()
        self.start.setRange(0, 999_999)
        self.start.setValue(column.start)
        self.append = QCheckBox(tr("Add phrases instead of replacing, until I press Enter"))
        self.append.setChecked(column.append)
        self.dictate = QCheckBox(tr("Fill this column by dictation"))
        self.dictate.setChecked(column.dictate or column.counter)
        self.about = label("", "small")
        self.problem = Problem()
        buttons = QDialogButtonBox()
        save_button = buttons.addButton(tr("Save"), QDialogButtonBox.ButtonRole.AcceptRole)
        save_button.setDefault(True)
        save_button.setObjectName("primary")
        buttons.addButton(tr("Cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._form = form = QFormLayout()
        form.setSpacing(12)
        form.addRow(tr("Name"), self.label)
        form.addRow(tr("Type"), self.kind)
        form.addRow("", self.about)
        form.addRow(tr("Counts from"), self.start)
        form.addRow("", self.append)
        form.addRow("", self.dictate)
        layout = QVBoxLayout(self)
        roomy(layout)
        layout.addLayout(form)
        layout.addWidget(self.problem)
        layout.addStretch()
        layout.addWidget(buttons)
        self.setMinimumHeight(330)  # The rows change with the type, the window does not.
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
        self.append.setEnabled(replace(self._column, kind=kind).can_append)
        self.dictate.setEnabled(not counter)
        self.start.setEnabled(counter)
        for control in (self.append, self.dictate, self.start):
            self._form.setRowVisible(control, control.isEnabled())
        self.about.setText(
            {
                "name": tr("Every word starts with a capital letter."),
                "date": tr("A spoken date is written as 12.03.1847. The words stay among the guesses."),
                "number": tr("A spoken number is written in digits. The words stay among the guesses."),
                "sex": tr("The counters for men and women count by this column."),
                "row_number": tr("Counts the rows by itself."),
                "male_number": tr("Counts by the column of the type Sex and stays empty without it."),
                "female_number": tr("Counts by the column of the type Sex and stays empty without it."),
            }.get(kind, "")
        )

    def accept(self) -> None:
        try:
            self._save(self.column())
        except Exception as error:
            self.problem.setText(str(error))
            return
        super().accept()
