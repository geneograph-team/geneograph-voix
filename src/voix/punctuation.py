"""Writes spoken punctuation, such as "запятая", as marks, and joins the phrases of one cell."""

import re
from collections.abc import Iterable

MARKS = {
    "точка с запятой": ";",
    "вопросительный знак": "?",
    "восклицательный знак": "!",
    "открыть скобку": "(",
    "закрыть скобку": ")",
    "открыть кавычки": "«",
    "закрыть кавычки": "»",
    "запятая": ",",
    "двоеточие": ":",
    "точка": ".",
    "тире": "—",
    "дефис": "-",
}
NO_SPACE_BEFORE = ",.;:?!)»-"
NO_SPACE_AFTER = "(«-"
SPOKEN = re.compile(rf"(\s*)\b({'|'.join(MARKS)})\b(\s*)", re.IGNORECASE)


def write_marks(text: str) -> str:
    def mark(match: re.Match[str]) -> str:
        sign = MARKS[match[2].casefold()]
        return ("" if sign in NO_SPACE_BEFORE else match[1]) + sign + ("" if sign in NO_SPACE_AFTER else match[3])

    # One after another, because two neighbours share the space between them.
    while (written := SPOKEN.sub(mark, text, count=1)) != text:
        text = written
    return text


def join(old: str, new: str) -> str:
    """Add a phrase to the text of a cell."""
    close = new[:1] in tuple(NO_SPACE_BEFORE) or old[-1:] in tuple(NO_SPACE_AFTER)
    return old + ("" if close else " ") + new


def mark_words() -> Iterable[str]:
    return MARKS
