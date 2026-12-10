"""Compact effect settings and non-destructive, level-matched preview."""

import numpy as np
from PyQt6 import QtCore as C
from PyQt6 import QtWidgets as W

from .effects import catalog, validate_options
from .i18n import tr
from .playback import Playback


class EffectSettings(W.QDialog):
    def __init__(self, parent, method, options=None, strength=None):
        super().__init__(parent)
        effect = catalog()[method]
        values = validate_options(method, options)
        self.setWindowTitle(effect.name)
        layout = W.QVBoxLayout(self)
        note = W.QLabel(effect.help)
        note.setWordWrap(True)
        layout.addWidget(note)
        form = W.QFormLayout()
        layout.addLayout(form)
        self.controls = {}
        for p in effect.parameters:
            control = W.QDoubleSpinBox()
            control.setRange(p.minimum, p.maximum)
            control.setDecimals(1)
            control.setSuffix(p.unit)
            control.setValue(values[p.key])
            control.setToolTip(p.help)
            control.setAccessibleDescription(p.help)
            control.setToolTipDuration(20000)
            caption = W.QLabel(p.name)
            caption.setToolTip(p.help)
            form.addRow(caption, control)
            self.controls[p.key] = control
        self.strength = None
        if strength is not None:
            self.strength = W.QDoubleSpinBox()
            self.strength.setRange(0, 100)
            self.strength.setValue(strength * 100)
            self.strength.setSuffix(" %")
            self.strength.setToolTip(
                tr(
                    "Blends the processed sound with the input. 0% leaves audio unchanged; 100% applies the full effect."
                )
            )
            form.addRow(tr("Cleanup strength"), self.strength)
        buttons = W.QDialogButtonBox(
            W.QDialogButtonBox.StandardButton.Ok
            | W.QDialogButtonBox.StandardButton.Cancel
            | W.QDialogButtonBox.StandardButton.RestoreDefaults
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(
            W.QDialogButtonBox.StandardButton.RestoreDefaults
        ).clicked.connect(
            lambda: [
                self.controls[p.key].setValue(p.default) for p in effect.parameters
            ]
        )
        layout.addWidget(buttons)
        self.resize(
            min(480, self.screen().availableGeometry().width() - 32),
            self.sizeHint().height(),
        )

    def options(self):
        return {key: control.value() for key, control in self.controls.items()}


def matched_preview(original, processed):
    """Attenuate the louder RMS, never boost silence/noise or change the source."""
    rms = [
        float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))
        for x in (original, processed)
    ]
    if min(rms) < 1e-8:
        return original.copy(), processed.copy()
    target = min(rms)
    return tuple(
        (x * (target / value)).astype(np.float32)
        for x, value in zip((original, processed), rms)
    )


class PreviewDialog(W.QDialog):
    def __init__(self, parent, original, processed, rate):
        super().__init__(parent)
        if original.shape != processed.shape or not np.isfinite(processed).all():
            raise ValueError(tr("Invalid processing result."))
        self.setWindowTitle(tr("Filter preview · A/B"))
        self.original, self.processed, self.rate = original, processed, rate
        self.matched = matched_preview(original, processed)
        self.player = Playback()
        layout = W.QVBoxLayout(self)
        note = W.QLabel(
            tr(
                "Preview of the first {v0:.1f} seconds of the selected passage, or from the cursor. The track is unchanged. Close this window and use Clean to apply the filter.",
                v0=len(original) / rate,
            )
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        self.track = W.QComboBox()
        self.track.addItems([tr("A · Before filter"), tr("B · After filter")])
        self.track.setCurrentIndex(1)
        self.track.currentIndexChanged.connect(self.switch)
        layout.addWidget(self.track)
        self.match = W.QCheckBox(tr("Match preview levels"))
        self.match.setChecked(True)
        self.match.setToolTip(
            tr(
                "Attenuates the louder preview to match RMS. This is an approximate comparison, not LUFS normalization. Exported audio is unaffected."
            )
        )
        self.match.toggled.connect(self.switch)
        layout.addWidget(self.match)
        row = W.QHBoxLayout()
        for title, callback in [
            (tr("Play"), self.play),
            (tr("Pause"), self.player.pause),
            (tr("Stop"), self.stop),
        ]:
            button = W.QPushButton(title)
            button.clicked.connect(callback)
            row.addWidget(button)
        layout.addLayout(row)
        self.clock = W.QLabel()
        layout.addWidget(self.clock)
        self.error = W.QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        close = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        layout.addWidget(close)
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(
            lambda: self.clock.setText(
                tr(
                    "{position:.1f} / {duration:.1f} s",
                    position=self.player.position / rate,
                    duration=len(original) / rate,
                )
            )
        )
        self.timer.start(100)
        self.resize(
            min(500, self.screen().availableGeometry().width() - 32),
            self.sizeHint().height(),
        )

    def play(self):
        data = (
            self.matched if self.match.isChecked() else (self.original, self.processed)
        )
        position = (
            self.player.position if self.player.position < len(self.original) else 0
        )
        try:
            self.player.play(
                data[self.track.currentIndex()], self.rate, position, len(self.original)
            )
            self.error.clear()
        except Exception as exc:
            self.error.setText(str(exc))

    def switch(self):
        if self.player.playing:
            self.play()

    def stop(self):
        self.player.pause()
        self.player.position = 0

    def done(self, result):
        self.timer.stop()
        self.player.pause()
        super().done(result)
