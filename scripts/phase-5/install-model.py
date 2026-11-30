"""Install the pinned offline English model. No credentials or paid service."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
NAME = "vosk-model-small-en-us-0.15"
URL = "https://alphacephei.com/vosk/models/" + NAME + ".zip"


def validate(model):
    manifest = Path(__file__).with_name("vosk-files.sha256")
    for line in manifest.read_text().splitlines():
        checksum, relative = line.split("  ", 1)
        path = model / relative
        if (
            not path.is_file()
            or hashlib.sha256(path.read_bytes()).hexdigest() != checksum
        ):
            raise ValueError("Model checksum mismatch")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=ROOT / ".local/speech")
    args = parser.parse_args()
    target = args.destination / NAME
    if target.exists():
        validate(target)
        print("Pinned speech model already installed.")
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", interpolate=False)
    except ImportError:
        pass
    with tempfile.TemporaryDirectory(prefix="supportloop-model-") as folder:
        temp = Path(folder)
        source = Path(os.getenv("VOSK_MODEL_PATH", "/nonexistent"))
        if source.is_dir():
            validate(source)
            shutil.copytree(source, temp / NAME)
        else:
            archive = temp / "model.zip"
            with (
                urllib.request.urlopen(URL, timeout=60) as response,
                archive.open("wb") as output,
            ):
                count = 0
                while chunk := response.read(1024 * 1024):
                    count += len(chunk)
                    if count > 45 * 1024 * 1024:
                        raise ValueError("Archive exceeds expected bound")
                    output.write(chunk)
            with zipfile.ZipFile(archive) as contents:
                if (
                    sum(info.file_size for info in contents.infolist())
                    > 100 * 1024 * 1024
                ):
                    raise ValueError("Expanded model exceeds expected bound")
                if any(
                    not info.filename.startswith(NAME + "/")
                    or ".." in Path(info.filename).parts
                    for info in contents.infolist()
                ):
                    raise ValueError("Invalid model archive")
                contents.extractall(temp)
            validate(temp / NAME)
        args.destination.mkdir(parents=True, exist_ok=True)
        shutil.copytree(temp / NAME, target)
    print("Pinned offline English speech model installed.")


if __name__ == "__main__":
    main()
