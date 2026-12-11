<p align="center">
  <img src="assets/voxloom.png" width="112" alt="VoxLoom Studio logo">
</p>

<h1 align="center">VoxLoom Studio</h1>


<p align="center">
  Restore audio, find speech and transcribe selected passages — on your own computer.
</p>

<p align="center">
  <a href="docs/DOWNLOADS.md">Download &amp; install</a> ·
  <a href="docs/BUILDING.md">Build the app</a> ·
  <a href="docs/MODULES.md">All modules</a> ·
  <a href="docs/DEMO.md">Screenshots &amp; worked example</a> ·
  <a href="docs/STRONG_NOISE_DEMO.md">Strong-noise comparison</a> ·
  <a href="docs/CLEANUP_GUIDE.md">Cleanup guide</a> ·
  <a href="#features">Features</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="https://github.com/suroviimustang-ai/VoxLoom-Studio/issues">Report a bug</a>
</p>

<p align="center">
  <a href="https://github.com/suroviimustang-ai/VoxLoom-Studio/actions/workflows/ci.yml"><img src="https://github.com/suroviimustang-ai/VoxLoom-Studio/actions/workflows/ci.yml/badge.svg" alt="Native platform checks"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--only-blue" alt="License: GPL-3.0-only"></a>
  <a href="docs/BUILDING.md"><img src="https://img.shields.io/badge/Python-3.11-blue" alt="Python 3.11"></a>
</p>

Version 0.8.0 adds **speech intelligibility estimates** for the original and
processed recording. Open **Models → SQUIM Objective → Download and install**
once, then choose **Process → Speech intelligibility…** to compare the same
speech excerpts on each channel.

