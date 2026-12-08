"""Offline FlexSED adapter. Event scores are not transcripts or separated audio."""

from __future__ import annotations

import gc
import math
import re

import numpy as np

from .audio import resample, validate
from .i18n import tr
from .processing import model_directory

FRAME_RATE = 25
COLORS = ("#a98bfa", "#69baff", "#f0a567", "#e58fb6", "#d3cd73", "#77c8a0")


def parse_queries(text: str) -> list[str]:
    queries = list(
        dict.fromkeys(part.strip() for part in re.split(r"[,;]", text) if part.strip())
    )
    if not 1 <= len(queries) <= 6 or any(len(q) > 120 for q in queries):
        raise ValueError(
            tr("Enter 1–6 events separated by commas, up to 120 characters each.")
        )
    return queries


def available() -> bool:
    root = model_directory("flexsed")
    return all(
        (root / name).is_file()
        for name in (
            "flexsed_as.pt",
            "clap-text/config.json",
            "clap-text/model.safetensors",
            "clap-text/tokenizer.json",
            "manifest.json",
        )
    )


def score_regions(
    scores,
    duration,
    query,
    channel,
    threshold=0.5,
    min_seconds=0.12,
    gap_seconds=0.12,
    color=COLORS[0],
):
    """Merge frame runs without moving the final partial frame beyond the audio."""
    scores = np.asarray(scores, dtype=np.float32)
    if scores.ndim != 1 or not np.isfinite(scores).all():
        raise ValueError(tr("Invalid FlexSED scores."))
    if not math.isfinite(duration) or duration <= 0 or not 0.05 <= threshold <= 0.95:
        raise ValueError(tr("Invalid event duration or threshold."))
    mask = scores >= threshold
    edges = np.diff(np.pad(mask.astype(np.int8), (1, 1)))
    runs = list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))
    merged = []
    for a, b in runs:
        if merged and (a - merged[-1][1]) / FRAME_RATE <= gap_seconds + 1e-9:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    regions = []
    for a, b in merged:
        start, end = a / FRAME_RATE, min(duration, b / FRAME_RATE)
        if end - start + 1e-9 >= min_seconds:
            regions.append(
                dict(
                    start=start,
                    end=end,
                    label=query,
                    channel=channel,
                    score=float(scores[a:b].max()),
                    color=color,
                )
            )
    return regions


class FlexSED:
    def __init__(self, queries, model_queries=None):
        if not available():
            raise RuntimeError(
                tr(
                    "FlexSED / CLAP weights are missing. Open Models → Download and install FlexSED, or import its offline pack."
                )
            )
        import torch
        from transformers import ClapTextModelWithProjection, RobertaTokenizerFast

        from ._vendor.flexsed.sed_decoder import Decoder, TSED_Wrapper
        from ._vendor.flexsed.transformer import Dasheng_Encoder

        self.queries = parse_queries(",".join(queries))
        from .query_translation import translate_queries

        self.model_queries = (
            translate_queries(self.queries) if model_queries is None else model_queries
        )
        if (
            not isinstance(self.model_queries, list)
            or len(self.model_queries) != len(self.queries)
            or any(
                not isinstance(q, str)
                or not q.strip()
                or len(q) > 240
                or re.search(r"[А-Яа-яЁё]", q)
                for q in self.model_queries
            )
        ):
            raise ValueError(tr("Use a non-empty English description for each sound."))
        torch.set_num_threads(2)
        root = model_directory("flexsed")
        # Match upstream prompts and encode each independently (same padding behavior).
        tokenizer = RobertaTokenizerFast.from_pretrained(
            str(root / "clap-text"), local_files_only=True
        )
        clap = ClapTextModelWithProjection.from_pretrained(
            str(root / "clap-text"), local_files_only=True
        ).eval()
        with torch.inference_mode():
            embeddings = []
            for query in self.model_queries:
                prompt = f"The sound of {query.replace('_', ' ').capitalize()}"
                tokens = tokenizer([prompt], padding=True, return_tensors="pt")
                embeddings.append(clap(**tokens).text_embeds.unsqueeze(1))
            self.query = torch.cat(embeddings, dim=1)
        del clap, tokenizer
        gc.collect()
        encoder = Dasheng_Encoder(
            target_length=1008,
            patch_size=(64, 4),
            patch_stride=(64, 4),
            embed_dim=768,
            depth=12,
            num_heads=12,
        )
        decoder = Decoder(
            embed_dim=768, depth=6, num_heads=12, cls_dim=512, fusion="adaln"
        )
        self.model = TSED_Wrapper(encoder, decoder, [6, 7, 8, 9, 10, 11], False).eval()
        state = torch.load(
            root / "flexsed_as.pt", map_location="cpu", weights_only=True, mmap=True
        )
        self.model.load_state_dict(state["model"], strict=True)
        del state

    def predict(self, data, rate, threshold=0.5, channel=0):
        """channel=0 analyses channels independently; otherwise it is one-based."""
        import torch

        data = validate(data, rate)
        if not isinstance(channel, int) or not 0 <= channel <= data.shape[1]:
            raise ValueError(tr("Select an existing channel."))
        if not 0.05 <= threshold <= 0.95:
            raise ValueError(tr("The event threshold must be between 0.05 and 0.95."))
        duration = len(data) / rate
        channels = range(data.shape[1]) if channel == 0 else [channel - 1]
        regions, curves = [], []
        with torch.inference_mode():
            for ch in channels:
                audio = resample(data[:, ch], rate, 16000)
                blocks = []
                for start in range(0, len(audio), 160000):
                    segment = audio[start : start + 160000]
                    count = min(250, math.ceil(len(segment) / 640))
                    peak = float(np.max(np.abs(segment)))
                    if peak < 1e-9:
                        blocks.append(np.zeros((len(self.queries), count), np.float32))
                        continue
                    # Preserve upstream variable-length context. Pad only to one
                    # 40 ms frame, not to ten seconds: long synthetic silence changes attention.
                    padded = np.pad(
                        segment / (peak + 1e-9),
                        (0, max(640, count * 640) - len(segment)),
                    )
                    waveform = torch.from_numpy(padded.copy()).unsqueeze(0)
                    logits = self.model(
                        self.model.forward_to_spec(waveform), self.query
                    )
                    scores = torch.sigmoid(logits)[:, 0, :count].numpy().copy()
                    if (
                        scores.shape != (len(self.queries), count)
                        or not np.isfinite(scores).all()
                    ):
                        raise RuntimeError(tr("Unexpected FlexSED output."))
                    blocks.append(scores)
                scores = np.concatenate(blocks, axis=1)
                for index, query in enumerate(self.queries):
                    regions += score_regions(
                        scores[index],
                        duration,
                        query,
                        ch + 1,
                        threshold,
                        color=COLORS[index],
                    )
                    curves.append(
                        dict(label=query, channel=ch + 1, scores=scores[index].tolist())
                    )
        regions.sort(key=lambda r: (r["start"], r["channel"], r["label"]))
        return dict(
            events=regions,
            queries=self.queries,
            model_queries=getattr(self, "model_queries", self.queries),
            threshold=threshold,
            duration=duration,
            frame_rate=FRAME_RATE,
            curves=curves,
            model="FlexSED AudioSet-Strong",
            score_kind="model_score_not_calibrated_probability",
        )


def detect_events(data, rate, queries, threshold=0.5, channel=0, model_queries=None):
    return FlexSED(queries, model_queries).predict(data, rate, threshold, channel)
