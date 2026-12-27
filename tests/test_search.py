import pytest

from voix.search import Search
from voix.tables import Cell, Column, Key, Row, Table

NAME, NOTE, DATE, COUNTER = "name", "note", "date", "counter"


def table(*names: str) -> Table:
    columns = [
        Column(COUNTER, "№", "row_number"),
        Column(NAME, "Имя", "name"),
        Column(NOTE, "Заметка"),
        Column(DATE, "Дата", "date", year=1847),
    ]
    rows = [Row(str(number), {NAME: Cell(name)}) for number, name in enumerate(names)]
    return Table("t", "T", columns, rows, lambda id, steps: None)


def rows(found: list[Key]) -> list[str]:
    return [row for row, _ in found]


def test_text_is_found_by_case_words_and_column() -> None:
    names = table("Иван", "Иванов", "сын иван", "Анна")
    names.set_cell(("3", NOTE), Cell("Иван"))
    assert rows(Search("иван").find(names)) == ["0", "1", "2", "3"]
    assert rows(Search("Иван", case=True).find(names)) == ["0", "1", "3"]
    assert rows(Search("иван", words=True).find(names)) == ["0", "2", "3"]
    assert Search("Иван", column=NOTE).find(names) == [("3", NOTE)]
    assert Search("").find(names) == Search("0").find(names) == []  # Neither everything nor counters.


def test_replacing_is_exact_and_one_step_to_undo() -> None:
    names = table("Иван (1)", "Иван (1) и Иван (1)", "Иван 1")
    search = Search("(1)")
    assert search.replace(names, search.find(names), r"\1 [2]") == 2
    assert [names.text((str(row), NAME)) for row in range(3)] == [
        r"Иван \1 [2]",
        r"Иван \1 [2] и Иван \1 [2]",
        "Иван 1",
    ]
    names.undo()
    assert names.text(("1", NAME)) == "Иван (1) и Иван (1)" and not names.can_undo
    assert Search("Иван 1").replace(names, [("2", NAME)], "Иван 1") == 0 and not names.can_undo
    assert Search("Иван 1").replace(names, [("2", NAME)], "") == 1 and names.cell(("2", NAME)) is None


def test_a_doubtful_value_stays_marked_and_keeps_its_guesses() -> None:
    names = table("Анна")
    names.set_cell(("0", NAME), Cell("Иван Петров", True, ("Иван Петров", "Иван Петрин", "Иван Перов")))
    Search("Иван").replace(names, [("0", NAME)], "Иоанн")
    assert names.cell(("0", NAME)) == Cell("Иоанн Петров", True, ("Иоанн Петров", "Иван Петров", "Иван Петрин"))


def test_dates_are_completed_as_when_typed() -> None:
    names = table("Анна")
    names.set_cell(("0", DATE), Cell("12.03.1847"))
    Search("12.03.1847").replace(names, [("0", DATE)], "13.03")
    assert names.text(("0", DATE)) == "13.03.1847"


def test_a_failed_save_changes_nothing() -> None:
    def fail(*_: object) -> None:
        raise OSError("full")

    names = Table("t", "T", [Column(NAME, "Имя")], [Row("0", {NAME: Cell("Анна")})], fail)
    with pytest.raises(OSError):
        Search("Анна").replace(names, [("0", NAME)], "Ханна")
    assert names.text(("0", NAME)) == "Анна"
