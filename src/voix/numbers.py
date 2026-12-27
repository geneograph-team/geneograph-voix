"""Writes spoken Russian dates and numbers in digits. Leaves all other words as they were said."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import groupby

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


@dataclass(slots=True)
class _Number:
    value: int
    words: list[str]
    ordinal: bool = False

    @property
    def usual_word(self) -> bool:
        """In a sentence "один", "первый", "вторым" or the surname Сорока are rarely meant as numbers."""
        small = self.value == 1 or (self.ordinal and self.value < 10)
        return len(self.words) == 1 and (small or _plain(self.words[0]) == "сорока")


def _read(words: list[str]) -> list[_Number]:
    """The numbers up to 999,999 that number words form. A word that cannot continue a number begins the next one."""
    found: list[_Number] = []
    thousands, lowest = 0, UNIT  # Nothing can continue a number that does not exist yet.
    for word in words:
        value, place, ends = WORDS[_plain(word)]
        last = found[-1] if found and not found[-1].ordinal else None
        if place == THOUSAND:
            one = last and last.value % 10 == 1 and last.value % 100 != 11
            many = one or _plain(word) not in ("тысяча", "тысячу")
            if last and not ends and not thousands and many:
                last.value *= 1000
                last.words.append(word)
            else:
                found.append(_Number(value, [word], ends))
            thousands, lowest = 1, THOUSAND
            continue
        if last and place < lowest and not (place == TEEN and lowest <= TENS):
            last.value += value
            last.words.append(word)
            last.ordinal = ends
        else:
            found.append(_Number(value, [word], ends))
            thousands = 0
        lowest = UNIT if place == TEEN else place
    return found


def number(words: list[str]) -> int | None:
    """The one number that these words form."""
    if not all(_plain(word) in WORDS for word in words):
        return None
    found = _read(words)
    return found[0].value if len(found) == 1 else None


def _parts(text: str) -> list[_Number | str]:
    """Numbers and the other words in their order."""
    parts: list[_Number | str] = []
    for is_number, run in groupby(text.split(), lambda word: _plain(word) in WORDS):
        words = list(run)
        parts.extend(_read(words) if is_number else words)
    return parts


def write_number(text: str) -> str:
    """Digits for every number in the text, such as "45 лет"."""
    return " ".join(part if isinstance(part, str) else str(part.value) for part in _parts(text))


def _date(day: int, month: int, year: int | None) -> str | None:
    if not 1 <= day <= DAYS[month - 1] or (month == 2 and day == 29 and year and year % 4):
        return None  # In the Julian calendar every fourth year has a 29 February, also 1800 and 1900.
    return f"{day:02}.{month:02}" + (f".{year}" if year else "")


def write_date(text: str) -> str:
    """Day, month and year in digits, as far as they were said. Anything else only gets its numbers in digits."""
    words = [_plain(word) for word in text.split()]
    if len(words) > 1 and words[-1] in YEAR_WORDS:
        words.pop()
    parts = _parts(" ".join(words))
    match parts:
        case [_Number(value=year)] if year >= 1000:
            return str(year)
        case [_Number(value=day), str(name)] if name in MONTH_WORDS:
            date = _date(day, MONTH_WORDS[name], None)
        case [_Number(value=day), str(name), _Number(value=year)] if name in MONTH_WORDS and year >= 1000:
            date = _date(day, MONTH_WORDS[name], year)
        case [str(name), _Number(value=year)] if name in MONTH_WORDS and year >= 1000:
            date = f"{MONTH_WORDS[name]:02}.{year}"
        case [_Number(value=day), _Number(value=month, ordinal=True), _Number(value=year)] if (
            month <= 12 and year >= 1000
        ):
            date = _date(day, month, year)
        case _:
            date = None
    return date or write_number(text)


def add_year(text: str, year: int) -> str:
    """Complete a day and month in digits. Anything else stays."""
    match = re.fullmatch(r"\s*(\d{1,2})\.(\d{1,2})\.?\s*", text)
    if not year or not match or not 1 <= int(match[2]) <= 12:
        return text
    return _date(int(match[1]), int(match[2]), year) or text


def write_text(text: str) -> str:
    """Dates and numbers of a sentence in digits. Words that are rarely meant as numbers stay."""
    parts, result = _parts(text), list[str]()
    index = 0
    while index < len(parts):
        part, after = parts[index], parts[index + 1 : index + 3]
        index += 1
        if isinstance(part, str):
            result.append(part)
            continue
        name = after[0] if after else None
        if isinstance(name, str) and _plain(name) in MONTH_WORDS:
            said = after[1] if len(after) > 1 else None
            year = said.value if isinstance(said, _Number) and said.value >= 1000 else None
            date = _date(part.value, MONTH_WORDS[_plain(name)], year)
            if date and (part.ordinal or year):  # "Марта" is also a name.
                result.append(date)
                index += 2 if year else 1
                if year and index < len(parts) and str(parts[index]).casefold() in YEAR_WORDS:
                    index += 1
                continue
        result.extend(part.words if part.usual_word else [str(part.value)])
    return " ".join(result)


def write(text: str, kind: Kind) -> str:
    match kind:
        case "date":
            return write_date(text)
        case "number":
            return write_number(text)
        case "text":
            return write_text(text)
        case _:
            return text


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
