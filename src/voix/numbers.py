"""Writes spoken Russian dates and numbers in digits. Leaves everything it does not fully understand as it was said."""

from collections.abc import Iterable

from voix.tables import Kind

UNIT, TEEN, TENS, HUNDREDS, THOUSAND = range(5)

# Every spelling with ё also counts with е. "Семью" is left out: it is the usual word for a family.
CARDINALS: tuple[tuple[int, int, str], ...] = (
    (1, UNIT, "один одна одно одного одной одному одну одним одном"),
    (2, UNIT, "два две двух двум двумя"),
    (3, UNIT, "три трёх трём тремя"),
    (4, UNIT, "четыре четырёх четырём четырьмя"),
    (5, UNIT, "пять пяти пятью"),
    (6, UNIT, "шесть шести шестью"),
    (7, UNIT, "семь семи"),
    (8, UNIT, "восемь восьми восемью"),
    (9, UNIT, "девять девяти девятью"),
    *(
        (value, TEEN, f"{stem}ь {stem}и {stem}ью")
        for value, stem in enumerate(
            (
                "десят",
                "одиннадцат",
                "двенадцат",
                "тринадцат",
                "четырнадцат",
                "пятнадцат",
                "шестнадцат",
                "семнадцат",
                "восемнадцат",
                "девятнадцат",
            ),
            10,
        )
    ),
    (20, TENS, "двадцать двадцати двадцатью"),
    (30, TENS, "тридцать тридцати тридцатью"),
    (40, TENS, "сорок сорока"),
    (50, TENS, "пятьдесят пятидесяти пятьюдесятью"),
    (60, TENS, "шестьдесят шестидесяти шестьюдесятью"),
    (70, TENS, "семьдесят семидесяти семьюдесятью"),
    (80, TENS, "восемьдесят восьмидесяти восемьюдесятью"),
    (90, TENS, "девяносто девяноста"),
    (100, HUNDREDS, "сто ста"),
    (200, HUNDREDS, "двести двухсот двумстам"),
    (300, HUNDREDS, "триста трёхсот трёмстам"),
    (400, HUNDREDS, "четыреста четырёхсот четырёмстам"),
    (500, HUNDREDS, "пятьсот пятисот пятистам"),
    (600, HUNDREDS, "шестьсот шестисот шестистам"),
    (700, HUNDREDS, "семьсот семисот семистам"),
    (800, HUNDREDS, "восемьсот восьмисот восьмистам"),
    (900, HUNDREDS, "девятьсот девятисот девятистам"),
    (1000, THOUSAND, "тысяча тысячи тысячу тысяч тысяче тысячей"),
)
HARD = "ый ой ое ого ому ым ом ая ую ые ых"
ORDINALS: tuple[tuple[int, int, str], ...] = (
    (1, UNIT, "перв"),
    (2, UNIT, "втор"),
    (4, UNIT, "четвёрт"),
    (5, UNIT, "пят"),
    (6, UNIT, "шест"),
    (7, UNIT, "седьм"),
    (8, UNIT, "восьм"),
    (9, UNIT, "девят"),
    (10, TEEN, "десят"),
    (11, TEEN, "одиннадцат"),
    (12, TEEN, "двенадцат"),
    (13, TEEN, "тринадцат"),
    (14, TEEN, "четырнадцат"),
    (15, TEEN, "пятнадцат"),
    (16, TEEN, "шестнадцат"),
    (17, TEEN, "семнадцат"),
    (18, TEEN, "восемнадцат"),
    (19, TEEN, "девятнадцат"),
    (20, TENS, "двадцат"),
    (30, TENS, "тридцат"),
    (40, TENS, "сороков"),
    (50, TENS, "пятидесят"),
    (60, TENS, "шестидесят"),
    (70, TENS, "семидесят"),
    (80, TENS, "восьмидесят"),
    (90, TENS, "девяност"),
    (100, HUNDREDS, "сот"),
    (200, HUNDREDS, "двухсот"),
    (300, HUNDREDS, "трёхсот"),
    (400, HUNDREDS, "четырёхсот"),
    (500, HUNDREDS, "пятисот"),
    (600, HUNDREDS, "шестисот"),
    (700, HUNDREDS, "семисот"),
    (800, HUNDREDS, "восьмисот"),
    (900, HUNDREDS, "девятисот"),
)
WHOLE_THOUSANDS = ("тысячн", "двухтысячн", "трёхтысячн", "четырёхтысячн", "пятитысячн")
THIRD = "третий третье третьего третьему третьим третьем третья третьей третью"
MONTHS = (
    ("январ", "ь я е ю"),
    ("феврал", "ь я е ю"),
    ("март", " а е у"),
    ("апрел", "ь я е ю"),
    ("ма", "й я е ю"),
    ("июн", "ь я е ю"),
    ("июл", "ь я е ю"),
    ("август", " а е у"),
    ("сентябр", "ь я е ю"),
    ("октябр", "ь я е ю"),
    ("ноябр", "ь я е ю"),
    ("декабр", "ь я е ю"),
)
YEAR_WORDS = ("год", "года", "году")
DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def _plain(word: str) -> str:
    return word.casefold().replace("ё", "е")


