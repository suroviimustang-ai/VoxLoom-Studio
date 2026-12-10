# Download and install


This guide covers **VoxLoom 0.8.0**. A normal installation needs no separate Python,
Git, Windows terminal, API keys or dedicated graphics card. The interface starts
in English on Windows, macOS and Linux. Choose **Русский** in the top bar to
switch immediately; the setting is saved. Transcription language is independent.
Documentation is provided in English.

## 1. Download the app for your system

Use a direct link below. The same files are in **Assets** on the
[0.8.0 release page](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/tag/v0.8.0).
The **Source code** archives and `.json` build reports are not needed for installation.

| System | Download | Install or launch |
| --- | --- | --- |
| Windows 10/11 x64 | [Download EXE](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-windows-x64.exe) | Open the EXE, finish the installer, then launch VoxLoom from Start |
| Ubuntu 24.04 x64 | [Download AppImage](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-linux-x86_64.AppImage) | Make the file executable, then launch it |
| macOS 15+ Apple Silicon | [Download DMG](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.8.0/VoxLoom-Studio-0.8.0-macos-arm64.dmg) | Open the image, drag VoxLoom into Applications, then launch it from Applications |

This binary release is a preview. Windows binaries are unsigned and the macOS
app is not Developer ID signed or notarized. Consult the release reports for the
tested operating systems and exact source commit. Intel Macs are not supported by
this dependency profile.

On Linux:

```bash
chmod +x VoxLoom-Studio-0.8.0-linux-x86_64.AppImage
./VoxLoom-Studio-0.8.0-linux-x86_64.AppImage
```

If the system has no FUSE support, the runtime also supports:

```bash
APPIMAGE_EXTRACT_AND_RUN=1 ./VoxLoom-Studio-0.8.0-linux-x86_64.AppImage
```

## 2. Choose your models

