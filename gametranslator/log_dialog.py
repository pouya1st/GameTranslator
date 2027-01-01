"""View and export the local application event log."""
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QMessageBox,
                               QPlainTextEdit, QPushButton, QVBoxLayout)

from .diagnostics import export_log, read_log
from .i18n import tr


class LogDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Application logs"))
        self.resize(720, 420)
        layout = QVBoxLayout(self)
        self.viewer = QPlainTextEdit()
        self.viewer.setReadOnly(True)
        self.viewer.setLayoutDirection(Qt.LeftToRight)
        layout.addWidget(self.viewer)
        actions = QHBoxLayout()
        export = QPushButton(tr("Export logs"))
        export.clicked.connect(self.export)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.accept)
        actions.addWidget(export)
        actions.addStretch()
        actions.addWidget(close)
        layout.addLayout(actions)
        self.previous = None
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)

    def refresh(self):
        content = read_log()
        if content != self.previous:
            self.previous = content
            self.viewer.setPlainText(content or tr("No logs yet."))
            self.viewer.moveCursor(QTextCursor.End)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("Export logs"), "GameTranslator-logs.txt",
                                               tr("Text files (*.txt)"))
        if path:
            try:
                export_log(path)
            except OSError:
                QMessageBox.warning(self, tr("Export logs"), tr("Could not export logs."))