def _forms(stem: str, endings: str) -> list[str]:
    return [stem + ending for ending in endings.split(" ")]


def _number_words() -> dict[str, tuple[int, int, bool]]:
    """Value, place and whether the word can only end a number."""
    words = {_plain(form): (value, place, False) for value, place, forms in CARDINALS for form in forms.split()}
    words |= {_plain(form): (value, place, True) for value, place, stem in ORDINALS for form in _forms(stem, HARD)}
    words |= {_plain(form): (3, UNIT, True) for form in THIRD.split()}
    for value, stem in enumerate(WHOLE_THOUSANDS, 1):
        words |= {_plain(form): (value * 1000, THOUSAND, True) for form in _forms(stem, HARD)}
    return words


WORDS = _number_words()
MONTH_WORDS = {_plain(form): number for number, month in enumerate(MONTHS, 1) for form in _forms(*month)}


def number(words: list[str]) -> int | None:
    """The one number that these words form, up to 9,999."""
    total, lowest = 0, THOUSAND + 1
    ended = False
    for word in words:
        if ended or _plain(word) not in WORDS:
            return None
        value, place, ends = WORDS[_plain(word)]
        if place == THOUSAND:
            if total and (ends or total > 9 or lowest != UNIT):
                return None
            total, lowest = (total or 1) * 1000 if not ends else value, THOUSAND
        elif lowest <= place or (place == TEEN and lowest <= TENS):
            return None
        else:
            total += value
            lowest = UNIT if place == TEEN else place
        ended = ends
    return total or None


def write_number(text: str) -> str:
    """Digits for every number in the text, such as "45 лет". Unchanged if any of them is unclear."""
    result: list[str] = []
    run: list[str] = []
    for word in [*text.split(), ""]:
        if _plain(word) in WORDS:
            run.append(word)
            continue
        if run:
            value = number(run)
            if value is None:
                return text
            result.append(str(value))
            run = []
        if word:
            result.append(word)
    return " ".join(result)


def write_date(text: str) -> str:
    """Day, month and year in digits, as far as they were said. Unchanged if it is not a date."""
    words = [_plain(word) for word in text.split()]
    if len(words) > 1 and words[-1] in YEAR_WORDS:
        words.pop()
    places = [index for index, word in enumerate(words) if word in MONTH_WORDS]
    if len(places) > 1:
        return text
    if not places:
        year = number(words)
        return str(year) if year and year >= 1000 else text
    month = MONTH_WORDS[words[places[0]]]
    before, after = words[: places[0]], words[places[0] + 1 :]
    day, year = number(before), number(after)
    if (before and not day) or (after and (not year or year < 1000)) or (not before and not after):
        return text
    if day and (day > DAYS[month - 1] or (month == 2 and day == 29 and year and year % 4)):
        return text  # In the Julian calendar every fourth year has a 29 February, also 1800 and 1900.
    parts = [f"{day:02}"] if day else []
    return ".".join([*parts, f"{month:02}", *([str(year)] if year else [])])


def write(text: str, kind: Kind) -> str:
    return write_date(text) if kind == "date" else write_number(text) if kind == "number" else text


def usual_words(kind: Kind) -> Iterable[str]:
    """What people say in such a column, to help the engine hear it."""
    if kind in ("date", "number"):
        for _, _, forms in CARDINALS:
            yield from forms.split()[: 1 if kind == "date" else 3]
        for _, _, stem in ORDINALS:
            yield from _forms(stem, "ое ого")
        yield from ("третье", "третьего", "тысячного")
    if kind == "date":
        for stem, endings in MONTHS:
            yield from _forms(stem, " ".join(endings.split(" ")[:2]))
        yield from ("год", "года")
    if kind == "number":
        yield from [
            "год",
            "года",
            "лет",
            "месяц",
            "месяца",
            "месяцев",
            "неделя",
            "недели",
            "недель",
            "день",
            "дня",
            "дней",
        ]
