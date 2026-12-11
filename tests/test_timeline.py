import numpy as np
import pytest
from PyQt6 import QtCore as C

from voxloom.timeline import Timeline


@pytest.fixture
def timeline(app):
    widget = Timeline()
    yield widget
    widget.close()
    widget.deleteLater()
    app.sendPostedEvents(None, C.QEvent.Type.DeferredDelete)
    app.processEvents()


def test_auto_height_scales_each_channel_and_result_without_changing_audio(timeline):
    original = np.array([[0.1, -0.01], [-0.2, 0.005]], np.float32)
    result = original * 0.001
    saved = [original.copy(), result.copy()]
    timeline.set_audio(original, result, 16000)
    for track in range(2):
        for channel in range(2):
            assert timeline.peaks[track][channel] * timeline.display_gain(
                track, channel
            ) == pytest.approx(1)
    gains = [timeline.display_gain(0, c) for c in range(2)]
    timeline.zoom(0.5)
    assert gains == [timeline.display_gain(0, c) for c in range(2)]
    timeline.set_auto_height(False)
    assert timeline.display_gain(1, 1) == 1
    for actual, expected in zip(timeline.data, saved, strict=True):
        np.testing.assert_array_equal(actual, expected)


def test_envelope_keeps_channel_impulses_and_updates_after_processing(timeline):
    source = np.zeros((1025, 2), np.float32)
    source[255, 0], source[256, 1], source[-1, 1] = 0.5, -0.25, 0.1
    timeline.set_audio(source, None, 16000)
    low, high = timeline.envelopes[0]
    assert low.shape == high.shape == (5, 2)
    assert high[0, 0] == 0.5 and low[1, 1] == -0.25
    assert high[-1, 1] == pytest.approx(0.1)
    assert timeline.visible_channels(0) == [0, 1]
    timeline.set_channel(2)
    assert timeline.visible_channels(0) == [1]
    timeline.set_audio(source, source * 0.01, 16000)
    assert timeline.display_gain(1, 1) == pytest.approx(400)
    timeline.set_audio(source, None, 16000)
    assert timeline.peaks[1] is None


def test_silence_and_tiny_signals_have_finite_display_gain(timeline):
    source = np.zeros((500, 2), np.float32)
    source[:, 1] = 1e-15
    timeline.set_audio(source, None, 16000)
    assert timeline.display_gain(0, 0) == timeline.display_gain(0, 1) == 1
