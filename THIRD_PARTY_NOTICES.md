# VoxLoom Studio components

VoxLoom is a separate MatSoftAI project. Its interface was developed independently
using Keyboard_Lab's workflow principles: transport controls, a timeline,
selections and an event table. There are no direct runtime dependencies on
Keyboard_Lab or SpeechCleaner. The look-ahead limiter concept was adapted from
`SpeechCleaner-Avalonia/app/dsp/limiter.py`, adding linked gain control across
channels. The neural backend resampling approach also draws on SpeechCleaner.

Third-party libraries and weights retain their respective licenses. Available
license texts are collected from installed distributions into `licenses/`;
versions are recorded in `licenses/dependencies.json` and `requirements-lock.txt`.

- PyQt6: GPLv3 / Riverbank commercial license. This build uses the public GPL version.
- Qt: licenses of the relevant modules in the PyQt6-Qt6 distribution.
- noisereduce: MIT, https://github.com/timsainb/noisereduce
- DeepFilterNet: MIT / Apache-2.0, https://github.com/Rikorose/DeepFilterNet
- RNNoise: BSD-3-Clause, https://github.com/xiph/rnnoise
- pyrnnoise: https://github.com/pengzhendong/pyrnnoise
- Silero VAD: MIT, https://github.com/snakers4/silero-vad
- faster-whisper: MIT, https://github.com/SYSTRAN/faster-whisper
- Whisper: MIT, https://github.com/openai/whisper
- Vosk API: Apache-2.0, https://github.com/alphacep/vosk-api. User-selected model
  weights have separate licences: https://alphacephei.com/vosk/models.
  The linked small English 0.15 and Russian 0.22 models are Apache-2.0.

- CTranslate2: MIT, https://github.com/OpenNMT/CTranslate2
- ONNX Runtime: MIT, https://github.com/microsoft/onnxruntime
- PyAV and bundled FFmpeg libraries: licenses of the specific binary distribution.
- NumPy, SciPy, soundfile, sounddevice, pyloudnorm and PyTorch: license texts in `licenses/`.

Redistribution requires the applicable corresponding source and notices for
copyleft components, including PyQt. This file does not relicense dependencies.

## TorchAudio SQUIM Objective

Speech intelligibility estimation uses the unmodified SQUIM Objective DNS 2020
weights by Kumar et al. and the TorchAudio contributors. TorchAudio identifies
the checkpoint as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
[Model card and attribution](https://docs.pytorch.org/audio/2.8/generated/torchaudio.pipelines.SQUIM_OBJECTIVE.html)
and [TorchAudio source](https://github.com/pytorch/audio/tree/v2.8.0/src/torchaudio/models/squim).

## FlexSED

FlexSED inference sources: JHU-LCAP/FlexSED, copyright (c) 2025 Jiarui Hai,
MIT; license retained in licenses/FlexSED/LICENSE. Checkpoint Higobeatz/FlexSED
is tagged MIT by its publisher. Pinned versions and SHA-256 are recorded in
licenses/FlexSED/provenance.json and models/flexsed/manifest.json.
The CLAP text encoder is derived from laion/clap-htsat-unfused; its model card
is retained in licenses/CLAP/README.md. Transformers is Apache-2.0 and einops MIT;
installed distribution notices are collected by tools/collect_licenses.py.


## OPUS-MT Russian sound queries

The Russian-to-English query translator is Helsinki-NLP/opus-mt-ru-en, by the
Helsinki-NLP / OPUS-MT authors, distributed under CC BY 4.0 as stated in the
[pinned model card](https://huggingface.co/Helsinki-NLP/opus-mt-ru-en/tree/fbd6dc73284f95536648512cc21d57f19191961a).
Weights are unmodified. The original card, license text and pinned provenance are
in `licenses/OPUS-MT/`. VoxLoom adds its own reviewed glossary and a translation
review dialog; this does not imply endorsement by the model authors.
SentencePiece and sacremoses distribution notices are included in `licenses/`.

The restoration effects use libavfilter from the existing PyAV binary distribution;
no standalone FFmpeg executable is downloaded. Essentia and its models are not
bundled in this release.

## English demonstration recording

The worked example and screenshots use LibriSpeech dev-clean utterance
`1272-128104-0004`, prepared by Vassil Panayotov with the assistance of Daniel Povey,
from the LibriVox audiobook corpus. The [OpenSLR resource](https://www.openslr.org/12)
identifies the dataset license as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The sample was obtained from the Hugging Face `hf-internal-testing/librispeech_asr_dummy`
mirror at revision `5be91486e11a2d616f4ec5db8d3fd248585ac07a`, validation row 4.

Screenshots show the original waveform, derived waveforms and unedited recognition
output. Changes to the audio for the noise/clipping demonstrations are explicitly
listed in [the worked example](docs/DEMO.md). No private recording is used. The
source recording and derived audio files are not included in Git. This attribution
does not imply endorsement by LibriSpeech, LibriVox or the mirror's maintainers.
