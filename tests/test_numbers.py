"""The spoken forms are built here independently of the app's own tables."""

import calendar

import pytest

from voix.numbers import add_year, number, write_date, write_number, write_text
from voix.recognition import Result, Vocabulary

UNITS = ["один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять"]
TEENS = [
    "десять",
    "одиннадцать",
    "двенадцать",
    "тринадцать",
    "четырнадцать",
    "пятнадцать",
    "шестнадцать",
    "семнадцать",
    "восемнадцать",
    "девятнадцать",
]
TENS = ["двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто"]
HUNDREDS = ["сто", "двести", "триста", "четыреста", "пятьсот", "шестьсот", "семьсот", "восемьсот", "девятьсот"]
UNITS_OF = ["первого", "второго", "третьего", "четвёртого", "пятого", "шестого", "седьмого", "восьмого", "девятого"]
TEENS_OF = [
    "десятого",
    "одиннадцатого",
    "двенадцатого",
    "тринадцатого",
    "четырнадцатого",
    "пятнадцатого",
    "шестнадцатого",
    "семнадцатого",
    "восемнадцатого",
    "девятнадцатого",
]
TENS_OF = [
    "двадцатого",
    "тридцатого",
    "сорокового",
    "пятидесятого",
    "шестидесятого",
    "семидесятого",
    "восьмидесятого",
    "девяностого",
]
HUNDREDS_OF = [
    "сотого",
    "двухсотого",
    "трёхсотого",
    "четырёхсотого",
    "пятисотого",
    "шестисотого",
    "семисотого",
    "восьмисотого",
    "девятисотого",
]
MONTHS = [
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
]


def thousands(value: int) -> list[str]:
    if value == 0:
        return []
    if value == 1:
        return ["тысяча"]
    count = {1: "одна", 2: "две"}.get(value, UNITS[value - 1])
    return [count, "тысячи" if value < 5 else "тысяч"]


