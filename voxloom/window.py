from __future__ import annotations

import json
import os
import re
from pathlib import Path

import numpy as np
from PyQt6 import QtCore as C
from PyQt6 import QtGui as G
from PyQt6 import QtWidgets as W

from . import __version__
from .audio import bounds
from .diagnostics import LOG
from .files import write_text_atomic
from .i18n import language, tr
from .jobs import PLAYBACK_ACTIONS, Job
from .parameter_help import install_parameter_help, update_target_help
from .playback import Playback
from .processing import WHISPER_MODELS, resource_root
from .speech import Region
from .timeline import Timeline
from .ui_language import add_item, add_tab, apply_language, bind, retranslate

STYLE = """
QWidget { background: #161c25; color: #dbe5f3; font-family: 'Segoe UI'; font-size: 10pt; }
QMainWindow { background: #10151d; }
QMenuBar { background: #161c25; padding: 2px; }
QMenuBar::item { padding: 4px 6px; background: transparent; }
QMenuBar::item:selected, QMenu::item:selected { background: #31425a; }
QMenu { background: #202b3b; border: 1px solid #37475f; padding: 4px; }
QMenu::item { padding: 6px 24px; }
QMenu::item:disabled { color: #637087; }
QMenu::separator { height: 1px; background: #37475f; margin: 4px; }
QLabel#brand { font-size: 22pt; font-weight: 700; color: #f1f6ff; }
QLabel#muted { color: #91a1b9; }
QLabel#section { color: #5bdac6; font-size: 10pt; font-weight: 600; padding: 8px 0; }
QLabel#clock { font-family: Consolas; font-size: 21pt; color: #f4c163; padding: 6px 16px; background: #10151d; border-radius: 5px; }
QPushButton { background: #253143; border: 1px solid #37475f; border-radius: 5px; padding: 8px 12px; }
QPushButton:hover { background: #31425a; border-color: #758aa6; }
QPushButton:pressed { background: #405471; }
QPushButton:disabled { color: #637087; background: #1b2330; border-color: #283346; }
QPushButton#primary { background: #267e73; border-color: #42baa7; color: #f3fffc; font-weight: 600; }
QPushButton#primary:hover { background: #2f998c; }
QPushButton#primary:disabled { background: #233c3c; color: #658580; border-color: #36524f; }
QPushButton#danger { color: #ff9eaa; }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { background: #101722; border: 1px solid #354358; border-radius: 4px; padding: 6px; min-height: 20px; }
QComboBox QAbstractItemView { background: #202c3d; selection-background-color: #317e75; }
QTextEdit, QTableWidget { background: #101720; border: 1px solid #2c394b; selection-background-color: #335a60; }
QHeaderView::section { background: #202b3b; border: none; padding: 8px; color: #9fb1ca; }
QTableWidget::item { padding: 4px; }
QTabWidget::pane { border: none; }
QTabBar::tab { background: #1a2432; color: #95a6bf; padding: 9px 12px; border-bottom: 2px solid #243043; }
QTabBar::tab:selected { color: #7ae1cd; border-bottom: 2px solid #5bdac6; }
QGroupBox { border: 1px solid #2c394b; border-radius: 6px; margin-top: 12px; padding: 12px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; color: #a8bbd5; }
QSplitter::handle { background: #293447; width: 3px; height: 3px; }
QProgressBar { background: #101722; border: none; border-radius: 3px; height: 5px; }
QProgressBar::chunk { background: #5bdac6; }
QScrollBar:vertical { background: #101722; width: 10px; }
QScrollBar::handle:vertical { background: #41536c; min-height: 30px; border-radius: 4px; }
QScrollBar:horizontal { background: #101722; height: 10px; }
QScrollBar::handle:horizontal { background: #41536c; min-width: 30px; border-radius: 4px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: #101722; }
QStatusBar { color: #92a5be; background: #10151d; }
QToolTip { background: #26364b; color: #e2edff; border: 1px solid #526a87; }
"""

COMPACT_STYLE = """
QLabel#brand { font-size: 17pt; }
QLabel#section { padding: 3px 0; }
QLabel#clock { font-size: 16pt; padding: 3px 8px; }
QPushButton { padding: 4px 8px; }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit { padding: 3px; min-height: 18px; }
QTabBar::tab { padding: 5px 4px; }
QHeaderView::section { padding: 4px; }
QTableWidget::item { padding: 2px; }
"""


class ElidedLabel(W.QLabel):
    """Keep long filenames, selections and status messages inside their row."""

    def __init__(self, text, name="muted"):
        super().__init__()
        self.setObjectName(name)
        self.setMinimumWidth(0)
        self.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Preferred)
        bind(self, "setText", text)

    def setText(self, text):
        super().setText(text)
        self.setToolTip(text)

    def paintEvent(self, event):
        painter = G.QPainter(self)
        painter.setPen(self.palette().color(G.QPalette.ColorRole.WindowText))
        text = self.fontMetrics().elidedText(
            self.text(), C.Qt.TextElideMode.ElideRight, self.contentsRect().width()
        )
        painter.drawText(self.contentsRect(), self.alignment(), text)


def label(text, name=None):
    widget = W.QLabel()
    bind(widget, "setText", text)
    if name:
        widget.setObjectName(name)
    return widget


