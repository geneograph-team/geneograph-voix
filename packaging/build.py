"""Builds the Windows installer: uv run --locked packaging/build.py --models <folder> --inno <folder>."""

import argparse
import shutil
import subprocess
import sys
from importlib.metadata import distribution, version
from pathlib import Path

ROOT = Path(__file__).parents[1]
BUILD, DIST = ROOT / "build", ROOT / "dist"
SHIPPED = [
    "PySide6-Essentials",
    "shiboken6",
    "onnxruntime-directml",
    "onnx-asr",
    "numpy",
    "openpyxl",
    "et-xmlfile",
    "sounddevice",
    "cffi",
    "pyinstaller",  # Its start program is part of the app.
]


def collect_licenses(target: Path, shipped: list[str], python: Path, third_party: str) -> None:
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for name in shipped:
        package = distribution(name)
        texts = [
            file
            for file in package.files or []
            if file.name.upper().startswith(("LICEN", "COPYING", "THIRDPARTY")) and "Commercial" not in file.name
        ]
        if not texts and "side6" not in name.lower() and "shiboken" not in name:
            sys.exit(f"No license text found for {name}")
        for number, file in enumerate(texts):
            (target / name).mkdir(exist_ok=True)
            known = (target / name / file.name).exists()
            shutil.copy(str(file.locate()), target / name / (f"{number}-{file.name}" if known else file.name))
    (target / "python").mkdir()
    shutil.copy(python, target / "python")
    shutil.copy(ROOT / "LICENSE.txt", target)
    shutil.copy(ROOT / "packaging" / third_party, target / "THIRD-PARTY.txt")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="folder with gigaam-v4 and silero-vad")
    parser.add_argument("--inno", type=Path, required=True, help="folder with ISCC.exe of Inno Setup 7")
    options = parser.parse_args()
    pack = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN"]
    folders = ["--distpath", str(DIST), "--workpath", str(BUILD)]
    subprocess.run([*pack, *folders, str(ROOT / "packaging" / "voix.spec")], check=True)
    subprocess.run([str(DIST / "VoIx" / "VoIx.exe"), "--check-microphones"], check=True, timeout=60)
    collect_licenses(BUILD / "licenses", SHIPPED, Path(sys.base_prefix) / "LICENSE.txt", "THIRD-PARTY.txt")
    values = {
        "Version": version("geneograph-voix"),
        "Root": ROOT,
        "App": DIST / "VoIx",
        "Notices": BUILD / "licenses",
        "Models": options.models.resolve(),
        "Output": DIST,
    }
    defines = [f"/D{name}={value}" for name, value in values.items()]
    subprocess.run([str(options.inno / "ISCC.exe"), "/Qp", *defines, str(ROOT / "packaging" / "voix.iss")], check=True)
    for old in DIST.glob("GeneoGraph-VoIx-*-setup.exe"):
        if old.name != f"GeneoGraph-VoIx-{values['Version']}-setup.exe":
            old.unlink()


if __name__ == "__main__":
    main()
