"""Reproducible local -5 dB experiment using VoxLoom's production adapters."""

# Thread/offline settings must precede imports of native inference libraries.
# ruff: noqa: E402

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/strong-noise-reproduction"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "2"

import numpy as np
import soundfile as sf

from voxloom.speech import create_whisper_engine, detect, transcribe_with_engine


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def tokens(text):
    text = text.lower().replace("\u2019", "'")
    text = re.sub(r"\bmr\.?\b", "mister", text)
    return re.findall(r"[a-z]+(?:'[a-z]+)?", text)


def word_errors(reference, hypothesis):
    ref, hyp = tokens(reference), tokens(hypothesis)
    distances = np.zeros((len(ref) + 1, len(hyp) + 1), dtype=np.int32)
    distances[:, 0] = np.arange(len(ref) + 1)
    distances[0, :] = np.arange(len(hyp) + 1)
    for i, word in enumerate(ref, 1):
        for j, other in enumerate(hyp, 1):
            distances[i, j] = min(
                distances[i - 1, j] + 1,
                distances[i, j - 1] + 1,
                distances[i - 1, j - 1] + (word != other),
            )
    i, j = len(ref), len(hyp)
    alignment = []
    while i or j:
        if (
            i
            and j
            and distances[i, j] == distances[i - 1, j - 1] + (ref[i - 1] != hyp[j - 1])
        ):
            alignment.append(
                {
                    "op": "equal" if ref[i - 1] == hyp[j - 1] else "substitute",
                    "reference": ref[i - 1],
                    "hypothesis": hyp[j - 1],
                }
            )
            i, j = i - 1, j - 1
        elif i and distances[i, j] == distances[i - 1, j] + 1:
            alignment.append(
                {"op": "delete", "reference": ref[i - 1], "hypothesis": ""}
            )
            i -= 1
        else:
            alignment.append(
                {"op": "insert", "reference": "", "hypothesis": hyp[j - 1]}
            )
            j -= 1
    counts = {
        name: sum(a["op"] == name for a in alignment)
        for name in ("substitute", "delete", "insert")
    }
    return {
        "reference_words": len(ref),
        "hypothesis_words": len(hyp),
        "edits": int(distances[-1, -1]),
        "wer_percent": float(100 * distances[-1, -1] / len(ref)),
        **counts,
        "alignment": alignment[::-1],
    }


def rms(data):
    return float(np.sqrt(np.mean(np.asarray(data, dtype=np.float64) ** 2)))


def write_json(path, data):
    temporary = Path(path).with_suffix(".pending")
    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    temporary.replace(path)


def process_stage(case_key, stage_index, data, rate, spec, noise):
    folder = OUT / "jobs" / case_key / str(stage_index)
    folder.mkdir(parents=True, exist_ok=True)
    np.save(folder / "input.npy", data, allow_pickle=False)
    request = dict(action="denoise", rate=rate, input=str(folder / "input.npy"), **spec)
    if request.pop("use_profile", False):
        np.save(folder / "noise.npy", noise, allow_pickle=False)
        request["noise"] = str(folder / "noise.npy")
    request_path = folder / "request.json"
    write_json(request_path, request)
    started = time.monotonic()
    with (folder / "worker.log").open("w", encoding="utf-8") as log:
        run = subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--worker", str(request_path)],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=300,
        )
    response_path = folder / "result.json"
    response = (
        json.loads(response_path.read_text(encoding="utf-8"))
        if response_path.exists()
        else {}
    )
    if run.returncode or not response.get("ok"):
        raise RuntimeError(
            f"{case_key}: worker failed: {response}. See {folder / 'worker.log'}"
        )
    output = np.load(folder / "output.npy", allow_pickle=False)
    assert output.shape == data.shape and np.isfinite(output).all()
    return output, {
        "settings": spec,
        "seconds": time.monotonic() - started,
        "response": response,
    }


