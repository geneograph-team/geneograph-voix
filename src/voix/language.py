"""The language of the interface. Independent of the recognition language and of the records."""

import json
from functools import cache
from pathlib import Path

from voix.system import keys

LANGUAGES = {"en": "English", "ru": "Русский", "uk": "Українська"}
_current = {"language": "en"}


@cache
def _texts(language: str) -> dict[str, str]:
    if language == "en":
        return {}
    return json.loads((Path(__file__).parent / "languages" / f"{language}.json").read_text(encoding="utf-8"))


def use(language: str) -> None:
    _current["language"] = language if language in LANGUAGES else "en"


def current() -> str:
    return _current["language"]


def variants(text: str) -> list[str]:
    """The text in the current language first, then in all others."""
    return list(dict.fromkeys([tr(text), text, *(_texts(language).get(text, text) for language in LANGUAGES)]))


def tr(text: str) -> str:
    """The English text is the key. It is shown when a translation is missing."""
    return keys(_texts(_current["language"]).get(text, text))
