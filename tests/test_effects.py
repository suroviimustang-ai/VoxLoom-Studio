import numpy as np
import pytest

from voxloom.effects import catalog, process, validate_options
from voxloom.processing import denoise


@pytest.mark.parametrize("method", list(catalog()))
@pytest.mark.parametrize("channels", [1, 2, 8])
def test_filters_flush_keep_length_and_silence(method, channels):
    data = np.zeros((16003, channels), np.float32)
    result = process(data, 16000, method, None)
    assert result.shape == data.shape
    assert np.isfinite(result).all()
    np.testing.assert_array_equal(result, data)


@pytest.mark.parametrize("method", list(catalog()))
def test_very_short_effects_are_finite_and_aligned(method):
    data = np.full((13, 1), 0.05, np.float32)
    result = process(data, 48000, method, None)
    assert result.shape == data.shape
    assert np.isfinite(result).all()


@pytest.mark.parametrize(
    "method", ["spectral", "dsp", "rnnoise", "deepfilter", *catalog()]
)
def test_zero_strength_is_bit_exact_without_loading_models(method):
    data = np.array([[0.99, -0.95], [-0.999, 0.2]], np.float32)
    np.testing.assert_array_equal(denoise(data, 16000, method, 0), data)


def test_eq_changes_expected_band_without_mixing_channels():
    time = np.arange(48000) / 48000
    data = np.column_stack(
        [0.1 * np.sin(2 * np.pi * 320 * time), np.zeros(len(time))]
    ).astype(np.float32)
    output = process(data, 48000, "speech_eq", {"body": -6, "clarity": 0, "treble": 0})
    ratio = np.sqrt(np.mean(output[5000:, 0] ** 2) / np.mean(data[5000:, 0] ** 2))
    assert 0.49 < ratio < 0.52
    np.testing.assert_array_equal(output[:, 1], data[:, 1])


def test_click_repair_reduces_isolated_impulse():
    data = np.zeros((16000, 1), np.float32)
    data[8000, 0] = 0.7
    output = process(data, 16000, "declick", None)
    assert np.max(np.abs(output)) < 0.1


def test_pause_expander_reduces_quiet_signal():
    time = np.arange(16000) / 16000
    data = (0.0005 * np.sin(2 * np.pi * 300 * time)).astype(np.float32)[:, None]
    output = process(data, 16000, "softgate", None)
    ratio = np.sqrt(np.mean(output[8000:] ** 2) / np.mean(data[8000:] ** 2))
    assert 0.3 < ratio < 0.5


@pytest.mark.parametrize(
    "options",
    [
        {"gain": float("nan")},
        {"gain": 19},
        {"gain": True},
        {"gain": "5"},
        {"unknown": 2},
        [],
    ],
)
def test_bad_effect_parameters_rejected(options):
    with pytest.raises(ValueError):
        validate_options("leveler", options)


def test_preview_level_matching_is_attenuation_only():
    from voxloom.effect_ui import matched_preview

    original = np.array([[0.1, -0.1], [0.2, -0.2]], np.float32)
    processed = original * 3
    a, b = matched_preview(original, processed)
    np.testing.assert_array_equal(a, original)
    np.testing.assert_allclose(a, b, atol=1e-7)
    np.testing.assert_array_equal(processed, original * 3)
    a, b = matched_preview(np.zeros_like(original), processed)
    np.testing.assert_array_equal(b, processed)
