# Architecture

The Qt window owns an immutable original audio array and a separate processed
array. Audio contracts are float32, samples × channels, 1–8 channels. Selected
intervals use the original timeline; processing must preserve shape and duration.

Every decoding, restoration, detection, ASR and export operation runs in a
disposable QProcess. The parent exchanges JSON metadata and NumPy arrays through
a private temporary directory. Loading arrays disables pickle. Process failures,
invalid responses and cancellation settle the job and restore the controls.

Silero VAD finds speech intervals. FlexSED is an optional description-driven
event detector with its own trained decoder, Dasheng encoder and CLAP text
encoder. English queries describe sound categories independently of the recording's
spoken language. Start with
`Speech, Conversation, Whispering`; labels and scores require listening checks.
FlexSED does not clean audio or transcribe words. It processes channels separately
at 16 kHz in blocks up to ten seconds, with final padding only to a 40 ms frame.

RNNoise and DeepFilterNet3 operate at their internal sample rates and return a
duration-matched copy. Spectral Gate is DSP and has no learned weights. Whisper
base/small/large-v3-turbo use CPU INT8 with local files only. No key is required.

Audio and text exports use temporary files and replacement. Runtime diagnostics
are local and bounded. The original file is protected in the UI. Playback can
mix multichannel files for monitoring; VAD uses channels separately and Whisper
selects the highest-energy channel when All channels is selected. An explicit
channel choice sends an N×1 view to cleanup, normalization, VAD and ASR. Cleanup
results are validated and merged back into that channel of a full-layout copy;
crossfades touch only the edited interval/channel. Export always uses the full
active layout. FlexSED retains original channel numbers in its full-layout input.

Waveform envelopes cache per-channel minima/maxima in 256-sample blocks and peak
values per A/B channel. Automatic vertical scaling uses these cached peaks and
never mutates the audio. Rendering and channel switches reuse envelopes; horizontal
zoom does not recalculate the vertical reference. Speech view state is cached by
channel within the current recording. Streaming capture and speaker identity are
outside the current version.

## Restoration and query translation (0.5.0)

`effects.py` defines a bounded parameter catalog and libavfilter graphs executed in
disposable workers. Packed float frames avoid planar eight-channel conversion
issues; filter flushing must preserve the exact sample count and channel order.
The UI keeps independent parameter snapshots in each chain stage. Preview uses a
short copy and never commits a result; level matching only attenuates playback.

Russian event descriptions are translated in a separate worker before loading
FlexSED. The adapter uses a reviewed sound glossary and local OPUS-MT weights,
then releases translation-model memory. Users review/edit the English prompts
before detection. Original labels and actual model prompts are exported together.
English queries bypass translation. No audio or text is sent to a remote service.
