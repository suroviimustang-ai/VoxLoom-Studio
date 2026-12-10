"""Supported modules, verified pack URLs and activation instructions.

Pack links pin an already published release. Its v1 packs also match the 0.4
trusted catalog; changing an application version must not break download links.
"""

from html import escape

from .i18n import tr

PACK_RELEASE = (
    "https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/"
)


def catalog():
    from .effects import catalog as effects

    return [
        *[
            dict(
                id=key,
                name=effect.name,
                upstream="https://ffmpeg.org/ffmpeg-filters.html",
                instructions=tr(
                    "Cleanup → choose the filter → Filter settings → Preview → Clean. Built in; no model download required."
                ),
            )
            for key, effect in effects().items()
        ],
        dict(
            id="squim-objective",
            name="SQUIM Objective",
            download=True,
            upstream="https://docs.pytorch.org/audio/2.8/generated/torchaudio.pipelines.SQUIM_OBJECTIVE.html",
            instructions=tr(
                "Models → download SQUIM Objective → Process → Speech intelligibility. Select a passage to compare the same words before and after processing."
            ),
        ),
        dict(
            id="spectral",
            name="Spectral Gate",
            upstream="https://github.com/timsainb/noisereduce",
            instructions=tr(
                "Cleanup → Spectral Gate → Clean. Optionally select at least 0.1 s of noise, capture the profile, then select the speech to process. Enable Use noise profile."
            ),
        ),
        dict(
            id="rnnoise",
            name="RNNoise",
            upstream="https://github.com/xiph/rnnoise",
            instructions=tr(
                "Cleanup → RNNoise → Clean. Included native library and weights; no separate download."
            ),
        ),
        dict(
            id="silero",
            name="Silero VAD",
            upstream="https://github.com/snakers4/silero-vad",
            instructions=tr(
                "Speech → Find speech on track. Click a colored region to listen or transcribe. VAD detects intervals; it does not clean audio."
            ),
        ),
        dict(
            id="dsp",
            name=tr("Hum · notch filter"),
            upstream=None,
            instructions=tr(
                "Cleanup → Hum · notch filter → set fundamental, harmonics and optional low cut → Clean. No model download is required."
            ),
        ),
        dict(
            id="normalization",
            name="LUFS / Peak",
            upstream="https://github.com/csteinmetz1/pyloudnorm",
            instructions=tr(
                "Level → choose LUFS or Peak → set a target → Normalize. LUFS requires at least 0.4 s and supports up to 5 channels; Peak supports all 8."
            ),
        ),
        dict(
            id="whisper-base",
            name="Whisper Base",
            size="134 / 148 MB",
            pack="VoxLoom-Models-whisper-base-v1.zip",
            upstream="https://huggingface.co/Systran/faster-whisper-base",
            instructions=tr(
                "Speech → base → English or Auto-detect → select audio → Transcribe selection. A lighter multilingual model for quick drafts; supports all languages available in Whisper Base."
            ),
        ),
        dict(
            id="vosk",
            name="Vosk",
            upstream="https://alphacephei.com/vosk/models",
            instructions=tr(
                "Models → Download and install a Vosk model → Speech → Transcribe. The model determines the language. For other languages, download and extract a publisher model, then choose Speech → Vosk → Model folder."
            ),
        ),
        dict(
            id="whisper-small",
            name="Whisper Small",
            size="448 / 486 MB",
            pack="VoxLoom-Models-whisper-small-v1.zip",
            upstream="https://huggingface.co/Systran/faster-whisper-small",
            instructions=tr(
                "Models → Download and install Whisper Small → Speech → small → English or Auto-detect → Transcribe selection. The default multilingual model supports all languages available in Whisper Small."
            ),
        ),
        dict(
            id="whisper-large-v3-turbo",
            name="Whisper Large v3 Turbo",
            size="1.50 / 1.62 GB",
            pack="VoxLoom-Models-whisper-large-v3-turbo-v1.zip",
            upstream="https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo",
            instructions=tr(
                "Speech → large-v3-turbo → English or Auto-detect → select audio → Transcribe selection. Supports all languages available in Whisper Large v3 Turbo. Requires more memory than Base or Small."
            ),
        ),
        dict(
            id="DeepFilterNet3",
            name="DeepFilterNet3",
            size="8 / 9 MB",
            pack="VoxLoom-Models-DeepFilterNet3-v1.zip",
            upstream="https://github.com/Rikorose/DeepFilterNet",
            instructions=tr(
                "Cleanup → DeepFilterNet3 → Clean. Compare original A and processed B by listening. Uses 48 kHz internally; input sample rate and channel layout are preserved."
            ),
        ),
        dict(
            id="flexsed",
            name="FlexSED + CLAP",
            size="862 / 937 MB",
            pack="VoxLoom-Models-flexsed-v1.zip",
            upstream="https://huggingface.co/Higobeatz/FlexSED/tree/main/ckpts",
            instructions=tr(
                "Events → enter descriptions separated by commas → Find events. English works directly; Russian needs the RU → EN query pack. Results are listening markers, not separated audio or transcripts."
            ),
        ),
        dict(
            id="query-ru-en",
            name="OPUS-MT · RU → EN queries",
            size="294 / 311 MB",
            pack="VoxLoom-Models-query-ru-en-v1.zip",
            pack_release="https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.5.0/",
            upstream="https://huggingface.co/Helsinki-NLP/opus-mt-ru-en",
            instructions=tr(
                "Models → Download and install OPUS-MT → Events → enter Russian sound descriptions separated by commas. Translates text locally for CLAP; also requires FlexSED. English descriptions do not need this translator."
            ),
        ),
    ]


