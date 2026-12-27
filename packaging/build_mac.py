"""Builds the disk image for macOS: uv run --locked packaging/build_mac.py --models <folder>."""

import argparse
import platform
import plistlib
import shutil
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from build import BUILD, DIST, ROOT, SHIPPED, collect_licenses

APP = DIST / "GeneoGraph VoIx.app"
MODELS = {
    "gigaam-v4": [
        "v4_rnnt_encoder.int8.onnx",
        "v4_rnnt_decoder.int8.onnx",
        "v4_rnnt_joint.int8.onnx",
        "v4_rnnt_vocab.txt",
        "config.json",
        "LICENSE.txt",
    ],
    "silero-vad": ["silero_vad.onnx", "LICENSE.txt"],
}


def run(*command: str | Path, seconds: int | None = None) -> None:
    subprocess.run([str(part) for part in command], check=True, timeout=seconds)


def make_icon(target: Path) -> None:
    """The tools of macOS turn the largest picture of the Windows icon into all sizes."""
    folder = BUILD / "app.iconset"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    source = ROOT / "src" / "voix" / "assets" / "app.ico"
    for size in (16, 32, 128, 256):
        for name, pixels in ((f"icon_{size}x{size}.png", size), (f"icon_{size}x{size}@2x.png", 2 * size)):
            if pixels <= 256:
                run("sips", "-s", "format", "png", "-z", str(pixels), str(pixels), source, "--out", folder / name)
    run("iconutil", "-c", "icns", folder, "-o", target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="folder with gigaam-v4 and silero-vad")
    models: Path = parser.parse_args().models.resolve()
    if sys.platform != "darwin" or platform.machine() != "arm64":
        sys.exit("The disk image can only be built on a Mac with Apple Silicon")
    files = [Path(folder) / name for folder, names in MODELS.items() for name in names]
    if missing := [str(file) for file in files if not (models / file).is_file()]:
        sys.exit(f"Missing in {models}: {', '.join(missing)}")

    BUILD.mkdir(exist_ok=True)
    make_icon(BUILD / "app.icns")
    pack = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN"]
    run(*pack, "--distpath", DIST, "--workpath", BUILD, ROOT / "packaging" / "voix.spec")

    resources = APP / "Contents" / "Resources"
    for file in files:
        (resources / "models" / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(models / file, resources / "models" / file)
    shipped = ["onnxruntime" if name == "onnxruntime-directml" else name for name in SHIPPED]
    python = Path(sys.base_prefix) / "lib" / f"python{sys.version_info[0]}.{sys.version_info[1]}" / "LICENSE.txt"
    collect_licenses(resources / "licenses", shipped, python, "THIRD-PARTY-macOS.txt")

    # Apple Silicon starts only signed programs. "-" signs without a certificate, which costs nothing.
    run("codesign", "--force", "--sign", "-", APP)
    run("codesign", "--verify", "--deep", "--strict", APP)
    run(APP / "Contents" / "MacOS" / "VoIx", "--check-microphones", seconds=60)
    info = plistlib.loads((APP / "Contents" / "Info.plist").read_bytes())
    assert info["CFBundleShortVersionString"] == version("geneograph-voix")

    image = BUILD / "image"
    shutil.rmtree(image, ignore_errors=True)
    image.mkdir()
    run("ditto", APP, image / APP.name)
    (image / "Applications").symlink_to("/Applications")
    target = DIST / f"GeneoGraph-VoIx-{version('geneograph-voix')}-arm64.dmg"
    run("hdiutil", "create", "-ov", "-volname", "GeneoGraph VoIx", "-srcfolder", image, "-format", "UDZO", target)
    shutil.rmtree(image)
    run("hdiutil", "verify", target)
    for old in DIST.glob("GeneoGraph-VoIx-*-arm64.dmg"):
        if old != target:
            old.unlink()


if __name__ == "__main__":
    main()
