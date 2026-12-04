import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from voxloom import speech, vosk_speech


def test_invalid_folder_rejected_before_native_import(tmp_path):
    with pytest.raises(ValueError, match="Choose"):
        vosk_speech.validate_model_path(None)
    with pytest.raises(ValueError, match="Invalid"):
        vosk_speech.validate_model_path(str(tmp_path))
    for file in (
        "am/final.mdl",
        "conf/model.conf",
        "conf/mfcc.conf",
        "graph/HCLr.fst",
        "graph/Gr.fst",
    ):
        path = tmp_path / file
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"fixture")
    assert vosk_speech.validate_model_path(str(tmp_path)) == tmp_path


def test_explicit_model_path_never_uses_language_download(monkeypatch, tmp_path):
    monkeypatch.setattr(vosk_speech, "validate_model_path", lambda _: tmp_path)
    factory = Mock(return_value=object())
    monkeypatch.setitem(sys.modules, "vosk", SimpleNamespace(Model=factory))
    vosk_speech.create_engine(str(tmp_path))
    factory.assert_called_once_with(model_path=str(tmp_path))


def test_pcm_conversion_final_result_and_confidence(monkeypatch):
    recognizer = Mock()
    recognizer.AcceptWaveform.return_value = False
    recognizer.FinalResult.return_value = json.dumps(
        {
            "text": "hello world",
            "result": [
                {"word": "hello", "start": 0.1, "end": 0.2, "conf": 0.9},
                {"word": "world", "start": 0.3, "end": 0.4, "conf": 0.4},
            ],
        }
    )
    factory = Mock(return_value=recognizer)
    monkeypatch.setitem(sys.modules, "vosk", SimpleNamespace(KaldiRecognizer=factory))
    data = np.tile(np.array([[-2.0], [2.0]], np.float32), (8000, 1))
    result = vosk_speech.transcribe_with_engine(object(), data, 16000)
    pcm = np.frombuffer(
        b"".join(c.args[0] for c in recognizer.AcceptWaveform.call_args_list),
        dtype="<i2",
    )
    assert len(pcm) == 16000
    assert pcm.min() == -32768 and pcm.max() == 32767
    assert result["text"] == "hello world"
    assert result["review_count"] == 1
    assert result["segments"][0]["start"] == 0.1
    recognizer.SetWords.assert_called_once_with(True)
    recognizer.FinalResult.assert_called_once()


def test_empty_audio_recognition_returns_no_invented_text(monkeypatch):
    recognizer = Mock()
    recognizer.AcceptWaveform.return_value = False
    recognizer.FinalResult.return_value = '{"text":""}'
    monkeypatch.setitem(
        sys.modules, "vosk", SimpleNamespace(KaldiRecognizer=lambda *_: recognizer)
    )
    result = vosk_speech.transcribe_with_engine(object(), np.zeros((16000, 1)), 16000)
    assert result["text"] == "" and result["segments"] == []


def test_batch_vosk_loads_once_and_resets_recognition_for_each_region(monkeypatch):
    factory = Mock(return_value=object())
    recognize = Mock(
        return_value=dict(
            text="hello",
            language="model-defined",
            segments=[
                dict(
                    start=0.1,
                    end=0.4,
                    text="hello",
                    words=[dict(start=0.1, end=0.4, word="hello", conf=0.9)],
                )
            ],
            review_count=0,
        )
    )
    monkeypatch.setattr(vosk_speech, "create_engine", factory)
    monkeypatch.setattr(vosk_speech, "transcribe_with_engine", recognize)
    progress = []
    result = speech.transcribe_regions(
        np.zeros((64000, 1)),
        16000,
        "small",
        "en",
        [{"start": 2, "end": 3}, {"start": 0, "end": 1}],
        progress.append,
        backend="vosk",
        model_path="example",
    )
    factory.assert_called_once_with("example")
    assert recognize.call_count == 2 and result["errors"] == 0
    assert [s["start"] for s in result["segments"]] == pytest.approx([0.1, 2.1])
    assert [s["words"][0]["start"] for s in result["segments"]] == pytest.approx(
        [0.1, 2.1]
    )


def test_unknown_backend_is_not_silently_whisper():
    with pytest.raises(ValueError, match="Unknown"):
        speech.transcribe(np.zeros((16000, 1)), 16000, backend="typo")
