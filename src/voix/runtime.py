"""The library that runs the speech models. Loaded on first use, because that takes a moment."""

from functools import cache
from importlib import import_module
from typing import Any


@cache
def onnxruntime() -> Any:
    library: Any = import_module("onnxruntime")
    library.disable_telemetry_events()
    library.set_default_logger_severity(3)  # Errors only.
    return library
