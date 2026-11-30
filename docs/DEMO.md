# English recording: worked example and module gallery

These are actual VoxLoom windows showing real worker results, captured on
2026-11-30 from development source
[`ab80510`](https://github.com/suroviimustang-ai/VoxLoom-Studio/commit/ab80510e542718bfcc2f863d83691b0cbd820966).
The interface and examples are English. The latest source includes changes after
the 0.5.0 release; this documentation update does not replace the released installers.
Screenshots are rendered by the real Qt application at 1600 × 1000 logical pixels;
settings/catalog screenshots capture their actual widgets. No transcript, waveform
or detection is invented. Transcripts below are unedited model output.

The example exercises all **17 catalog components**, including all six optional
model packs. Successful execution is not proof of good enhancement or recognition.
It is one 29.4-second, 16 kHz, mono reading, not a representative benchmark or a
stereo test. Waveforms use **Auto scale**; their display heights do not measure
absolute gain or improvement in intelligibility.

## Recording and attribution

Source: **LibriSpeech dev-clean, `1272-128104-0004`**, prepared by Vassil Panayotov
with the assistance of Daniel Povey, from LibriVox audiobook recordings.
[OpenSLR dataset and license declaration](https://www.openslr.org/12) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Downloaded from the [Hugging Face sample mirror](https://huggingface.co/datasets/hf-internal-testing/librispeech_asr_dummy)
at revision `5be91486e11a2d616f4ec5db8d3fd248585ac07a`, `clean/validation`, row 4.
The [pinned Parquet file](https://huggingface.co/datasets/hf-internal-testing/librispeech_asr_dummy/resolve/5be91486e11a2d616f4ec5db8d3fd248585ac07a/clean/validation-00000-of-00001.parquet)
contains this utterance's original FLAC bytes and reference text; select by its ID.

Original FLAC SHA-256:
`07244790e9a8300bfcbf12c28ac5230792e75238d03b2ac167a72bf3943c5404`.

The original clip is preserved. A separate **added-noise** copy has one second of
silence at each end, deterministic Gaussian noise at 12 dB nominal SNR relative
to the original clip RMS, 60/120/180 Hz tones (amplitude `0.007 / harmonic index`),
and five 16-sample Hann-shaped impulses at 0.5, 5.5, 11.5, 21.5 and 30.8 seconds
(amplitude 0.25). NumPy's `default_rng(20261129)` generates the Gaussian noise;
normalize its RMS before mixing. The 12 dB value covers Gaussian noise only, not
the added tones/impulses. This derivative is 31.4 seconds long.

A separate **added-clipping** copy hard-clips the original at its 97th percentile
absolute amplitude (about 3% of samples). These are disclosed test modifications,
not defects claimed to exist in the original. No other person's private recording
is used. Audio remains local; Git contains screenshots, attribution and result data.

## Speech detection and transcription

Silero VAD, threshold 0.50 and minimum silence 350 ms, found four regions in the
original and five in the added-noise copy. Batch transcription processed all four
original regions chronologically with no worker errors. Its context differs from
transcribing the entire clip in one pass.

All ASR runs used English, local CPU inference, beam size 5, temperature 0,
VAD filtering and no conditioning on previous text. The table reports **word error
rate (WER)** against the 68-word corpus reference. Lowercase and punctuation
normalization is shared by reference and hypotheses; `Mr.` becomes `mister`, hyphens
separate words and internal apostrophes are retained. Proper names are not corrected.
WER is edit distance divided by reference word count; it does not measure audio quality.

| Input and recognition mode | Word edits / reference words | WER | Actual window |
| --- | ---: | ---: | --- |
| Original · Base | 10 / 68 | 14.71% | [Screenshot](../assets/screenshots/english-demo/whisper-base.png) |
| Original · Small | 8 / 68 | 11.76% | [Screenshot](../assets/screenshots/english-demo/whisper-small.png) |
| Original · Large v3 Turbo | 3 / 68 | 4.41% | [Screenshot](../assets/screenshots/english-demo/whisper-large-v3-turbo.png) |
| Original · Small, four VAD fragments | 6 / 68 | 8.82% | [Screenshot](../assets/screenshots/english-demo/speech-batch.png) |
| Added noise · Small | 15 / 68 | 22.06% | [Screenshot](../assets/screenshots/english-demo/speech-added-noise.png) |
| Added noise → DeepFilterNet3 · Small | 14 / 68 | 20.59% | [Screenshot](../assets/screenshots/english-demo/speech-cleaned.png) |
| Added noise → three-stage chain · Small | 13 / 68 | 19.12% | [Screenshot](../assets/screenshots/english-demo/chain-transcript.png) |

The noisy-input runs use Small throughout. Their modest WER change does not establish
that the chain helps other recordings. The original Turbo result still contains
errors, including proper names and `at em` versus `adam`. No result is corrected
to make the screenshot look better.

<details>
<summary>Batch transcription: four detected speech regions</summary>

![Batch transcription: four detected speech regions](../assets/screenshots/english-demo/speech-batch.png)

</details>

<details>
<summary>Corpus reference and complete unedited transcripts</summary>

**Corpus reference**

> LINNELL'S PICTURES ARE A SORT OF UP GUARDS AND AT EM PAINTINGS AND MASON'S EXQUISITE IDYLLS ARE AS NATIONAL AS A JINGO POEM MISTER BIRKET FOSTER'S LANDSCAPES SMILE AT ONE MUCH IN THE SAME WAY THAT MISTER CARKER USED TO FLASH HIS TEETH AND MISTER JOHN COLLIER GIVES HIS SITTER A CHEERFUL SLAP ON THE BACK BEFORE HE SAYS LIKE A SHAMPOOER IN A TURKISH BATH NEXT MAN

**Original · Base**

> Linnell's pictures are a sort of upgards and atom paintings, and Mason's exquisite ittles are as national as a jingo poem. Mr. Birk at Foster's landscapes smile at one much in the same way that Mr. Carker used to flash his teeth. And Mr. John Collier gives his sitter a cheerful slap on the back. he says, like a shampoo and a Turkish bath. Next man!

**Original · Small**

> Linnell's pictures are a sort of up-guards-and-atom paintings, and Mason's exquisite idylls are as national as a jingle poem. Mr. Birkut Foster's landscapes smile at one much in the same way that Mr. Karker used to flash his teeth. And Mr. John Collier gives his sitter a cheerful slap in the back before he says, like a shampoo, and a Turkish bath. Next man!

**Original · Large v3 Turbo**

> linnell's pictures are a sort of up guards and adam paintings and mason's exquisite idylls are as national as a jingo poem mr birkett foster's landscapes smile at one much in the same way that mr carker used to flash his teeth and mr john collier gives his sitter a cheerful slap on the back before he says like a shampooer in a turkish bath next man

**Original · Small, four VAD fragments**

> Linnell's pictures are a sort of Up Guards and Adam paintings, and Mason's exquisite idols are as national as a Jingo poem. Mr. Birkett Foster's landscapes smile at one much in the same way that Mr. Carker used to flash his teeth. and Mr. John Collier gives his sitter a cheerful slap on the back. Before he says, like a shampoo or a Turkish bath, next man!

**Added noise · Small**

> Linnell's pictures are a sort of up-guards-and-atom paintings, and Mason's exquisite idles are as national as a djingo poem. Mr. Birkitt Foster's landscapes smile at one much in the same way as at Mr. Cracow's Mr. Flash's teeth, and Mr. John Collier gives his sitter a cheerful slap in the back before he says, like a shampoo and a Turkish bath. Next man.

**Added noise → DeepFilterNet3 · Small**

> Linnell's pictures are a sort of up-guards-and-atom paintings, and Mason's exquisite idylls are as national as a jingle poem. Mr. Birkitt Foster's landscapes smile at one much in the same way as at Mr. Carcoe's Mr. Flash's teeth, and Mr. John Collier gives his sitter a cheerful slap on the back, before he saves, like a shampoo and a Turkish bath. Next man.

**Added noise → three-stage chain · Small**

> Linnell's pictures are a sort of up-guards-and-atom paintings, and Mason's exquisite idylls are as national as a jingle poem. Mr. Birkitt Foster's landscapes smile at one much in the same way as at Mr. Carco, Mr. Flash's teeth. And Mr. John Collier gives his sitter a cheerful slap on the back, before he says, like a shampoo and a Turkish bath. Next man!

</details>

## Cleanup and normalization

Each standalone cleanup starts from the same added-noise copy, at 80% strength,
with default effect parameters unless stated below. These filters are demonstrated
independently; applying every one is not a recommended preset. Cleanup screenshots
leave the transcript pane empty rather than attaching an unrelated earlier ASR run.

| Module | Demonstrated settings / result | Images |
| --- | --- | --- |
| Spectral Gate | Profile captured from the noise-only interval 0.05–0.40 s; profile enabled. | [Result](../assets/screenshots/english-demo/cleanup-spectral.png) |
| RNNoise | Processed the complete added-noise recording; source shape/duration preserved. | [Result](../assets/screenshots/english-demo/cleanup-rnnoise.png) |
| DeepFilterNet3 | Processed the complete added-noise recording. Small transcription was repeated on its result. | [Result](../assets/screenshots/english-demo/cleanup-deepfilter.png) |
| Harmonic notch filter | 60 Hz fundamental, 3 harmonics, 70 Hz low cut. | [Result](../assets/screenshots/english-demo/cleanup-dsp.png) |
| Speech leveler | Maximum boost 9 dB, noise floor −50 dBFS. | [Result](../assets/screenshots/english-demo/cleanup-leveler.png) · [Parameters](../assets/screenshots/english-demo/settings-leveler.png) |
| Speech equalizer | 320 Hz: −3 dB; 3 kHz: +3 dB. The 8 kHz adjustment is skipped at this 16 kHz sample rate. | [Result](../assets/screenshots/english-demo/cleanup-speech_eq.png) · [Parameters](../assets/screenshots/english-demo/settings-speech_eq.png) |
| Click repair | Applied to the added-noise copy containing five deliberate impulses. | [Result](../assets/screenshots/english-demo/cleanup-declick.png) · [Parameters](../assets/screenshots/english-demo/settings-declick.png) |
| De-esser | Default sensitivity/treble reduction; successful execution alone does not prove a benefit on this voice. | [Result](../assets/screenshots/english-demo/cleanup-deesser.png) · [Parameters](../assets/screenshots/english-demo/settings-deesser.png) |
| Pause expander | Threshold -45 dBFS, maximum reduction 9 dB; compare quiet word endings against the source. | [Result](../assets/screenshots/english-demo/cleanup-softgate.png) · [Parameters](../assets/screenshots/english-demo/settings-softgate.png) |
| Clipping repair (experimental) | Applied to the separately clipped original. Reconstruction is approximate. | [Result](../assets/screenshots/english-demo/cleanup-declip.png) · [Parameters](../assets/screenshots/english-demo/settings-declip.png) |
| LUFS / Peak normalization | Separate runs targeting −16 LUFS and −1 dBFS sample peak. The LUFS run reported −16.3 LUFS after peak limiting. | [LUFS](../assets/screenshots/english-demo/normalize-lufs.png) · [Peak](../assets/screenshots/english-demo/normalize-peak.png) |

<details>
<summary>Spectral Gate: real input and processed waveforms</summary>

![Spectral Gate: real input and processed waveforms](../assets/screenshots/english-demo/cleanup-spectral.png)

</details>
<details>
<summary>Experimental clipping repair on deliberately clipped audio</summary>

![Experimental clipping repair on deliberately clipped audio](../assets/screenshots/english-demo/cleanup-declip.png)

</details>

## Processing chain and preview

The example chain starts from the added-noise input: harmonic notch filtering
(60 Hz, 3 harmonics, 70 Hz low cut, 100%), DeepFilterNet3 (80%), then −16 LUFS
normalization. The first two stages remove different types of interference; the
last adjusts level subject to the sample-peak limiter. The screenshot's transcript
is a fresh Small-model run on this exact chain result. All three stages completed.

<details>
<summary>Editable three-stage chain</summary>

![Editable three-stage chain](../assets/screenshots/english-demo/processing-chain.png)

</details>

![Actual chain result and transcript](../assets/screenshots/english-demo/chain-transcript.png)

<details>
<summary>Real ten-second A/B preview with RMS level matching</summary>

![Real ten-second A/B preview with RMS level matching](../assets/screenshots/english-demo/filter-preview.png)

</details>

## FlexSED / CLAP: an unsuccessful detection example

The exact prompts were `Speech, Music, Dog barking`. At both **0.50** and **0.20**,
FlexSED returned **zero events** despite audible speech. Maximum frame scores were
Speech: 0.0837, Music: 0.1625, Dog barking: 0.0059.

At **0.05**, it returned **26 events**: 10 Speech, 16 Music.
The Music labels are suspect on this spoken-word clip and need listening review. Lowering the
threshold did not turn this into reliable speech segmentation. The low-threshold
image is a failure/sensitivity illustration, not a recommended setting. Silero VAD
is the dedicated speech detector. FlexSED scores are not calibrated probabilities.

<details>
<summary>FlexSED at 0.50: no detected events</summary>

![FlexSED at 0.50: no detected events](../assets/screenshots/english-demo/sound-events.png)

</details>
<details>
<summary>FlexSED at 0.20: still no detected events</summary>

![FlexSED at 0.20: still no detected events](../assets/screenshots/english-demo/sound-events-threshold-020.png)

</details>
<details>
<summary>FlexSED at 0.05: fragmented speech and suspect Music labels</summary>

![FlexSED at 0.05: fragmented speech and suspect Music labels](../assets/screenshots/english-demo/sound-events-threshold-005.png)

</details>

## Optional query translation and model catalog

The separate OPUS-MT module was also exercised: the glossary mapped `речь` to
`speech`, and the neural translator mapped `человек читает книгу вслух` to
`Man reads the book out loud`. The review dialog shows those actual outputs.
The review was cancelled after capture; this translated prompt was not used for
the detection results above. English descriptions work directly without translation.

<details>
<summary>Optional query translation: real glossary and neural outputs</summary>

![Optional query translation: real glossary and neural outputs](../assets/screenshots/english-demo/query-translation.png)

</details>
<details>
<summary>Model catalog: all six optional packs installed</summary>

![Model catalog: all six optional packs installed](../assets/screenshots/english-demo/model-catalog.png)

</details>

## Data and limits

[Machine-readable source, transcripts, timestamps, settings and image hashes](../assets/screenshots/english-demo/results.json).

The all-module run checked finite output, preserved sample/channel shape and
unchanged original audio for each standalone cleanup. It does not cover every
format, language, operating system, stereo behavior or noise condition. The
16 kHz source has no information above 8 kHz. Timings from this session are not
a performance benchmark. Installation status is separate from recognition quality.
