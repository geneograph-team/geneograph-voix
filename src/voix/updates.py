"""Asks GitHub for the latest release. The only use of the network, and only when the user wants it."""

import json
import re
import threading
from collections.abc import Callable
from importlib.metadata import version
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

LATEST = "https://api.github.com/repos/geneograph-team/geneograph-voix/releases/latest"
PROJECT = "https://github.com/geneograph-team/geneograph-voix"
PAGE = PROJECT + "/releases/latest"


def current_version() -> str:
    return version("geneograph-voix")


def _numbers(text: str) -> list[int]:
    return [int(number) for number in re.findall(r"\d+", text)[:3]]


def is_newer(found: str, current: str) -> bool:
    return _numbers(found) > _numbers(current)


def latest() -> str:
    """The version of the latest release, or an empty text if there is none yet."""
    try:
        with urlopen(Request(LATEST, headers={"User-Agent": "VoIx"}), timeout=10) as answer:
            data: Any = json.load(answer)
    except HTTPError as error:
        if error.code == 404:
            return ""
        raise
    return str(data["tag_name"]).removeprefix("voix-v")


def check(post: Callable[[Callable[[], None]], None], done: Callable[[str | Exception], None]) -> None:
    """Calls done with the newest version or the error, without holding up the window."""

    def run() -> None:
        try:
            result: str | Exception = latest()
        except Exception as error:
            result = error
        post(lambda: done(result))

    threading.Thread(target=run, name="updates", daemon=True).start()
