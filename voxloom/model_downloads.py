"""Explicit, resumable model downloads with hash checks and atomic activation."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from pathlib import Path, PurePosixPath

from .files import write_text_atomic
from .i18n import tr


def catalog():
    from .processing import resource_root

    return json.loads(
        (resource_root() / "assets/model-downloads.json").read_text("utf-8")
    )["models"]


def model_path(name, spec=None):
    from .modelpacks import installed_directory
    from .processing import model_directory, resource_root, writable_models

    spec = catalog()[name] if spec is None else spec
    installed = installed_directory(writable_models(), name)
    if installed is not None:
        return installed
    if spec.get("backend") == "vosk":
        return resource_root() / "models" / spec["bundled_folder"]
    return model_directory(name)


def ready(name, spec=None):
    spec = catalog()[name] if spec is None else spec
    folder = model_path(name, spec)
    try:
        return all(
            (folder / filename).is_file()
            and (
                (folder / filename).stat().st_size == info["bytes"]
                or matches(folder / filename, info)
            )
            for filename, info in spec["files"].items()
        )
    except OSError:
        return False


def default_vosk_path(saved: str = "") -> str:
    """Keep a user's chosen model; otherwise discover a managed or bundled one."""
    from .vosk_speech import validate_model_path

    if saved:
        try:
            return str(validate_model_path(saved))
        except (OSError, ValueError):
            pass  # A moved or incomplete custom model must not mask a usable one.
    for name, spec in catalog().items():
        if spec.get("backend") == "vosk" and ready(name, spec):
            return str(model_path(name, spec))
    return ""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def matches(path, spec):
    if (
        path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() in (".json", ".txt", ".ini")
    ):
        # Full Windows bundles can contain CRLF metadata. The trusted pack catalog
        # uses LF; compare the same canonical bytes without modifying the bundle.
        if path.stat().st_size > spec["bytes"] * 2:
            return False
        data = path.read_bytes().replace(b"\r\n", b"\n")
        return (
            len(data) == spec["bytes"]
            and hashlib.sha256(data).hexdigest() == spec["sha256"]
        )
    return (
        path.is_file()
        and not path.is_symlink()
        and path.stat().st_size == spec["bytes"]
        and digest(path) == spec["sha256"]
    )


def fetch(url, target, *, limit, expected=None, progress=lambda *_: None):
    """Keep interrupted transfers; validate Range replies before appending."""
    if not url.startswith("https://"):
        raise ValueError(tr("Model downloads require HTTPS."))
    if target.is_symlink():
        raise ValueError(tr("Invalid model download cache."))
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if expected is None or matches(target, expected):
            progress(target.stat().st_size, target.stat().st_size)
            return target
        target.unlink()
    partial = target.with_suffix(target.suffix + ".partial")
    if partial.is_symlink():
        raise ValueError(tr("Invalid model download cache."))
    last = None
    for attempt in range(3):
        start = partial.stat().st_size if partial.exists() else 0
        if (
            expected is not None
            and start == expected["bytes"]
            and matches(partial, expected)
        ):
            os.replace(partial, target)
            progress(start, start)
            return target
        if start >= limit:
            partial.unlink()
            start = 0
        headers = {
            "User-Agent": "VoxLoom-Model-Downloader",
            "Accept-Encoding": "identity",
        }
        if start:
            headers["Range"] = f"bytes={start}-"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                if not response.url.startswith("https://"):
                    raise ValueError(tr("Model downloads require HTTPS."))
                status = response.status
                if status == 206:
                    match = re.fullmatch(
                        r"bytes (\d+)-(\d+)/(\d+)",
                        response.headers.get("Content-Range", ""),
                    )
                    if not match or int(match[1]) != start or int(match[2]) < start:
                        raise ValueError(
                            tr("Invalid server response to a resumed download.")
                        )
                    total = int(match[3])
                    if int(match[2]) >= total:
                        raise ValueError(
                            tr("Invalid server response to a resumed download.")
                        )
                    mode = "ab"
                elif status == 200:
                    start = 0
                    total = int(response.headers.get("Content-Length", 0))
                    mode = "wb"
                else:
                    raise ValueError(
                        tr("Unexpected model download response: {code}", code=status)
                    )
                if total > limit:
                    raise ValueError(tr("The model download exceeds its allowed size."))
                received = start
                with partial.open(mode) as output:
                    while chunk := response.read(1024**2):
                        received += len(chunk)
                        if received > limit:
                            raise ValueError(
                                tr("The model download exceeds its allowed size.")
                            )
                        output.write(chunk)
                        progress(received, total or limit)
                if total and received != total:
                    raise OSError(tr("The model download was interrupted."))
            if expected is not None and not matches(partial, expected):
                partial.unlink(missing_ok=True)
                raise ValueError(
                    tr("Downloaded model checksum mismatch. Please retry.")
                )
            os.replace(partial, target)
            return target
        except (TimeoutError, urllib.error.URLError, ConnectionError, OSError) as exc:
            last = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code == 416:
                partial.unlink(missing_ok=True)
            if attempt < 2:
                time.sleep(attempt + 1)
    raise RuntimeError(
        tr(
            "Model download failed. Check your connection and retry; partial downloads are kept. {detail}",
            detail=str(last),
        )
    ) from last