class MainWindow(W.QMainWindow):
    def __init__(self, settings=None):
        super().__init__()
        fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for filename in ["segoeui.ttf", "seguisb.ttf", "consola.ttf", "seguisym.ttf"]:
            if (fonts / filename).is_file():
                G.QFontDatabase.addApplicationFont(str(fonts / filename))
        bind(self, "setWindowTitle", "VoxLoom Studio · MatSoftAI")
        # Density and panel arrangement follow logical pixels, including high DPI.
        self.setMinimumSize(320, 240)
        self.setStyleSheet(STYLE)
        self.setAcceptDrops(True)
        self.source = self.result = self.previous = self.noise = None
        self.rate, self.path = 48000, None
        self.regions = []
        self.events = []
        self.event_analysis = {}
        self.selection = None
        self.job = None
        self.region_index = -1
        self._transcript_region: Region | None = None
        self.transcript_segments = []
        self._channel = 0
        self._channel_sessions = {}
        self.pipeline_stages = []
        self.pipeline_outcome = "audio"
        self.effect_options = {}
        self._pipeline_run = None
        self.player = Playback()
        self.settings = settings if settings is not None else C.QSettings()
        self._density_mode = None
        self._narrow_results = None
        self._build()
        from .menus import WorkspaceMenus

        self.menus = WorkspaceMenus(self)
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(40)
        self.transport_shortcuts = []
        for sequence, action in [
            ("Space", self.toggle_play),
            ("Escape", self.stop),
        ]:
            shortcut = G.QShortcut(G.QKeySequence(sequence), self)
            shortcut.activated.connect(action)
            self.transport_shortcuts.append(shortcut)
        W.QApplication.instance().focusChanged.connect(self.update_transport_shortcuts)
        self.update_transport_shortcuts()
        self.refresh()

    def update_transport_shortcuts(self, *args):
        editing = isinstance(
            self.focusWidget(), (W.QLineEdit, W.QTextEdit, W.QPlainTextEdit)
        )
        for shortcut in self.transport_shortcuts:
            shortcut.setEnabled(not editing)

    def button(self, text, callback, primary=False):
        button = W.QPushButton()
        bind(button, "setText", text)
        button.clicked.connect(callback)
        if primary:
            button.setObjectName("primary")
        return button

    def _build(self):
        root = W.QWidget()
        self.setCentralWidget(root)
        layout = self.root_layout = W.QVBoxLayout(root)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(12)
        header = self.header_layout = W.QHBoxLayout()
        mark = W.QLabel()
        mark.setPixmap(
            G.QPixmap(str(resource_root() / "assets/voxloom.png")).scaled(
                38,
                38,
                C.Qt.AspectRatioMode.KeepAspectRatio,
                C.Qt.TransformationMode.SmoothTransformation,
            )
        )
        header.addWidget(mark)
        header.addWidget(label("VoxLoom", "brand"))
        self.tagline = label("STUDIO  /  SPEECH RESTORATION", "muted")
        header.addWidget(self.tagline)
        header.addStretch()
        self.ui_language = W.QComboBox()
        self.ui_language.addItem("English", "en")
        self.ui_language.addItem("Русский", "ru")
        self.ui_language.setCurrentIndex(self.ui_language.findData(language()))
        bind(
            self.ui_language,
            "setToolTip",
            tr("Interface language (separate from transcription language)"),
        )
        self.ui_language.currentIndexChanged.connect(self.change_language)
        header.addWidget(self.ui_language)
        self.open_button = self.button(tr("Open audio"), self.open_file)
        self.models_button = self.button(tr("Models"), self.models)
        self.export_button = self.button(tr("Export audio"), self.export_audio, True)
        for widget in [self.open_button, self.models_button, self.export_button]:
            header.addWidget(widget)
        layout.addLayout(header)
        transport = self.transport_layout = W.QHBoxLayout()
        self.play_button = self.button(tr("Play"), self.play)
        self.pause_button = self.button(tr("Pause"), self.pause)
        self.play_button.setIcon(
            self.style().standardIcon(W.QStyle.StandardPixmap.SP_MediaPlay)
        )
        self.pause_button.setIcon(
            self.style().standardIcon(W.QStyle.StandardPixmap.SP_MediaPause)
        )
        self.stop_button = self.button(tr("Stop"), self.stop)
        self.stop_button.setIcon(
            self.style().standardIcon(W.QStyle.StandardPixmap.SP_MediaStop)
        )
        bind(
            self.play_button,
            "setToolTip",
            tr("Play from the cursor. Space toggles play/pause."),
        )
        bind(
            self.pause_button, "setToolTip", tr("Pause and keep the current position.")
        )
        bind(self.stop_button, "setToolTip", tr("Stop — Esc"))
        self.clock = label("00:00.000", "clock")
        self.a_b = W.QComboBox()
        self.a_b.setSizeAdjustPolicy(W.QComboBox.SizeAdjustPolicy.AdjustToContents)
        add_item(self.a_b, tr("A  ·  Original"), "original")
        add_item(self.a_b, tr("B  ·  Result"), "result")
        bind(
            self.a_b,
            "setToolTip",
            tr("Track used for playback, speech detection and subsequent processing"),
        )
        self.a_b.currentIndexChanged.connect(self.switch_track)
        self.selection_label = ElidedLabel(tr("Whole file"))
        for widget in [
            self.play_button,
            self.pause_button,
            self.stop_button,
            self.clock,
            self.a_b,
            self.selection_label,
        ]:
            transport.addWidget(widget, 1 if widget is self.selection_label else 0)
        self.zoom_out = self.button("−", lambda: self.timeline.zoom(1.5))
        self.zoom_in = self.button("+", lambda: self.timeline.zoom(1 / 1.5))
        self.fit_button = self.button(tr("Whole file"), lambda: self.timeline.fit())
        bind(self.zoom_out, "setToolTip", tr("Zoom out"))
        bind(self.zoom_in, "setToolTip", tr("Zoom in"))
        bind(self.fit_button, "setToolTip", tr("Fit the entire recording"))
        for button in (self.zoom_out, self.zoom_in, self.fit_button):
            transport.addWidget(button)
        layout.addLayout(transport)
        self.file_label = ElidedLabel(
            tr("Local processing • recordings are not sent to the cloud")
        )
        layout.addWidget(self.file_label)
        channel_row = W.QHBoxLayout()
        channel_row.addWidget(label(tr("Channel")))
        self.channel = W.QComboBox()
        add_item(self.channel, tr("All channels"), 0)
        self.channel.setMinimumContentsLength(12)
        self.channel.setSizeAdjustPolicy(
            W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        bind(
            self.channel,
            "setToolTip",
            tr(
                "Choose the channel to view, hear, clean and transcribe. Other channels remain unchanged. Export always keeps all channels."
            ),
        )
        self.channel.currentIndexChanged.connect(self.switch_channel)
        channel_row.addWidget(self.channel)
        self.auto_height = W.QCheckBox()
        bind(self.auto_height, "setText", tr("Auto scale"))
        bind(
            self.auto_height,
            "setToolTip",
            tr(
                "Fits each waveform to its own peak without changing audio volume. Turn off to compare actual amplitudes. Shift + wheel adjusts vertical zoom."
            ),
        )
        self.auto_height.setChecked(True)
        self.auto_height.toggled.connect(
            lambda checked: self.timeline.set_auto_height(checked)
        )
        channel_row.addWidget(self.auto_height)
        self.pipeline_button = self.button(tr("Chain (0)"), self.show_pipeline)
        bind(
            self.pipeline_button,
            "setToolTip",
            tr(
                "Build a chain of filters, then optionally mark speech and transcribe every fragment."
            ),
        )
        channel_row.addWidget(self.pipeline_button)
        channel_row.addStretch()
        layout.addLayout(channel_row)
        bind(
            self.export_button,
            "setToolTip",
            tr(
                "Export the active A/B track with all channels, or the selected time interval. Channel monitoring and waveform height do not change the exported audio."
            ),
        )
        body = self.body = W.QSplitter(C.Qt.Orientation.Horizontal)
        body.setChildrenCollapsible(False)
        layout.addWidget(body, 1)
        self.controls = W.QWidget()
        self.controls.setMinimumWidth(246)
        self.controls.setMaximumWidth(350)
        left = self.controls_layout = W.QVBoxLayout(self.controls)
        left.setContentsMargins(0, 0, 12, 0)
        tabs = self.tool_tabs = W.QTabWidget()
        tabs.setUsesScrollButtons(False)
        left.addWidget(tabs)
        clean = W.QWidget()
        clean_layout = W.QVBoxLayout(clean)
        add_tab(tabs, clean, tr("Cleanup"))
        clean_layout.addWidget(label(tr("01  NOISE REDUCTION"), "section"))
        self.method = W.QComboBox()
        for name, key in [
            (tr("Spectral Gate · adaptive"), "spectral"),
            (tr("RNNoise · neural"), "rnnoise"),
            (tr("DeepFilterNet3 · neural"), "deepfilter"),
            (tr("Hum · notch filter"), "dsp"),
        ]:
            add_item(self.method, name, key)
        clean_layout.addWidget(self.method)
        self.method_help = [
            tr(
                "Reduces steady hiss and background noise. Start here for general cleanup. A noise-only selection can improve the result; excessive strength may sound watery."
            ),
            tr(
                "Reduces background noise around speech using RNNoise. Useful for conversations; may also suppress music and quiet voices."
            ),
            tr(
                "Improves speech using DeepFilterNet3. Requires its model pack. Compare with the original: very quiet words may be suppressed."
            ),
            tr(
                "Removes tonal hum with narrow notch filters at the fundamental and its multiples. Set the hum frequency, for example 50 or 60 Hz. Does not remove broad hiss. Low cut is optional."
            ),
        ]
        from .effects import catalog

        for key, effect in catalog().items():
            add_item(self.method, effect.name, key)
            self.method_help.append(effect.help)
        for index, tip in enumerate(self.method_help):
            bind(self.method, "setItemData", index, tip, C.Qt.ItemDataRole.ToolTipRole)
        self.hum_controls = W.QWidget()
        hum_form = W.QFormLayout(self.hum_controls)
        hum_form.setContentsMargins(0, 0, 0, 0)
        self.hum_frequency = W.QDoubleSpinBox()
        self.hum_frequency.setRange(20, 1000)
        self.hum_frequency.setDecimals(1)
        self.hum_frequency.setValue(50)
        bind(self.hum_frequency, "setSuffix", tr(" Hz"))
        self.hum_harmonics = W.QSpinBox()
        self.hum_harmonics.setRange(1, 32)
        self.hum_harmonics.setValue(6)
        self.low_cut = W.QDoubleSpinBox()
        self.low_cut.setRange(0, 300)
        self.low_cut.setValue(70)
        bind(self.low_cut, "setSuffix", tr(" Hz"))
        for title, control, tip in [
            (
                tr("Fundamental"),
                self.hum_frequency,
                tr(
                    "Frequency of the hum in Hz. For mains hum try 50 or 60 Hz; other tonal noises may need a different value."
                ),
            ),
            (
                tr("Harmonics"),
                self.hum_harmonics,
                tr(
                    "Includes the fundamental: 3 at 60 Hz removes 60, 120 and 180 Hz. Frequencies at or above half the sample rate are skipped. More notches can affect the voice."
                ),
            ),
            (
                tr("Low cut"),
                self.low_cut,
                tr(
                    "Reduces low rumble below this frequency. Set 0 Hz to disable. High values can make voices sound thin."
                ),
            ),
        ]:
            caption = label(title)
            bind(caption, "setToolTip", tip)
            bind(control, "setToolTip", tip)
            hum_form.addRow(caption, control)
        clean_layout.addWidget(self.hum_controls)
        self.effect_settings_button = self.button(
            tr("Filter settings…"), self.edit_effect
        )
        clean_layout.addWidget(self.effect_settings_button)
        self.strength = W.QSlider(C.Qt.Orientation.Horizontal)
        self.strength.setRange(0, 100)
        self.strength.setValue(80)
        self.strength_label = label(tr("Cleanup strength · 80%"), "muted")
        self.strength.valueChanged.connect(
            lambda v: bind(
                self.strength_label, "setText", tr("Cleanup strength · {v0}%", v0=v)
            )
        )
        clean_layout.addWidget(self.strength_label)
        clean_layout.addWidget(self.strength)
        self.use_noise = W.QCheckBox()
        bind(self.use_noise, "setText", tr("Use noise profile"))
        clean_layout.addWidget(self.use_noise)
        self.noise_button = self.button(
            tr("Capture noise from selection"), self.capture_noise
        )
        clean_layout.addWidget(self.noise_button)
        self.noise_label = label(tr("Select at least 0.1 s without speech."), "muted")
        self.noise_label.setWordWrap(True)
        clean_layout.addWidget(self.noise_label)
        self.method.currentIndexChanged.connect(self.update_cleanup_controls)
        self.update_cleanup_controls()
        self.clean_button = self.button(tr("Clean"), self.clean, True)
        self.add_clean_stage = self.button(
            tr("Add stage"), lambda: self.add_pipeline_stage("denoise")
        )
        bind(
            self.add_clean_stage,
            "setToolTip",
            tr(
                "Add the current filter settings to the chain without processing audio."
            ),
        )
        clean_actions = W.QHBoxLayout()
        clean_actions.addWidget(self.clean_button)
        clean_actions.addWidget(self.add_clean_stage)
        clean_layout.addLayout(clean_actions)
        self.preview_button = self.button(tr("Preview · 10 s"), self.preview_cleanup)
        bind(
            self.preview_button,
            "setToolTip",
            tr(
                "Process up to 10 seconds from the selection or cursor, then compare before and after without changing the track."
            ),
        )
        clean_layout.addWidget(self.preview_button)
        clean_layout.addStretch()
        level = W.QWidget()
        level_layout = W.QVBoxLayout(level)
        add_tab(tabs, level, tr("Level"))
        level_layout.addWidget(label(tr("LOUDNESS NORMALIZATION"), "section"))
        self.norm_mode = W.QComboBox()
        add_item(self.norm_mode, tr("Integrated loudness · LUFS"), "lufs")
        add_item(self.norm_mode, tr("Peak · dBFS"), "peak")
        level_layout.addWidget(self.norm_mode)
        self.target = W.QDoubleSpinBox()
        self.target.setRange(-36, -1)
        self.target.setValue(-16)
        bind(self.target, "setSuffix", " LUFS")
        self.norm_mode.currentIndexChanged.connect(self.normalization_mode)
        level_layout.addWidget(self.target)
        self.normalize_button = self.button(tr("Normalize"), self.apply_normalize)
        self.add_normalize_stage = self.button(
            tr("Add stage"), lambda: self.add_pipeline_stage("normalize")
        )
        bind(
            self.add_normalize_stage,
            "setToolTip",
            tr(
                "Add the current normalization target to the chain without changing audio."
            ),
        )
        level_actions = W.QHBoxLayout()
        level_actions.addWidget(self.normalize_button)
        level_actions.addWidget(self.add_normalize_stage)
        level_layout.addLayout(level_actions)
        note = label(
            tr(
                "Processes the active A/B track, or just the selection if present. The original remains available."
            ),
            "muted",
        )
        note.setWordWrap(True)
        level_layout.addWidget(note)
        level_layout.addStretch()
        self.undo_button = self.button(tr("Undo processing"), self.undo)
        self.undo_button.setIcon(
            self.style().standardIcon(W.QStyle.StandardPixmap.SP_ArrowBack)
        )
        left.addWidget(self.undo_button)
        speech = W.QWidget()
        speech_layout = W.QVBoxLayout(speech)
        add_tab(tabs, speech, tr("Speech"))
        speech_layout.addWidget(label(tr("01  SPEECH DETECTION · SILERO"), "section"))
        self.threshold = W.QDoubleSpinBox()
        self.threshold.setRange(0.1, 0.95)
        self.threshold.setSingleStep(0.05)
        self.threshold.setValue(0.5)
        self.silence = W.QSpinBox()
        self.silence.setRange(100, 3000)
        self.silence.setValue(350)
        bind(self.silence, "setSuffix", tr(" ms"))
        vad_fields = W.QFormLayout()
        vad_fields.addRow(label(tr("Speech threshold")), self.threshold)
        vad_fields.addRow(label(tr("Silence")), self.silence)
        bind(self.silence, "setToolTip", tr("Silence between speech fragments"))
        speech_layout.addLayout(vad_fields)
        self.detect_button = self.button(tr("Find speech on track"), self.detect, True)
        speech_layout.addWidget(self.detect_button)
        speech_layout.addWidget(label(tr("02  SPEECH TO TEXT"), "section"))
        self.asr_backend = W.QComboBox()
        add_item(self.asr_backend, "Whisper", "whisper")
        add_item(self.asr_backend, "Vosk", "vosk")
        bind(
            self.asr_backend,
            "setToolTip",
            tr(
                "Choose a local speech recognizer. Whisper is multilingual; Vosk uses the language of the selected model folder."
            ),
        )
        self.asr_model = W.QComboBox()
        for name in WHISPER_MODELS:
            add_item(self.asr_model, name)
        self.asr_model.setCurrentText("small")
        self.vosk_model_button = self.button(
            tr("Model folder…"), self.choose_vosk_model
        )
        from .model_downloads import default_vosk_path

        self.vosk_model_path = default_vosk_path(
            str(self.settings.value("vosk_model_path", ""))
        )
        asr_row = W.QHBoxLayout()
        asr_row.addWidget(self.asr_backend)
        asr_row.addWidget(self.asr_model, 1)
        asr_row.addWidget(self.vosk_model_button, 1)
        speech_layout.addLayout(asr_row)
        self.language = W.QComboBox()
        for text, key in [
            (tr("English"), "en"),
            (tr("Auto-detect"), "auto"),
            (tr("Russian"), "ru"),
        ]:
            add_item(self.language, text, key)
        speech_layout.addWidget(self.language)
        self.vosk_model_label = label("", "muted")
        self.vosk_model_label.setMinimumWidth(0)
        self.vosk_model_label.setSizePolicy(
            W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Preferred
        )
        speech_layout.addWidget(self.vosk_model_label)
        self.asr_backend.currentIndexChanged.connect(self.update_asr_controls)
        self.update_asr_controls()
        self.transcribe_all = W.QCheckBox()
        bind(
            self.transcribe_all,
            "setToolTip",
            tr(
                "Recognize all speech fragments in time order on the active track and channel. The time selection is ignored. Completed text is kept if you cancel. New runs are appended to the text field."
            ),
        )
        self.transcribe_all.toggled.connect(self.refresh)
        speech_layout.addWidget(self.transcribe_all)
        self.transcribe_button = self.button(
            tr("Transcribe selection"), self.transcribe, True
        )
        speech_layout.addWidget(self.transcribe_button)
        hint = label(
            tr(
                "Click a speech region or drag to select audio. Only the selection on the active track is transcribed."
            ),
            "muted",
        )
        hint.setWordWrap(True)
        speech_layout.addWidget(hint)
        self.speech_hint = hint
        bind(
            self.transcribe_button,
            "setToolTip",
            hint._language_bindings[("setText", None)][0],
        )
        speech_layout.addStretch()
        events = W.QWidget()
        event_layout = W.QVBoxLayout(events)
        add_tab(tabs, events, tr("Events"))
        event_layout.addWidget(label(tr("FLEXSED · SEARCH BY DESCRIPTION"), "section"))
        event_hint = label(
            tr(
                "Enter English sound descriptions separated by commas. English queries work directly; Russian queries use the offline RU → EN pack."
            ),
            "muted",
        )
        event_hint.setWordWrap(True)
        event_layout.addWidget(event_hint)
        self.event_queries = W.QLineEdit("Speech, Conversation, Whispering")
        bind(self.event_queries, "setPlaceholderText", "Speech, Dog, Door")
        event_layout.addWidget(self.event_queries)
        self.event_threshold_label = label(tr("Model score threshold"), "muted")
        event_layout.addWidget(self.event_threshold_label)
        self.event_threshold = W.QDoubleSpinBox()
        self.event_threshold.setRange(0.05, 0.95)
        self.event_threshold.setSingleStep(0.05)
        self.event_threshold.setValue(0.5)
        event_layout.addWidget(self.event_threshold)
        self.event_channel = W.QComboBox()
        add_item(self.event_channel, tr("Each channel separately"), 0)
        event_layout.addWidget(self.event_channel)
        self.events_button = self.button(tr("Find events"), self.detect_events, True)
        event_layout.addWidget(self.events_button)
        note = label(
            tr(
                "Analyzes the selection or the entire active A/B track. Colored bars below the waveform mark events. Audio is unchanged. Review quiet speech by listening."
            ),
            "muted",
        )
        note.setWordWrap(True)
        event_layout.addWidget(note)
        self.event_note = note
        bind(
            self.events_button,
            "setToolTip",
            note._language_bindings[("setText", None)][0],
        )
        event_layout.addStretch()
        body.addWidget(self.controls)
        workspace = self.workspace = W.QSplitter(C.Qt.Orientation.Vertical)
        workspace.setChildrenCollapsible(False)
        body.addWidget(workspace)
        self.timeline = Timeline()
        workspace.addWidget(self.timeline)
        self.timeline.selectionChanged.connect(self.select_range)
        self.timeline.seekRequested.connect(self.seek)
        self.timeline.regionClicked.connect(self.select_region)
        self.timeline.eventClicked.connect(self.select_event)
        self.results_host = W.QStackedWidget()
        workspace.addWidget(self.results_host)
        bottom = self.results_splitter = W.QSplitter(C.Qt.Orientation.Horizontal)
        bottom.setChildrenCollapsible(False)
        self.results_tabs = W.QTabWidget()
        self.results_host.addWidget(bottom)
        self.results_host.addWidget(self.results_tabs)
        regions_box = self.regions_box = W.QWidget()
        regions_layout = W.QVBoxLayout(regions_box)
        regions_layout.setContentsMargins(0, 0, 6, 0)
        regions_header = W.QHBoxLayout()
        self.regions_label = label(tr("MARKERS"), "section")
        regions_header.addWidget(self.regions_label)
        regions_header.addStretch()
        self.add_region_button = self.button("+", self.add_region)
        self.delete_region_button = self.button("−", self.delete_region)
        bind(
            self.add_region_button, "setToolTip", tr("Add selection as a speech region")
        )
        bind(
            self.delete_region_button,
            "setToolTip",
            tr("Delete the selected speech region"),
        )
        regions_header.addWidget(self.add_region_button)
        regions_header.addWidget(self.delete_region_button)
        regions_layout.addLayout(regions_header)
        self.table = W.QTableWidget(0, 3)
        bind(self.table, "setHorizontalHeaderLabels", ["№", tr("Start"), tr("Length")])
        self.table.horizontalHeader().setSectionResizeMode(
            W.QHeaderView.ResizeMode.Stretch
        )
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(
            W.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.table_selected)
        self.table.cellDoubleClicked.connect(lambda *_: self.play_selection())
        self.region_tabs = W.QTabWidget()
        add_tab(self.region_tabs, self.table, tr("Speech"))
        self.event_table = W.QTableWidget(0, 4)
        bind(
            self.event_table,
            "setHorizontalHeaderLabels",
            [tr("Event"), tr("Start"), tr("Channel"), tr("Score")],
        )
        self.event_table.horizontalHeader().setSectionResizeMode(
            W.QHeaderView.ResizeMode.Stretch
        )
        self.event_table.verticalHeader().hide()
        self.event_table.setSelectionBehavior(
            W.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.event_table.setSelectionMode(
            W.QAbstractItemView.SelectionMode.SingleSelection
        )
        self.event_table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.event_table.itemSelectionChanged.connect(self.event_selected)
        self.event_table.cellDoubleClicked.connect(lambda *_: self.play_selection())
        add_tab(self.region_tabs, self.event_table, tr("Events"))
        self.region_tabs.currentChanged.connect(lambda _: self.refresh())
        regions_layout.addWidget(self.region_tabs)
        region_actions = W.QHBoxLayout()
        self.listen_button = self.button(tr("Listen"), self.play_selection)
        self.listen_button.setIcon(
            self.style().standardIcon(W.QStyle.StandardPixmap.SP_MediaPlay)
        )
        self.labels_button = self.button(tr("Markers JSON"), self.export_regions)
        region_actions.addWidget(self.listen_button)
        region_actions.addWidget(self.labels_button)
        regions_layout.addLayout(region_actions)
        bottom.addWidget(regions_box)
        transcript_box = self.transcript_box = W.QWidget()
        text_layout = W.QVBoxLayout(transcript_box)
        text_layout.setContentsMargins(6, 0, 0, 0)
        transcript_title = self.transcript_title = label(tr("TRANSCRIPT"), "section")
        transcript_title.setWordWrap(True)
        text_layout.addWidget(transcript_title)
        self.transcript = W.QTextEdit()
        self.transcript.textChanged.connect(self._save_region_edit)
        bind(
            self.transcript,
            "setPlaceholderText",
            tr(
                "Recognized text will appear here.\n\nSpeech tab → Transcribe selection.\nYou can edit the text before exporting TXT."
            ),
        )
        text_layout.addWidget(self.transcript)
        text_actions = W.QHBoxLayout()
        self.save_text_button = self.button("TXT", self.export_text)
        bind(self.save_text_button, "setToolTip", tr("Save edited text"))
        self.save_srt_button = self.button("SRT", self.export_srt)
        bind(
            self.save_srt_button,
            "setToolTip",
            tr(
                "Original model transcript with recording timestamps; editor changes are saved in TXT"
            ),
        )
        text_actions.addWidget(self.save_text_button)
        text_actions.addWidget(self.save_srt_button)
        text_layout.addLayout(text_actions)
        bottom.addWidget(transcript_box)
        body.setSizes([300, 1100])
        workspace.setSizes([450, 260])
        bottom.setSizes([420, 640])
        footer = self.footer_layout = W.QHBoxLayout()
        self.message = ElidedLabel(
            tr("Ready. Open a recording, then choose cleanup or speech detection.")
        )
        footer.addWidget(self.message, 1)
        self.progress = W.QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedWidth(130)
        self.progress.setTextVisible(False)
        self.progress.hide()
        footer.addWidget(self.progress)
        self.cancel_button = self.button(tr("Cancel task"), self.cancel_job)
        self.cancel_button.setObjectName("danger")
        self.cancel_button.hide()
        footer.addWidget(self.cancel_button)
        layout.addLayout(footer)
        bind(
            self.statusBar(),
            "showMessage",
            tr(
                "VoxLoom Studio {v0} · Offline  •  MatSoftAI  |  Ctrl+wheel: zoom  •  Space: play/pause",
                v0=__version__,
            ),
        )
        self.page_layouts = (clean_layout, level_layout, speech_layout, event_layout)
        for combo in self.controls.findChildren(W.QComboBox):
            combo.setSizeAdjustPolicy(
                W.QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(10)
            combo.setSizePolicy(
                W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Fixed
            )
        install_parameter_help(self)
        self._apply_density()

    def change_language(self):
        code = self.ui_language.currentData()
        apply_language(W.QApplication.instance(), code)
        self.settings.setValue("ui_language", code)
        self.settings.sync()
        retranslate(self)
        self.timeline.update()
        bind(self.message, "setText", tr("Interface language saved."))
        self.menus.refresh()

    def _apply_density(self):
        if not hasattr(self, "page_layouts"):
            return
        compact = self.height() < 850 or self.width() < 1180
        narrow = self.width() < 1100
        if compact != self._density_mode:
            self._density_mode = compact
            self.setStyleSheet(STYLE + (COMPACT_STYLE if compact else ""))
            self.root_layout.setContentsMargins(
                *((10, 6, 10, 6) if compact else (18, 12, 18, 12))
            )
            self.root_layout.setSpacing(6 if compact else 10)
            for row in (self.header_layout, self.transport_layout, self.footer_layout):
                row.setSpacing(6 if compact else 8)
            self.controls_layout.setContentsMargins(0, 0, 6 if compact else 12, 0)
            self.controls_layout.setSpacing(4 if compact else 8)
            for page in self.page_layouts:
                page.setContentsMargins(6, 6, 6, 6)
                page.setSpacing(5 if compact else 8)
            self.controls.setMaximumWidth(270 if compact else 320)
            self.timeline.setMinimumHeight(180 if compact else 250)
            self.speech_hint.setVisible(not compact)
            self.event_note.setVisible(not compact)
            self.statusBar().setVisible(not compact)
            self.body.setSizes([256 if compact else 300, max(1, self.width() - 300)])
            self.workspace.setSizes(
                [max(180, self.height() * 3 // 5), max(180, self.height() * 2 // 5)]
            )
        if narrow != self._narrow_results:
            self._narrow_results = narrow
            if narrow:
                add_tab(self.results_tabs, self.regions_box, tr("Markers"))
                add_tab(self.results_tabs, self.transcript_box, tr("Text"))
                self.results_host.setCurrentWidget(self.results_tabs)
            else:
                while self.results_tabs.count():
                    self.results_tabs.removeTab(0)
                self.results_splitter.addWidget(self.regions_box)
                self.results_splitter.addWidget(self.transcript_box)
                self.regions_box.show()
                self.transcript_box.show()
                self.results_splitter.setSizes([420, 640])
                self.results_host.setCurrentWidget(self.results_splitter)
        self.tagline.setVisible(self.width() >= 1250 and not compact)

    def active(self):
        return (
            self.result
            if self.a_b.currentData() == "result" and self.result is not None
            else self.source
        )

    def playback_available(self):
        return self.source is not None and (
            self.job is None or getattr(self.job, "action", None) in PLAYBACK_ACTIONS
        )

    def channel_slice(self) -> slice:
        """Keep the samples-by-channels contract even for a single channel."""
        return (
            slice(None)
            if self._channel == 0
            else slice(self._channel - 1, self._channel)
        )

    def selected_audio(self) -> np.ndarray:
        return self.active()[:, self.channel_slice()]

    def reset_channels(self) -> None:
        self._channel = 0
        self._channel_sessions.clear()
        blocker = C.QSignalBlocker(self.channel)
        self.channel.clear()
        add_item(self.channel, tr("All channels"), 0)
        for index in range(self.source.shape[1]):
            title = (
                (tr("Left · L") if index == 0 else tr("Right · R"))
                if self.source.shape[1] == 2
                else tr("Channel {v0}", v0=index + 1)
            )
            add_item(self.channel, title, index + 1)
        del blocker
        self.timeline.set_channel(0)

    def switch_channel(self) -> None:
        if self.source is None or self.job:
            return
        playing = self.player.playing
        self.pause()
        self._channel_sessions[self._channel] = (
            self.regions,
            self.selection,
            self.transcript.toPlainText(),
            self.transcript_segments,
            self._transcript_region,
            self.region_index,
        )
        self._channel = self.channel.currentData()
        self.timeline.set_channel(self._channel)
        regions, selection, text, segments, edited_region, index = (
            self._channel_sessions.get(
                self._channel, ([], self.selection, "", [], None, -1)
            )
        )
        self.regions = regions
        self.update_regions()
        self.select_range(*(selection or (0, 0)))
        self.transcript.setPlainText(text)
        self._transcript_region = edited_region
        if 0 <= index < len(regions):
            self.region_index = index
            with C.QSignalBlocker(self.table):
                self.table.selectRow(index)
        self.transcript_segments = segments
        self.refresh()
        if playing:
            self.play()

    def refresh(self):
        loaded, busy = self.source is not None, self.job is not None
        self.pipeline_button.setEnabled(loaded and not busy)
        bind(
            self.pipeline_button,
            "setText",
            tr("Chain ({v0})", v0=len(self.pipeline_stages)),
        )
        self.add_clean_stage.setEnabled(loaded and not busy)
        self.add_normalize_stage.setEnabled(loaded and not busy)
        count = len(self.regions)
        if not count and self.transcribe_all.isChecked():
            with C.QSignalBlocker(self.transcribe_all):
                self.transcribe_all.setChecked(False)
        bind(self.transcribe_all, "setText", tr("All found fragments ({v0})", v0=count))
        self.transcribe_all.setEnabled(loaded and bool(count) and not busy)
        batch = self.transcribe_all.isChecked()
        bind(
            self.speech_hint,
            "setText",
            tr("Recognize all marked speech fragments, ignoring the time selection.")
            if batch
            else tr(
                "Recognize the selected time interval on the active track and channel."
            ),
        )
        bind(
            self.transcribe_button,
            "setText",
            tr("Transcribe {v0} fragments", v0=count)
            if batch
            else tr("Transcribe selection"),
        )
        bind(
            self.transcribe_button,
            "setToolTip",
            tr("Recognize all marked speech fragments, ignoring the time selection.")
            if batch
            else tr(
                "Recognize the selected time interval on the active track and channel."
            ),
        )
        self.transcript.setReadOnly(busy)
        self.channel.setEnabled(loaded and not busy)
        self.event_channel.setEnabled(not busy and self._channel == 0)
        for widget in [
            self.controls,
            self.timeline,
            self.table,
            self.event_table,
            self.a_b,
            self.open_button,
            self.models_button,
            self.ui_language,
        ]:
            widget.setEnabled(not busy)
        for widget in [
            self.export_button,
            self.clean_button,
            self.preview_button,
            self.normalize_button,
            self.detect_button,
            self.add_region_button,
            self.delete_region_button,
            self.labels_button,
            self.events_button,
        ]:
            widget.setEnabled(loaded and not busy)
        self.play_button.setEnabled(self.playback_available())
        self.pause_button.setEnabled(self.playback_available() and self.player.playing)
        self.stop_button.setEnabled(self.playback_available())
        self.a_b.model().item(1).setEnabled(self.result is not None)
        self.noise_button.setEnabled(loaded and self.selection is not None and not busy)
        self.transcribe_button.setEnabled(
            loaded
            and (bool(count) if batch else self.selection is not None)
            and not busy
        )
        self.listen_button.setEnabled(
            self.playback_available() and self.selection is not None
        )
        self.add_region_button.setEnabled(
            loaded
            and self.selection is not None
            and not busy
            and self.region_tabs.currentIndex() == 0
        )
        self.delete_region_button.setEnabled(
            not busy and self.region_index >= 0 and self.region_tabs.currentIndex() == 0
        )
        self.undo_button.setEnabled(self.result is not None and not busy)
        self.cancel_button.setVisible(busy)
        self.progress.setVisible(busy)
        self.save_srt_button.setEnabled(bool(self.transcript_segments) and not busy)
        if hasattr(self, "menus"):
            self.menus.refresh()

    def error(self, text):
        text = text or tr("Processing error.")
        bind(self.message, "setText", str(text).splitlines()[0][:180])
        W.QMessageBox.warning(self, "VoxLoom Studio", text)

    def open_file(self):
        if self.job:
            return
        path, _ = W.QFileDialog.getOpenFileName(
            self,
            tr("Open audio recording"),
            self.settings.value("folder", ""),
            tr(
                "Audio (*.wav *.flac *.mp3 *.ogg *.oga *.opus *.aac *.acc *.m4a *.aif *.aiff *.wma *.mp4 *.webm);;All files (*)"
            ),
        )
        if path:
            self.load_path(path)

    def load_path(self, path):
        if self.job:
            return

        def loaded(response, output):
            from .audio import validate

            output = validate(output, response["rate"])
            self.source, self.rate, self.path = (
                output,
                response["rate"],
                str(Path(path).resolve()),
            )
            self.source.setflags(write=False)
            self.reset_channels()
            self.result = self.previous = self.noise = None
            self.pipeline_stages.clear()
            self.pipeline_outcome = "audio"
            self.regions, self.selection, self.region_index = [], None, -1
            self.timeline.selection = None
            self.timeline.cursor = 0.0
            self.events = []
            self.event_analysis = {}
            self.update_events()
            self.event_channel.clear()
            add_item(self.event_channel, tr("Each channel separately"), 0)
            for channel in range(output.shape[1]):
                add_item(
                    self.event_channel, tr("Channel {v0}", v0=channel + 1), channel + 1
                )
            self._transcript_region = None
            self.transcript.clear()
            self.transcript_segments = []
            self.use_noise.setChecked(False)
            bind(
                self.noise_label, "setText", tr("Select at least 0.1 s without speech.")
            )
            self.a_b.setCurrentIndex(0)
            self.timeline.set_audio(self.source, None, self.rate)
            self.timeline.fit()
            self.update_regions()
            self.select_range(0, 0)
            bind(
                self.file_label,
                "setText",
                tr(
                    "{name}   •   {rate} Hz   •   {channels} ch   •   {duration:.2f} s",
                    name=Path(path).name,
                    rate=self.rate,
                    channels=output.shape[1],
                    duration=len(output) / self.rate,
                ),
            )
            self.settings.setValue("folder", str(Path(path).parent))

        self.run_job(
            {"action": "load", "path": str(path)},
            tr("Opening and decoding the recording…"),
            loaded,
        )

    def run_job(
        self,
        request,
        title,
        callback,
        data=None,
        noise=None,
        on_progress=None,
        on_finished=None,
        comparison=None,
    ):
        if self.job:
            return
        if request.get("action") not in PLAYBACK_ACTIONS:
            self.player.pause()
        job = Job(self)
        job.action = request.get("action")
        self.job = job
        self.progress.setRange(
            0, len(request["regions"]) if "regions" in request else 0
        )
        self.progress.setValue(0)
        if on_progress is not None:
            job.progress.connect(on_progress)
        bind(self.message, "setText", title)
        self.refresh()

        def finished(response, output):
            self.job = None
            success = False
            try:
                if response.get("ok"):
                    callback(response, output)
                    success = True
                    bind(self.message, "setText", response.get("message", tr("Done.")))
                elif job.cancelled:
                    bind(self.message, "setText", response["error"])
                else:
                    LOG.error(
                        "Worker failed: %s",
                        response.get("traceback", response.get("error")),
                    )
                    self.error(response.get("error", tr("Processing error.")))
            except Exception as exc:
                LOG.exception("Applying worker result failed")
                self.error(str(exc))
            finally:
                job.deleteLater()
                self.refresh()
                if on_finished is not None:
                    on_finished(success)

        job.finished.connect(finished)
        try:
            job.start(request, data, noise, comparison=comparison)
        except Exception as exc:
            job.cleanup()
            LOG.exception("Starting worker failed")
            self.job = None
            job.deleteLater()
            self.refresh()
            self.error(str(exc))
            if on_finished is not None:
                on_finished(False)

    def cancel_job(self):
        if self.job:
            self.job.cancel()

    def processing_range(self):
        if self.selection:
            return bounds(*self.selection, self.rate, len(self.source))
        return 0, len(self.source)

    def process_audio(self, request, title, noise=None, on_finished=None):
        if self.source is None or self.job:
            return
        current = self.active()
        a, b = self.processing_range()
        channels = self.channel_slice()
        selected = current[a:b, channels]

        def completed(response, output):
            if output.shape != selected.shape or not np.isfinite(output).all():
                raise ValueError(tr("Invalid processing result."))
            self.previous = self.result
            # Reading from A for a repeat run must preserve earlier B edits elsewhere.
            updated = (self.result if self.result is not None else current).copy()
            # Short edge fades avoid clicks on partial edits; the file edges are untouched.
            fade = min(round(self.rate * 0.005), (b - a) // 2)
            if a > 0 and fade:
                weights = np.linspace(0, 1, fade)[:, None]
                output[:fade] = (
                    selected[:fade] * (1 - weights) + output[:fade] * weights
                )
            if b < len(current) and fade:
                weights = np.linspace(1, 0, fade)[:, None]
                output[-fade:] = (
                    selected[-fade:] * (1 - weights) + output[-fade:] * weights
                )
            updated[a:b, channels] = output
            self.result = updated
            self.invalidate_result_events()
            self.a_b.setCurrentIndex(1)
            self.timeline.set_audio(self.source, self.result, self.rate)

        self.run_job(
            dict(request, rate=self.rate),
            title,
            completed,
            selected,
            None if noise is None else noise[:, channels],
            **({"on_finished": on_finished} if on_finished is not None else {}),
        )

    def cleanup_request(self, method=None):
        method = method or self.method.currentData()
        return dict(
            action="denoise",
            method=method,
            strength=self.strength.value() / 100,
            hum_frequency=self.hum_frequency.value(),
            hum_harmonics=self.hum_harmonics.value(),
            low_cut=self.low_cut.value(),
            effect_options=dict(self.effect_options.get(method, {})),
        )

    def normalization_request(self, mode=None):
        current = self.norm_mode.currentData()
        mode = mode or current
        return dict(
            action="normalize",
            mode=mode,
            target=self.target.value()
            if mode == current
            else (-1 if mode == "peak" else -16),
        )

    def add_pipeline_stage(self, action, method=None):
        if self.source is None or self.job:
            return
        from .pipeline import Stage

        if len(self.pipeline_stages) >= 32:
            return self.error(tr("A chain can contain up to 32 stages."))
        request = (
            self.cleanup_request(method)
            if action == "denoise"
            else self.normalization_request(method)
        )
        noise = None
        if request.get("method") == "spectral" and self.use_noise.isChecked():
            if self.noise is None:
                return self.error(
                    tr("Capture a noise profile before adding this stage.")
                )
            noise = self.noise.copy()
            noise.setflags(write=False)
        self.pipeline_stages.append(Stage(request, noise))
        bind(
            self.message,
            "setText",
            tr("Stage added. Open Chain to review and run the sequence."),
        )
        self.refresh()
        return True

    def show_pipeline(self):
        if self.source is None or self.job:
            return
        from .pipeline import PipelineDialog

        dialog = PipelineDialog(self)
        dialog.exec()
        dialog.deleteLater()

    def chain_model_issue(self, outcome):
        if any(
            s.enabled
            and s.request.get("method") == "deepfilter"
            and s.request["strength"] > 0
            for s in self.pipeline_stages
        ):
            from .model_downloads import ready

            if not ready("DeepFilterNet3"):
                return "DeepFilterNet3", tr(
                    "DeepFilterNet3 is missing. Open Models → Download and install, or import an offline pack."
                )
        if outcome != "text":
            return None, ""
        if self.asr_backend.currentData() == "vosk":
            from .vosk_speech import validate_model_path

            try:
                validate_model_path(self.vosk_model_path)
            except (OSError, ValueError) as exc:
                return None, str(exc)
        else:
            from .processing import whisper_ready

            model = self.asr_model.currentText()
            if not whisper_ready(model):
                return f"whisper-{model}", tr(
                    "Whisper {v0} is missing or damaged. Open Models → Download and install, or import an offline pack.",
                    v0=model,
                )
        return None, ""

    def run_pipeline(self, outcome="audio", input_track="original"):
        if self.source is None or self.job or self._pipeline_run is not None:
            return
        from .pipeline import Stage

        stages = [
            Stage(dict(s.request), s.noise) for s in self.pipeline_stages if s.enabled
        ]
        if not stages and outcome == "audio":
            return
        _, issue = self.chain_model_issue(outcome)
        if issue:
            return self.error(issue)
        if input_track == "result" and self.result is None:
            return
        self.a_b.setCurrentIndex(self.a_b.findData(input_track))
        if not stages:
            self.detect(in_selection=True, transcribe=outcome == "text")
            return
        self._pipeline_run = dict(
            stages=stages, index=0, before=self.result, outcome=outcome
        )
        self._run_pipeline_step()

    def _run_pipeline_step(self):
        state = self._pipeline_run
        stage = state["stages"][state["index"]]
        title = tr(
            "Chain: stage {v0} of {v1} · {v2}",
            v0=state["index"] + 1,
            v1=len(state["stages"]),
            v2=stage.title(),
        )

        def settled(success):
            if success:
                state["index"] += 1
                # One undo restores the state before the entire chain.
                self.previous = state["before"]
            if not success or state["index"] == len(state["stages"]):
                self._pipeline_run = None
                if success and state["outcome"] != "audio":
                    self.detect(
                        in_selection=True, transcribe=state["outcome"] == "text"
                    )
                    return
                bind(
                    self.message,
                    "setText",
                    tr(
                        "Chain stopped after {v0} of {v1} stages. The last completed result is kept.",
                        v0=state["index"],
                        v1=len(state["stages"]),
                    )
                    if not success
                    else tr(
                        "Chain complete: {v0} stages. Undo restores the pre-chain result.",
                        v0=state["index"],
                    ),
                )
                self.refresh()
            else:
                self._run_pipeline_step()

        self.process_audio(stage.request, title, stage.noise, on_finished=settled)

    def update_cleanup_controls(self):
        method = self.method.currentData()
        from .effects import catalog

        self.effect_settings_button.setVisible(method in catalog())
        self.hum_controls.setVisible(method == "dsp")
        for widget in (self.use_noise, self.noise_button, self.noise_label):
            widget.setVisible(method == "spectral")
        bind(self.method, "setToolTip", self.method_help[self.method.currentIndex()])

    def edit_effect(self):
        from .effect_ui import EffectSettings

        method = self.method.currentData()
        dialog = EffectSettings(self, method, self.effect_options.get(method))
        if dialog.exec() == W.QDialog.DialogCode.Accepted:
            self.effect_options[method] = dialog.options()
        dialog.deleteLater()

    def preview_cleanup(self):
        if self.source is None or self.job:
            return
        use_noise = (
            self.method.currentData() == "spectral" and self.use_noise.isChecked()
        )
        if use_noise and self.noise is None:
            return self.error(tr("Capture a noise profile before previewing."))
        a, b = self.processing_range()
        if self.selection is None:
            a = min(
                max(0, round(self.timeline.cursor * self.rate)), len(self.source) - 1
            )
        b = min(b, a + 10 * self.rate)
        original = self.active()[a:b, self.channel_slice()].copy()
        rate = self.rate

        def completed(response, output):
            from .effect_ui import PreviewDialog

            dialog = PreviewDialog(self, original, output, rate)
            dialog.exec()
            dialog.deleteLater()

        self.run_job(
            dict(self.cleanup_request(), rate=rate),
            tr("Preparing preview…"),
            completed,
            original,
            self.noise[:, self.channel_slice()] if use_noise else None,
        )

    def clean(self):
        if (
            self.method.currentData() == "spectral"
            and self.use_noise.isChecked()
            and self.noise is None
        ):
            return self.error(
                tr(
                    "Select a fragment without speech, then click Capture noise from selection."
                )
            )
        self.process_audio(
            self.cleanup_request(),
            tr("Reducing noise…"),
            self.noise
            if self.use_noise.isChecked() and self.method.currentData() == "spectral"
            else None,
        )

    def capture_noise(self):
        if not self.selection or self.source is None:
            return
        a, b = self.processing_range()
        if b - a < self.rate * 0.1:
            return self.error(
                tr("Select at least 0.1 seconds without speech for the noise profile.")
            )
        self.noise = self.active()[a:b].copy()
        self.use_noise.setChecked(True)
        bind(
            self.noise_label,
            "setText",
            tr(
                "Profile: {v0:.2f}–{v1:.2f} s. Used by Spectral Gate only.",
                v0=a / self.rate,
                v1=b / self.rate,
            ),
        )

    def normalization_mode(self):
        peak = self.norm_mode.currentData() == "peak"
        self.target.setRange(-36, -1)
        self.target.setValue(-1 if peak else -16)
        bind(self.target, "setSuffix", " dBFS" if peak else " LUFS")
        update_target_help(self)

    def apply_normalize(self):
        self.process_audio(
            self.normalization_request(),
            tr("Normalizing loudness…"),
        )

    def undo(self):
        if self.job or self.result is None:
            return
        self.player.pause()
        self.result, self.previous = self.previous, None
        self.invalidate_result_events()
        if self.result is None:
            self.a_b.setCurrentIndex(0)
        self.timeline.set_audio(self.source, self.result, self.rate)
        bind(self.message, "setText", tr("Last processing step undone."))
        self.refresh()

    def detect(self, *, in_selection=False, transcribe=False):
        if self.source is None or self.job:
            return
        a, b = self.processing_range() if in_selection else (0, len(self.source))
        found = []

        def completed(response, output):
            start, end = a / self.rate, b / self.rate
            for entry in response["regions"]:
                left = max(start, start + entry["start"])
                right = min(end, start + entry["end"])
                if right > left:
                    found.append(Region(left, right, entry.get("text", "")))
            if in_selection:
                self._transcript_region = None
                kept = self.markers_outside_range(start, end)
                self.regions = sorted([*kept, *found], key=lambda r: r.start)
            else:
                self.regions = found
            self.update_regions()
            if not in_selection:
                self.select_range(0, 0)
            self.region_tabs.setCurrentIndex(0)
            if self._narrow_results:
                self.results_tabs.setCurrentWidget(self.regions_box)
            response["message"] = (
                tr("Speech regions found: {v0}.", v0=len(found))
                if found
                else tr(
                    "No speech found in this range. Try a lower speech threshold in the Speech tab."
                )
            )

        def finish(success):
            if success and found:
                self.transcribe_all.setChecked(True)
                self.transcribe_found_regions(found)

        self.run_job(
            {
                "action": "detect",
                "rate": self.rate,
                "threshold": self.threshold.value(),
                "silence_ms": self.silence.value(),
            },
            tr("Silero VAD: finding speech…"),
            completed,
            self.selected_audio()[a:b],
            **({"on_finished": finish} if transcribe else {}),
        )

    def markers_outside_range(self, start, end):
        """Retain untouched markers and trim older markers crossing a selection edge."""
        kept = []
        for region in self.regions:
            if region.end <= start or end <= region.start:
                kept.append(region)
                continue
            if start <= region.start and region.end <= end:
                continue
            # A handwritten label cannot reliably be split at a time boundary.
            # Keep its original text with its full interval in the transcript.
            if region.text:
                caption = tr("[{v0:.3f}–{v1:.3f} s]", v0=region.start, v1=region.end)
                cursor = self.transcript.textCursor()
                cursor.movePosition(G.QTextCursor.MoveOperation.End)
                cursor.insertText(f"\n{caption}\n{region.text}\n")
            for left, right in ((region.start, start), (end, region.end)):
                if left < right:
                    segments = [
                        s
                        for s in region.segments
                        if left <= s["start"] and s["end"] <= right
                    ]
                    kept.append(
                        Region(
                            left,
                            right,
                            " ".join(s["text"].strip() for s in segments),
                            segments,
                        )
                    )
        return kept

    def update_regions(self):
        self.timeline.regions = self.regions
        self.timeline.update()
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.regions))
        for row, region in enumerate(self.regions):
            for col, value in enumerate(
                [
                    f"{row + 1:02}",
                    tr("{v0:.3f} s", v0=region.start),
                    tr("{v0:.3f} s", v0=region.end - region.start),
                ]
            ):
                item = W.QTableWidgetItem()
                bind(item, "setText", value)
                self.table.setItem(row, col, item)
        self.table.clearSelection()
        self.table.blockSignals(False)
        bind(
            self.region_tabs, "setTabText", 0, tr("Speech · {v0}", v0=len(self.regions))
        )
        self.region_index = -1

        self.refresh()

    def detect_events(self):
        if self.source is None or self.job:
            return
        from .events import available, parse_queries

        try:
            queries = parse_queries(self.event_queries.text())
            if not available():
                raise ValueError(
                    tr(
                        "FlexSED is missing. Open Models → Download and install FlexSED, or import its offline pack."
                    )
                )
        except ValueError as exc:
            return self.error(str(exc))
        if any(re.search(r"[А-Яа-яЁё]", q) for q in queries):
            from .query_ui import QueryReview

            approved = []

            def translated(response, output):
                dialog = QueryReview(self, queries, response["model_queries"])
                if dialog.exec() == W.QDialog.DialogCode.Accepted:
                    approved.extend(dialog.queries())
                dialog.deleteLater()

            self.run_job(
                {"action": "translate_queries", "text": self.event_queries.text()},
                tr("Translating sound descriptions offline…"),
                translated,
                on_finished=lambda success: (
                    self._run_event_search(queries, approved)
                    if success and approved
                    else None
                ),
            )
            return
        self._run_event_search(queries, queries)

    def _run_event_search(self, queries, model_queries):
        a, b = self.processing_range()
        track = self.a_b.currentData()

        def completed(response, output):
            offset = a / self.rate
            self.events = [
                dict(e, start=e["start"] + offset, end=e["end"] + offset, track=track)
                for e in response["events"]
            ]
            self.event_analysis = {
                k: response[k]
                for k in ("model", "queries", "threshold", "frame_rate", "score_kind")
            }
            self.event_analysis.update(track=track, start=offset, end=b / self.rate)
            self.event_analysis["model_queries"] = response.get(
                "model_queries", queries
            )
            prompts = ", ".join(self.event_analysis["model_queries"])
            bind(
                self.event_note,
                "setText",
                tr(
                    "CLAP search descriptions: {v0}. Review translations and event markers by listening.",
                    v0=prompts,
                ),
            )
            self.update_events()
            self.select_range(0, 0)
            self.region_tabs.setCurrentIndex(1)
            if self._narrow_results:
                self.results_tabs.setCurrentWidget(self.regions_box)
            response["message"] = tr(
                "FlexSED: {v0} events. Listen to review the model predictions.",
                v0=len(self.events),
            )

        self.run_job(
            dict(
                action="events",
                rate=self.rate,
                queries=queries,
                model_queries=model_queries,
                threshold=self.event_threshold.value(),
                channel=self._channel or self.event_channel.currentData(),
            ),
            tr("FlexSED: analyzing sound events…"),
            completed,
            self.active()[a:b],
        )

    def invalidate_result_events(self):
        if self.event_analysis.get("track") == "result":
            self.events = []
            self.event_analysis = {}
            self.update_events()

    def update_events(self):
        self.timeline.events = self.events
        self.timeline.update()
        bind(
            self.region_tabs, "setTabText", 1, tr("Events · {v0}", v0=len(self.events))
        )
        self.event_table.blockSignals(True)
        self.event_table.setRowCount(len(self.events))
        for row, event in enumerate(self.events):
            values = [
                event["label"],
                tr("{v0:.2f} s", v0=event["start"]),
                str(event["channel"]),
                f"{event['score']:.2f}",
            ]
            for col, value in enumerate(values):
                item = W.QTableWidgetItem()
                bind(item, "setText", value)
                bind(
                    item,
                    "setToolTip",
                    tr(
                        "{v0:.3f}–{v1:.3f} s · {v2} · model score, not a guarantee of an event",
                        v0=event["start"],
                        v1=event["end"],
                        v2=event["track"],
                    ),
                )
                if col == 0:
                    item.setForeground(G.QColor(event["color"]))
                self.event_table.setItem(row, col, item)
        self.event_table.clearSelection()
        self.event_table.blockSignals(False)

    def event_selected(self):
        rows = self.event_table.selectionModel().selectedRows()
        if rows:
            self.select_event(rows[0].row())

    def select_event(self, index):
        if self.job or not 0 <= index < len(self.events):
            return
        event = self.events[index]
        self.player.pause()
        self.channel.setCurrentIndex(self.channel.findData(event["channel"]))
        self.a_b.setCurrentIndex(
            1 if event["track"] == "result" and self.result is not None else 0
        )
        self.select_range(event["start"], event["end"])
        self.region_tabs.setCurrentIndex(1)
        self.event_table.blockSignals(True)
        self.event_table.selectRow(index)
        self.event_table.blockSignals(False)
        self.timeline.cursor = event["start"]
        if (
            not self.timeline.left
            <= event["start"]
            < self.timeline.left + self.timeline.span
        ):
            self.timeline.left = max(
                0, min(event["start"], self.timeline.duration - self.timeline.span)
            )
        self.timeline.update()

    def table_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            self.select_region(rows[0].row())

    def select_region(self, index):
        if self.job or not 0 <= index < len(self.regions):
            return
        self.player.pause()
        region = self.regions[index]
        self.select_range(region.start, region.end)
        self.region_index = index
        self.table.blockSignals(True)
        self.table.selectRow(index)
        self.table.blockSignals(False)
        self.timeline.cursor = region.start
        if not self.transcribe_all.isChecked():
            self.transcript.setPlainText(region.text)
            self._transcript_region = region
            self.transcript_segments = region.segments
        if (
            not self.timeline.left
            <= region.start
            < self.timeline.left + self.timeline.span
        ):
            self.timeline.left = max(
                0, min(region.start, self.timeline.duration - self.timeline.span)
            )
        self.timeline.update()
        self.refresh()

    def _save_region_edit(self) -> None:
        if self._transcript_region is not None:
            self._transcript_region.text = self.transcript.toPlainText()

    def select_range(self, start, end):
        self._transcript_region = None
        if not self.transcribe_all.isChecked():
            self.transcript.clear()
            self.transcript_segments = []
        self.selection = (start, end) if end > start else None
        self.timeline.selection = self.selection
        self.region_index = -1
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.blockSignals(False)
        self.event_table.blockSignals(True)
        self.event_table.clearSelection()
        self.event_table.blockSignals(False)
        bind(
            self.selection_label,
            "setText",
            tr("{v0:.3f} → {v1:.3f} s  /  {v2:.3f} s", v0=start, v1=end, v2=end - start)
            if self.selection
            else tr("Whole file"),
        )
        self.timeline.update()
        self.refresh()

    def add_region(self):
        if not self.selection or self.job:
            return
        start, end = self.selection
        if any(start < r.end and end > r.start for r in self.regions):
            return self.error(tr("The selection overlaps an existing region."))
        self.regions.append(Region(start, end))
        self.regions.sort(key=lambda r: r.start)
        self.update_regions()

    def delete_region(self):
        if self.job or not 0 <= self.region_index < len(self.regions):
            return
        del self.regions[self.region_index]
        self.update_regions()
        self.select_range(0, 0)

    def update_asr_controls(self):
        use_vosk = self.asr_backend.currentData() == "vosk"
        self.asr_model.setVisible(not use_vosk)
        self.language.setVisible(not use_vosk)
        self.vosk_model_button.setVisible(use_vosk)
        self.vosk_model_label.setVisible(use_vosk)
        name = (
            Path(self.vosk_model_path).name
            if self.vosk_model_path
            else tr("Choose a model folder")
        )
        bind(self.vosk_model_label, "setText", name)
        bind(
            self.vosk_model_button,
            "setToolTip",
            tr(
                "Choose a custom Vosk folder containing am, conf and graph. To download a supported model, open Models. The model determines the spoken language."
            ),
        )
        self.vosk_model_label.setToolTip(self.vosk_model_path)

    def choose_vosk_model(self):
        path = W.QFileDialog.getExistingDirectory(
            self, tr("Select an extracted Vosk model"), self.vosk_model_path
        )
        if not path:
            return
        from .vosk_speech import validate_model_path

        try:
            validate_model_path(path)
        except ValueError as exc:
            self.error(str(exc))
            return
        self.vosk_model_path = path
        self.settings.setValue("vosk_model_path", path)
        self.update_asr_controls()

    def asr_options(self):
        return dict(
            backend=self.asr_backend.currentData(), model_path=self.vosk_model_path
        )

    def transcribe(self):
        if self.job or self.source is None:
            return
        if self.transcribe_all.isChecked():
            return self.transcribe_found_regions()
        if not self.selection or self.source is None:
            return
        a, b = self.processing_range()
        region_index = self.region_index

        def completed(response, output):
            self.transcript.setPlainText(response["text"])
            if self._narrow_results:
                self.results_tabs.setCurrentWidget(self.transcript_box)
            self.transcript_segments = [
                dict(s, start=s["start"] + a / self.rate, end=s["end"] + a / self.rate)
                for s in response["segments"]
            ]
            if 0 <= region_index < len(self.regions):
                self.regions[region_index].text = response["text"]
                self._transcript_region = self.regions[region_index]
                self._transcript_region.segments = self.transcript_segments
            response["message"] = tr(
                "Transcription complete. Language: {v0}.", v0=response["language"]
            )
            if response.get("review_count"):
                response["message"] += tr(
                    " Listen to review: {v0}.", v0=response["review_count"]
                )

        self.run_job(
            {
                "action": "transcribe",
                "rate": self.rate,
                "model": self.asr_model.currentText(),
                "language": self.language.currentData(),
                **self.asr_options(),
            },
            tr("Transcribing the selected fragment…"),
            completed,
            self.selected_audio()[a:b],
        )

    def transcribe_found_regions(self, regions=None):
        regions = list(self.regions if regions is None else regions)
        if not regions or self.source is None or self.job:
            return
        received = set()
        channel = self.channel.currentText()
        track = self.a_b.currentText()

        def progress(record):
            index = record["index"]
            if index in received:
                return
            if not received:
                self._transcript_region = None
                self.transcript_segments = []
                heading = tr("Transcription run · {v0} · {v1}", v0=track, v1=channel)
                cursor = self.transcript.textCursor()
                cursor.movePosition(G.QTextCursor.MoveOperation.End)
                cursor.insertText(
                    ("\n\n" if self.transcript.toPlainText() else "") + heading + "\n"
                )
            received.add(index)
            text = record["text"] or tr("[No speech recognized]")
            if not record["ok"]:
                text = tr("[Recognition failed: {v0}]", v0=record["error"])
            else:
                regions[index].text = record["text"]
                regions[index].segments = record["segments"]
                self.transcript_segments.extend(record["segments"])
            caption = tr("[{v0:.3f}–{v1:.3f} s]", v0=record["start"], v1=record["end"])
            cursor = self.transcript.textCursor()
            cursor.movePosition(G.QTextCursor.MoveOperation.End)
            cursor.insertText("\n" + caption + "\n" + text + "\n")
            self.transcript.setTextCursor(cursor)
            self.transcript.ensureCursorVisible()
            self.progress.setValue(record["completed"])
            bind(
                self.message,
                "setText",
                tr(
                    "Recognized {v0} of {v1} fragments. Completed text is kept on cancellation.",
                    v0=record["completed"],
                    v1=record["total"],
                ),
            )
            if self._narrow_results:
                self.results_tabs.setCurrentWidget(self.transcript_box)

        def completed(response, output):
            # Also consume the final response, without duplicating streamed text.
            for record in response["regions"]:
                progress(record)
            response["message"] = tr(
                "Batch complete: {v0} fragments, {v1} errors.",
                v0=len(received),
                v1=response["errors"],
            )

        self.run_job(
            dict(
                action="transcribe",
                rate=self.rate,
                model=self.asr_model.currentText(),
                language=self.language.currentData(),
                regions=[r.as_dict() for r in regions],
                **self.asr_options(),
            ),
            tr("Loading the model for all speech fragments…"),
            completed,
            self.selected_audio(),
            on_progress=progress,
        )

    def seek(self, seconds):
        self.player.pause()
        self.timeline.cursor = seconds

    def switch_track(self):
        playing = self.player.playing
        self.player.pause()
        if playing:
            self.toggle_play()

    def toggle_play(self):
        if self.player.playing:
            self.pause()
        else:
            self.play()

    def pause(self):
        if not self.playback_available():
            return
        if self.player.stream is not None:
            self.player.pause()
            self.timeline.cursor = self.player.position / self.rate
        else:
            self.player.pause()
        self.timeline.update()

    def play(self):
        if not self.playback_available():
            return
        if self.player.playing:
            return
        a, b = self.processing_range()
        start = round(self.timeline.cursor * self.rate)
        if not a <= start < b:
            start = a
        try:
            self.player.play(self.selected_audio(), self.rate, start, b)
        except Exception as exc:
            self.error(tr("Could not open the playback device: {v0}", v0=exc))

    def play_selection(self):
        if self.selection:
            self.player.pause()
            self.timeline.cursor = self.selection[0]
            self.toggle_play()

    def stop(self):
        self.player.pause()
        self.timeline.cursor = self.selection[0] if self.selection else 0.0
        self.timeline.update()

    def tick(self):
        if self.player.stream is not None:
            self.timeline.cursor = self.player.position / self.rate
            self.timeline.update()
        self.pause_button.setEnabled(self.playback_available() and self.player.playing)
        t = self.timeline.cursor
        bind(self.clock, "setText", f"{int(t // 60):02}:{t % 60:06.3f}")

    def export_audio(self):
        if self.source is None or self.job:
            return
        a, b = self.processing_range()
        name = (
            Path(self.path).stem
            + ("_fragment" if self.selection else "_restored")
            + ".wav"
        )
        path, _ = W.QFileDialog.getSaveFileName(
            self,
            tr("Save active track / selection"),
            str(Path(self.path).with_name(name)),
            "WAV (*.wav);;FLAC (*.flac);;OGG (*.ogg)",
        )
        if not path:
            return
        if Path(path).resolve() == Path(self.path).resolve():
            return self.error(
                tr("The original file is protected. Choose another name.")
            )
        self.run_job(
            {"action": "export", "path": path, "rate": self.rate},
            tr("Exporting audio…"),
            lambda *_: None,
            self.active()[a:b],
        )

    def write_text(self, title, extension, content):
        path, _ = W.QFileDialog.getSaveFileName(
            self,
            title,
            "transcript." + extension,
            f"{extension.upper()} (*.{extension})",
        )
        if path:
            try:
                if self.path and Path(path).resolve() == Path(self.path).resolve():
                    raise ValueError(
                        tr("The original file is protected. Choose another name.")
                    )
                write_text_atomic(path, content)
                bind(self.message, "setText", tr("Saved: {v0}", v0=path))
            except (OSError, ValueError) as exc:
                self.error(str(exc))

    def export_text(self):
        self.write_text(tr("Save text"), "txt", self.transcript.toPlainText())

    def export_srt(self):
        def stamp(seconds):
            ms = round(seconds * 1000)
            return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

        body = "\n\n".join(
            f"{i + 1}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}"
            for i, s in enumerate(self.transcript_segments)
        )
        self.write_text(
            tr("Save subtitles with original recording timestamps"), "srt", body + "\n"
        )

    def export_regions(self):
        data = {
            "schema": "voxloom.regions.v1",
            "source": self.path,
            "rate": self.rate,
            "frames": len(self.source),
            "speech_channel": self._channel,
            "regions": [r.as_dict() for r in self.regions],
            "events": self.events,
            "event_analysis": self.event_analysis,
        }
        self.write_text(
            tr("Save speech regions and events"),
            "json",
            json.dumps(data, ensure_ascii=False, indent=2),
        )

    def models(self):
        from .model_manager import show_model_manager

        show_model_manager(self)

    def install_models(self, dialog=None):
        if self.job:
            return
        paths, _ = W.QFileDialog.getOpenFileNames(
            self,
            tr("Select VoxLoom model packs from GitHub Releases"),
            "",
            "VoxLoom model packs (*.zip)",
        )
        if not paths:
            return
        if dialog is not None:
            dialog.accept()
        self.run_job(
            {"action": "install_models", "paths": paths},
            tr("Checking and installing models…"),
            lambda *_: None,
        )

    def dragEnterEvent(self, event):
        if (
            not self.job
            and event.mimeData().hasUrls()
            and event.mimeData().urls()[0].isLocalFile()
        ):
            event.acceptProposedAction()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_density()

    def dropEvent(self, event):
        if not self.job:
            self.load_path(event.mimeData().urls()[0].toLocalFile())

    def closeEvent(self, event):
        self.player.pause()
        if self.job:
            self.job.cancel()
            self.job.process.waitForFinished(3000)
        event.accept()
