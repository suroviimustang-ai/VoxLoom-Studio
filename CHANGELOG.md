# Changelog

## Unreleased

- Build a filter sequence inside **Process → Processing chain…**. Start from the
  original or a previous result and choose audio, speech markers, or a timed
  transcript of every detected fragment. Select the recognizer in the same dialog.
- Preserve earlier edits on other channels and outside a selection when starting
  again from the original track. Keep speech and subtitle times relative to the file.

## 0.8.0 — 2026-12-10

- Estimate speech intelligibility offline with SQUIM Objective. Compare original
  and processed speech on matched excerpts per channel, inspect the predicted
  STOI and select an excerpt for listening. Install the weights from Models.

- Keep manual speech-region text edits when navigating markers and exporting JSON.
  Restore the original timed subtitles when returning to a transcribed region.
- Restore selection transcription when the active channel has no speech regions.
- Start filter previews at the visible timeline cursor after seeking or stopping.
- Reuse fully received, verified partial downloads and fall back to an installed
  Vosk model when the saved custom folder is incomplete.
- Localize waveform labels, file information and frequency units. Update Vosk
  and FlexSED setup hints for the in-app model manager.

## 0.7.0 — 2026-12-08

- Add an English/Russian model manager with Download and install buttons, source
  links, installed sizes, progress, cancellation and resumable HTTPS downloads.
- Verify model files against pinned SHA-256 digests before atomic activation;
  retain the old revision on failure and prevent concurrent writes by two windows.
- Download Whisper, DeepFilterNet3, OPUS-MT and two Vosk models from their respective
  publishers/conversion repositories. Label FlexSED/CLAP's prepared VoxLoom pack.
- Discover managed Vosk folders automatically and preserve manual ZIP imports for
  computers without internet. Document sources and installation in English.

- Fix DeepFilterNet startup on computers without Git by disabling its optional
  repository-metadata logger. Worker errors still reach application diagnostics.
- Add native inference regression coverage with an empty executable search path
  and exclude developer tools from packaged GUI-worker validation on Windows.

## 0.6.0 — 2026-12-04

- Publish a controlled −5 dB speech/noise experiment, all ten audio variants,
  thirty uncorrected Whisper/Vosk transcripts, WER scores and real UI screenshots.
- Validate Vosk selection and batch recognition in frozen native builds and
  installed/mounted packages before publishing new EXE, AppImage and DMG files.

- Add a Vosk backend with explicit local model folders, selection/batch recognition,
  word timestamps, EN/RU controls, model links and native-library collection.

- Replace the illustrative README image with a real English recording workflow.
  Add a module screenshot gallery, source attribution, exact processing settings,
  unedited transcripts and documented recognition/detection failures.
- Describe Whisper packs as multilingual throughout installation and module guides,
  with English examples and Auto-detect for other supported languages.
- Default speech recognition to English independently of the interface language;
  update English/Russian parameter help and model instructions accordingly.

## 0.5.0

- Add non-destructive 10-second A/B filter preview with optional RMS level matching.
- Add built-in speech leveler, speech EQ, click repair, de-esser, gentle pause
  expansion and experimental clipping repair, using the bundled libavfilter.
- Add conservative starter chains; explain every new parameter in English/Russian.
- Make zero cleanup strength a sample-exact bypass, including loud peaks.
- Accept comma-separated English/Russian sound descriptions. Add a sixth optional
  pack for local OPUS-MT translation, a reviewed audio glossary, editable translation
  review, and exported original/model prompts. Legacy semicolons remain accepted.
- Include the cleanup guide in public sources and native packages.


- Add an ordered processing chain with parameter/noise-profile snapshots, stage
  editing, reordering and bypass. Stages run on the previous result; failure or
  cancellation stops the chain while retaining completed work. One audio undo
  returns to the pre-chain result. New recordings clear the session-only chain.

- Add an All found fragments checkbox for chronological batch transcription with
  one Whisper model load. Append timestamped results progressively, keep completed
  text on cancellation, and continue after individual fragment errors. SRT exports
  successful segments from the latest started output run with source timestamps.

