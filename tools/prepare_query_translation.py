"""Prepare pinned OPUS-MT Russian-to-English weights for offline sound queries."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "Helsinki-NLP/opus-mt-ru-en"
REVISION = "fbd6dc73284f95536648512cc21d57f19191961a"
WEIGHTS_SHA256 = "535450eb5613f3cc912f9ca3e54cfef6c14d201b319c24a88faf776a65538b5d"
FILES = (
    "config.json",
    "generation_config.json",
    "pytorch_model.bin",
    "source.spm",
    "target.spm",
    "vocab.json",
    "tokenizer_config.json",
    "README.md",
)


def main():
    from huggingface_hub import snapshot_download

    destination = ROOT / "models/query-ru-en"
    snapshot_download(
        REPOSITORY, revision=REVISION, local_dir=destination, allow_patterns=FILES
    )
    with (destination / "pytorch_model.bin").open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise ValueError("OPUS-MT checksum mismatch")
    (destination / "provenance.json").write_text(
        json.dumps(
            {
                "repository": REPOSITORY,
                "revision": REVISION,
                "weights_sha256": WEIGHTS_SHA256,
                "license": "CC-BY-4.0",
                "purpose": "Russian-to-English sound query translation",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("OPUS-MT query translator: verified", flush=True)


if __name__ == "__main__":
    main()