def cardinal(value: int) -> str:
    words = thousands(value // 1000)
    rest = value % 1000
    if rest >= 100:
        words.append(HUNDREDS[rest // 100 - 1])
    rest %= 100
    if 10 <= rest < 20:
        words.append(TEENS[rest - 10])
    else:
        if rest >= 20:
            words.append(TENS[rest // 10 - 2])
        if rest % 10:
            words.append(UNITS[rest % 10 - 1])
    return " ".join(words)


def ordinal(value: int) -> str:
    """The last word that is not zero takes the ordinal ending."""
    words = cardinal(value).split()
    if value % 1000 == 0:
        return {1: "тысячного", 2: "двухтысячного"}[value // 1000]
    if value % 100 == 0:
        words[-1] = HUNDREDS_OF[value // 100 % 10 - 1]
    elif 10 <= value % 100 < 20:
        words[-1] = TEENS_OF[value % 100 - 10]
    elif value % 10 == 0:
        words[-1] = TENS_OF[value % 100 // 10 - 2]
    else:
        words[-1] = UNITS_OF[value % 10 - 1]
    return " ".join(words)


def test_every_number_up_to_9999() -> None:
    for value in range(1, 10_000):
        assert number(cardinal(value).split()) == value, cardinal(value)
        assert write_number(f"{cardinal(value)} лет") == f"{value} лет"


def test_every_date_of_every_year_from_1600_to_2030() -> None:
    for year in range(1600, 2031):
        assert write_date(f"{ordinal(year)} года") == str(year)
        assert write_date(f"март {ordinal(year)}") == f"03.{year}"
    for year in (1800, 1847, 1900, 1917, 2000):
        for month, name in enumerate(MONTHS, 1):
            for day in range(1, 32):
                said = f"{ordinal(day)} {name} {ordinal(year)} года"
                heard = f"{day} {name} {year} года"  # Impossible dates only get digits.
                longest = 29 if month == 2 and year % 4 == 0 else calendar.monthrange(1847, month)[1]
                expected = f"{day:02}.{month:02}.{year}" if day <= longest else heard
                assert write_date(said) == expected
                if day <= (29 if month == 2 else longest):
                    assert write_date(f"{ordinal(day)} {name}") == f"{day:02}.{month:02}"


@pytest.mark.parametrize(
    ("said", "written"),
    [
        ("двенадцатое марта тысяча восемьсот сорок седьмого года", "12.03.1847"),
        ("Двадцать третье Мая тысяча девятьсот третий год", "23.05.1903"),
        ("пятого июня", "05.06"),
        ("того же числа", "того же числа"),
        ("двенадцатое", "12"),
        ("двенадцатое третьего тысяча восемьсот сорок седьмого", "12.03.1847"),
        ("марта", "марта"),
        ("сорок седьмого года", "47 года"),
        ("пятое марта сорок седьмого", "5 марта 47"),
        ("тридцатое февраля", "30 февраля"),
        ("пятое или шестое марта", "5 или 6 марта"),
        ("пятое марта шестое мая", "5 марта 6 мая"),
        ("в год", "в год"),
        ("", ""),
    ],
)
def test_dates_as_people_say_them(said: str, written: str) -> None:
    assert write_date(said) == written


@pytest.mark.parametrize(
    ("said", "written"),
    [
        ("сорок пять", "45"),
        ("два года три месяца", "2 года 3 месяца"),
        ("трёх недель", "3 недель"),
        ("лист сорок пятый оборот", "лист 45 оборот"),
        ("сто двадцать первая", "121"),
        ("пять шесть", "5 6"),
        ("двадцать двенадцать", "20 12"),
        ("сорок пятый три", "45 3"),
        ("десять тысяч", "10000"),
        ("двести сорок одна тысяча пятьсот", "241500"),
        ("двенадцатое тысяча восемьсот", "12 1800"),
        ("полтора года", "полтора года"),
        ("семью", "семью"),
        ("неизвестно", "неизвестно"),
    ],
)
def test_numbers_as_people_say_them(said: str, written: str) -> None:
    assert write_number(said) == written


@pytest.mark.parametrize(
    ("said", "written"),
    [
        ("крестьянин сорока пяти лет", "крестьянин 45 лет"),
        ("умер двенадцатого марта тысяча восемьсот сорок седьмого года от чахотки", "умер 12.03.1847 от чахотки"),
        ("родился пятого июня", "родился 05.06"),
        ("двенадцатого марта сорок пять лет", "12.03 45 лет"),
        ("в мае тысяча восемьсот сорок седьмого года", "в мае 1847 года"),
        ("третье августа", "03.08"),
        ("вторым браком один сын", "вторым браком один сын"),
        ("купец первой гильдии иван сорока", "купец первой гильдии иван сорока"),
        ("дочери пять марта и анна", "дочери 5 марта и анна"),
    ],
)
def test_numbers_in_a_sentence(said: str, written: str) -> None:
    assert write_text(said) == written


def test_the_words_stay_available_and_other_values_are_marked() -> None:
    said = ("двенадцатое марта", "двенадцатого марта", "тринадцатое марта", "двенадцатая марта")
    vocabulary = Vocabulary(["двенадцатое", "марта"])
    guesses, marked = Result(said, (0.0, 0.5, 1.0, 1.5)).written(vocabulary, "date")
    assert guesses == ["12.03", "13.03", "двенадцатое марта"] and marked
    guesses, marked = Result(said, (0.0, 0.5, 3.0, 3.5)).written(vocabulary, "date")
    assert guesses[0] == "12.03" and not marked  # Only another form of the same date is close.
    guesses, marked = Result(said, (0.0, 0.5, 3.0, 3.5)).written(vocabulary, "text")
    assert guesses == list(said[:3])
    guesses, _ = Result(("того же числа", "того же часа"), (0.0, 5.0)).written(vocabulary, "date")
    assert guesses == ["того же числа", "того же часа"]


def test_text_columns_write_digits_and_marks_if_wanted() -> None:
    said = ("иван петров запятая сорок пять лет", "иван петров запятая сорока пяти лет", "иван петров запятая")
    result = Result(said, (0.0, 0.5, 5.0))
    assert result.written(Vocabulary(), "text")[0] == list(said)
    both = Vocabulary(digits=True, marks=True)
    guesses, marked = result.written(both, "text")
    assert guesses == ["иван петров, 45 лет", "иван петров,", said[0]] and not marked
    guesses, marked = Result(("сорок пять", "сорок шесть"), (0.0, 0.5)).written(both, "text")
    assert guesses == ["45", "46", "сорок пять"] and marked
    guesses, _ = Result(("анна дефис мария",), (0.0,)).written(both, "name")
    assert guesses == ["Анна-Мария", "Анна Дефис Мария"]
    assert Result(("пять",), (0.0,)).written(both, "name")[0] == ["Пять"]


@pytest.mark.parametrize(
    ("text", "year", "completed"),
    [
        ("12.03", 1847, "12.03.1847"),
        ("5.6", 1847, "05.06.1847"),
        ("29.02", 1848, "29.02.1848"),
        ("29.02", 1847, "29.02"),
        ("12.03", 0, "12.03"),
        ("12.03.1846", 1847, "12.03.1846"),
        ("03.1846", 1847, "03.1846"),
        ("12.13", 1847, "12.13"),
        ("12", 1847, "12"),
        ("того же числа", 1847, "того же числа"),
    ],
)
def test_a_missing_year_is_added(text: str, year: int, completed: str) -> None:
    assert add_year(text, year) == completed
