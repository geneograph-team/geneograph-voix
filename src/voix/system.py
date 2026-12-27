"""What differs between Windows and macOS."""

import re
import sys
from pathlib import Path

MAC: bool = sys.platform == "darwin"
FONT = ".AppleSystemUIFont" if MAC else "Segoe UI"


def installed() -> Path:
    """Where the installed app keeps the speech models and the licenses."""
    program = Path(sys.executable).parent
    return program.parent / "Resources" if MAC else program


def keys(text: str) -> str:
    """Name keys as on the keyboard of this computer. F keys of a Mac need Fn, unless its settings say otherwise."""
    if not MAC:
        return text
    return re.sub(r"\bF(\d)\b", r"Fn+F\1", text.replace("Ctrl", "Cmd").replace("Alt+", "Option+"))
