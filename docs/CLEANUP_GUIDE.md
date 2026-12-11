# Cleanup and transport

The controls described here are available in VoxLoom 0.5.0.

Open a recording, listen to the original (track A), choose a cleanup method and
click Clean. Processing creates track B. Compare A and B at similar loudness,
then export the preferred track. A selection limits processing and export to
that interval; clear the selection to export the whole track.

Play starts or resumes at the cursor. Pause keeps the current position. Stop
returns to the start of the selection, or the file when nothing is selected.
Space toggles play/pause. Whisper can run while you listen.

To transcribe all detected speech, first choose **Find speech on track**, then
enable **All found fragments (N)** above the transcription button. Click
**Transcribe N fragments**. The worker loads Whisper once and processes the marked
intervals chronologically on the active A/B track and channel, ignoring the time
selection. Progress and timestamped text appear after each fragment. Cancel keeps
completed output; a failed fragment is marked and subsequent fragments continue.
If no regions exist, run speech detection or add speech markers first.

Existing editor text is retained: a new batch appends a new run with track/channel
and time labels. TXT saves the editor contents. SRT contains recognized segments
from the latest run that produced output (including partial output after cancel),
using the original recording timestamps. A failure before the first fragment keeps
the previous text and subtitles. Turn the checkbox off for single-selection mode.

Hover over a cleanup method in the dropdown, or over the selected method, for
an explanation in the current interface language.

| Method | When to try it |
| --- | --- |
| Spectral Gate | Steady hiss or general background noise. Optionally capture a noise-only interval. Too much reduction can introduce watery artifacts. |
| RNNoise | Noisy conversations. Included in the application. Can suppress music and weak voices. |
| DeepFilterNet3 | Speech enhancement; requires its model pack. Compare quiet words against the original. |
| Hum · notch filter | Tonal hum and regularly spaced harmonics. Does not remove broadband hiss. No model required. |
| Speech leveler | Smooth quiet/loud passages after cleanup. Maximum boost limits noise amplification; Noise floor protects low-level pauses. Channels share gain. |
| Speech equalizer | Adjust body at 320 Hz, clarity at 3 kHz and treble at 8 kHz. Treble adjustment is skipped at sample rates of 16 kHz or lower. |
| Remove clicks | Repair short impulses by interpolation. Lower Click threshold detects more, including potentially useful consonants. |
| Soften sibilance · de-esser | Reduce sharp s/sh sounds. Increase sensitivity or treble reduction gently to avoid dull or lispy speech. |
| Soften pauses · expander | Attenuate quiet passages without hard silence. Raise the threshold to reduce more background, but watch for lost whispers/endings. |
| Repair clipping · experimental | Attempt to reconstruct flattened peaks. Cannot restore lost waveform details exactly; compare a short clipped passage first. |

