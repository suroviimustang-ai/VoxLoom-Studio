# Modules: downloads, installation and activation

This is the complete supported catalog for VoxLoom 0.6.0 on Windows, macOS and
Ubuntu. Open **Models** in the app for the same instructions, clickable links and
installation status in English or Russian. Eleven components are included; six
optional packs cover Whisper, DeepFilterNet3, FlexSED/CLAP and Russian query translation.
Vosk's runtime is also included; its language models use separate extracted folders.

## Install any optional pack

1. Click its **Download ZIP** link below or in **Models**. Your browser saves the file.
2. Keep the ZIP intact. In VoxLoom choose **Models → Install pack…**, select one to
   six ZIP files and wait for verification and installation to finish.
3. Reopen **Models** and check **installed**. Select that component in its tool tab
   using the activation instructions below. Installing Base does not select it in
   place of Small; choose `base` explicitly.
4. Open audio and select the desired passage, or leave no selection to process the
   full track where supported. For batch transcription, enable All found fragments
   after detecting speech; single-fragment transcription requires a selection.

The five original **v1 packs from release 0.3.0** remain compatible with 0.6.0.
The new query translator is a separate v1 pack from 0.5.0. These are application-ready packs; upstream repositories
are linked separately for provenance and development. Once installed, all inference
is offline. You do not need Python, CUDA, an API account or separate CLAP downloads.

## Complete catalog

