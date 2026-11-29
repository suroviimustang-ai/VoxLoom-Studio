"""Plain-language parameter help, shared by controls and their captions."""

from PyQt6 import QtWidgets as W

from .i18n import Message, tr
from .ui_language import bind


def parameter_tip(window: W.QWidget, control: W.QWidget, text: Message) -> None:
    """Bind localized help to a control and its form label, where present."""
    widgets = [control]
    for form in window.findChildren(W.QFormLayout):
        caption = form.labelForField(control)
        if caption is not None:
            widgets.append(caption)
    for widget in widgets:
        bind(widget, "setToolTip", text)
        bind(widget, "setAccessibleDescription", text)
        widget.setToolTipDuration(20000)


def target_help(mode: str) -> Message:
    return (
        tr(
            "Target sample peak in dBFS. Start at −1 dBFS.\nCloser to 0 (for example −1 instead of −6) is louder; more negative is quieter.\nAll selected channels share one gain. Gain increases are limited to +24 dB."
        )
        if mode == "peak"
        else tr(
            "Target overall loudness in LUFS. Start at −16 LUFS.\nCloser to 0 (for example −16 instead of −23) is louder; more negative is quieter.\nRequires at least 0.4 seconds. Gain limits and peak limiting may prevent reaching the target."
        )
    )


def update_target_help(window) -> None:
    parameter_tip(window, window.target, target_help(window.norm_mode.currentData()))


def install_parameter_help(window) -> None:
    for control, text in [
        (
            window.strength,
            tr(
                "More cleanup reduces more noise but can damage quiet words.\nMove left for a gentler result; move right for stronger suppression.\nIf speech sounds watery or loses consonants, reduce the value."
            ),
        ),
        (
            window.hum_frequency,
            tr(
                "Sets the fundamental frequency of tonal hum, not the cleanup strength.\nHigher values move the notches to higher frequencies; lower values move them down.\nTry 50 or 60 Hz for mains hum. Tune to the noise you actually hear."
            ),
        ),
        (
            window.hum_harmonics,
            tr(
                "Number of notches, including the fundamental.\nMore removes additional overtones but can affect the voice; fewer preserves more sound.\nExample: 3 at 60 Hz targets 60, 120 and 180 Hz. Start low and add only as needed.\nFrequencies at or above half the sample rate are skipped."
            ),
        ),
        (
            window.low_cut,
            tr(
                "Cuts low-frequency rumble. Start around 70 Hz.\nHigher removes more bass but can make voices thin; lower keeps more bass and rumble.\nSet 0 Hz to disable the low cut."
            ),
        ),
        (
            window.use_noise,
            tr(
                "On: Spectral Gate learns the background from your captured noise profile.\nOff: it estimates changing noise automatically.\nUse a profile only when the selected sample contains noise without speech."
            ),
        ),
        (
            window.noise_button,
            tr(
                "Select at least 0.1 seconds containing only the background, then capture it.\nAvoid breaths, words and clicks that you want to keep.\nThe profile is used only by Spectral Gate; a matching channel is selected automatically."
            ),
        ),
        (
            window.threshold,
            tr(
                "Speech detector threshold. Start at 0.50.\nLower finds more quiet speech, but may mark noise as speech.\nHigher rejects more noise, but may miss whispers. Audio is not changed."
            ),
        ),
        (
            window.silence,
            tr(
                "Pause length used to separate speech fragments. Start at 350 ms.\nHigher joins speech across longer pauses, making fewer, longer fragments.\nLower splits speech more often. This does not remove silence from the audio."
            ),
        ),
        (
            window.asr_model,
            tr(
                "base uses the fewest resources; small is the default starting point.\nlarge-v3-turbo needs more memory; recognition quality depends on the recording.\nThe selected model pack must be installed. Compare difficult words by listening."
            ),
        ),
        (
            window.language,
            tr(
                "Language spoken in the recording, separate from the interface language.\nChoose English for English recordings, or Auto-detect for any language supported by the selected Whisper model.\nLanguage detection can be less reliable on short or noisy fragments."
            ),
        ),
        (
            window.event_queries,
            tr(
                "Describe sounds in English, separated by commas.\nExample: speech, whispering, door. Russian queries are also supported with the offline RU → EN pack.\nMore queries search for more categories; they do not strengthen noise reduction."
            ),
        ),
        (
            window.event_threshold,
            tr(
                "FlexSED score threshold. Start at 0.50; it is not a probability of correctness.\nLower adds more possible events and false detections.\nHigher keeps fewer events and may miss quiet sounds. Listen to verify the markers."
            ),
        ),
        (
            window.event_channel,
            tr(
                "Select a channel for FlexSED, or analyze each channel separately.\nThe main Left/Right selector overrides this setting when a single channel is chosen.\nSearching for events adds markers; it does not clean the audio."
            ),
        ),
        (
            window.norm_mode,
            tr(
                "LUFS adjusts overall loudness; Peak sets the highest sample level.\nStart with LUFS for listening, or Peak to control the maximum amplitude.\nNormalization changes volume, not noise or waveform display scaling."
            ),
        ),
    ]:
        parameter_tip(window, control, text)
    for caption, control in (
        (window.strength_label, window.strength),
        (window.event_threshold_label, window.event_threshold),
    ):
        text = control._language_bindings[("setToolTip", None)][0]
        parameter_tip(window, caption, text)
    update_target_help(window)
