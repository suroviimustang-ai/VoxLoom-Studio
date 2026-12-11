"""User-ordered processing stages with independent parameter snapshots."""

from dataclasses import dataclass

import numpy as np
from PyQt6 import QtCore as C
from PyQt6 import QtWidgets as W

from .i18n import tr


def starter_chain(key):
    """Conservative starting points, never an automatic quality guarantee."""
    methods = {
        "gentle": [("spectral", 0.45), ("speech_eq", 0.5), ("leveler", 0.7)],
        "hum": [("dsp", 0.8), ("spectral", 0.4), ("leveler", 0.7)],
        "clicks": [("declick", 0.8), ("spectral", 0.35), ("leveler", 0.6)],
    }[key]
    return [
        Stage(
            dict(
                action="denoise",
                method=method,
                strength=strength,
                hum_frequency=50.0,
                hum_harmonics=6,
                low_cut=70.0,
            )
        )
        for method, strength in methods
    ]


@dataclass
class Stage:
    request: dict
    noise: np.ndarray | None = None
    enabled: bool = True

    def title(self) -> str:
        r = self.request
        if r["action"] == "normalize":
            return tr(
                "Normalize · {v0} {v1}",
                v0=r["target"],
                v1="LUFS" if r["mode"] == "lufs" else "dBFS",
            )
        from .effects import catalog

        name = {
            "spectral": "Spectral Gate",
            "rnnoise": "RNNoise",
            "deepfilter": "DeepFilterNet3",
            "dsp": tr("Hum · notch filter"),
            **{key: effect.name for key, effect in catalog().items()},
        }[r["method"]]
        text = tr("{v0} · {v1:.0f}%", v0=name, v1=r["strength"] * 100)
        if r["method"] == "dsp":
            text += tr(
                " · {v0} Hz / {v1} harmonics",
                v0=r["hum_frequency"],
                v1=r["hum_harmonics"],
            )
        if self.noise is not None:
            text += tr(" · noise profile")
        return text


