"""Downloads the speech models for a build: uv run --locked packaging/models.py <folder>."""

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

# Folder: source with an exact revision, and the SHA-256 of each file.
MODELS = {
    "gigaam-v4": (
        "istupakov/gigaam-v4-onnx/resolve/8dc5855a691fb7f77081a46bf74c33980647c137",
        {
            "v4_rnnt_encoder.int8.onnx": "2709bd3955d33d3f966e2ede092f957bf629010f48fbc120e3773343d8c7f922",
            "v4_rnnt_encoder.fp16.onnx": "b2aa1f45e7ccbd414373c9e30b9dee0c2b1e87e40deb048df41bf834b1f27f96",
            "v4_rnnt_decoder.int8.onnx": "2c841480f79447e91442455a0e8f67b7b141942af6f94f89d5301a2ea2e82174",
            "v4_rnnt_joint.int8.onnx": "ee7fc8695ac57519b5b3d591feaadcf946700a3d9a16016fbec64f7187cde8e7",
            "v4_rnnt_vocab.txt": "531ead751cc5929eb9dc5876de762c6a428139218ccd13f6eb8e2cc5be362a5e",
            "config.json": "90a6eaf3b2c8de5b64cd42cebd7b7816a0cec6d75cc175b6647b84b1a0649b7d",
            "LICENSE.txt": "d02ed0afc408cb4ed5eb34b233096ad8c3db8b6751cd9385276a6725dbf92925",
        },
    ),
    "silero-vad": (
        "istupakov/silero-vad-onnx/resolve/4eb445749f1adca3812a6a971e870c7d344d733d",
        {
            "silero_vad.onnx": "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31",
            "LICENSE.txt": "2e63e9a38b6e8fc0c7bc37ce174caca1862870856c6daf5697cfb785e925520b",
        },
    ),
}
GRAPHICS_CARD_ONLY = "v4_rnnt_encoder.fp16.onnx"


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder: Path = parser.parse_args().folder
    for name, (source, files) in MODELS.items():
        (folder / name).mkdir(parents=True, exist_ok=True)
        for file, expected in files.items():
            target = folder / name / file
            if file == GRAPHICS_CARD_ONLY and sys.platform == "darwin":
                continue
            if target.exists() and sha256(target) == expected:
                continue
            print(f"Downloading {file}", flush=True)
            part = target.with_name(target.name + ".part")
            urllib.request.urlretrieve(f"https://huggingface.co/{source}/{file}", part)
            if (found := sha256(part)) != expected:
                part.unlink()
                sys.exit(f"{file} is not the expected file: {found}")
            part.replace(target)


if __name__ == "__main__":
    main()
