# VoxLoom Studio 0.6.0 — Vosk and transparent speech restoration tests

Preview release for Windows 10/11 x64, Ubuntu 24.04 x86_64 and macOS 15+ Apple Silicon.

- Choose Whisper or Vosk in the Speech tab. Vosk works offline with an explicitly
  selected, extracted model folder; the folder determines the spoken language.
- Selection and all-found-fragments recognition share the same worker lifecycle,
  cancellation, timestamps, TXT/SRT export and per-channel/A/B track selection.
- English and Russian UI, English-first launch, English-default Whisper recognition.
- Exact official Vosk model links and setup instructions in the model catalogue.
- New real interface screenshots with detected speech and an honest −5 dB test:
  ten audio variants, all thirty Whisper/Vosk texts, fixed settings and WER scores.
  No filter reliably recovered this severe example; compact Vosk was not a
  replacement for Whisper quality on this clip.

[Install](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.6.0/docs/DOWNLOADS.md) ·
[Models and setup](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.6.0/docs/MODULES.md) ·
[Audio, screenshots and all results](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.6.0/docs/STRONG_NOISE_DEMO.md) ·
[Changelog](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.6.0/CHANGELOG.md)

Compact installers include recognition runtimes, not all language models. Existing
VoxLoom v1 model packs remain compatible. Download Vosk models from their publisher,
unzip and choose Speech → Vosk → Model folder; do not use Install pack for Vosk ZIPs.
Whisper remains the default. No account, network inference or dedicated GPU is needed.

The native release pipeline tests Vosk in frozen and installed/mounted applications
on each platform, alongside the existing Whisper, cleanup and event-search checks.
Test-only Vosk weights are fetched from a hash-pinned community mirror and are not
bundled in compact installers. Reports identify the source commit and completed
checks; SHA256SUMS.txt covers release assets.

Windows binaries are unsigned. The macOS app is not Developer ID signed/notarized;
Intel Macs are not included. Application source is GPL-3.0-only. Vosk API is
Apache-2.0; individual model licences vary. Public demo audio is CC BY 4.0 with
attribution; private user recordings are not distributed. Cleanup and transcription
remain fallible: review important passages by listening.
