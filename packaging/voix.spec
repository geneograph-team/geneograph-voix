# PyInstaller: packs the app with its own Python into one folder. Run through build.py or build_mac.py.
import sys
from importlib.metadata import version
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, copy_metadata

root = Path(SPECPATH).parent
mac = sys.platform == "darwin"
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

if mac:
    UNUSED = ("libportaudio64bit", "libportaudio32bit", "libportaudioarm64", "qtquick", "qtqml", "qtpdf")
else:
    UNUSED = ("asio", "libportaudio32bit", "libportaudioarm64", ".dylib", "opengl32sw", "qt6quick", "qt6qml", "qt6pdf")
KEPT_TEXTS = ("qtbase_ru.qm", "qtbase_uk.qm")


def needed(name: str) -> bool:
    name = name.replace("\\", "/").lower()
    if "pyside6/" in name and "/translations/" in name:
        return name.endswith(KEPT_TEXTS)
    return not any(part in name for part in UNUSED)


analysis.binaries = [item for item in analysis.binaries if needed(item[0])]
analysis.datas = [item for item in analysis.datas if needed(item[0])]

program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="VoIx",
    icon=None if mac else str(source / "assets" / "app.ico"),
    console=False,
    upx=False,
    target_arch="arm64" if mac else None,
)
folder = COLLECT(program, analysis.binaries, analysis.datas, name="VoIx", upx=False)
if mac:
    BUNDLE(
        folder,
        name="GeneoGraph VoIx.app",
        icon=str(root / "build" / "app.icns"),  # Made by build_mac.py.
        bundle_identifier="com.geneograph.voix",
        version=version("geneograph-voix"),
        info_plist={
            "CFBundleName": "GeneoGraph VoIx",  # In the menu bar.
            "CFBundleDisplayName": "GeneoGraph VoIx",
            "CFBundleDevelopmentRegion": "en",
            "CFBundleLocalizations": ["en", "ru", "uk"],  # Otherwise macOS reports English as the language.
            "LSMinimumSystemVersion": "14.0",
            "LSApplicationCategoryType": "public.app-category.productivity",
            "NSHighResolutionCapable": True,
            "NSMicrophoneUsageDescription": "GeneoGraph VoIx writes what you say into your table. Your voice stays on this Mac.",
        },
    )
