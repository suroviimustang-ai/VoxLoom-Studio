"""Local, non-intrusive estimates of STOI on matched speech excerpts."""

from __future__ import annotations

import math

import numpy as np

from .audio import resample
from .i18n import tr
from .model_downloads import catalog, matches, model_path
from .speech import detect

MODEL = "squim-objective"
RATE = 16000
MAX_EXCERPTS = 6


def load_predictor():
    spec = catalog()[MODEL]
    filename, record = next(iter(spec["files"].items()))
    path = model_path(MODEL, spec) / filename
    if not matches(path, record):
        raise RuntimeError(tr("Open Models and download or repair SQUIM Objective."))
    try:
        import torch
        from torchaudio.models import squim_objective_base
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            tr(
                "SQUIM requires the PyTorch and TorchAudio runtime. See the build guide."
            )
        ) from exc
    model = squim_objective_base()
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.eval()

    @torch.inference_mode()
    def predict(samples):
        tensor = torch.from_numpy(np.array(samples, dtype=np.float32, copy=True))
        return model(tensor.unsqueeze(0))[0].item()

    return predict


def speech_intervals(channel, rate):
    """Limit VAD memory for long recordings and merge adjoining block boundaries."""
    if len(channel) < rate:
        return []
    intervals = []
    for offset in range(0, len(channel), 30 * rate):
        block = channel[offset : offset + 30 * rate]
        for region in detect(block[:, None], rate):
            start = offset + round(region.start * rate)
            end = offset + min(len(block), round(region.end * rate))
            if intervals and start <= intervals[-1][1]:
                intervals[-1] = (intervals[-1][0], max(end, intervals[-1][1]))
            else:
                intervals.append((start, end))
    return intervals


def excerpts(intervals, rate):
    """Split voiced regions into 1–4 s excerpts and sample across the recording."""
    windows = []
    for start, end in intervals:
        if end - start < rate:
            continue
        count = math.ceil((end - start) / (4 * rate))
        edges = np.linspace(start, end, count + 1, dtype=np.int64).tolist()
        windows.extend(zip(edges, edges[1:]))
    if len(windows) <= MAX_EXCERPTS:
        return windows
    return [
        windows[i]
        for i in np.linspace(0, len(windows) - 1, MAX_EXCERPTS).round().astype(int)
    ]


def score(channel, rate, start, end, intervals, predict):
    voiced = sum(max(0, min(end, b) - max(start, a)) for a, b in intervals)
    if voiced < rate // 2:
        return None
    samples = resample(channel[start:end], rate, RATE)
    if not np.isfinite(samples).all() or np.max(np.abs(samples)) < 1e-8:
        return None
    value = predict(samples)
    return value if math.isfinite(value) and 0 <= value <= 1 else None


def assess(original, rate, processed=None):
    if processed is not None and processed.shape != original.shape:
        raise ValueError(tr("The two tracks must have matching channels and duration."))
    tracks = [original] if processed is None else [original, processed]
    channels = []
    predict = None
    for index in range(original.shape[1]):
        regions = [speech_intervals(track[:, index], rate) for track in tracks]
        windows = excerpts(regions[0], rate)
        if not windows and processed is not None:
            windows = excerpts(regions[1], rate)
        rows = []
        for start, end in windows:
            if predict is None:
                predict = load_predictor()
            values = [
                score(track[:, index], rate, start, end, spans, predict)
                for track, spans in zip(tracks, regions, strict=True)
            ]
            rows.append(dict(start=start / rate, end=end / rate, scores=values))
        medians = []
        for side in range(len(tracks)):
            values = [row["scores"][side] for row in rows]
            medians.append(
                float(np.median(values)) if values and None not in values else None
            )
        channels.append(dict(excerpts=rows, medians=medians))
    return {"channels": channels}