class PipelineDialog(W.QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle(tr("Processing chain"))
        layout = W.QVBoxLayout(self)
        note = W.QLabel(
            tr(
                "Choose an input, add filters in the order you want, then choose what to produce."
            )
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        inputs = W.QHBoxLayout()
        self.input_track = W.QComboBox()
        for i in range(window.a_b.count()):
            self.input_track.addItem(window.a_b.itemText(i), window.a_b.itemData(i))
        self.input_track.model().item(1).setEnabled(window.result is not None)
        self.input_track.setToolTip(
            tr(
                "Start from A to compare repeat runs. Choose B to apply this chain to your previous result."
            )
        )
        input_label = W.QLabel(tr("Start from"))
        input_label.setBuddy(self.input_track)
        inputs.addWidget(input_label)
        inputs.addWidget(self.input_track)
        scope = W.QLabel(
            f"{window.channel.currentText()} · {window.selection_label.text()}"
        )
        scope.setWordWrap(True)
        inputs.addWidget(scope, 1)
        layout.addLayout(inputs)
        presets = W.QHBoxLayout()
        self.preset = W.QComboBox()
        self.preset.setAccessibleName(tr("Starter preset"))
        for title, key in [
            (tr("Gentle speech cleanup"), "gentle"),
            (tr("Mains hum · 50 Hz"), "hum"),
            (tr("Speech with clicks"), "clicks"),
        ]:
            self.preset.addItem(title, key)
        self.preset.setToolTip(
            tr(
                "Starting points only. Add a preset, review each stage and adjust it for your recording. The hum preset starts at 50 Hz."
            )
        )
        presets.addWidget(self.preset, 1)
        self.preset_button = W.QPushButton(tr("Add preset"))
        self.preset_button.clicked.connect(self.add_preset)
        presets.addWidget(self.preset_button)
        layout.addLayout(presets)
        filters = W.QHBoxLayout()
        self.filter = W.QComboBox()
        self.filter.setAccessibleName(tr("Step to add"))
        for control in (window.method, window.norm_mode):
            for i in range(control.count()):
                self.filter.addItem(control.itemText(i), control.itemData(i))
                tip = (
                    control.itemData(i, C.Qt.ItemDataRole.ToolTipRole)
                    or control.toolTip()
                )
                self.filter.setItemData(
                    self.filter.count() - 1, tip, C.Qt.ItemDataRole.ToolTipRole
                )
        self.filter.currentIndexChanged.connect(
            lambda i: self.filter.setToolTip(
                self.filter.itemData(i, C.Qt.ItemDataRole.ToolTipRole)
            )
        )
        self.filter.setCurrentIndex(window.method.currentIndex())
        self.filter.setToolTip(self.filter.currentData(C.Qt.ItemDataRole.ToolTipRole))
        filters.addWidget(self.filter, 1)
        self.add_button = W.QPushButton(tr("Add step"))
        self.add_button.clicked.connect(self.add_filter)
        filters.addWidget(self.add_button)
        layout.addLayout(filters)
        self.list = W.QListWidget()
        self.list.setAccessibleName(tr("Processing steps in order"))
        self.list.setMinimumHeight(100)
        self.list.itemChanged.connect(self.toggle)
        self.list.currentRowChanged.connect(self.refresh_buttons)
        self.list.itemDoubleClicked.connect(lambda *_: self.edit())
        layout.addWidget(self.list, 1)
        row = W.QHBoxLayout()
        self.buttons = []
        for name, callback in [
            (tr("Move up"), lambda: self.move(-1)),
            (tr("Move down"), lambda: self.move(1)),
            (tr("Edit stage"), self.edit),
            (tr("Remove"), self.remove),
        ]:
            button = W.QPushButton(name)
            button.clicked.connect(callback)
            row.addWidget(button)
            self.buttons.append(button)
        layout.addLayout(row)
        results = W.QHBoxLayout()
        output_label = W.QLabel(tr("After the filters"))
        results.addWidget(output_label)
        self.outcome = W.QComboBox()
        output_label.setBuddy(self.outcome)
        self.outcome.addItem(tr("Finish with audio"), "audio")
        self.outcome.addItem(tr("Mark speech on the waveform"), "speech")
        self.outcome.addItem(tr("Mark speech and transcribe every fragment"), "text")
        self.outcome.setCurrentIndex(self.outcome.findData(window.pipeline_outcome))
        results.addWidget(self.outcome, 1)
        layout.addLayout(results)
        self.asr_row = W.QWidget()
        choices = W.QHBoxLayout(self.asr_row)
        choices.setContentsMargins(0, 0, 0, 0)
        self.recognizer, self.model, self.language = [W.QComboBox() for _ in range(3)]
        for copy, source, title in (
            (self.recognizer, window.asr_backend, tr("Speech recognizer")),
            (self.model, window.asr_model, tr("Model")),
            (self.language, window.language, tr("Spoken language")),
        ):
            for i in range(source.count()):
                copy.addItem(source.itemText(i), source.itemData(i))
            copy.setCurrentIndex(source.currentIndex())
            copy.setAccessibleName(title)
            copy.setToolTip(source.toolTip())
            copy.currentIndexChanged.connect(source.setCurrentIndex)
            choices.addWidget(copy)
        self.vosk_folder = W.QPushButton(tr("Model folder…"))
        self.vosk_folder.clicked.connect(self.choose_vosk)
        choices.addWidget(self.vosk_folder)
        choices.addStretch()
        layout.addWidget(self.asr_row)
        self.hint = W.QLabel()
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        footer = W.QDialogButtonBox()
        self.models_button = footer.addButton(
            tr("Models…"), W.QDialogButtonBox.ButtonRole.ActionRole
        )
        self.models_button.clicked.connect(self.open_models)
        self.run_button = footer.addButton(
            tr("Run chain"), W.QDialogButtonBox.ButtonRole.AcceptRole
        )
        self.run_button.setObjectName("primary")
        footer.addButton(W.QDialogButtonBox.StandardButton.Close)
        footer.accepted.connect(self.run)
        footer.rejected.connect(self.reject)
        layout.addWidget(footer)
        self.outcome.currentIndexChanged.connect(self.refresh_buttons)
        self.recognizer.currentIndexChanged.connect(self.refresh_buttons)
        self.model.currentIndexChanged.connect(self.refresh_buttons)
        self.rebuild()
        self.resize(
            min(620, window.screen().availableGeometry().width() - 32),
            min(480, window.screen().availableGeometry().height() - 40),
        )

    def add_filter(self):
        key = self.filter.currentData()
        action = "normalize" if key in ("peak", "lufs") else "denoise"
        if self.window.add_pipeline_stage(action, key):
            self.rebuild(len(self.window.pipeline_stages) - 1)

    def open_models(self):
        from .model_manager import show_model_manager

        model, _ = self.window.chain_model_issue(self.outcome.currentData())
        if (
            model is None
            and self.outcome.currentData() == "text"
            and self.recognizer.currentData() == "whisper"
        ):
            model = f"whisper-{self.model.currentText()}"
        self.accept()
        show_model_manager(self.window, model)

    def choose_vosk(self):
        self.window.choose_vosk_model()
        self.refresh_buttons()

    def rebuild(self, selected=0):
        blocker = C.QSignalBlocker(self.list)
        self.list.clear()
        for number, stage in enumerate(self.window.pipeline_stages, 1):
            item = W.QListWidgetItem(f"{number}. {stage.title()}")
            item.setToolTip(stage.title())
            item.setFlags(item.flags() | C.Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                C.Qt.CheckState.Checked if stage.enabled else C.Qt.CheckState.Unchecked
            )
            self.list.addItem(item)
        self.list.setCurrentRow(min(selected, self.list.count() - 1))
        del blocker
        self.refresh_buttons()
        self.window.refresh()

    def add_preset(self):
        stages = starter_chain(self.preset.currentData())
        if len(self.window.pipeline_stages) + len(stages) > 32:
            W.QMessageBox.warning(
                self, tr("Processing chain"), tr("A chain can contain up to 32 stages.")
            )
            return
        start = len(self.window.pipeline_stages)
        self.window.pipeline_stages.extend(stages)
        self.rebuild(start)

    def refresh_buttons(self):
        index = self.list.currentRow()
        for button in self.buttons:
            button.setEnabled(index >= 0)
        self.buttons[0].setEnabled(index > 0)
        self.buttons[1].setEnabled(0 <= index < self.list.count() - 1)
        outcome = self.outcome.currentData()
        self.window.pipeline_outcome = outcome
        text = outcome == "text"
        whisper = self.recognizer.currentData() == "whisper"
        self.asr_row.setVisible(text)
        self.model.setVisible(whisper)
        self.language.setVisible(whisper)
        self.vosk_folder.setVisible(not whisper)
        self.vosk_folder.setToolTip(self.window.vosk_model_path)
        _, missing = self.window.chain_model_issue(outcome)
        self.models_button.setVisible(text or bool(missing))
        has_filters = any(s.enabled for s in self.window.pipeline_stages)
        if missing:
            hint = missing
        elif outcome != "audio":
            hint = tr(
                "Speech markers within the chosen range come from the final audio."
            )
        elif not has_filters:
            hint = tr("Add a preset or a step, or enable a step in the list.")
        else:
            hint = ""
        self.hint.setText(hint)
        self.hint.setVisible(bool(hint))
        self.run_button.setEnabled(
            self.window.source is not None
            and not missing
            and (outcome != "audio" or has_filters)
        )
        self.run_button.setDefault(True)

    def toggle(self, item):
        self.window.pipeline_stages[self.list.row(item)].enabled = (
            item.checkState() == C.Qt.CheckState.Checked
        )
        self.refresh_buttons()

    def move(self, offset):
        index = self.list.currentRow()
        target = index + offset
        stages = self.window.pipeline_stages
        if 0 <= index < len(stages) and 0 <= target < len(stages):
            stages[index], stages[target] = stages[target], stages[index]
            self.rebuild(target)

    def remove(self):
        index = self.list.currentRow()
        if index >= 0:
            del self.window.pipeline_stages[index]
            self.rebuild(index)

    def edit(self):
        index = self.list.currentRow()
        if index < 0:
            return
        stage = self.window.pipeline_stages[index]
        from .effect_ui import EffectSettings
        from .effects import catalog

        if stage.request.get("method") in catalog():
            r = stage.request
            editor = EffectSettings(
                self, r["method"], r.get("effect_options"), r["strength"]
            )
            if editor.exec() == W.QDialog.DialogCode.Accepted:
                r["effect_options"] = editor.options()
                r["strength"] = editor.strength.value() / 100
                self.rebuild(index)
            return
        editor = W.QDialog(self)
        editor.setWindowTitle(tr("Edit stage"))
        layout = W.QVBoxLayout(editor)
        form = W.QFormLayout()
        layout.addLayout(form)
        r = stage.request
        if r["action"] == "normalize":
            fields = [("target", tr("Target level"), self.window.target, r["target"])]
        else:
            fields = [
                (
                    "strength",
                    tr("Cleanup strength"),
                    self.window.strength,
                    r["strength"] * 100,
                )
            ]
            if r["method"] == "dsp":
                fields += [
                    (
                        "hum_frequency",
                        tr("Fundamental"),
                        self.window.hum_frequency,
                        r["hum_frequency"],
                    ),
                    (
                        "hum_harmonics",
                        tr("Harmonics"),
                        self.window.hum_harmonics,
                        r["hum_harmonics"],
                    ),
                    ("low_cut", tr("Low cut"), self.window.low_cut, r["low_cut"]),
                ]
        controls = {}
        for key, title, source, value in fields:
            control = W.QDoubleSpinBox()
            control.setRange(source.minimum(), source.maximum())
            control.setDecimals(0 if key in ("strength", "hum_harmonics") else 1)
            control.setValue(value)
            control.setToolTip(source.toolTip())
            if key == "target":
                control.setSuffix(" LUFS" if r["mode"] == "lufs" else " dBFS")
                from .parameter_help import target_help

                control.setToolTip(target_help(r["mode"]))
            elif key == "strength":
                control.setSuffix(" %")
            elif key in ("hum_frequency", "low_cut"):
                control.setSuffix(tr(" Hz"))
            caption = W.QLabel(title)
            caption.setToolTip(control.toolTip())
            form.addRow(caption, control)
            controls[key] = control
        buttons = W.QDialogButtonBox(
            W.QDialogButtonBox.StandardButton.Ok
            | W.QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(editor.accept)
        buttons.rejected.connect(editor.reject)
        layout.addWidget(buttons)
        if editor.exec() == W.QDialog.DialogCode.Accepted:
            for key, control in controls.items():
                value = control.value()
                r[key] = (
                    value / 100
                    if key == "strength"
                    else int(value)
                    if key == "hum_harmonics"
                    else value
                )
            self.rebuild(index)

    def run(self):
        self.accept()
        self.window.run_pipeline(
            self.outcome.currentData(), self.input_track.currentData()
        )
