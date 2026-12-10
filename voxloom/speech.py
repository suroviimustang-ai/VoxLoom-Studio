from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from itertools import groupby

import numpy as np

from .audio import bounds, mono_for_speech, resample
from .i18n import tr
from .processing import model_directory


@dataclass
class Region:
    start: float
    end: float
    text: str = ""
    segments: list[dict] = field(default_factory=list, repr=False, compare=False)

    def as_dict(self):
        # Preserve the marker export and worker input schema. SRT uses segments.
        return {"start": self.start, "end": self.end, "text": self.text}


def review_segment(part, duration: float) -> dict:
    """Flag suspicious output; these heuristics cannot establish transcription accuracy."""
    text = part.text.strip()
    words = re.findall(r"\w+", text.lower())
    reasons = []
    if any(sum(1 for _ in group) >= 6 for _, group in groupby(words)):
        reasons.append("repetition")
    for size in range(3, min(7, len(words) // 3 + 1)):
        counts = Counter(
            tuple(words[i : i + size]) for i in range(len(words) - size + 1)
        )
        if (
            counts
            and max(counts.values()) >= 3
            and max(counts.values()) * size >= 0.45 * len(words)
        ):
            if "repetition" not in reasons:
                reasons.append("repetition")
            break
    if part.avg_logprob < -1.0:
        reasons.append("low_model_score")
    if part.no_speech_prob >= 0.6:
        reasons.append("possible_non_speech")
    if getattr(part, "compression_ratio", 0) > 2.4:
        reasons.append("high_compression")
    start = max(0.0, min(float(part.start), duration))
    end = max(start, min(float(part.end), duration))
    if len(text) > 45 * max(0.5, end - start):
        reasons.append("implausible_text_rate")
    return dict(
        start=start,
        end=end,
        text=tr("[unintelligible — listen to review]") if reasons else text,
        candidate_text=text if reasons else "",
        needs_review=bool(reasons),
        review_reasons=reasons,
        avg_logprob=float(part.avg_logprob),
        no_speech_prob=float(part.no_speech_prob),
    )


def review_sequence(segments: list[dict]) -> list[dict]:
    """Whisper can repeat a sentence across separate timestamped segments."""

    def key(record):
        return tuple(
            re.findall(r"\w+", (record.get("candidate_text") or record["text"]).lower())
        )

    for _, group in groupby(segments, key=key):
        run = list(group)
        if len(run) < 3:
            continue
        for record in run:
            if not record.get("candidate_text"):
                record["candidate_text"] = record["text"]
            record["needs_review"] = True
            record["text"] = tr("[unintelligible — listen to review]")
            if "repeated_segments" not in record.setdefault("review_reasons", []):
                record["review_reasons"].append("repeated_segments")
    return segments


def detect(
    data: np.ndarray,
    rate: int,
    threshold: float = 0.5,
    silence_ms: int = 350,
    min_speech_ms: int = 200,
) -> list[Region]:
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    # Union per-channel VAD: do not lose speech on a quieter microphone.
    intervals = []
    for channel in data.T:
        audio = resample(channel, rate, 16000)
        chunks = get_speech_timestamps(
            audio,
            VadOptions(
                threshold=threshold,
                min_speech_duration_ms=min_speech_ms,
                min_silence_duration_ms=silence_ms,
                speech_pad_ms=100,
                max_speech_duration_s=30,
            ),
        )
        intervals.extend(
            (c["start"] / 16000, min(len(data) / rate, c["end"] / 16000))
            for c in chunks
        )
    merged: list[Region] = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1].end:
            merged[-1].end = max(merged[-1].end, end)
        elif end > start:
            merged.append(Region(start, end))
    return merged


def transcribe(
    data: np.ndarray,
    rate: int,
    model: str = "small",
    language: str = "en",
    *,
    backend: str = "whisper",
    model_path: str | None = None,
) -> dict:
    engine, recognize = create_transcriber(model, backend, model_path)
    return recognize(engine, data, rate, language)


def create_transcriber(model, backend="whisper", model_path=None):
    if backend == "whisper":
        return create_whisper_engine(model), transcribe_with_engine
    if backend == "vosk":
        from .vosk_speech import create_engine
        from .vosk_speech import transcribe_with_engine as recognize

        return create_engine(model_path), recognize
    raise ValueError(tr("Unknown speech recognition engine."))


def create_whisper_engine(model: str):
    """Load one offline model per job, reusable across a batch of regions."""
    from .processing import whisper_ready

    if not whisper_ready(model):
        raise RuntimeError(
            tr(
                "Whisper {v0} is missing or damaged. Open Models → Download and install, or import an offline pack.",
                v0=model,
            )
        )
    from ctranslate2 import get_supported_compute_types
    from faster_whisper import WhisperModel

    path = model_directory(f"whisper-{model}")
    compute = "int8" if "int8" in get_supported_compute_types("cpu") else "float32"
    return WhisperModel(
        str(path),
        device="cpu",
        compute_type=compute,
        cpu_threads=4,
        local_files_only=True,
    )


def transcribe_with_engine(engine, data: np.ndarray, rate: int, language: str) -> dict:
    audio = resample(mono_for_speech(data), rate, 16000)
    parts, info = engine.transcribe(
        audio,
        language=None if language == "auto" else language,
        beam_size=5,
        temperature=0,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    segments = review_sequence(
        [review_segment(p, len(audio) / 16000) for p in parts if p.text.strip()]
    )
    return {
        "text": " ".join(p["text"] for p in segments),
        "language": info.language,
        "segments": segments,
        "review_count": sum(s["needs_review"] for s in segments),
    }


def transcribe_regions(
    data,
    rate,
    model,
    language,
    regions,
    on_progress,
    *,
    backend="whisper",
    model_path=None,
) -> dict:
    """Recognize time-ordered regions, reporting each completed result durably."""
    if not isinstance(regions, list) or not 1 <= len(regions) <= 10000:
        raise ValueError(tr("Select between one and 10000 speech fragments."))
    prepared = []
    for index, region in enumerate(regions):
        start, end = region["start"], region["end"]
        a, b = bounds(start, end, rate, len(data))
        if start < 0 or end > len(data) / rate:
            raise ValueError(tr("Speech fragment is outside the recording."))
        prepared.append((a, b, index))
    prepared.sort()
    engine, recognize = create_transcriber(model, backend, model_path)
    results, segments = [], []
    for number, (a, b, index) in enumerate(prepared, 1):
        record = dict(
            index=index,
            start=a / rate,
            end=b / rate,
            completed=number,
            total=len(prepared),
        )
        try:
            response = recognize(engine, data[a:b], rate, language)
            record.update(response, ok=True)
            record["segments"] = [
                dict(s, start=s["start"] + a / rate, end=s["end"] + a / rate)
                for s in response["segments"]
            ]
            for segment in record["segments"]:
                if "words" in segment:
                    segment["words"] = [
                        dict(
                            word,
                            start=word["start"] + a / rate,
                            end=word["end"] + a / rate,
                        )
                        for word in segment["words"]
                    ]
            segments.extend(record["segments"])
        except Exception as exc:
            record.update(ok=False, error=str(exc), text="", segments=[])
        # Persist outside the inference exception handler: disk failures must stop the job.
        on_progress(record)
        results.append(record)
    return dict(
        regions=results,
        segments=segments,
        errors=sum(not item["ok"] for item in results),
    )
