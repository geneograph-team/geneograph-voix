"""The spoken forms are built here independently of the app's own tables."""

import calendar

import pytest

from voix.numbers import number, write_date, write_number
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
                longest = 29 if month == 2 and year % 4 == 0 else calendar.monthrange(1847, month)[1]
                expected = f"{day:02}.{month:02}.{year}" if day <= longest else said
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
        ("двенадцатое", "двенадцатое"),
        ("марта", "марта"),
        ("сорок седьмого года", "сорок седьмого года"),
        ("пятое марта сорок седьмого", "пятое марта сорок седьмого"),
        ("тридцатое февраля", "тридцатое февраля"),
        ("пятое или шестое марта", "пятое или шестое марта"),
        ("пятое марта шестое мая", "пятое марта шестое мая"),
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
        ("пять шесть", "пять шесть"),
        ("двадцать двенадцать", "двадцать двенадцать"),
        ("сорок пятый три", "сорок пятый три"),
        ("десять тысяч", "десять тысяч"),
        ("полтора года", "полтора года"),
        ("семью", "семью"),
        ("неизвестно", "неизвестно"),
    ],
)
def test_numbers_as_people_say_them(said: str, written: str) -> None:
    assert write_number(said) == written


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
