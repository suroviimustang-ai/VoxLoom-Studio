"""Exercise interrupted transfers and activation without downloading real weights."""

import hashlib
import io
import json
import urllib.error
import zipfile
from unittest.mock import Mock

import pytest
from PyQt6.QtCore import QLockFile

from voxloom import model_downloads as downloads
from voxloom import modelpacks, processing


def info(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class Response(io.BytesIO):
    url = "https://example.test/model"

    def __init__(self, data, status=200, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {"Content-Length": str(len(data))}


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setenv("VOXLOOM_MODEL_HOME", str(tmp_path / "models"))
    monkeypatch.setattr(downloads.time, "sleep", lambda _: None)
    monkeypatch.setattr(
        downloads,
        "model_path",
        lambda name, spec=None: (
            modelpacks.installed_directory(processing.writable_models(), name)
            or tmp_path / "absent"
        ),
    )
    payload = b"verified weights"
    spec = {
        "kind": "files",
        "files": {"model.bin": {**info(payload), "url": "https://example.test/model"}},
    }
    monkeypatch.setattr(downloads, "catalog", lambda: {"test": spec})
    return spec, payload


@pytest.mark.parametrize("status", [200, 206])
def test_resume_or_restart_when_server_ignores_range(tmp_path, monkeypatch, status):
    payload = b"complete weights"
    target = tmp_path / "model.bin"
    target.with_suffix(".bin.partial").write_bytes(payload[:5])
    response = Response(
        payload[5:] if status == 206 else payload,
        status,
        {
            "Content-Range": f"bytes 5-{len(payload) - 1}/{len(payload)}",
            "Content-Length": str(len(payload)),
        },
    )
    opener = Mock(return_value=response)
    monkeypatch.setattr(downloads.urllib.request, "urlopen", opener)
    downloads.fetch(
        "https://example.test/model", target, limit=len(payload), expected=info(payload)
    )
    assert opener.call_args.args[0].headers["Range"] == "bytes=5-"
    assert target.read_bytes() == payload


def test_bad_range_never_appends(tmp_path, monkeypatch):
    target = tmp_path / "model.bin"
    partial = target.with_suffix(".bin.partial")
    partial.write_bytes(b"keep")
    monkeypatch.setattr(
        downloads.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: Response(
            b"wrong", 206, {"Content-Range": "bytes 0-4/9"}
        ),
    )
    with pytest.raises(ValueError, match="resumed"):
        downloads.fetch("https://example.test/model", target, limit=9)
    assert partial.read_bytes() == b"keep"
    assert not target.exists()


def test_connection_failure_keeps_partial_for_next_attempt(
    tmp_path, monkeypatch, sandbox
):
    target = tmp_path / "weights"
    partial = target.with_suffix(".partial")
    partial.write_bytes(b"keep")
    opener = Mock(side_effect=urllib.error.URLError("offline"))
    monkeypatch.setattr(downloads.urllib.request, "urlopen", opener)
    with pytest.raises(RuntimeError, match="partial downloads are kept"):
        downloads.fetch("https://example.test/model", target, limit=100)
    assert partial.read_bytes() == b"keep"
    assert opener.call_count == 3


def test_verified_install_is_discovered_without_second_download(
    tmp_path, monkeypatch, sandbox
):
    spec, payload = sandbox
    opener = Mock(side_effect=lambda *_a, **_kw: Response(payload))
    monkeypatch.setattr(downloads.urllib.request, "urlopen", opener)
    result = downloads.download_model("test")
    assert result["path"] == str(
        modelpacks.installed_directory(processing.writable_models(), "test")
    )
    assert downloads.ready("test", spec)
    assert downloads.download_model("test")["already_installed"]
    assert opener.call_count == 1


def test_bad_hash_preserves_active_revision(tmp_path, monkeypatch, sandbox):
    spec, payload = sandbox
    monkeypatch.setattr(
        downloads.urllib.request, "urlopen", lambda *_a, **_kw: Response(payload)
    )
    downloads.download_model("test")
    previous = modelpacks.installed_directory(processing.writable_models(), "test")
    spec["files"]["model.bin"] = {
        **info(b"new weights here"),
        "url": "https://example.test/model",
    }
    with pytest.raises(ValueError, match="checksum"):
        downloads.download_model("test")
    assert (
        modelpacks.installed_directory(processing.writable_models(), "test") == previous
    )
    assert (previous / "model.bin").read_bytes() == payload


def test_pointer_failure_does_not_activate_model(tmp_path, monkeypatch, sandbox):
    _, payload = sandbox
    monkeypatch.setattr(
        downloads.urllib.request, "urlopen", lambda *_a, **_kw: Response(payload)
    )
    monkeypatch.setattr(
        downloads,
        "write_text_atomic",
        Mock(side_effect=PermissionError("locked pointer")),
    )
    with pytest.raises(PermissionError):
        downloads.download_model("test")
    assert modelpacks.installed_directory(processing.writable_models(), "test") is None
    assert not list(processing.writable_models().rglob("revision-*"))


def test_archive_extracts_only_expected_files_and_verifies(
    tmp_path, monkeypatch, sandbox
):
    spec, payload = sandbox
    spec.update(
        kind="archive",
        url="https://example.test/model.zip",
        prefix="model/",
        max_bytes=4096,
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("model/model.bin", payload)
        archive.writestr("../../escape", b"not extracted")
    monkeypatch.setattr(
        downloads.urllib.request,
        "urlopen",
        lambda *_a, **_kw: Response(buffer.getvalue()),
    )
    downloads.download_model("test")
    assert not (tmp_path / "escape").exists()
    assert downloads.ready("test", spec)


def test_broken_archive_retry_can_download_again(tmp_path, monkeypatch, sandbox):
    spec, _ = sandbox
    spec.update(
        kind="archive",
        url="https://example.test/model.zip",
        prefix="model/",
        max_bytes=4096,
    )
    opener = Mock(side_effect=lambda *_a, **_kw: Response(b"bad zip"))
    monkeypatch.setattr(downloads.urllib.request, "urlopen", opener)
    for _ in range(2):
        with pytest.raises(zipfile.BadZipFile):
            downloads.download_model("test")
    assert opener.call_count == 2


def test_two_instances_cannot_write_same_download(tmp_path, sandbox):
    root = processing.writable_models()
    root.mkdir()
    lock = QLockFile(str(root / ".download-test.lock"))
    assert lock.tryLock(0)
    try:
        with pytest.raises(RuntimeError, match="another VoxLoom"):
            downloads.download_model("test")
    finally:
        lock.unlock()


def test_catalog_paths_and_urls_are_pinned():
    catalog = downloads.catalog()
    assert "squim-objective" in catalog and len(catalog) == 9
    for name, spec in catalog.items():
        assert spec["source"].startswith("https://")
        for filename, record in spec["files"].items():
            assert ".." not in filename and not filename.startswith("/")
            assert len(record["sha256"]) == 64 and record["bytes"] > 0
            if "url" in record:
                assert "/resolve/main/" not in record["url"]
        if name in modelpacks.load_catalog():
            expected = modelpacks.load_catalog()[name]["files"]
            assert {
                f: {k: v for k, v in r.items() if k in ("bytes", "sha256")}
                for f, r in spec["files"].items()
            } == expected


def test_http_and_unknown_models_rejected(tmp_path, sandbox):
    with pytest.raises(ValueError, match="HTTPS"):
        downloads.fetch("http://example.test/model", tmp_path / "model", limit=10)
    with pytest.raises(ValueError, match="Unknown"):
        downloads.download_model("../outside")


def test_fully_received_partial_is_verified_without_network(tmp_path, monkeypatch):
    target = tmp_path / "weights.bin"
    payload = b"complete weights"
    target.with_suffix(".bin.partial").write_bytes(payload)
    monkeypatch.setattr(
        downloads.urllib.request,
        "urlopen",
        Mock(side_effect=AssertionError("unexpected network request")),
    )
    downloads.fetch(
        "https://example.test/model", target, limit=len(payload), expected=info(payload)
    )
    assert target.read_bytes() == payload


def test_incomplete_saved_vosk_falls_back_to_managed_model(tmp_path, monkeypatch):
    saved = tmp_path / "old"
    (saved / "am").mkdir(parents=True)
    (saved / "am/final.mdl").write_bytes(b"left over")
    monkeypatch.setattr(downloads, "ready", lambda name, _: name == "vosk-ru")
    monkeypatch.setattr(downloads, "model_path", lambda *_: tmp_path / "managed")
    assert downloads.default_vosk_path(str(saved)) == str(tmp_path / "managed")


def test_managed_vosk_found_on_next_start(tmp_path, monkeypatch):
    root = tmp_path / "models"
    monkeypatch.setenv("VOXLOOM_MODEL_HOME", str(root))
    revision = "revision-" + "a" * 32
    model = root / "vosk-en" / revision
    (model / "am").mkdir(parents=True)
    (model / "am/final.mdl").write_bytes(b"test")
    (model.parent / "current.json").write_text(json.dumps({"revision": revision}))
    monkeypatch.setattr(
        downloads,
        "catalog",
        lambda: {
            "vosk-en": {"backend": "vosk", "files": {"am/final.mdl": info(b"test")}}
        },
    )
    assert downloads.default_vosk_path() == str(model)


def test_windows_metadata_matches_canonical_catalog_without_redownload(
    tmp_path, monkeypatch
):
    path = tmp_path / "config.json"
    path.write_bytes(b'{\r\n"test":true\r\n}\r\n')
    spec = {"files": {"config.json": info(b'{\n"test":true\n}\n')}}
    monkeypatch.setattr(downloads, "model_path", lambda *_: tmp_path)
    assert downloads.matches(path, spec["files"]["config.json"])
    assert downloads.ready("test", spec)
    assert b"\r\n" in path.read_bytes()
