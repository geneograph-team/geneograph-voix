"""Sets of columns for new tables. They never hold records."""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from voix.language import tr
from voix.tables import Column, Kind, default_columns, new_id


@dataclass(frozen=True, slots=True)
class Template:
    id: str  # Empty for a ready-made one.
    name: str
    columns: tuple[Column, ...]
    lists: tuple[tuple[str, ...], ...] = ()  # The glossary lists ticked for each column.


def _column(label: str, kind: Kind = "text", append: bool = False, dictate: bool = True, width: int = 120) -> Column:
    return Column(new_id(), label, kind, append, dictate, width, wrap=append)


def _counter() -> Column:
    return _column("№", "row_number", dictate=False, width=45)


def _ending() -> tuple[Column, Column]:
    return (
        _column("Страница", "number", dictate=False, width=80),
        _column("Комментарий", dictate=False, width=200),
    )


def ready_made() -> list[Template]:
    date = _column("Дата", "date", width=100)
    first, last = _column("Имя", "name"), _column("Фамилия", "name", width=130)
    sex = _column("Пол", "sex", width=50)
    marriages = (
        _counter(),
        date,
        _column("Жених", "name", width=200),
        _column("Возраст жениха", "number", width=110),
        _column("Невеста", "name", width=200),
        _column("Возраст невесты", "number", width=115),
        _column("Поручители", append=True, width=300),
        *_ending(),
    )
    deaths = (
        _counter(),
        sex,
        _column("№ М", "male_number", dictate=False, width=50),
        _column("№ Ж", "female_number", dictate=False, width=50),
        date,
        first,
        last,
        _column("Возраст", "number", width=90),
        _column("Причина смерти", width=180),
        *_ending(),
    )
    census = (
        _counter(),
        _column("Двор", "number", width=70),
        first,
        last,
        sex,
        _column("Возраст", "number", width=90),
        _column("Родство", width=140),
        *_ending(),
    )
    return [
        Template("", tr("Births"), tuple(default_columns())),
        Template("", tr("Marriages"), marriages),
        Template("", tr("Deaths"), deaths),
        Template("", tr("Census"), census),
        Template("", tr("Empty"), (_counter(), _column("Текст", width=300))),
    ]


def fresh(columns: Sequence[Column]) -> list[Column]:
    """The same columns for another table."""
    return [replace(column, id=new_id()) for column in columns]