In the development version, **Process → Processing chain…** lets you clean a
recording, mark its speech and transcribe every detected fragment in one run.
You can also finish with audio or speech markers. [Processing chain walkthrough](docs/CLEANUP_GUIDE.md#processing-chains)

## First launch

1. Download the app for your system: [Windows EXE](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-windows-x64.exe), [Ubuntu AppImage](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-linux-x86_64.AppImage), or [macOS Apple Silicon DMG](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-macos-arm64.dmg).
2. Launch VoxLoom and open **Models**. Click **Download and install** next to **Whisper Small** for multilingual speech recognition, including English and all other languages supported by that model.
3. Optionally install **DeepFilterNet3** the same way for neural speech cleanup. Wait for **Model ready**, then use the Speech or Cleanup tab. No folder selection or restart is needed.

**[Step-by-step installation guide](docs/DOWNLOADS.md) · [All modules: sources and activation](docs/MODULES.md).**
No separate Python, Git, API keys or dedicated graphics card are required.
Downloads happen only when requested. For an offline computer, transfer verified
ZIP packs and use **Models → Install pack…** instead.

![VoxLoom workspace: original and processed tracks, speech regions and transcript](assets/screenshots/workspace.png)

*Real English speech from LibriSpeech, shown with deliberately added noise (A),
a DeepFilterNet3 result (B), detected speech regions and unedited Vosk output.
See the [strong-noise comparison](docs/STRONG_NOISE_DEMO.md) for all audio,
settings and recognition errors, and the [module gallery](docs/DEMO.md).
The screenshot demonstrates the workflow, not accurate recognition. This is one example,
not a general quality benchmark.*

**Compact apps and separate model packs are distributed through
[GitHub Releases](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases).**
Choose a Windows EXE installer, Linux AppImage or Apple Silicon macOS DMG, then
install the models you need through **Models → Download and install**. See the [download guide](docs/DOWNLOADS.md). Source history contains code and
build instructions; binaries and weights are release assets. After model setup,
audio processing works offline.

| Platform | Build from source | Validation |
| --- | --- | --- |
| Windows 10/11 x64 | [Instructions](docs/BUILDING.md#windows) | Local packaged-app checks and native CI passed |
| macOS 15+ Apple Silicon | [Instructions](docs/BUILDING.md#macos-15-apple-silicon) | Native tests and interface checks passed in CI |
| Ubuntu 24.04 x64 | [Instructions](docs/BUILDING.md#ubuntu-2404-x64) | Native tests and interface checks passed in CI |

See [GitHub Actions](https://github.com/suroviimustang-ai/VoxLoom-Studio/actions)
for current results. CI does not replace installer testing on a clean system.
The [first successful run on November 11, 2026](https://github.com/suroviimustang-ai/VoxLoom-Studio/actions/runs/42965738853)
passed 47 tests and six simulated display configurations on each operating system.

## Features

- Open WAV, FLAC, MP3, OGG, AAC/M4A and other formats through libsndfile/PyAV.
- Keep the original track A intact, process a separate track B, and audition selections.
- Restore speech with Spectral Gate, RNNoise and DeepFilterNet3; filter hum and
  normalize loudness using LUFS or sample peaks.
- Find speech with Silero VAD and sound events with FlexSED + CLAP, with colored regions.
- Estimate speech intelligibility on the original and after filtering. Compare
  the same excerpts per channel and jump to a phrase for listening.
  [SQUIM setup and interpretation](docs/MODULES.md#speech-intelligibility)
- Transcribe English and all other languages supported by the selected multilingual
  Whisper model (base, small or large-v3-turbo); export TXT and SRT. Choose English
  for English recordings or Auto-detect for other supported languages.
- Export WAV/FLAC/OGG audio and JSON regions; cancel background processing.
- Start with a splash screen and fit the window to the current monitor's work area,
  accounting for display scaling.
- Use a compact layout without scrolling the whole window: normalization has its
  own tab, and narrow windows switch between regions and text with tabs. Display
  checks cover work areas down to 800×600 logical pixels; long text and lists scroll
  within their own panels.

Compact packages include Python, Qt, audio codecs, RNNoise, Silero VAD and six
built-in restoration effects. Preview a filter with level-matched A/B, or add
stages to an editable processing chain. See the [cleanup guide](docs/CLEANUP_GUIDE.md).
Spectral Gate and DSP also work immediately. Whisper, DeepFilterNet3 and FlexSED
use optional verified models, downloadable inside the app. Once installed, the selected models work without
internet, API keys, a separate Python installation or CUDA. Audio stays local.
The full model-bundled build remains available for users building from source.

## Workflow

The interface starts in **English** on every supported operating system. Select
**Русский** in the top bar to switch immediately; your choice is saved for later
launches. This setting is independent of the spoken language selected for Whisper.
Documentation is maintained in English.

1. Open a recording with the open button or drag a file into the window.
2. Choose A/B as the input for playback and subsequent processing.
3. In **Cleanup**, choose a method and strength. Capture a noise profile
   from a pause without speech when using profile-based reduction.
4. Use **Speech → Find speech on track**, or enter comma-separated sound descriptions
   in **Events**, such as `Speech, Conversation, Whispering`. Russian descriptions
   use the optional RU → EN pack and an editable translation review.
5. Select and transcribe a passage, or enable **All found fragments** to transcribe
   all marked speech chronologically.
6. Export audio, text or regions. Text edits are saved to TXT; SRT preserves the
   model's original segments with timestamps on the recording's timeline.

Open **Level** for normalization. On short windows, spacing contracts and
additional explanations appear in tooltips. Hover over truncated filenames and
status messages to read them in full.

Space: play/pause · Esc: stop · Ctrl+O: open · Ctrl+S: export audio ·
Ctrl+Alt+Z: undo processing · Ctrl+Z: undo text edits · Ctrl+mouse wheel: zoom the timeline.

Classic **File, Edit, View, Process and About** menus provide the same commands
as the workspace. Use **View → Interface language** to switch English/Russian.

## Run from source

Download the sources with **Code → Download ZIP**, or clone the repository:

```bash
git clone https://github.com/suroviimustang-ai/VoxLoom-Studio.git
cd VoxLoom-Studio
```

On Windows, with Python 3.11 x64, run these commands in PowerShell from the project
directory. For macOS and Ubuntu, follow the [native build guide](docs/BUILDING.md).

```powershell
py -3.11 -m venv .venv311
.venv311/Scripts/python tools/install_dependencies.py
.venv311/Scripts/python tools/doctor.py
.venv311/Scripts/python tools/prepare_models.py
.venv311/Scripts/python tools/prepare_flexsed.py
.venv311/Scripts/python tools/prepare_query_translation.py
./run.ps1
```

Preparation requires a network connection and several gigabytes of disk space.
Whisper revisions and SHA-256 checksums are pinned in `model-sources.json`;
FlexSED/CLAP revisions are pinned in the preparation script. Base is useful for
quick drafts, small offers a balance, and turbo is a larger option. Having a model
available does not guarantee accurate transcription of quiet or damaged speech.

## Checks and packaging

```powershell
.venv311/Scripts/python -m pytest -q
.venv311/Scripts/python tools/check_startup.py
.venv311/Scripts/python tools/build_portable.py
./build.ps1
.venv311/Scripts/python tools/finalize_flexsed_release.py
```

`build_portable.py` creates a native application directory or a macOS `.app`.
The local Windows installer pipeline (`build.ps1`) requires Inno Setup 6 and an
English Windows SAPI voice for its speech fixture. It checks mandatory weights,
DLL imports, the frozen executable, codecs, VAD, denoisers, FlexSED and all three
Whisper models without downloading models at runtime.
Full installer output: `release/VoxLoom-Studio-Setup-0.8.0-Offline-win-x64.exe`.
The same pipeline's portable output is `dist-flexsed/VoxLoom/VoxLoom.exe`;
keep the entire directory.

For compact EXE/AppImage/DMG packages, use `python tools/build_portable.py --compact`
followed by `python tools/package_release.py` on the target OS. See
[build and packaging instructions](docs/BUILDING.md#compact-release-packages).

## Limitations

- Whisper may omit, repeat or invent words. Verify transcripts by listening.
  The absence of an “unintelligible” label is not evidence of accuracy.
- FlexSED detects events; it does not clean audio, transcribe words or identify
  people. Its scores are not calibrated probabilities.
- The app accepts up to eight channels and 1.5 GB of PCM data and processes audio
  in memory. On an 8 GB RAM system, use short selections with large models.
  LUFS normalization supports up to five channels.
- Session history is not saved between launches. Export your work before closing.
  The limiter controls sample peaks; true-peak limiting is not claimed.
- Source and packaging checks are separate workflows. The release pipeline tests
  each native bundle, installs all model packs and checks the installed or mounted
  distribution before publishing it. See the release's reports for its exact commit.
- The Windows executable is not digitally signed. Local checks do not replace
  installation testing in a clean virtual machine.

## License and contributing

Copyright (C) 2026 MatSoftAI and VoxLoom contributors. Application code and original
assets are available under [GPL-3.0-only](LICENSE), without warranty. Use,
modification and redistribution, including commercial use, are allowed subject
to the license. Third-party code and weights retain their respective licenses.

[Components and licenses](THIRD_PARTY_NOTICES.md) · [Architecture](docs/ARCHITECTURE.md) ·
[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Releases](docs/RELEASING.md) ·
[Changelog](CHANGELOG.md) · [Publishing sources](docs/PUBLISHING.md).

For developers: [Python, PowerShell and configuration standards](docs/CODING_STANDARDS.md).

Repository presentation was inspired by [Nota](https://github.com/nota-daw/nota).
VoxLoom is an independent MatSoftAI application and does not use Nota code or
artwork. VoxLoom dependencies are listed in `THIRD_PARTY_NOTICES.md`.
