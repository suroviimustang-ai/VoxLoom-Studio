"""One disposable process per operation: bounded threads and hard cancellation."""

from __future__ import annotations

import json
import traceback
from pathlib import Path

import numpy as np

from .i18n import set_language, tr


def execute(request_path: str) -> int:
    set_language("en")
    root = Path(request_path).parent
    result = {}
    try:
        request = json.loads(Path(request_path).read_text(encoding="utf-8"))
        if not isinstance(request, dict):
            raise ValueError(tr("Invalid processing request."))
        set_language(request.get("ui_language", "en"))
        from .audio import load_audio, save_audio
        from .processing import denoise, normalize
        from .speech import detect, transcribe

        action = request["action"]
        if action == "download_model":
            from .files import write_text_atomic
            from .model_downloads import download_model

            def report_download(record):
                write_text_atomic(root / "download-progress.json", json.dumps(record))

            result = download_model(
                request["model"],
                progress=report_download,
                staging_root=request.get("staging_root"),
            )
            result["message"] = tr("Model ready: {name}", name=request["model"])
        elif action == "install_models":
            from .modelpacks import install_pack

            paths = request.get("paths")
            if not isinstance(paths, list) or not 1 <= len(paths) <= 6:
                raise ValueError(tr("Select between one and six model packs."))
            staging = request.get("staging_root")
            installed = [
                install_pack(
                    Path(path), staging_root=Path(staging) if staging else None
                )
                for path in paths
            ]
            result = {"message": tr("Installed models: ") + ", ".join(installed)}
        elif action == "translate_queries":
            from .events import parse_queries
            from .query_translation import translate_queries

            queries = parse_queries(request["text"])
            result = {"queries": queries, "model_queries": translate_queries(queries)}
        elif action == "load":
            data, rate = load_audio(request["path"])
            np.save(root / "output.npy", data, allow_pickle=False)
            result = {"rate": rate}
        else:
            data = np.load(request["input"], mmap_mode="r", allow_pickle=False)
            rate = request["rate"]
            if action == "denoise":
                noise = (
                    np.load(request["noise"], allow_pickle=False)
                    if request.get("noise")
                    else None
                )
                output = denoise(
                    data,
                    rate,
                    request["method"],
                    request["strength"],
                    noise,
                    hum_frequency=request.get("hum_frequency", 50.0),
                    hum_harmonics=request.get("hum_harmonics", 6),
                    low_cut=request.get("low_cut", 70.0),
                    effect_options=request.get("effect_options"),
                )
                np.save(root / "output.npy", output, allow_pickle=False)
            elif action == "normalize":
                output, note = normalize(data, rate, request["mode"], request["target"])
                np.save(root / "output.npy", output, allow_pickle=False)
                result = {"message": note}
            elif action == "intelligibility":
                from .intelligibility import assess

                comparison = (
                    np.load(request["comparison"], mmap_mode="r", allow_pickle=False)
                    if request.get("comparison")
                    else None
                )
                result = assess(data, rate, comparison)
            elif action == "detect":
                result = {
                    "regions": [
                        r.as_dict()
                        for r in detect(
                            data, rate, request["threshold"], request["silence_ms"]
                        )
                    ]
                }
            elif action == "events":
                from .events import detect_events

                result = detect_events(
                    data,
                    rate,
                    request["queries"],
                    request.get("threshold", 0.5),
                    request.get("channel", 0),
                    model_queries=request.get("model_queries"),
                )
            elif action == "transcribe":
                if "regions" in request:
                    from .files import write_text_atomic
                    from .speech import transcribe_regions

                    progress = root / "progress"
                    progress.mkdir()

                    def report(record):
                        write_text_atomic(
                            progress / f"{record['completed']:06}.json",
                            json.dumps(record, ensure_ascii=False),
                        )

                    result = transcribe_regions(
                        data,
                        rate,
                        request["model"],
                        request["language"],
                        request["regions"],
                        report,
                        backend=request.get("backend", "whisper"),
                        model_path=request.get("model_path"),
                    )
                else:
                    result = transcribe(
                        data,
                        rate,
                        request["model"],
                        request["language"],
                        backend=request.get("backend", "whisper"),
                        model_path=request.get("model_path"),
                    )
            elif action == "export":
                save_audio(request["path"], data, rate)
                result = {"message": tr("Saved: {v0}", v0=request["path"])}
            else:
                raise ValueError(tr("Unknown operation."))
        result["ok"] = True
    except Exception as exc:
        result = {"ok": False, "error": str(exc), "traceback": traceback.format_exc()}
    try:
        from .files import write_text_atomic

        write_text_atomic(root / "result.json", json.dumps(result, ensure_ascii=False))
    except OSError:
        # The parent also handles a missing response (e.g. full disk / access denied).
        return 1
    return 0 if result["ok"] else 1
