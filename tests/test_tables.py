from dataclasses import replace

import pytest

from voix.tables import Cell, Column, Row, SetCell, Table

ROW, SEX, MEN, WOMEN, NAME, LONG, NOTE = (
    Column("n", "№", "row_number", dictate=False),
    Column("sex", "Пол", "sex"),
    Column("m", "№ М", "male_number", dictate=False),
    Column("w", "№ Ж", "female_number", dictate=False),
    Column("name", "Имя"),
    Column("long", "Восприемники", append=True),
    Column("note", "Комментарий", dictate=False),
)


def make(rows: int = 3) -> Table:
    columns = [ROW, SEX, MEN, WOMEN, NAME, LONG, NOTE]
    return Table("t", "Test", columns, [Row(f"r{i}") for i in range(rows)], lambda table, steps: None)


def test_undo_and_redo_restore_values_marks_and_rows() -> None:
    table = make()
    guess = Cell("Бережников", True, ("Бережников", "Вережников"))
    table.set_cell(("r0", "name"), guess)
    assert table.choose(("r0", "name"), 1)
    assert table.cell(("r0", "name")) == Cell("Вережников", False, guess.alternatives)
    table.remove_rows(["r0", "r2"])
    assert [row.id for row in table.rows] == ["r1"]

    table.undo()
    assert [row.id for row in table.rows] == ["r0", "r1", "r2"]
    change = table.undo()
    assert change and change.focus == ("r0", "name")
    assert table.cell(("r0", "name")) == guess
    table.undo()
    assert table.cell(("r0", "name")) is None and not table.can_undo
    for _ in range(3):
        table.redo()
    assert [row.id for row in table.rows] == ["r1"] and not table.can_redo


def test_a_new_edit_clears_redo_and_an_unchanged_value_is_no_edit() -> None:
    table = make()
    table.set_cell(("r0", "name"), Cell("Анна"))
    table.undo()
    table.set_cell(("r0", "name"), Cell("Марфа"))
    assert not table.can_redo
    revision = table.revision(("r0", "name"))
    table.set_cell(("r0", "name"), Cell("Марфа"))
    assert table.revision(("r0", "name")) == revision


def test_a_failed_save_changes_nothing() -> None:
    table = make()
    table.set_cell(("r0", "name"), Cell("Анна"))

    def fail(table: str, steps: object) -> None:
        raise OSError("disk full")

    table._save = fail  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(OSError):
        table.set_cell(("r0", "name"), Cell("Марфа"))
    with pytest.raises(OSError):
        table.undo()
    assert table.text(("r0", "name")) == "Анна" and table.can_undo and not table.can_redo


def test_counters_follow_the_sex_column_only() -> None:
    table = make(4)
    for row, sex in enumerate(["Ж", "м.", "?"]):
        table.set_cell((f"r{row}", "sex"), Cell(sex))
    table.set_cell(("r3", "name"), Cell("Анна"))
    assert [table.text((f"r{i}", "n")) for i in range(4)] == ["1", "2", "3", "4"]
    assert [table.text((f"r{i}", "m")) for i in range(4)] == ["", "1", "", ""]
    assert [table.text((f"r{i}", "w")) for i in range(4)] == ["1", "", "", ""]
    with pytest.raises(ValueError):
        table.set_cell(("r0", "m"), Cell("7"))


def test_next_field_skips_counters_and_notes() -> None:
    table = make(2)
    assert table.next_field(("r0", "sex")) == ("r0", "name")
    assert table.next_field(("r0", "long")) == ("r1", "sex")
    assert table.next_field(("r0", "note")) == ("r1", "sex")
    assert table.next_field(("r1", "long")) is None
    assert table.next_field(("r1", "sex"), backwards=True) == ("r0", "long")
    assert table.next_field(("r0", "sex"), backwards=True) is None


def test_changes_are_reported_after_they_are_applied() -> None:
    table = make()
    seen: list[tuple[object, str]] = []
    table.changed = lambda steps: seen.append((steps[0], table.text(("r0", "name"))))
    table.set_cell(("r0", "name"), Cell("Анна"))
    assert seen == [(SetCell("r0", "name", None, Cell("Анна")), "Анна")]


def test_changes_that_would_break_a_table_are_refused() -> None:
    table = make()
    table.set_cell(("r0", "note"), Cell("лист порван"))
    refused = [
        lambda: table.insert_columns(0, Column("x", " ")),
        lambda: table.insert_columns(0, Column("x", "имя")),
        lambda: table.insert_columns(0, Column("x", "Пол матери", "sex")),
        lambda: table.change_column(replace(LONG, kind="male_number")),
        lambda: table.remove_column("w") or table.change_column(replace(NOTE, kind="female_number")),
    ]
    for change in refused:
        with pytest.raises(ValueError):
            change()
    for column in ("sex", "name"):
        table.remove_column(column)
    with pytest.raises(ValueError):
        table.remove_column("long")
    with pytest.raises(ValueError):
        table.change_column(replace(LONG, dictate=False))
    assert table.text(("r0", "note")) == "лист порван"


def test_a_new_width_survives_undo_of_another_change() -> None:
    table = make()
    table.change_column(replace(NAME, label="Имя младенца"))
    table.set_width("name", 333)
    table.undo()
    assert (table.column("name").label, table.column("name").width) == ("Имя", 333)


def test_the_numbers_of_a_counter_stay_when_it_becomes_editable() -> None:
    columns = [Column("n", "№", "row_number", dictate=False, start=5), Column("name", "Имя", "name")]
    table = Table("t", "Test", columns, [Row(f"r{i}") for i in range(3)], lambda table, steps: None)
    table.set_cells({("r0", "name"): Cell("Анна"), ("r1", "name"): Cell("Иван")})
    table.change_column(replace(columns[0], kind="number"))
    assert [table.text((f"r{i}", "n")) for i in range(3)] == ["5", "6", ""]
    table.set_cell(("r1", "n"), Cell("7"))
    table.undo()
    table.undo()
    assert table.column("n").counter and table.text(("r1", "n")) == "6"
