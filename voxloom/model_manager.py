"""Model downloads with explicit sources, progress and an offline import fallback."""

from html import escape

from PyQt6 import QtCore as C
from PyQt6 import QtGui as G
from PyQt6 import QtWidgets as W

from .i18n import tr
from .model_downloads import catalog, model_path, ready
from .processing import writable_models
from .ui_language import bind


def create_model_manager(window, selected_model=None):
    from .modules import catalog_html

    dialog = W.QDialog(window)
    dialog.setWindowTitle(tr("VoxLoom models"))
    layout = W.QVBoxLayout(dialog)
    intro = W.QLabel(
        tr(
            "Speech intelligibility requires SQUIM Objective. Click Download and install on the selected row, then run Speech intelligibility again."
        )
        if selected_model == "squim-objective"
        else tr(
            "Choose a model and click Download and install. VoxLoom verifies it and makes it available automatically. Interrupted downloads can be resumed. Models stay installed when the app is updated."
        )
    )
    intro.setWordWrap(True)
    layout.addWidget(intro)
    table = W.QTableWidget()
    table.setColumnCount(4)
    table.setHorizontalHeaderLabels(
        [tr("Model"), tr("Installed size"), tr("Status"), tr("Action")]
    )
    sources = catalog()
    table.setRowCount(len(sources))
    table.verticalHeader().hide()
    table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
    table.horizontalHeader().setSectionResizeMode(0, W.QHeaderView.ResizeMode.Stretch)
    for column in (1, 2, 3):
        table.horizontalHeader().setSectionResizeMode(
            column, W.QHeaderView.ResizeMode.ResizeToContents
        )
    hint = tr(
        "Downloads to the models folder shown below. Checks SHA-256 before activation. Cancel keeps partial downloads; click again to resume. Existing models are preserved if a download fails."
    )

    def use_vosk(name):
        path = str(model_path(name, sources[name]))
        window.vosk_model_path = path
        window.settings.setValue("vosk_model_path", path)
        window.asr_backend.setCurrentIndex(window.asr_backend.findData("vosk"))
        window.update_asr_controls()

    def start(name):
        if window.job:
            return
        spec = sources[name]
        dialog.accept()

        def progress(record):
            phase = record.get("phase")
            total = int(record.get("total", 0))
            done = int(record.get("downloaded", 0))
            if phase == "downloading" and total > 0:
                window.progress.setRange(0, 1000)
                window.progress.setValue(min(1000, done * 1000 // total))
                message = tr(
                    "Downloading {name}: {done:.1f} / {total:.1f} MB",
                    name=spec["name"],
                    done=done / 1e6,
                    total=total / 1e6,
                )
            else:
                window.progress.setRange(0, 0)
                message = tr("Checking and activating {name}…", name=spec["name"])
            bind(window.message, "setText", message)

        def completed(response, _):
            if spec.get("backend") == "vosk":
                use_vosk(name)
            elif name.startswith("whisper-"):
                window.asr_backend.setCurrentIndex(
                    window.asr_backend.findData("whisper")
                )
                window.asr_model.setCurrentText(name.removeprefix("whisper-"))
            window.refresh()

        window.run_job(
            {"action": "download_model", "model": name},
            tr("Preparing model download…"),
            completed,
            on_progress=progress,
        )

    for row, (name, spec) in enumerate(sources.items()):
        installed = ready(name, spec)
        item = W.QTableWidgetItem(spec["name"])
        item.setToolTip(tr("Source: {url}", url=spec["source"]))
        table.setItem(row, 0, item)
        table.setItem(
            row,
            1,
            W.QTableWidgetItem(
                tr(
                    "{size:.0f} MB",
                    size=sum(f["bytes"] for f in spec["files"].values()) / 1e6,
                )
            ),
        )
        table.setItem(
            row,
            2,
            W.QTableWidgetItem(tr("Ready") if installed else tr("Not installed")),
        )
        button = W.QPushButton(
            tr("Use / verify")
            if installed and spec.get("backend") == "vosk"
            else tr("Verify / repair")
            if installed
            else tr("Download and install")
        )
        button.setToolTip(hint)
        button.setEnabled(window.job is None)
        button.clicked.connect(lambda _, key=name: start(key))
        table.setCellWidget(row, 3, button)
        table.setRowHeight(row, 42)
    table.setMinimumHeight(160)
    layout.addWidget(table, 2)
    source = W.QLabel()
    source.setObjectName("modelSource")
    source.setWordWrap(True)
    source.setOpenExternalLinks(True)

    def show_source(row, *_):
        if row < 0:
            return
        spec = list(sources.values())[row]
        url = spec["source"]
        source.setText(
            escape(
                tr("Prepared VoxLoom pack (converted encoder)")
                if spec["kind"] == "pack"
                else tr("Original model source")
            )
            + f': <a style="color: #75dfca" href="{escape(url, quote=True)}">{escape(url)}</a>'
        )

    table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
    table.currentCellChanged.connect(show_source)
    table.setCurrentCell(
        list(sources).index(selected_model) if selected_model else 0, 0
    )
    layout.addWidget(source)
    details = W.QTextBrowser()
    details.setOpenExternalLinks(True)
    details.document().setDefaultStyleSheet("a { color: #75dfca; }")
    details.setHtml(catalog_html())
    details.setToolTip(
        tr(
            "Upstream links describe the original models. FlexSED/CLAP uses a prepared VoxLoom pack because its text encoder is converted for the app."
        )
    )
    layout.addWidget(details, 1)
    folder = W.QLabel(tr("Models folder: {path}", path=str(writable_models())))
    folder.setWordWrap(True)
    folder.setTextInteractionFlags(C.Qt.TextInteractionFlag.TextSelectableByMouse)
    layout.addWidget(folder)
    actions = W.QHBoxLayout()
    open_folder = W.QPushButton(tr("Open models folder"))

    def open_models():
        try:
            path = writable_models()
            path.mkdir(parents=True, exist_ok=True)
            G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(path)))
        except OSError as exc:
            window.error(str(exc))

    open_folder.clicked.connect(open_models)
    actions.addWidget(open_folder)
    install = W.QPushButton(tr("Install pack…"))
    install.setToolTip(
        tr(
            "Import a previously downloaded VoxLoom ZIP. Useful when this computer has no internet connection."
        )
    )
    install.setEnabled(window.job is None)
    install.clicked.connect(lambda: window.install_models(dialog))
    actions.addWidget(install)
    close = W.QPushButton(tr("Close"))
    close.clicked.connect(dialog.accept)
    actions.addWidget(close)
    layout.addLayout(actions)
    available = window.screen().availableGeometry().size() - C.QSize(32, 48)
    dialog.resize(C.QSize(940, 720).boundedTo(available))
    return dialog


def show_model_manager(window, selected_model=None):
    dialog = create_model_manager(window, selected_model)
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()
