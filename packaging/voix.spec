# PyInstaller: packs the app with its own Python into one folder. Run through build.py.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

root = Path(SPECPATH).parent
source = root / "src" / "voix"

analysis = Analysis(
    [str(root / "packaging" / "start.py")],
    pathex=[str(root / "src")],
    datas=[
        (str(source / "languages"), "voix/languages"),
        (str(source / "assets"), "voix/assets"),
        (str(source / "ui" / "images"), "voix/ui/images"),
        *collect_data_files("onnx_asr"),
        *copy_metadata("geneograph-voix"),
        *copy_metadata("onnx-asr"),
    ],
    hiddenimports=["onnxruntime", "onnx_asr", "sounddevice"],  # Loaded by name, which PyInstaller cannot see.
    excludes=["tkinter", "sympy", "mpmath", "PIL", "lxml", "setuptools", "pip", "huggingface_hub"],
)

UNUSED = ("asio", "libportaudio32bit", "libportaudioarm64", ".dylib", "opengl32sw", "qt6quick", "qt6qml", "qt6pdf")
KEPT_TEXTS = ("qtbase_ru.qm", "qtbase_uk.qm")


def needed(name: str) -> bool:
    name = name.replace("\\", "/").lower()
    if "pyside6/translations/" in name:
        return name.endswith(KEPT_TEXTS)
    return not any(part in name for part in UNUSED)


analysis.binaries = [item for item in analysis.binaries if needed(item[0])]
analysis.datas = [item for item in analysis.datas if needed(item[0])]

program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="VoIx",
    icon=str(source / "assets" / "app.ico"),
    console=False,
    upx=False,
)
COLLECT(program, analysis.binaries, analysis.datas, name="VoIx", upx=False)
