"""Run a read-only assessment of the timeline selection and review the excerpts."""

from PyQt6 import QtCore as C
from PyQt6 import QtWidgets as W

from .i18n import tr
from .intelligibility import MODEL
from .model_downloads import ready
from .model_manager import show_model_manager


def start_assessment(window):
    if window.source is None or window.job:
        return
    if not ready(MODEL):
        show_model_manager(window, MODEL)
        return
    start, end = window.processing_range()
    channels = window.channel_slice()
    first_channel = window.channel.currentData() or 1
    offset = start / window.rate
    comparison = (
        window.result[start:end, channels] if window.result is not None else None
    )

    def completed(report, _):
        show_report(window, report["channels"], first_channel, offset)

    window.run_job(
        {"action": "intelligibility", "rate": window.rate},
        tr("Estimating speech intelligibility…"),
        completed,
        window.source[start:end, channels],
        comparison=comparison,
    )


def show_report(window, channels, first_channel, offset):
    dialog = W.QDialog(window)
    dialog.setWindowTitle(tr("Speech intelligibility"))
    layout = W.QVBoxLayout(dialog)
    guide = W.QLabel(
        tr(
            "SQUIM estimates STOI on a scale of 0 to 1. Higher scores suggest clearer speech. "
            "The score does not measure the percentage of words understood."
        )
    )
    guide.setWordWrap(True)
    layout.addWidget(guide)
    paired = len(channels[0]["medians"]) == 2
    labels = [tr("Channel"), tr("Excerpt"), tr("A · Original")]
    if paired:
        labels.extend([tr("B · Processed"), tr("Change (B − A)")])
    table = W.QTableWidget(0, len(labels))
    table.setHorizontalHeaderLabels(labels)
    table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().hide()
    layout.addWidget(table)
    locations = {}

    def add_row(channel, label, scores):
        row = table.rowCount()
        table.insertRow(row)
        cells = [
            str(channel),
            label,
            *["—" if s is None else f"{s:.3f}" for s in scores],
        ]
        if paired:
            cells.append("—" if None in scores else f"{scores[1] - scores[0]:+.3f}")
        for column, value in enumerate(cells):
            table.setItem(row, column, W.QTableWidgetItem(value))
        return row

    for channel, record in enumerate(channels, first_channel):
        rows = record["excerpts"]
        summary = (
            tr("Median ({count} excerpts)", count=len(rows))
            if rows
            else tr("Insufficient detected speech")
        )
        add_row(channel, summary, record["medians"])
        for excerpt in rows:
            start, end = offset + excerpt["start"], offset + excerpt["end"]
            row = add_row(
                channel,
                tr("{start:.2f}–{end:.2f} s", start=start, end=end),
                excerpt["scores"],
            )
            locations[row] = (channel, start, end)
    table.resizeColumnsToContents()
    table.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.ResizeMode.Stretch)
    hint = W.QLabel(
        tr(
            "A dash means there was too little usable speech for a score. "
            "A median requires a score for every sampled excerpt on that track. "
            "Select an excerpt to review it on the timeline."
        )
    )
    hint.setWordWrap(True)
    layout.addWidget(hint)
    buttons = W.QDialogButtonBox()
    select = buttons.addButton(
        tr("Select excerpt"), W.QDialogButtonBox.ButtonRole.ActionRole
    )
    close = buttons.addButton(tr("Close"), W.QDialogButtonBox.ButtonRole.RejectRole)
    close.clicked.connect(dialog.reject)
    select.setEnabled(False)
    table.itemSelectionChanged.connect(
        lambda: select.setEnabled(table.currentRow() in locations)
    )

    def select_excerpt():
        location = locations.get(table.currentRow())
        if location is not None:
            channel, start, end = location
            if window.source.shape[1] > 1:
                window.channel.setCurrentIndex(window.channel.findData(channel))
            window.select_range(start, end)
            dialog.accept()

    select.clicked.connect(select_excerpt)
    table.cellDoubleClicked.connect(lambda *_: select_excerpt())
    layout.addWidget(buttons)
    dialog.resize(
        C.QSize(710, 440).boundedTo(
            window.screen().availableGeometry().size() - C.QSize(32, 48)
        )
    )
    try:
        dialog.exec()
    finally:
        dialog.deleteLater()
