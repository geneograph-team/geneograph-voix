import ast
import io
import json
import re
from pathlib import Path

import pytest

import voix
from voix import system, updates
from voix.updates import is_newer

SOURCE = Path(voix.__path__[0])


def used_texts() -> set[str]:
    found: set[str] = set()
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("tr", "variants"):
                text = node.args[0]
                if isinstance(text, ast.Constant):
                    found.add(str(text.value))
                else:
                    assert path.name == "language.py", f"{path.name}, line {node.lineno}: not a fixed text"
    return found


@pytest.mark.parametrize("name", ["ru", "uk"])
def test_every_text_is_translated_with_the_same_places_for_values(name: str) -> None:
    texts: dict[str, str] = json.loads((SOURCE / "languages" / f"{name}.json").read_text("utf-8"))
    assert texts.keys() == used_texts()
    for english, translated in texts.items():
        assert re.findall("%[sd]", english) == re.findall("%[sd]", translated), english
        for keys in re.findall(r"Alt\+|F\d|Ctrl\+[A-Z]\b", english):
            assert keys in translated, english


def test_keys_are_named_as_on_the_keyboard(monkeypatch: pytest.MonkeyPatch) -> None:
    text = "Previous (Ctrl+Page Up), all (F8), Alt+цифра"
    monkeypatch.setattr("voix.system.MAC", False)
    assert system.keys(text) == text
    monkeypatch.setattr("voix.system.MAC", True)
    assert system.keys(text) == "Previous (Cmd+Page Up), all (Fn+F8), Option+цифра"


def test_versions() -> None:
    assert is_newer("0.10.0", "0.9.1") and is_newer("1.0", "0.9.1")
    assert not is_newer("0.1.0", "0.1.0") and not is_newer("", "0.1.0")


def test_the_version_is_read_from_the_tag_of_a_release(monkeypatch: pytest.MonkeyPatch) -> None:
    def answer(*_: object, timeout: int) -> io.BytesIO:
        return io.BytesIO(b'{"tag_name": "voix-v0.2.0"}')

    monkeypatch.setattr("voix.updates.urlopen", answer)
    assert updates.latest() == "0.2.0"
