from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from voxloom import speech


@pytest.mark.parametrize(
    ("options", "expected_language"),
    [({}, "en"), ({"language": "auto"}, None), ({"language": "fr"}, "fr")],
)
def test_transcription_language_routing(monkeypatch, options, expected_language):
    engine = Mock()
    engine.transcribe.return_value = ([], SimpleNamespace(language="fr"))
    monkeypatch.setattr(speech, "create_whisper_engine", lambda _: engine)
    result = speech.transcribe(np.zeros((16000, 1)), 16000, **options)
    assert engine.transcribe.call_args.kwargs["language"] == expected_language
    assert result["language"] == "fr"


def test_batch_reuses_model_orders_regions_and_offsets_segments(monkeypatch):
    data = np.zeros((16000 * 5, 1), np.float32)
    part = SimpleNamespace(
        start=0.1,
        end=0.7,
        text="hello",
        avg_logprob=-0.1,
        no_speech_prob=0.01,
        compression_ratio=1,
    )
    engine = Mock()
    engine.transcribe.return_value = ([part], SimpleNamespace(language="en"))
    factory = Mock(return_value=engine)
    monkeypatch.setattr(speech, "create_whisper_engine", factory)
    progress = []
    result = speech.transcribe_regions(
        data,
        16000,
        "base",
        "en",
        [{"start": 3, "end": 4}, {"start": 1, "end": 2}],
        progress.append,
    )
    factory.assert_called_once_with("base")
    assert engine.transcribe.call_count == 2
    assert [r["index"] for r in progress] == [1, 0]
    assert [r["completed"] for r in progress] == [1, 2]
    assert [s["start"] for s in result["segments"]] == pytest.approx([1.1, 3.1])
    assert result["errors"] == 0


def test_batch_continues_after_fragment_error(monkeypatch):
    monkeypatch.setattr(speech, "create_whisper_engine", lambda _: object())
    recognize = Mock(
        side_effect=[
            RuntimeError("bad fragment"),
            dict(text="second", language="en", segments=[], review_count=0),
        ]
    )
    monkeypatch.setattr(speech, "transcribe_with_engine", recognize)
    progress = []
    result = speech.transcribe_regions(
        np.zeros((32000, 1)),
        16000,
        "base",
        "en",
        [{"start": 0, "end": 1}, {"start": 1, "end": 2}],
        progress.append,
    )
    assert result["errors"] == 1
    assert progress[0]["error"] == "bad fragment"
    assert progress[1]["text"] == "second"


@pytest.mark.parametrize(
    "regions",
    [
        [],
        [{"start": -1, "end": 1}],
        [{"start": 0, "end": 5}],
        [{"start": 1, "end": 1}],
        [{"start": float("nan"), "end": 1}],
    ],
)
def test_batch_rejects_invalid_intervals_before_loading_model(monkeypatch, regions):
    factory = Mock()
    monkeypatch.setattr(speech, "create_whisper_engine", factory)
    with pytest.raises(ValueError):
        speech.transcribe_regions(
            np.zeros((32000, 1)), 16000, "base", "en", regions, Mock()
        )
    factory.assert_not_called()
