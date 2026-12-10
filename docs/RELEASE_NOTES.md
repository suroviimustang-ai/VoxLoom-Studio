# VoxLoom Studio 0.8.0 — compare speech intelligibility before and after cleanup

Preview release for Windows 10/11 x64, Ubuntu 24.04 x86_64 and macOS 15+ Apple Silicon.

Choose **Models → SQUIM Objective → Download and install** to get the official
29.6 MB TorchAudio model. Open a recording and select **Process → Speech
intelligibility…**. After filtering, run it again to compare A and B on up to six
matched speech excerpts per channel. Select a row to listen to the same passage.
Higher predicted STOI suggests clearer speech. Measuring how many words a person
understands requires a listening test.

This release also preserves edits to speech regions, restores single-fragment
recognition when a channel has no markers, and improves filter previews and
recovery from interrupted model downloads.

Open **Models**, select a model and click **Download and install**. VoxLoom shows
its source and installed size, downloads with progress, checks SHA-256 and makes
the model available automatically. Cancel keeps partial data; click again to resume.
Models live in the app's persistent data folder and survive application updates.

- Whisper Base, Small and Large v3 Turbo: multilingual CTranslate2 models from
  pinned conversion repositories on Hugging Face.
- DeepFilterNet3: the author's GitHub model archive.
- OPUS-MT: Helsinki-NLP's pinned query-translation model.
- Vosk Small English and Russian: publisher-hosted models, installed and selected
  without manually extracting ZIPs or choosing folders.
- FlexSED/CLAP: clearly labelled, verified VoxLoom pack with the converted encoder.
- English-first interface with Russian translation, tooltips, visible source links,
  offline ZIP import and atomic activation that preserves previous working models.
- Fix DeepFilterNet startup on computers without Git. Packaged-app checks now
  exclude developer executables from the search path.

[Install](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.8.0/docs/DOWNLOADS.md) ·
[Models and exact sources](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.8.0/docs/MODULES.md) ·
[Changelog](https://github.com/suroviimustang-ai/VoxLoom-Studio/blob/v0.8.0/CHANGELOG.md)

Compact installers contain the runtimes and built-in filters, with optional models
downloaded only on request. Existing verified v1 packs remain compatible. After
setup, audio processing stays offline; no API account or dedicated GPU is needed.
If a publisher is unreachable, the app reports the error and retains partial data;
it does not silently choose another host. Arbitrary model files are not plug-ins.

Windows binaries are unsigned. The macOS app is not Developer ID signed/notarized;
Intel Macs are not included. Source is GPL-3.0-only; model licences are documented
separately. Native validation reports and SHA256SUMS.txt accompany the assets.
Transcription and denoising remain fallible: review important passages by listening.