These six effects use the existing bundled [FFmpeg audio filters](https://ffmpeg.org/ffmpeg-filters.html)
through [PyAV](https://pyav.org/docs/stable/api/filter.html). No model pack,
standalone FFmpeg installation or online service is needed. **Filter settings…**
opens the relevant parameters; hover over each label or value for starting points
and the effect of increasing/decreasing it. The main Strength control blends the
processed result with the input. **0% is an exact bypass**. The final limiter is a
linked sample-peak limiter, not a true-peak guarantee.

## Preview before applying

Select a representative passage and click **Preview · 10 s**. Without a selection,
preview starts at the cursor. Up to ten seconds are processed using the current
filter settings and selected channel. Switch **A · Before filter / B · After filter**
while playing; Pause keeps position and Stop returns to the preview start.

**Match preview levels** attenuates the louder variant to the same RMS. It does
not boost a silent variant, alter the recording or affect export. RMS matching is
an approximate listening aid, not perceptual/LUFS equality. Disable it to hear the
actual level change. Close the preview and click **Clean** to process your selected
interval (or whole track). A preview uses only its short context, so adaptive and
neural filters may differ slightly when run over the complete recording.

## Processing chains

To turn a recording into a transcript in the development version:

1. Open the recording. Choose a channel or drag over the passage you want. Leave
   the timeline unselected to use the whole file.
2. Open **Process → Processing chain…** or click **Chain (N)**. Leave **Start
   from** on **A · Original**. Pick **Gentle speech cleanup** and click **Add
   preset**, or choose a single filter and click **Add step**. You can also start
   with an empty list to recognize speech without filtering.
3. Under **After the filters**, choose **Mark speech and transcribe every
   fragment**. Choose Whisper and a spoken language (or **Auto-detect**), or
   choose Vosk and its model folder. If a recognizer is missing, open **Models…**,
   install it and reopen the chain. Your steps are kept for the open recording.
4. Click **Run chain**. Silero finds speech on the final audio. Each fragment
   appears in time order in the text panel with recording-relative timestamps.
   Listen to passages against A, review the text and export TXT or SRT.

![Processing chain with four enabled filters and Whisper set to transcribe each speech fragment](../assets/screenshots/processing-chain.png)

Choose **Finish with audio** for cleanup alone, or **Mark speech on the waveform**
to listen to detected passages without transcribing them. Use the stage checkboxes
to bypass a filter, the arrows to change order, and **Edit stage** to adjust its
parameters. **Add stage** in the Cleanup and Level tabs also appends a snapshot of
the current settings and any captured noise profile.

Opening the editor selects A as the starting point for repeatable comparisons.
Select **B · Result** when you want to apply additional steps to a previous
result. Each enabled filter receives the preceding filter's output. Edits outside
the selected channel and time range are retained on B. A selection updates speech
markers inside its bounds. A marker crossing an edge is trimmed, and its prior
label is kept with its original timestamps in the text panel.

Cancel stops the chain and keeps completed audio steps and any text already
recognized. **Undo processing** restores the audio from before the chain.
Open a new recording to start a fresh chain. For the mains-hum preset, edit the
fundamental to match the recording (the preset starts at 50 Hz).

## Hum settings

This is a bank of harmonic notch filters (Q = 30), applied forwards and backwards
for offline zero-phase filtering. It is not a speech-separation model.

- **Fundamental:** the hum frequency, 20–1000 Hz. Try 50 or 60 Hz for mains hum;
  these are examples, not automatic detections.
- **Harmonics:** 1–32, including the fundamental. With 60 Hz and 3 harmonics,
  the filter targets 60, 120 and 180 Hz. Frequencies at or above half the sample
  rate are skipped. Use only as many as needed to avoid affecting the voice.
- **Low cut:** optional low-frequency rumble reduction, 0–300 Hz. Set 0 to
  disable. Raising it too far makes voices thin.
- **Strength:** blends the filtered and original signal. At less than 100%,
  some hum remains by design.

## Stereo and multiple channels

Use **Channel → Left · L / Right · R** to view, monitor and process one stereo
channel. Other layouts offer numbered channels. The selected channel is also
used by speech detection, Whisper and FlexSED. A single channel is monitored as
mono; the stereo file itself is not converted. The selector is locked during jobs.

To clean channels in sequence, choose Left and Clean, leave **B · Result** active,
then choose Right and Clean. Only the selected channel and time interval change;
the previous edit on the other channel remains. Undo restores the last audio edit.
Selecting A again intentionally starts the next operation from the original.
Noise profiles retain all channels; the matching channel is used for cleanup.
Speech markers, selections and transcript drafts are kept per channel view during
the session, so you can return to the previous channel's text. Save wanted text
before opening another recording. Marker JSON identifies the active speech channel
(0 means all channels).

**All channels** processes the complete layout. Stereo playback retains left and
right; monitoring more than two channels currently averages them into both speakers.
Neural cleanup processes channels separately and can change the stereo image.
The speech leveler and pause expander link their gain decisions across selected
channels. EQ, de-click, de-esser and de-clip preserve the channel layout.
Normalization applies shared gain and linked limiting to the channels being
processed; processing just one channel can deliberately change the L/R balance.

In All channels mode, VAD merges speech intervals from every channel; Whisper uses
the strongest channel of each selected fragment. Choose Left and then Right to
transcribe both explicitly. This is not automatic speaker separation. FlexSED uses
its own Events channel selector only when the main selector is All channels.

**Export always retains all channels** of the active A/B track, even while one
channel is monitored. A time selection still limits the exported interval.

## Waveform height

**Auto scale** is on by default. Each channel of the original and
processed tracks is fitted to its own peak. Quiet results remain visible without
changing volume, samples or export. The scale shown as ×N is a display multiplier.
Silence remains a flat line. Peaks are calculated over the whole track so panning
and horizontal zoom do not make the vertical scale jump.

Turn Auto scale off to compare real amplitudes between tracks/channels. Shift +
wheel provides additional vertical zoom; toggling Auto scale resets that manual
zoom. Waveform size with Auto scale enabled is not a loudness measurement.

The separation between visual zoom and audio gain follows the behavior documented
in the [Audacity waveform guide](https://www.audacityteam.org/manual/waveform/).
Independent channel editing is also described in its
[stereo track guide](https://manual.audacityteam.org/man/splitting_and_joining_stereo_tracks.html).