The Whisper Base, Small and Large v3 Turbo packs provide **multilingual speech
recognition**, including English and all other languages supported by each model.
Choose **English** for English recordings or **Auto-detect** for another supported
language. One model pack covers its supported languages; no per-language download
is required. The interface language is independent of the recording's language.
See the upstream [Whisper models and languages](https://github.com/openai/whisper#available-models-and-languages).
Recognition accuracy varies by language, model and recording quality.

| Component | Installation | Activation and use |
| --- | --- | --- |
| [Spectral Gate](https://github.com/timsainb/noisereduce) | Included — nothing to download | Cleanup → Spectral Gate → Clean. Optionally select at least 0.1 s of noise, capture the profile, then select the speech to process. Enable Use noise profile. |
| [RNNoise](https://github.com/xiph/rnnoise) | Included — nothing to download | Cleanup → RNNoise → Clean. Included native library and weights; no separate download. |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Included — nothing to download | Speech → Find speech on track. Click a colored region to listen or transcribe. VAD detects intervals; it does not clean audio. |
| Hum · notch filter | Included — nothing to download | Cleanup → Hum · notch filter → choose fundamental, number of harmonics and optional low cut → Clean. |
| [LUFS / Peak](https://github.com/csteinmetz1/pyloudnorm) | Included — nothing to download | Level → choose LUFS or Peak → set a target → Normalize. LUFS requires at least 0.4 s and supports up to 5 channels; Peak supports all 8. |
| [Speech leveler / speech EQ / click repair / de-esser / pause expander / experimental de-clip](https://ffmpeg.org/ffmpeg-filters.html) | Six included effects — nothing to download | Cleanup → choose effect → Filter settings → Preview → Clean. See the [parameter and workflow guide](CLEANUP_GUIDE.md). |
| [Whisper Base](https://huggingface.co/Systran/faster-whisper-base) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-base-v1.zip) · 134 / 148 MB download / installed | Speech → base → choose the spoken language → select audio → Transcribe selection. A lighter model for quick drafts. |
| [Whisper Small](https://huggingface.co/Systran/faster-whisper-small) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-small-v1.zip) · 448 / 486 MB download / installed | Speech → small → choose the spoken language → select audio → Transcribe selection. The default transcription choice; its pack must be installed. |
| [Whisper Large v3 Turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-large-v3-turbo-v1.zip) · 1.50 / 1.62 GB download / installed | Speech → large-v3-turbo → choose the spoken language → select audio → Transcribe selection. Requires more memory than Base or Small. |
| [DeepFilterNet3](https://github.com/Rikorose/DeepFilterNet) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-DeepFilterNet3-v1.zip) · 8 / 9 MB download / installed | Cleanup → DeepFilterNet3 → Clean. Compare original A and processed B by listening. Uses 48 kHz internally; input sample rate and channel layout are preserved. |
| [FlexSED + CLAP](https://huggingface.co/Higobeatz/FlexSED/tree/main/ckpts) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-flexsed-v1.zip) · 862 / 937 MB download / installed | Events → enter descriptions separated by commas → Find events. English works directly; Russian needs the RU → EN query pack. Results are listening markers, not separated audio or transcripts. |
| [OPUS-MT RU → EN queries](https://huggingface.co/Helsinki-NLP/opus-mt-ru-en) | [Download ZIP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.5.0/VoxLoom-Models-query-ru-en-v1.zip) · approximately 294 / 311 MB download / installed | Models → Install pack → Events → enter Russian descriptions → review/edit English translations → Find events. Also install FlexSED. English descriptions bypass translation. |

## Vosk

Vosk is an additional offline recognizer, alongside Whisper. It uses a separate
model per language and does not automatically detect the language. Select
**Speech → Vosk → Model folder…**. Both a selected passage and **All found fragments**
use this engine, with timestamps, TXT/SRT export and cancellation through the worker.
The folder choice is saved. Switching engines does not replace existing text.

1. Download an official model: [English small 0.15, about 40 MB](https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip)
   or [Russian small 0.22, about 45 MB](https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip).
   Both are listed as Apache-2.0 in the [official model catalogue](https://alphacephei.com/vosk/models).
   The same catalogue links larger models and other languages; their licences vary.
2. Unzip the archive into a permanent directory. Select the inner folder containing
   `am`, `conf` and `graph`. Keep that directory available; the app does not copy it.
3. Select audio on the desired A/B track and channel, or detect speech and enable
   **All found fragments**, then transcribe. Vosk's language follows the selected
   model, independently of the interface language. Whisper language controls are
   hidden while Vosk is selected.

These are upstream ZIPs, **not VoxLoom model packs**: do not pass them to
**Models → Install pack**. No automatic downloads, account or GPU are required.
The adapter converts only the recognition input to mono PCM16 at 16 kHz; the source
audio and export format are preserved. Word confidence is a review hint, not a
calibrated accuracy percentage. Small models can be useful on modest CPUs, but
they are not promised to outperform Whisper on noisy recordings or proper names.

Build dependencies include the Vosk runtime and the PyInstaller spec collects its
native library. Model directories remain separately chosen by the user. The
0.6.0 release checks recognition in frozen applications and installed/mounted
distributions on Windows, macOS and Ubuntu. See the release's validation reports.

## Listen, compare and export

Cleanup and normalization use the active **A/B** track and the selected passage
(or the whole track when nothing is selected). **A** always preserves the original;
**B** contains the processed copy. Silero searches the full active track; FlexSED
searches the selection or the full active track. Set the spoken language in
**Speech** independently of the interface language. Use **Listen** or Space to
audition the selection, **TXT** to save edited text, **SRT** for the model's original
timed segments, and **Export audio** for WAV/FLAC/OGG.

Spectral Gate is the `noisereduce` spectral gating implementation. Stationary mode
uses the captured noise profile; adaptive mode works without one. Avoid capturing
quiet speech as noise. After capturing a pause, select the speech you actually want
to process. Strong denoising can remove quiet words; compare A and B by listening.

FlexSED's CLAP component is a text encoder used for event descriptions. Its labels
are not a transcript, and neither component separates a target speaker. Enter
1–6 descriptions separated by **commas**, up to 120 characters each. English labels
stay English when changing the interface language. Russian input works in either
interface language with the query pack: for example `речь, шёпот, хлопок двери`.
Common sound names use a reviewed glossary; other phrases use OPUS-MT. Translation
can be wrong, particularly for ambiguous words: inspect the editable English
descriptions before starting the search. The event table retains your original labels;
marker JSON includes both `queries` and `model_queries` for reproducibility.
Legacy semicolon-separated input is accepted, but all displayed examples use commas.
Changing the threshold changes which event markers are shown; scores are not
calibrated guarantees. UMX SE, ConvTasNet and PANNs are **not integrated**.

## Integrity, space and troubleshooting

The installer checks every model file against `assets/model-catalog.json` (path,
size, SHA-256), stages the result, then activates the completed revision. Cancelled
or failed installation leaves the previous revision active. Allow disk space for
both the ZIP and the extracted model; replacing a model also retains older files.
Use the release's `SHA256SUMS.txt` to verify downloaded ZIPs externally.

Arbitrary `.pth`, `.pt`, `.onnx`, Hugging Face snapshots, source ZIPs and VST plugins
cannot be imported as model packs. If a ZIP is rejected, download the exact linked
VoxLoom pack again. Do not rename a weight file to ZIP or edit the trusted catalog
to bypass verification. See [storage paths and troubleshooting](DOWNLOADS.md).

## Building or preparing weights from source

Follow [the platform build guide](BUILDING.md) first. From the repository root,
using its prepared Python environment:

```bash
# All three Whisper models and DeepFilterNet3
python tools/prepare_models.py
# Or just one Whisper model plus DeepFilterNet3
python tools/prepare_models.py --whisper base
python tools/prepare_models.py --whisper small
python tools/prepare_models.py --whisper large-v3-turbo
# FlexSED checkpoint plus the required CLAP text encoder and tokenizer
python tools/prepare_flexsed.py
python tools/prepare_query_translation.py
# Validate all prepared models; build the six application-ready packs
python tools/doctor.py --models
python tools/build_model_packs.py
```

The three `--whisper` commands are alternatives, not mandatory extra steps after
the all-model command. `doctor --models` and pack creation require all six packs'
source models. Scripts pin revisions and verify weights; `prepare_flexsed.py`
converts the CLAP text encoder to the layout expected by the adapter. Source runs
read the `models` folder; compact installed applications use per-user storage.
Model provenance is recorded in [model-sources.json](../model-sources.json),
[prepare_flexsed.py](../tools/prepare_flexsed.py) and [license notices](LICENSES.md).
The CLAP upstream model is [laion/clap-htsat-unfused](https://huggingface.co/laion/clap-htsat-unfused).
