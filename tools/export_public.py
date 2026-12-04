"""Create a new, allowlisted source tree. Never export the working directory wholesale."""

import argparse
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP = (
    ".editorconfig",
    ".gitattributes",
    "PSScriptAnalyzerSettings.psd1",
    "requirements-dev.txt",
    "README.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    ".gitignore",
    "pyproject.toml",
    "requirements.txt",
    "requirements-neural.txt",
    "requirements-flexsed.txt",
    "requirements-lock.txt",
    "model-sources.json",
    "main.py",
    "run.ps1",
    "build.ps1",
    "build-flexsed.ps1",
    "VoxLoom.spec",
)
TOOLS = (
    "check_style.py",
    "check_powershell.ps1",
    "prepare_models.py",
    "prepare_flexsed.py",
    "prepare_query_translation.py",
    "prepare_assets.py",
    "prepare_speech_fixture.ps1",
    "collect_licenses.py",
    "check_qt_imports.py",
    "verify_release.py",
    "finalize_flexsed_release.py",
    "check_startup.py",
    "recipe_chain_dsp.py",
    "export_public.py",
    "install_dependencies.py",
    "ci_install.py",
    "doctor.py",
    "build_portable.py",
    "build_model_packs.py",
    "package_release.py",
    "prepare_speech_fixture.py",
    "prepare_vosk_fixture.py",
    "run_strong_noise_demo.py",
    "verify_native_bundle.py",
    "check_package.py",
    "release_assets.py",
    "windows_runtime.py",
)
DOCS = (
    "ARCHITECTURE.md",
    "RELEASING.md",
    "LICENSES.md",
    "BUILDING.md",
    "CODING_STANDARDS.md",
    "PUBLISHING.md",
    "DOWNLOADS.md",
    "MODULES.md",
    "CLEANUP_GUIDE.md",
    "DEMO.md",
    "STRONG_NOISE_DEMO.md",
    "RELEASE_NOTES.md",
)


PUBLIC_DEMO_AUDIO = {
    "assets/benchmarks/strong-noise/audio/00-clean.wav": "f5ae7c53857f0629eaa9d0513cfe850c86f126cf8b923526a57f979eac261850",
    "assets/benchmarks/strong-noise/audio/01-noisy.wav": "3b1211ac34afb22d9509c55604d377d97b395ac1e40118f648f8910640deeee2",
    "assets/benchmarks/strong-noise/audio/02-notch.wav": "cce31d5c9b9261dc6b111ec65b7cc755370ed8fabf8ab574561920d77adb3f5b",
    "assets/benchmarks/strong-noise/audio/03-speech-eq.wav": "207ed91439961340713cbca79f7a45de089e25536ae833870295eda43352b006",
    "assets/benchmarks/strong-noise/audio/04-spectral-adaptive.wav": "4829b079ae78c9942cfa0b9228aea82b3c3f8b3f69186d216b1b2c7341a0330f",
    "assets/benchmarks/strong-noise/audio/05-spectral-profile.wav": "921568a6652be69d636802a5d84d2911cc8e493726d0f7b53f872725b3b2fe18",
    "assets/benchmarks/strong-noise/audio/06-rnnoise.wav": "a97b7dda21aa48bccc33de9e437fe3cbe133ba4c2d07afefb1ded675468a15da",
    "assets/benchmarks/strong-noise/audio/07-deepfilter-80.wav": "3dfa3f70eb7cf266f1f70d4b6aaed003dd191f69b562f7e4e8283144cb3cb115",
    "assets/benchmarks/strong-noise/audio/08-deepfilter-100.wav": "29747926c1d330e3f58ba76ed7f558b2c374a1faf0bfe7c710469317876f9e86",
    "assets/benchmarks/strong-noise/audio/09-chain.wav": "b076cbcc47b298a193db7de415ea39272bffe918157a1780fbeeb2b60caaa0d4",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export(destination):
    destination.mkdir(parents=True, exist_ok=False)
    paths = [ROOT / name for name in TOP]
    paths += [ROOT / "tools" / name for name in TOOLS]
    paths += [ROOT / "docs" / name for name in DOCS]
    paths += [ROOT / "packaging/VoxLoom-FlexSED.iss"]
    paths += [
        ROOT / "packaging/VoxLoom-Compact.iss",
        ROOT / "packaging/tool-sources.json",
    ]
    for folder in ("voxloom", "tests", "assets", "licenses", ".github"):
        paths += [
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file()
            and "__pycache__" not in p.parts
            and p.suffix not in (".pyc", ".log")
        ]
    manifest = []
    for source in sorted(set(paths)):
        relative = source.relative_to(ROOT)
        if source.suffix.lower() in (
            ".wav",
            ".flac",
            ".mp3",
            ".ogg",
            ".aac",
            ".m4a",
            ".srt",
            ".pt",
            ".pth",
            ".npy",
            ".npz",
            ".bin",
            ".safetensors",
        ):
            if PUBLIC_DEMO_AUDIO.get(relative.as_posix()) != digest(source):
                raise ValueError(
                    f"Private/binary data in public source list: {relative}"
                )
        if source.stat().st_size >= 95 * 1024**2:
            raise ValueError(f"File too large for public sources: {relative}")
        if source.suffix not in (".png", ".ico", ".icns", ".wav"):
            content = source.read_text(encoding="utf-8-sig", errors="replace")
            # Literal local-user paths and likely credential formats, not generic examples.
            if re.search(
                r"(?i)[a-z]:[/\\]Users[/\\]sever|gh[pousr]_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}",
                content,
            ):
                raise ValueError(f"Potential private information: {relative}")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        manifest.append(
            dict(
                path=relative.as_posix(),
                bytes=target.stat().st_size,
                sha256=digest(target),
            )
        )
    (destination / "SOURCE_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    archive = destination.parent / (destination.name + ".zip")
    with zipfile.ZipFile(
        archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zf:
        for path in sorted(destination.rglob("*")):
            if path.is_file():
                zf.write(
                    path, str(Path(destination.name) / path.relative_to(destination))
                )
    print(
        json.dumps(
            dict(
                source_tree=str(destination),
                archive=str(archive),
                files=len(manifest),
                bytes=archive.stat().st_size,
                sha256=digest(archive),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--destination", type=Path, default=ROOT / "public-export/VoxLoom-Studio"
    )
    export(parser.parse_args().destination.resolve())
