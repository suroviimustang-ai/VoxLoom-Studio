import json
import subprocess
import sys

import numpy as np
import pytest

from voxloom import intelligibility as metric


def test_sampling_spans_first_and_last_voiced_regions():
    windows = metric.excerpts([(0, 750), (2000, 54321)], 1000)
    assert len(windows) == metric.MAX_EXCERPTS
    assert windows[0][0] == 2000 and windows[-1][1] == 54321
    assert all(1000 <= b - a <= 4000 for a, b in windows)
    assert all(b <= c for (_, b), (c, _) in zip(windows, windows[1:]))


def test_no_detected_speech_has_no_number_or_model_load(monkeypatch):
    monkeypatch.setattr(metric, "speech_intervals", lambda *_: [])
    monkeypatch.setattr(metric, "load_predictor", lambda: pytest.fail("loaded model"))
    report = metric.assess(np.zeros((32000, 2), np.float32), 16000)
    assert report["channels"] == [{"excerpts": [], "medians": [None]}] * 2


def test_matching_excerpts_channel_isolation_and_missing_scores(monkeypatch):
    rate = 8000
    original = np.ones((4 * rate, 2), np.float32) * 0.25
    processed = original * 2
    processed[:, 1] = 0
    processed[-rate:, 0] = 0
    intervals = [(0, rate), (3 * rate, 4 * rate)]
    monkeypatch.setattr(
        metric,
        "speech_intervals",
        lambda channel, _: [(a, b) for a, b in intervals if np.any(channel[a:b])],
    )

    def predict(samples):
        assert len(samples) == 16000
        return float(np.median(samples))

    monkeypatch.setattr(metric, "load_predictor", lambda: predict)
    left, right = metric.assess(original, rate, processed)["channels"]
    assert left["excerpts"][0]["scores"] == pytest.approx([0.25, 0.5], abs=0.001)
    assert left["excerpts"][1]["scores"][1] is None
    assert left["medians"][1] is None and right["medians"][1] is None
    assert metric.assess(processed[:, 1:], rate, original[:, 1:])["channels"][0][
        "medians"
    ][1] == pytest.approx(0.25, abs=0.001)


def test_mismatched_tracks_rejected():
    with pytest.raises(ValueError, match="matching"):
        metric.assess(np.ones((8000, 1)), 8000, np.ones((7999, 1)))


def test_worker_with_optional_weights_on_public_speech(tmp_path):
    from voxloom.audio import load_audio
    from voxloom.model_downloads import ready
    from voxloom.processing import resource_root

    if not ready(metric.MODEL):
        pytest.skip("SQUIM weights are optional")
    audio, rate = load_audio(
        str(resource_root() / "assets/benchmarks/strong-noise/audio/00-clean.wav")
    )
    samples = tmp_path / "audio.npy"
    np.save(samples, audio[rate : 4 * rate], allow_pickle=False)
    request = tmp_path / "request.json"
    request.write_text(
        json.dumps({"action": "intelligibility", "input": str(samples), "rate": rate}),
        encoding="utf-8",
    )
    process = subprocess.run(
        [sys.executable, str(resource_root() / "main.py"), "--worker", str(request)],
        capture_output=True,
        timeout=120,
    )
    report = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert process.returncode == 0 and report["ok"], report
    channel = report["channels"][0]
    assert 0 < channel["medians"][0] <= 1
