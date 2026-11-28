"""Small, offline restoration filters backed by the bundled libavfilter."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from numbers import Real

import numpy as np

from .i18n import tr


@dataclass(frozen=True)
class Parameter:
    key: str
    name: str
    minimum: float
    maximum: float
    default: float
    help: str
    unit: str = ""


@dataclass(frozen=True)
class Effect:
    name: str
    help: str
    parameters: tuple[Parameter, ...]


def catalog() -> dict[str, Effect]:
    """Translate at call time so an open application can switch languages."""
    return {
        "leveler": Effect(
            tr("Speech leveler"),
            tr(
                "Smooths changes between quiet and loud passages. Can also raise background noise; clean the recording first. Channels share the gain."
            ),
            (
                Parameter(
                    "gain",
                    tr("Maximum boost"),
                    0,
                    18,
                    9,
                    tr(
                        "Limits amplification of quiet passages. Higher values make quiet speech and background noise louder. Start at 9 dB."
                    ),
                    " dB",
                ),
                Parameter(
                    "floor",
                    tr("Noise floor"),
                    -70,
                    -25,
                    -50,
                    tr(
                        "Passages below this peak level are not boosted. Raise toward −25 dB to protect louder background noise; lower toward −70 dB to include very quiet speech."
                    ),
                    " dBFS",
                ),
            ),
        ),
        "speech_eq": Effect(
            tr("Speech equalizer"),
            tr(
                "Adjusts voice tone: reduce boxiness around 320 Hz, add clarity around 3 kHz, or soften high-frequency hiss. Does not separate voices from noise."
            ),
            (
                Parameter(
                    "body",
                    tr("Body · 320 Hz"),
                    -9,
                    6,
                    -3,
                    tr(
                        "Negative values reduce a boomy or boxy sound. Positive values add warmth. Too much reduction makes voices thin."
                    ),
                    " dB",
                ),
                Parameter(
                    "clarity",
                    tr("Clarity · 3 kHz"),
                    -6,
                    6,
                    3,
                    tr(
                        "Positive values emphasize consonants; negative values soften harshness. Start at +3 dB. Boosting can also reveal noise."
                    ),
                    " dB",
                ),
                Parameter(
                    "treble",
                    tr("Treble · 8 kHz"),
                    -9,
                    3,
                    -3,
                    tr(
                        "Negative values soften hiss and brightness. Too much reduction dulls speech. This band is skipped when the sample rate is 16 kHz or lower."
                    ),
                    " dB",
                ),
            ),
        ),
        "declick": Effect(
            tr("Remove clicks"),
            tr(
                "Repairs short impulsive clicks by interpolation. Strong settings may change consonants and other wanted transients. Preview before applying."
            ),
            (
                Parameter(
                    "threshold",
                    tr("Click threshold"),
                    1,
                    10,
                    3,
                    tr(
                        "Lower values detect more clicks but can affect consonants. Higher values only repair stronger clicks. Start at 3."
                    ),
                ),
            ),
        ),
        "deesser": Effect(
            tr("Soften sibilance · de-esser"),
            tr(
                "Softens sharp s and sh sounds. Excessive reduction makes speech dull or lispy; compare the preview with the original."
            ),
            (
                Parameter(
                    "intensity",
                    tr("Sensitivity"),
                    0,
                    100,
                    30,
                    tr(
                        "Higher values trigger more de-essing. Start at 30%; lower it if normal consonants become dull."
                    ),
                    " %",
                ),
                Parameter(
                    "ducking",
                    tr("Treble reduction"),
                    0,
                    100,
                    40,
                    tr(
                        "Higher values reduce more treble when sibilance is detected. Start at 40%; excessive reduction can sound unnatural."
                    ),
                    " %",
                ),
            ),
        ),
        "softgate": Effect(
            tr("Soften pauses · expander"),
            tr(
                "Gently lowers quiet passages instead of cutting them to silence. Does not identify speech: an excessive threshold can suppress whispers and word endings."
            ),
            (
                Parameter(
                    "threshold",
                    tr("Pause threshold"),
                    -70,
                    -15,
                    -45,
                    tr(
                        "Audio below this level is attenuated. Raise toward −15 dB to reduce more background; lower toward −70 dB to preserve quiet words."
                    ),
                    " dBFS",
                ),
                Parameter(
                    "reduction",
                    tr("Maximum reduction"),
                    0,
                    30,
                    9,
                    tr(
                        "Maximum attenuation in quiet passages. Higher values make pauses quieter but can expose abrupt changes. Start at 9 dB."
                    ),
                    " dB",
                ),
            ),
        ),
        "declip": Effect(
            tr("Repair clipping · experimental"),
            tr(
                "Attempts to reconstruct flattened peaks. Lost waveform details cannot be recovered exactly. May introduce artifacts; use only on a clipped passage and preview it."
            ),
            (),
        ),
    }


def validate_options(method: str, options: dict | None) -> dict[str, float]:
    specification = catalog().get(method)
    if specification is None:
        raise ValueError(tr("Unknown method: {v0}", v0=method))
    options = {} if options is None else options
    if not isinstance(options, dict) or set(options) - {
        p.key for p in specification.parameters
    }:
        raise ValueError(tr("Invalid effect settings."))
    values = {}
    for p in specification.parameters:
        value = options.get(p.key, p.default)
        if (
            isinstance(value, bool)
            or not isinstance(value, Real)
            or not np.isfinite(value)
            or not p.minimum <= value <= p.maximum
        ):
            raise ValueError(tr("Invalid effect settings."))
        values[p.key] = float(value)
    return values


def filter_chain(method: str, rate: int, options: dict | None) -> list[tuple[str, str]]:
    v = validate_options(method, options)
    if method == "leveler":
        return [
            (
                "dynaudnorm",
                f"f=250:g=15:p=0.89:m={10 ** (v['gain'] / 20)}:r=0.1:n=1:t={10 ** (v['floor'] / 20)}",
            )
        ]
    if method == "speech_eq":
        chain = [
            ("equalizer", f"f=320:t=q:w=1.3:g={v['body']}"),
            ("equalizer", f"f=3000:t=q:w=1.1:g={v['clarity']}"),
        ]
        if rate > 16000:
            chain.append(("treble", f"f=8000:t=q:w=0.7:g={v['treble']}"))
        return chain
    if method == "declick":
        return [("adeclick", f"t={v['threshold']}")]
    if method == "deesser":
        return [("deesser", f"i={v['intensity'] / 100}:m={v['ducking'] / 100}:f=0.5")]
    if method == "softgate":
        return [
            (
                "agate",
                f"threshold={10 ** (v['threshold'] / 20)}:ratio=2:range={10 ** (-v['reduction'] / 20)}:attack=15:release=150:link=maximum",
            )
        ]
    return [("adeclip", "")]


def process(
    data: np.ndarray, rate: int, method: str, options: dict | None
) -> np.ndarray:
    """Flush delayed filters and preserve sample count and channel order exactly."""
    import av

    chain = filter_chain(method, rate, options)
    missing = [name for name, _ in chain if name not in av.filter.filters_available]
    if missing:
        raise RuntimeError(
            tr("This build is missing audio filters: {v0}", v0=", ".join(missing))
        )
    # Layout names only describe storage to libavfilter; no remapping or downmixing.
    layout = {
        1: "mono",
        2: "stereo",
        3: "2.1",
        4: "quad",
        5: "5.0",
        6: "5.1",
        7: "6.1",
        8: "7.1",
    }[data.shape[1]]
    graph = av.filter.Graph()
    graph.threads = 2
    source = graph.add_abuffer(
        sample_rate=rate, format="flt", layout=layout, time_base=Fraction(1, rate)
    )
    previous = source
    for name, args in chain:
        node = graph.add(name, args)
        previous.link_to(node)
        previous = node
    output_format = graph.add(
        "aformat", f"sample_fmts=flt:sample_rates={rate}:channel_layouts={layout}"
    )
    previous.link_to(output_format)
    sink = graph.add("abuffersink")
    output_format.link_to(sink)
    graph.configure()
    output = np.empty_like(data)
    written = 0

    def drain():
        nonlocal written
        while True:
            try:
                frame = sink.pull()
            except (av.error.BlockingIOError, av.error.EOFError):
                return
            samples = frame.to_ndarray().reshape(-1, data.shape[1])
            end = written + len(samples)
            if end > len(output) or samples.shape[1] != data.shape[1]:
                raise RuntimeError(tr("Invalid processing result."))
            output[written:end] = samples
            written = end

    for start in range(0, len(data), 8192):
        frame = av.AudioFrame.from_ndarray(
            np.ascontiguousarray(data[start : start + 8192]).reshape(1, -1),
            format="flt",
            layout=layout,
        )
        frame.sample_rate = rate
        frame.time_base = Fraction(1, rate)
        frame.pts = start
        source.push(frame)
        drain()
    source.push(None)
    drain()
    if written != len(data) or not np.isfinite(output).all():
        raise RuntimeError(
            tr("The model changed the track length; the result was rejected.")
        )
    return output
