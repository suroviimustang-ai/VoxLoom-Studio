"""Let users inspect ambiguous translations before event detection."""

import re

from PyQt6 import QtWidgets as W

from .i18n import tr


class QueryReview(W.QDialog):
    def __init__(self, parent, queries, translated):
        super().__init__(parent)
        self.setWindowTitle(tr("Review sound descriptions"))
        layout = W.QVBoxLayout(self)
        note = W.QLabel(
            tr(
                "CLAP searches with these English descriptions. Common sound terms use a reviewed glossary; other phrases are machine translated and may be wrong. Edit a translation if needed. Your original labels are kept."
            )
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        form = W.QFormLayout()
        layout.addLayout(form)
        self.fields = []
        for original, translated_text in zip(queries, translated, strict=True):
            field = W.QLineEdit(translated_text)
            field.setMaxLength(240)
            caption = W.QLabel(original)
            caption.setWordWrap(True)
            form.addRow(caption, field)
            self.fields.append(field)
        buttons = W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Cancel)
        self.search = buttons.addButton(
            tr("Find events"), W.QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for field in self.fields:
            field.textChanged.connect(self.refresh)
        self.refresh()
        self.resize(
            min(560, self.screen().availableGeometry().width() - 32),
            self.sizeHint().height(),
        )

    def queries(self):
        return [field.text().strip() for field in self.fields]

    def refresh(self):
        self.search.setEnabled(
            all(text and not re.search(r"[А-Яа-яЁё]", text) for text in self.queries())
        )
