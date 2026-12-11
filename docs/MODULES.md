# Modules: downloads, installation and activation

This is the supported catalog for the current source tree on Windows, macOS and
Ubuntu. Open **Models** in the app for the same instructions, clickable links and
installation status in English or Russian. Eleven components are included; six
optional packs cover Whisper, DeepFilterNet3, FlexSED/CLAP and Russian query translation.
Vosk's runtime is also included; its small English and Russian models can be installed from the same download table.

## Download and activate a model

1. Open **Models**, select a row to see its source, then click **Download and install**.
2. Follow progress in the main status bar. **Cancel** keeps downloaded data; click
   again to resume. Files are checked before activation, with no manual extraction.
3. After **Model ready**, use the corresponding tool tab. A downloaded Whisper or
   Vosk model is selected for recognition automatically. Managed Vosk models are
   discovered on subsequent launches; a saved valid custom folder takes precedence.
4. For all-fragment transcription, open audio, detect speech and enable
   **All found fragments**. Single-fragment recognition needs a selection.

| Download button | Source used by the app |
| --- | --- |
| Whisper Base / Small | [Systran's CTranslate2 conversions](https://huggingface.co/Systran), pinned revisions; not the original OpenAI PyTorch files |
| Whisper Large v3 Turbo | [mobiuslabsgmbh's CTranslate2 conversion](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo), pinned revision |
| DeepFilterNet3 | [Author's GitHub model archive](https://github.com/Rikorose/DeepFilterNet/tree/main/models), pinned commit |
| FlexSED + CLAP | [Verified VoxLoom v1 pack](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.6.0/VoxLoom-Models-flexsed-v1.zip); includes app-specific text-encoder conversion. [Original FlexSED weights](https://huggingface.co/Higobeatz/FlexSED/tree/main/ckpts) |
| OPUS-MT RU → EN | [Helsinki-NLP](https://huggingface.co/Helsinki-NLP/opus-mt-ru-en), pinned revision; local provenance metadata is supplied by VoxLoom |
| Vosk Small English / Russian | [Official Vosk server](https://alphacephei.com/vosk/models), verified per-file hashes |
| SQUIM Objective | [TorchAudio model card](https://docs.pytorch.org/audio/2.8/generated/torchaudio.pipelines.SQUIM_OBJECTIVE.html) · [Official weights, 29.6 MB](https://download.pytorch.org/torchaudio/models/squim_objective_dns2020.pth) |

Exact download URLs, sizes and SHA-256 digests are committed in
[`assets/model-downloads.json`](../assets/model-downloads.json). Updating the app
does not automatically download new weights. Existing models remain available.
Downloads use HTTPS and do not upload recordings or transcripts.

**Offline alternative:** use the **Download ZIP** links in the catalog below,
transfer the intact archives, and choose **Models → Install pack…**. Old verified
v1 packs remain compatible. The app checks every file against its own catalog.
Imported packs do not change the recognition model selection automatically.
Once installed, inference works offline without Python, CUDA or an API account.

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

## Speech intelligibility

1. Open **Models**, select **SQUIM Objective** and click **Download and install**.
   VoxLoom verifies the official weights. Assessment then works offline on CPU.
2. Open a recording. Select a phrase to assess that passage, or clear the
   selection to sample the recording. Pick **All channels**, **Left** or **Right**
   as needed.
3. Choose **Process → Speech intelligibility…**. With just the original, the
   report shows A. After applying a filter or a chain, run the command again for
   A, B and their difference. Each row compares the same channel and time range.
4. Select a time range in the report and click **Select excerpt**. Use the
   transport and A/B switch to hear both versions of those words.

SQUIM predicts the Short-Time Objective Intelligibility (STOI) index from a
single waveform. Higher scores on its 0–1 scale suggest clearer speech.
Estimating the fraction of words a person understands requires a listening test.
The model was trained on DNS 2020. Overlapping voices, whispering, severe
distortion or unusual noise can make its estimates unreliable.

VoxLoom runs Silero VAD independently on each track and channel. It takes up to six
1–4 second excerpts spread across the detected speech regions on A. When A has no
eligible regions it selects them on B. It scores the same intervals on each track
at 16 kHz. A dash marks insufficient detected speech or an unusable estimate.
The summary shows each track's median only when all sampled excerpts have a score.
The difference column subtracts A from B in index units. Detection may miss quiet
words, and unscored parts can still contain speech. Compare scores for the same
recording, time range and channel. [TorchAudio SQUIM implementation](https://github.com/pytorch/audio/blob/v2.8.0/src/torchaudio/models/squim/objective.py)

For controlled experiments with a time-aligned clean recording of the same
utterance, [pystoi](https://github.com/mpariente/pystoi) computes reference-based
STOI and extended STOI. If a checked transcript is available, [JiWER](https://github.com/jitsi/jiwer)
measures the recognizer's word and character error rates. See the project's
[strong-noise comparison](STRONG_NOISE_DEMO.md) for an example of how the
intelligibility prediction and recognition errors can rank filters differently.

### Measuring a room or a transmission system

The SQUIM feature accepts an ordinary speech recording. The following acoustic
measures require additional measurements:

| Measure | Required input and interpretation |
| --- | --- |
| STI / STIPA | Use a calibrated test signal through the transmission path. An indirect STI calculation can use an appropriate impulse response with speech and noise levels under the method's conditions. The index ranges from 0 to 1. [IEC 60268-16](https://webstore.iec.ch/en/publication/26771) |
| RASTI | A legacy, two-band STI method using the 500 Hz and 2 kHz bands. It is mainly relevant to historical comparisons. [Brüel & Kjær measurement note](https://www.bksv.com/-/media/literature/Application-Note/bo0521.ashx) |
| C50 / C80 | Use a measured room impulse response aligned to the direct arrival. Compare energy in the first 50 ms (speech) or 80 ms (music) with the remaining energy, in dB. [Python Acoustics implementation](https://github.com/python-acoustics/python-acoustics/blob/master/acoustics/room.py) |
| %ALcons | The percentage of consonants lost in an articulation test. The Peutz method estimates it from room and source conditions. A checked transcript measures a recognizer's errors separately. [ETH Zürich room acoustics notes, §7.2](https://people.ee.ethz.ch/~isistaff/courses/ak2/skriptA2-english.pdf#page=97) |

## Vosk

Vosk is an additional offline recognizer, alongside Whisper. It uses a separate
model per language and does not automatically detect the language. Select
**Models → Vosk Small English → Download and install** for automatic setup, or
**Speech → Vosk → Model folder…** for a custom extracted model. Both a selected passage and **All found fragments**
use this engine, with timestamps, TXT/SRT export and cancellation through the worker.
The folder choice is saved. Switching engines does not replace existing text.

For a manually managed model or a language outside the download table:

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
**Models → Install pack**. The dedicated download buttons handle the two listed
Vosk archives automatically. No account or GPU is required.
The adapter converts only the recognition input to mono PCM16 at 16 kHz; the source
audio and export format are preserved. Word confidence is a review hint, not a
calibrated accuracy percentage. Small models can be useful on modest CPUs, but
they are not promised to outperform Whisper on noisy recordings or proper names.

Build dependencies include the Vosk runtime and the PyInstaller spec collects its
native library. Managed models are discovered automatically; custom folders remain
under user control. The
0.7.0 release checks recognition in frozen applications and installed/mounted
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