- Add directional parameter help in English and Russian, including matching form
  captions and mode-specific normalization targets. Rename Auto height to Auto
  scale and reduce horizontal spacing between top-level menu items.

- Add a shared All channels / Left / Right selector (numbered channels for other
  layouts) for monitoring, cleanup, normalization, VAD and transcription.
  Single-channel edits preserve all other channels; export retains the full layout.
- Keep speech annotations and transcript drafts separately for each channel view.
- Show separate channel waveforms with automatic peak-based display height for
  each A/B channel, a visible scale factor and an opt-out for amplitude comparisons.
  Display scaling never changes audio samples or export levels.

- Separate Play, Pause and Stop with standard transport icons. Pause preserves
  the exact playback position; Space still toggles playback.
- Replace the fixed 50 Hz DSP preset with a configurable harmonic notch bank:
  fundamental 20–1000 Hz, 1–32 harmonics including the fundamental, and optional
  low cut (0–300 Hz). Harmonics at or above Nyquist are skipped.
- Add English/Russian explanations for all cleanup methods and hum settings.
- Hide noise-profile controls outside Spectral Gate and avoid requiring a noise
  profile when running another method.

## 0.4.2

- Keep playback running when Whisper starts, completes, fails or is cancelled.
- Keep Play/Pause, Stop and Listen available during transcription while protecting
  the selected source track and interval from changes.
- Continue pausing playback before operations that replace audio.

## 0.4.1

- Add classic File, Edit, View, Process and About menus in English and Russian.
- Share menu commands and enabled states with the workspace controls.
- Preserve native text-editor undo; use Ctrl+Alt+Z to undo audio processing.
- Keep English CLAP queries and event names unchanged when switching languages.

## 0.4.0

- English-first UI with persistent live Russian switching on all platforms.
- Localized splash, controls, tooltips, errors and worker responses.
- Complete module catalog with verified download links and activation instructions.
- English-only Markdown documentation; removed separate Russian files.
- Added catalog/translation coverage, worker-language and session-preservation checks.
- Select a complete current x64 Visual C++ runtime for all Windows DLL copies,
  preventing Qt's older runtime from shadowing ONNX dependencies.


## 0.3.0

- Add compact Windows EXE, Linux AppImage and Apple Silicon macOS DMG builders.
- Distribute five optional model packs with a trusted file-hash catalog.
- Install packs through the Models dialog with atomic activation and rollback on failure.
- Validate native bundles, model installation and installed or mounted distributions
  before publishing release assets with SHA-256 checksums.
- Make English the default documentation language and retain Russian translations.

## 0.2.2

- Standardize owned Python and PowerShell sources, pin formatter/analyzer versions,
  and add EditorConfig, Git line-ending rules, coding standards and quality CI.

- Remove whole-window scrolling and adapt spacing to the available logical size.
- Move normalization into its own tool tab; retain readable control text.
- Switch results between side-by-side panels and tabs on narrow windows.
- Keep filenames and long progress messages within their row, with full tooltips.
- Check all tool pages, busy controls and panel state across six display profiles.

## 0.2.1

- Bundle Whisper base, small and large-v3-turbo; remove runtime downloads.
- Add startup branding and maximize to the current screen work area.
- Keep the window within small/high-DPI displays with scrollable content.
- Recover from malformed worker output and locked temporary files.
- Preserve existing TXT/SRT/JSON exports when replacement fails.
- Close disconnected audio devices and add bounded local diagnostics.
- Prepare GPLv3 public sources, CI and pinned model manifests.
- Add native RNNoise library selection and source-build profiles for Windows,
  Apple Silicon macOS and Ubuntu; non-Windows execution still needs native validation.

## 0.2.0

- Add offline FlexSED + CLAP event detection, colored events, per-channel
  analysis and selection-to-Whisper workflow.

## 0.1.0

- Add A/B restoration, Spectral Gate, RNNoise, DeepFilterNet3, Silero VAD,
  Whisper, normalization and audio/text export.