def main():
    for directory in ("raw", "audio", "transcripts", "jobs"):
        (OUT / directory).mkdir(exist_ok=True)
    provenance = json.loads(
        (ROOT / "assets/benchmarks/strong-noise/whisper-results.json").read_text(
            encoding="utf-8"
        )
    )["source"]
    if len(sys.argv) != 2:
        raise SystemExit(
            "Usage: python tools/run_strong_noise_demo.py /path/to/1272-128104-0004.flac"
        )
    source_path = Path(sys.argv[1]).resolve()
    assert digest(source_path) == provenance["sha256"]
    clean, rate = sf.read(source_path, dtype="float32", always_2d=True)
    assert rate == 16000 and clean.shape[1] == 1
    assert word_errors("one two three", "one four three five")["edits"] == 2
    assert word_errors("one two", "")["delete"] == 2
    assert word_errors("Mr. Smith", "mister smith")["edits"] == 0

    pad = rate
    clean = np.pad(clean, ((pad, pad), (0, 0)))
    span = slice(pad, len(clean) - pad)
    rng = np.random.default_rng(20261130)
    white = rng.standard_normal(len(clean))
    frequencies = np.fft.rfftfreq(len(clean), 1 / rate)
    pink = np.fft.irfft(
        np.fft.rfft(rng.standard_normal(len(clean)))
        / np.sqrt(np.maximum(frequencies, 20)),
        n=len(clean),
    )
    t = np.arange(len(clean)) / rate
    hum = sum(np.sin(2 * np.pi * 60 * k * t + 0.2 * k) / k for k in (1, 2, 3))
    components = [component / rms(component[span]) for component in (white, pink, hum)]
    # The fractions describe component powers before final summation/scaling;
    # total SNR is measured after summation, so cross terms are accounted for.
    noise = sum(
        np.sqrt(weight) * component
        for weight, component in zip((0.60, 0.25, 0.15), components)
    )[:, None]
    noise *= rms(clean[span]) * 10 ** (5 / 20) / rms(noise[span])
    noisy = clean.astype(np.float64) + noise
    shared_gain = min(1.0, 0.8 / float(np.max(np.abs(noisy))))
    clean = (clean * shared_gain).astype(np.float32)
    noise = (noise * shared_gain).astype(np.float32)
    noisy = (noisy * shared_gain).astype(np.float32)
    actual_snr = 20 * np.log10(rms(clean[span]) / rms((noisy - clean)[span]))
    assert abs(actual_snr + 5) < 1e-5 and np.max(np.abs(noisy)) <= 0.801
    sf.write(OUT / "raw/added-noise-only.wav", noise, rate, subtype="FLOAT")
    profile = noisy[round(0.10 * rate) : round(0.90 * rate)].copy()
    np.testing.assert_array_equal(clean[:rate], 0)

    notch = dict(
        method="dsp", strength=1.0, hum_frequency=60, hum_harmonics=3, low_cut=70
    )
    cases = [
        ("00-clean", "Original reference", []),
        ("01-noisy", "Strong noise (-5 dB SNR)", []),
        ("02-notch", "Harmonic notch + high-pass", [notch]),
        (
            "03-speech-eq",
            "Speech EQ",
            [
                dict(
                    method="speech_eq",
                    strength=1.0,
                    effect_options={"body": -3, "clarity": 3, "treble": -3},
                )
            ],
        ),
        (
            "04-spectral-adaptive",
            "SpectralGate adaptive 95%",
            [dict(method="spectral", strength=0.95)],
        ),
        (
            "05-spectral-profile",
            "SpectralGate noise profile 95%",
            [dict(method="spectral", strength=0.95, use_profile=True)],
        ),
        ("06-rnnoise", "RNNoise 100%", [dict(method="rnnoise", strength=1.0)]),
        (
            "07-deepfilter-80",
            "DeepFilterNet3 80%",
            [dict(method="deepfilter", strength=0.80)],
        ),
        (
            "08-deepfilter-100",
            "DeepFilterNet3 100%",
            [dict(method="deepfilter", strength=1.0)],
        ),
        (
            "09-chain",
            "Notch -> DeepFilterNet3 100%",
            [notch, dict(method="deepfilter", strength=1.0)],
        ),
    ]
    report_path = OUT / "results.json"
    signature = {
        "script_sha256": digest(__file__),
        "source_sha256": provenance["sha256"],
        "code_sha256": {
            name: digest(ROOT / name)
            for name in (
                "voxloom/processing.py",
                "voxloom/speech.py",
                "voxloom/audio.py",
                "voxloom/effects.py",
                "voxloom/rnnoise_native.py",
            )
        },
    }
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        assert report["signature"] == signature, (
            "Experiment changed: choose a fresh output directory."
        )
    else:
        report = {
            "signature": signature,
            "date": __import__("datetime").date.today().isoformat(),
            "source": provenance,
            "sample_rate": rate,
            "frames": len(clean),
            "duration_seconds": len(clean) / rate,
            "noise": {
                "seed": 20261130,
                "snr_db": float(actual_snr),
                "snr_window_seconds": [1.0, len(clean) / rate - 1.0],
                "snr_definition": "Ratio of full original-utterance power (including natural pauses) to added-noise power on the same interval; not active-speech SNR.",
                "component_power_weights_before_sum": {
                    "white": 0.60,
                    "pink": 0.25,
                    "hum": 0.15,
                },
                "pink_low_frequency_floor_hz": 20,
                "hum_hz": [60, 120, 180],
                "padding_seconds_each_end": 1,
                "input_shared_gain": shared_gain,
                "profile_seconds": [0.10, 0.90],
            },
            "asr": {
                "models": ["small", "large-v3-turbo"],
                "device": "cpu",
                "compute_type": "int8",
                "language": "en",
                "beam_size": 5,
                "temperature": 0,
                "vad_filter": True,
                "condition_on_previous_text": False,
                "input": "Full float32 track, identical time span for every case; raw candidate text is scored even if flagged by review heuristics.",
            },
            "versions": {
                name: version(name)
                for name in (
                    "numpy",
                    "scipy",
                    "noisereduce",
                    "deepfilternet",
                    "faster-whisper",
                    "ctranslate2",
                    "onnxruntime",
                )
            },
            "cases": [],
        }
    for key, label, stages in cases:
        existing = next((c for c in report["cases"] if c["key"] == key), None)
        if existing:
            assert digest(OUT / existing["raw_audio"]) == existing["raw_sha256"]
            continue
        print(f"PROCESS {label}", flush=True)
        data = clean.copy() if key == "00-clean" else noisy.copy()
        stage_results = []
        for index, spec in enumerate(stages):
            data, detail = process_stage(key, index, data, rate, spec, profile)
            stage_results.append(detail)
        sf.write(OUT / f"raw/{key}.wav", data, rate, subtype="FLOAT")
        assert np.max(np.abs(data)) < 1.0
        # All listening files use the SAME gain as the analysis tracks, no
        # individual normalization or limiter added by the experiment.
        sf.write(OUT / f"audio/{key}.wav", data, rate, subtype="PCM_16")
        pause = np.concatenate(
            [
                data[round(0.30 * rate) : round(0.80 * rate)],
                data[
                    round((len(data) / rate - 0.70) * rate) : round(
                        (len(data) / rate - 0.20) * rate
                    )
                ],
            ]
        )
        noisy_pause = np.concatenate(
            [
                noisy[round(0.30 * rate) : round(0.80 * rate)],
                noisy[
                    round((len(data) / rate - 0.70) * rate) : round(
                        (len(data) / rate - 0.20) * rate
                    )
                ],
            ]
        )
        vad = detect(data, rate)
        record = {
            "key": key,
            "label": label,
            "stages": stage_results,
            "raw_audio": f"raw/{key}.wav",
            "audio": f"audio/{key}.wav",
            "raw_sha256": digest(OUT / f"raw/{key}.wav"),
            "audio_sha256": digest(OUT / f"audio/{key}.wav"),
            "peak_dbfs": float(20 * np.log10(np.max(np.abs(data)))),
            "rms_dbfs": float(20 * np.log10(rms(data))),
            "pause_noise_reduction_db": None
            if key == "00-clean"
            else float(20 * np.log10(rms(noisy_pause) / max(rms(pause), 1e-12))),
            "vad_regions": [r.as_dict() for r in vad],
            "vad_seconds": sum(r.end - r.start for r in vad),
            "recognition": {},
        }
        report["cases"].append(record)
        write_json(report_path, report)
        print(
            f"SAVED {key}: noise reduction in pauses {record['pause_noise_reduction_db']}, VAD {record['vad_seconds']:.1f}s",
            flush=True,
        )
    for model in report["asr"]["models"]:
        if all(model in case["recognition"] for case in report["cases"]):
            continue
        print(f"LOAD WHISPER {model}", flush=True)
        engine = create_whisper_engine(model)
        for case in report["cases"]:
            if model in case["recognition"]:
                continue
            print(f"TRANSCRIBE {model}: {case['label']}", flush=True)
            data, _ = sf.read(OUT / case["raw_audio"], dtype="float32", always_2d=True)
            started = time.monotonic()
            response = transcribe_with_engine(engine, data, rate, "en")
            raw_text = " ".join(
                s.get("candidate_text") or s["text"] for s in response["segments"]
            )
            result = {
                "seconds": time.monotonic() - started,
                "raw_text": raw_text,
                "application_response": response,
                "score": word_errors(provenance["reference"], raw_text),
            }
            case["recognition"][model] = result
            (OUT / "transcripts" / f"{case['key']}-{model}.txt").write_text(
                raw_text + "\n", encoding="utf-8"
            )
            write_json(report_path, report)
            print(
                f"DONE {model} {case['key']}: WER {result['score']['wer_percent']:.2f}% ({result['score']['edits']}/{result['score']['reference_words']}), {result['seconds']:.1f}s",
                flush=True,
            )
        del engine
    assert digest(source_path) == provenance["sha256"]
    report["complete"] = True
    write_json(report_path, report)
    print("COMPLETE: ten variants, two Whisper models; source unchanged.", flush=True)


if __name__ == "__main__":
    main()