**Start with Whisper Small for multilingual speech recognition.** It transcribes
English and all other languages supported by that model and is already selected
by default in the app. The Base, Small and Large v3 Turbo packs are multilingual;
you do not need a separate pack for each spoken language. Language coverage depends
on the model, and accuracy varies with the language and recording. See Whisper's
[models and languages](https://github.com/openai/whisper#available-models-and-languages).
Optionally add DeepFilterNet3 for neural speech cleanup. Other packs can be installed later.

For speech intelligibility, choose **Models → SQUIM Objective → Download and
install**. The 29.6 MB checkpoint comes from PyTorch. Open a recording and choose
**Process → Speech intelligibility…** to estimate STOI. Run the command again
after applying a filter to compare the same excerpts. [Model and interpretation](MODULES.md#speech-intelligibility)

Open **Models**, choose a model and click **Download and install**. The app shows
the source and installed size, downloads in the background, verifies SHA-256 hashes
and activates the model automatically. The status bar shows download progress;
**Cancel** preserves partial downloads. Click the same button again to resume.
On servers without resume support the current file restarts safely.

Whisper and OPUS-MT use pinned Hugging Face repositories; DeepFilterNet3 uses its
author's GitHub archive; Vosk uses the publisher's server. FlexSED/CLAP uses a
clearly labelled, verified VoxLoom pack containing the converted text encoder.
See [sources and model details](MODULES.md). A network error does not silently
switch to another source or replace an installed model.

The compact app already includes Spectral Gate, DSP, RNNoise, Silero VAD and six
[restoration effects](CLEANUP_GUIDE.md). They need no model download.

**Offline alternative:** download the ZIPs below on another computer, transfer
them intact, then use **Models → Install pack…**. These same packs work on all
three supported operating systems.

| Download pack | Purpose | Download / installed size, approximately |
| --- | --- | --- |
| [Whisper Small](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-small-v1.zip) | Start here: speech to text | 448 / 486 MB |
| [DeepFilterNet3](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-DeepFilterNet3-v1.zip) | Optional neural speech cleanup | 8 / 9 MB |
| [Whisper Base](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-base-v1.zip) | A lighter transcription option | 134 / 148 MB |
| [Whisper Large v3 Turbo](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-whisper-large-v3-turbo-v1.zip) | A larger transcription model | 1.50 / 1.62 GB |
| [FlexSED + CLAP](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.3.0/VoxLoom-Models-flexsed-v1.zip) | Find sounds by description; optional for ordinary speech detection and transcription | 862 / 937 MB |
| [OPUS-MT RU → EN queries](https://github.com/suroviimustang-ai/VoxLoom-Studio/releases/download/v0.5.0/VoxLoom-Models-query-ru-en-v1.zip) | Translate Russian sound descriptions locally for FlexSED/CLAP | approximately 294 / 311 MB |

For **every built-in and optional component**, including its upstream project,
activation steps and limitations, see the [complete module catalog](MODULES.md).
The same catalog is available in English and Russian inside **Models**, with
download buttons, visible sources and a manual ZIP-import fallback.

## 3. Optional: import packs without internet

1. Keep each ZIP intact; do not unpack it manually.
2. Open **Models → Install pack…** in VoxLoom.
3. Select one or more packs. The app checks file names, sizes and SHA-256 hashes
   against its built-in catalog before activating a model.
4. Wait for the installation status. For transcription, choose a model you installed
   in the **Speech** tab. No restart or internet connection is required.
5. Reopen **Models**. The starter pack should show **Whisper Small — installed**,
   and the cleanup pack **DeepFilterNet3 — installed**, if selected.
   Other models can remain uninstalled.

## Optional: use Vosk instead of Whisper

Use **Models → Vosk Small English → Download and install** for automatic setup.
The Russian small model is also available in the table. The selected Vosk model
sets the spoken language and becomes available immediately.

For other languages or a manually managed model, download the [English small model, about 40 MB](https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip),
or choose your spoken language from the [official model catalogue](https://alphacephei.com/vosk/models).
Unzip it into a permanent folder, then choose **Speech → Vosk → Model folder…**
and select the folder containing `am`, `conf` and `graph`. Vosk ZIPs are upstream
models and must be extracted; **Models → Install pack** accepts VoxLoom packs only.
No restart is needed. The selected model determines Vosk's language.
See [all Vosk setup details and limitations](MODULES.md#vosk).

## 4. Get your first transcript

1. Open a short recording with clear speech using **Ctrl+O**, or drag it into the window.
2. Keep the original track **A** active. Open **Speech**, then click
   **Find speech on track**. Colored intervals should appear.
3. Click an interval or select a short passage with the mouse. Choose **small** and
   **English** for an English recording, or **Auto-detect** for any other language
   supported by the selected model, then **Transcribe selection**. The interface
   language does not restrict which spoken languages Whisper can recognize.
4. Wait for the text, check it by listening, and save it with **TXT**.

Cleanup before transcription is optional. To compare results, open **Cleanup**, choose RNNoise or your installed DeepFilterNet3, then process the audio.
The original stays on **A**, the result is on **B**. Listen to both; choose **B**
to transcribe the processed audio.

## Troubleshooting

| What you see | What to do |
| --- | --- |
| Model not installed | Import its ZIP using Models. In the Speech tab, select that installed model: installing Base does not automatically replace Small |
| Transcription button disabled | Open audio, then select a speech interval or passage; wait for other processing to finish |
| Download interrupted | Check the connection, reopen Models and click the download button again; completed files and partial transfers are reused |
| ZIP rejected or checksum mismatch | Download the pack again using the verified links in Models or this guide. Keep the original ZIP intact; an app source archive is not a model pack |
| Not enough disk space | Allow space for the app, the downloaded ZIP and the extracted model; model sizes are listed above |
| Processing is slow or memory runs out | Start with a short selection; install Base and select `base` instead of a larger model |
| Operating system blocks launch | This preview has no Windows signature or Apple notarization. See [Microsoft's guidance](https://support.microsoft.com/en-gb/windows/security/windows-security/app-browser-control-in-the-windows-security-app) or [Apple's guidance](https://support.apple.com/en-us/102445). This guide does not require disabling system protections |

If you still need help, [open an issue](https://github.com/suroviimustang-ai/VoxLoom-Studio/issues)
with your OS and app versions, the selected model and the exact error message.
A description is usually enough; do not attach private recordings or transcripts.

## Model storage and updates

**Models → Open models folder** opens the exact managed location. Models survive
application updates. There is no need to copy files into Program Files, a mounted
DMG or an AppImage. **Verify / repair** checks an installed model and downloads a
replacement if needed. An unavailable publisher or a checksum mismatch is reported;
previous working revisions stay available. Interrupted data is stored in
`.downloads` under the models folder and reused on the next attempt.


A failed or cancelled installation does not activate an incomplete revision.
When replacing a model, the previous revision remains on disk. Allow room for
the downloaded ZIP, the new extracted model and any older revisions.

Installed models are stored outside the application bundle:

- Windows: `%LOCALAPPDATA%/VoxLoom/models`.
- macOS: `~/Library/Application Support/VoxLoom/models`.
- Linux: `${XDG_DATA_HOME:-~/.local/share}/voxloom/models`.

For a custom location, set `VOXLOOM_MODEL_HOME` to an absolute path before launch.
Do not edit the `current.json` revision pointers manually. Older model packs may
be rejected if a future app version changes its trusted catalog; use matching packs.

## Verify downloads

Each release includes `SHA256SUMS.txt` and build reports. For example, on Windows:

```powershell
Get-FileHash -Algorithm SHA256 .\VoxLoom-Studio-0.8.0-windows-x64.exe
```

Compare the result with the matching filename in `SHA256SUMS.txt`. On Linux use
`sha256sum`, or `shasum -a 256` on macOS. The app also verifies model contents during
installation. Model outputs still require listening checks; integrity checks do
not establish transcription accuracy.

## Desktop menus

File opens recordings and exports audio, text, subtitles and markers. Edit provides
text editing and **Undo processing (Ctrl+Alt+Z)**; Ctrl+Z undoes text edits in the
focused editor. View changes waveform zoom, tool pages and interface language.
Process runs cleanup, normalization, speech/event detection and transcription,
and opens Models. About shows the application version and project link.
Commands that require audio or a selection stay disabled until available.
English CLAP queries and event labels are preserved when changing UI language.

## Listening during transcription

Starting Whisper or Vosk keeps playback running. Play/Pause, Stop and Listen remain
available while it works. The track and selected interval stay locked until the
task ends. Cancelling transcription does not stop playback. Cleanup, normalization
and loading a different recording still pause playback before replacing audio.
