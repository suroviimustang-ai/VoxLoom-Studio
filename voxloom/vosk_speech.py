"""Offline Vosk adapter. Only explicit local model paths are accepted."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .audio import mono_for_speech, resample, validate
from .i18n import tr


def validate_model_path(path: str | None) -> Path:
    if not path or not Path(path).is_absolute():
        raise ValueError(tr("Choose an extracted Vosk model folder first."))
    folder = Path(path)
    required = ("am/final.mdl", "conf/model.conf", "conf/mfcc.conf")
    graph = (folder / "graph/HCLG.fst").is_file() or all(
        (folder / name).is_file() for name in ("graph/HCLr.fst", "graph/Gr.fst")
    )
    if not graph or not all((folder / name).is_file() for name in required):
        raise ValueError(
            tr(
                "Invalid Vosk model folder. Select the extracted folder containing am, conf and graph, not its parent or ZIP archive."
            )
        )
    return folder


def create_engine(path: str | None):
    folder = validate_model_path(path)
    try:
        from vosk import Model
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            tr(
                "Vosk runtime is unavailable. Install the project dependencies or use a build that includes Vosk."
            )
        ) from exc
    try:
        # Passing a path prevents the library's automatic model download.
        return Model(model_path=str(folder))
    except Exception as exc:
        raise RuntimeError(
            tr("Could not load the Vosk model: {v0}", v0=str(exc))
        ) from exc


def transcribe_with_engine(engine, data, rate, language=None):
    from vosk import KaldiRecognizer

    audio = resample(mono_for_speech(validate(data, rate)), rate, 16000)
    pcm = np.clip(np.rint(np.clip(audio, -1, 1) * 32768), -32768, 32767).astype("<i2")
    recognizer = KaldiRecognizer(engine, 16000)
    recognizer.SetWords(True)
    duration = len(audio) / 16000
    segments = []
    last_end = 0.0

    def consume(payload, fallback_end):
        nonlocal last_end
        response = json.loads(payload)
        text = response.get("text", "").strip()
        if not text:
            return
        words = response.get("result", [])
        start = float(words[0]["start"]) if words else last_end
        end = float(words[-1]["end"]) if words else fallback_end
        confidence = [float(word["conf"]) for word in words]
        if not np.isfinite([start, end, *confidence]).all():
            raise ValueError(
                tr("Vosk returned invalid timestamps or confidence values.")
            )
        start = max(0.0, min(start, duration))
        end = max(start, min(end, duration))
        low_confidence = bool(confidence and min(confidence) < 0.55)
        segments.append(
            dict(
                start=start,
                end=end,
                text=text,
                candidate_text="",
                needs_review=low_confidence,
                review_reasons=["low_word_confidence"] if low_confidence else [],
                words=words,
            )
        )
        last_end = end

    for start in range(0, len(pcm), 4000):
        if recognizer.AcceptWaveform(pcm[start : start + 4000].tobytes()):
            consume(recognizer.Result(), min((start + 4000) / 16000, duration))
    consume(recognizer.FinalResult(), duration)
    return dict(
        text=" ".join(s["text"] for s in segments),
        language=tr("model-defined"),
        segments=segments,
        review_count=sum(s["needs_review"] for s in segments),
        backend="vosk",
    )
