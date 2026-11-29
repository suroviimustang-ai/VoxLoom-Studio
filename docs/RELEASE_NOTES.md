# VoxLoom Studio 0.5.0 — Speech restoration workflow

Preview release for Windows 10/11 x64, Ubuntu 24.04 x86_64 and macOS 15+ Apple Silicon.

- Six built-in restoration effects: speech leveler, speech EQ, click repair,
  de-esser, pause expander and experimental clipping repair. No new DSP downloads.
- Non-destructive 10-second A/B preview with optional RMS level matching.
- Editable processing chains with bypass, reordering, parameter snapshots,
  starter presets, cancellation and one-step undo of the complete chain.
- Batch Whisper transcription of all marked speech, progressive timestamped text
  and preservation of completed output on cancellation. The model packs support
  English and all other languages available in the selected multilingual Whisper
  model; choose Auto-detect for languages beyond the explicit language choices.
- Left/right channel selection for monitoring and processing, separate waveforms
  with display-only Auto scale, and export retaining all channels.
- Separate Play/Pause/Stop, configurable harmonic notch filter, and directional
  parameter help in English and Russian. Zero strength is now sample-exact bypass.
- Comma-separated English or Russian sound queries. A sixth optional model pack
  adds offline Russian-to-English translation, a reviewed audio glossary and an
  editable translation check before FlexSED search. English queries need no translator.
- English on first launch, live Russian switch, English-only documentation.

[Install](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.5.0/docs/DOWNLOADS.md) ·
[Modules and exact pack links](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.5.0/docs/MODULES.md) ·
[Cleanup guide](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.5.0/docs/CLEANUP_GUIDE.md)

Existing v1 model packs from 0.3.0 remain compatible. Only Russian event queries
need the new OPUS-MT pack. Compact distributions install packs via Models; the
source-build option can bundle all six packs for offline use.

Native packages must pass source tests, both-language layout checks, verified model
installation and frozen worker tests before publication. Release reports identify
source commits and completed checks. SHA256SUMS.txt covers release assets.
The test speech fixture is synthetic; user recordings are not distributed.

Windows binaries are unsigned. The macOS app is not Developer ID signed/notarized;
Intel Mac builds are not included. Clipping repair remains experimental. Essentia,
dereverberation and target-speaker separation are not integrated in this release.
Review model outputs by listening; cleanup does not guarantee improved recognition.

Application source is GPL-3.0-only. Dependencies and model weights retain their
licenses; the query translator is CC BY 4.0 with attribution included in the packs.