def download_model(name, *, progress=lambda *_: None, staging_root=None):
    from PyQt6.QtCore import QLockFile

    from .processing import writable_models

    sources = catalog()
    if name not in sources:
        raise ValueError(tr("Unknown model download."))
    root = writable_models()
    root.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(root / f".download-{name}.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise RuntimeError(
            tr(
                "This model is being downloaded in another VoxLoom window. Please wait and retry."
            )
        )
    try:
        return _download_model(
            name, sources[name], root, progress=progress, staging_root=staging_root
        )
    finally:
        lock.unlock()


def _download_model(name, spec, root: Path, *, progress, staging_root):
    from .modelpacks import install_pack

    expected = spec["files"]
    for filename in expected:
        path = PurePosixPath(filename)
        if (
            path.is_absolute()
            or ".." in path.parts
            or "\\" in filename
            or ":" in filename
        ):
            raise ValueError(tr("Invalid model download catalog."))
    progress({"phase": "checking", "downloaded": 0, "total": 0})
    current = model_path(name, spec)
    if all(matches(current / f, info) for f, info in expected.items()):
        return {"model": name, "path": str(current), "already_installed": True}
    key = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:24]
    cache = root / ".downloads" / key
    cache.mkdir(parents=True, exist_ok=True)
    required = sum(f["bytes"] for f in expected.values())
    if (
        shutil.disk_usage(root).free
        < 2 * required + spec.get("max_bytes", 0) + 64 * 1024**2
    ):
        raise OSError(
            tr("There is not enough free space to download and install this model.")
        )
    last_report = 0.0

    def report(done, total, file=""):
        nonlocal last_report
        now = time.monotonic()
        if now - last_report > 0.2 or done == total:
            progress(
                {
                    "phase": "downloading",
                    "downloaded": done,
                    "total": total,
                    "file": file,
                }
            )
            last_report = now

    if spec["kind"] == "pack":
        archive = fetch(
            spec["url"],
            cache / "model.zip",
            limit=spec["max_bytes"],
            expected=spec,
            progress=report,
        )
        with zipfile.ZipFile(archive) as zf:
            if json.loads(zf.read("pack.json")).get("model") != name:
                raise ValueError(tr("The downloaded pack contains a different model."))
        progress({"phase": "installing", "downloaded": 0, "total": 0})
        installed = install_pack(archive, staging_root=staging_root)
        if installed != name:
            raise ValueError(tr("The downloaded pack contains a different model."))
        archive.unlink(missing_ok=True)
        return {"model": name, "path": str(model_path(name, spec))}
    archive = None
    if spec["kind"] == "archive":
        archive = fetch(
            spec["url"], cache / "model.zip", limit=spec["max_bytes"], progress=report
        )
    stage = (Path(staging_root) if staging_root else root) / (
        ".install-" + uuid.uuid4().hex
    )
    stage.mkdir(parents=True, exist_ok=True)
    try:
        downloaded = 0
        for filename, info in expected.items():
            target = stage / filename
            target.parent.mkdir(parents=True, exist_ok=True)
            if archive is not None:
                with zipfile.ZipFile(archive) as zf:
                    member = zf.getinfo(spec["prefix"] + filename)
                    if member.file_size > info["bytes"] * 2 + 1024:
                        raise ValueError(tr("The model file exceeds the allowed size."))
                    with zf.open(member) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output, 1024**2)
                if target.suffix in (".json", ".txt", ".ini"):
                    target.write_bytes(target.read_bytes().replace(b"\r\n", b"\n"))
            elif "inline" in info:
                target.write_text(info["inline"], encoding="utf-8", newline="\n")
            else:
                local = fetch(
                    info["url"],
                    cache / filename,
                    limit=info["bytes"],
                    expected=info,
                    progress=lambda done, total, file=filename: report(
                        downloaded + done, required, file
                    ),
                )
                shutil.copyfile(local, target)
            if not matches(target, info):
                if archive is not None:
                    archive.unlink(missing_ok=True)
                raise ValueError(tr("Model checksum mismatch: {v0}", v0=filename))
            downloaded += info["bytes"]
        progress({"phase": "installing", "downloaded": required, "total": required})
        parent = root / name
        parent.mkdir(exist_ok=True)
        revision = "revision-" + uuid.uuid4().hex
        destination = parent / revision
        os.replace(stage, destination)
        try:
            write_text_atomic(
                parent / "current.json", json.dumps({"revision": revision})
            )
        except BaseException:
            shutil.rmtree(destination)
            raise
        shutil.rmtree(cache)
        return {"model": name, "path": str(destination)}
    except (zipfile.BadZipFile, KeyError, ValueError):
        if archive is not None:
            archive.unlink(missing_ok=True)
        raise
    finally:
        if stage.exists():
            shutil.rmtree(stage)
