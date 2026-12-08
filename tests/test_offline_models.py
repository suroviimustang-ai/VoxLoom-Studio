import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from voxloom import processing
from voxloom.speech import transcribe


def test_deepfilter_runs_without_git_or_external_programs(tmp_path):
    model = processing.model_directory("DeepFilterNet3")
    if not (model / "checkpoints/model_120.ckpt.best").is_file():
        pytest.skip("Requires the optional DeepFilterNet3 model")
    empty_path = tmp_path / "empty-path"
    empty_path.mkdir()
    environment = dict(
        os.environ,
        PATH=str(empty_path),
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
    )
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import numpy as np; from voxloom.processing import denoise; "
            "audio=np.random.default_rng(1).normal(0, .01, (24000, 1)).astype('float32'); "
            "clean=denoise(audio, 48000, 'deepfilter', 1.0); "
            "assert clean.shape == audio.shape and np.isfinite(clean).all()",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("missing", (*processing.WHISPER_FILES, "vocabulary.txt"))
def test_partial_whisper_bundle_does_not_fall_back_to_download(
    tmp_path, monkeypatch, missing
):
    for name in (*processing.WHISPER_FILES, "vocabulary.txt"):
        if name != missing:
            (tmp_path / name).write_bytes(b"fixture")
    monkeypatch.setattr(processing, "model_directory", lambda _: tmp_path)
    assert not processing.whisper_ready("base")
    with pytest.raises(RuntimeError, match="Download and install"):
        transcribe(np.zeros((16000, 1), dtype=np.float32), 16000, "base")


def test_turbo_accepts_json_vocabulary(tmp_path, monkeypatch):
    for name in (*processing.WHISPER_FILES, "vocabulary.json"):
        (tmp_path / name).write_bytes(b"fixture")
    monkeypatch.setattr(processing, "model_directory", lambda _: tmp_path)
    assert processing.whisper_ready("large-v3-turbo")