def installed(module):
    from .processing import model_directory, whisper_ready

    if module.get("download"):
        from .model_downloads import ready

        return ready(module["id"])
    if "pack" not in module:
        return True
    key = module["id"]
    if key.startswith("whisper-"):
        return whisper_ready(key.removeprefix("whisper-"))
    if key == "DeepFilterNet3":
        return (model_directory(key) / "config.ini").is_file()
    if key == "query-ru-en":
        from .query_translation import available

        return available()
    from .events import available

    return available()


def catalog_html():
    parts = ["<h2>" + escape(tr("Modules and model packs")) + "</h2>"]
    parts.append(
        "<p>"
        + escape(
            tr(
                "Use Download and install in the table above. For offline transfer, open Download ZIP, keep the ZIP intact and choose Install pack. Installation verifies every file. Installed models work offline on Windows, macOS and Linux."
            )
        )
        + "</p>"
    )
    for module in sorted(catalog(), key=lambda item: "pack" not in item):
        status = (
            tr("External model folder")
            if module["id"] == "vosk"
            else tr("Built in")
            if "pack" not in module and not module.get("download")
            else tr("installed")
            if installed(module)
            else tr("not installed")
        )
        parts.append(f"<h3>{escape(module['name'])} — {escape(status)}</h3>")
        parts.append("<p>" + escape(module["instructions"]) + "</p>")
        links = []
        if module["id"] == "vosk":
            for name, url in (
                (
                    "vosk-model-small-en-us-0.15 (40 MB)",
                    "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
                ),
                (
                    "vosk-model-small-ru-0.22 (45 MB)",
                    "https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip",
                ),
            ):
                links.append(f'<a href="{url}">{name}</a>')
        if "pack" in module:
            url = module.get("pack_release", PACK_RELEASE) + module["pack"]
            links.append(
                f'<a href="{url}">{escape(tr("Download ZIP"))}</a> · {escape(module["size"])} ({escape(tr("download / installed"))})'
            )
        if module["upstream"]:
            links.append(
                f'<a href="{module["upstream"]}">{escape(tr("Upstream project"))}</a>'
            )
        parts.append("<p>" + " · ".join(links) + "</p>")
    parts.append(
        "<p>"
        + escape(
            tr(
                "Use the download buttons or import a verified VoxLoom ZIP. Arbitrary .pth/.onnx files and VST plugins cannot be imported directly. UMX SE, ConvTasNet and PANNs are not integrated."
            )
        )
        + "</p>"
    )
    return "".join(parts)
