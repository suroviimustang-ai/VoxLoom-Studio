"""Fetch a hash-pinned Vosk model for native tests, not distribution assets."""

import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = json.loads(
        (ROOT / "assets/benchmarks/strong-noise/vosk-model-source.json").read_text(
            "utf-8"
        )
    )
    target = ROOT / "artifacts/vosk-fixture"
    base = f"https://huggingface.co/{source['repository']}/resolve/{source['revision']}"
    for entry in source["files"]:
        path = (target / entry["path"]).resolve()
        if not path.is_relative_to(target.resolve()):
            raise ValueError("Invalid model fixture path")
        path.parent.mkdir(parents=True, exist_ok=True)
        if (
            path.exists()
            and hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]
        ):
            continue
        temporary = path.with_suffix(path.suffix + ".download")
        checksum = hashlib.sha256()
        size = 0
        with (
            urllib.request.urlopen(base + "/" + entry["path"], timeout=120) as response,
            temporary.open("wb") as output,
        ):
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > entry["bytes"]:
                    raise ValueError("Model fixture exceeds expected size")
                checksum.update(chunk)
                output.write(chunk)
        if size != entry["bytes"] or checksum.hexdigest() != entry["sha256"]:
            temporary.unlink(missing_ok=True)
            raise ValueError("Model fixture checksum mismatch")
        temporary.replace(path)
    print("Verified Vosk test model; excluded from application distribution")


if __name__ == "__main__":
    main()
