"""Desktop shell, preferences and first-run experience."""
from pathlib import Path
import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPalette
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QComboBox,
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTabWidget, QVBoxLayout, QWidget)

from .i18n import set_language, tr
from .model_manager import model_ready
from .paths import data_root, resource_root
from .preferences import DEFAULTS, load_preferences, save_preferences
from .services import Services
from .ui import Control
from .updates import REPOSITORY, VERSION


def apply_appearance(app, prefs):
    set_language(prefs["language"])
    app.setStyle("Fusion")
    palette = app.style().standardPalette()
    if prefs["theme"] == "dark":
        colors = {
            QPalette.Window: "#252831", QPalette.WindowText: "#e9edf5",
            QPalette.Base: "#191c24", QPalette.AlternateBase: "#303440",
            QPalette.Text: "#e9edf5", QPalette.Button: "#343946",
            QPalette.ButtonText: "#e9edf5", QPalette.ToolTipBase: "#303440",
            QPalette.ToolTipText: "#e9edf5", QPalette.Highlight: "#487bd1",
            QPalette.HighlightedText: "#ffffff", QPalette.Link: "#8ab4ff",
        }
        for role, color in colors.items():
            palette.setColor(role, QColor(color))
        palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#828897"))
        palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#828897"))
    app.setPalette(palette)
    app.setLayoutDirection(Qt.RightToLeft if prefs["language"] == "fa" else Qt.LeftToRight)


class PreferencesDialog(QDialog):
    def __init__(self, prefs, parent=None, first_run=False):
        super().__init__(parent)
        self.setWindowTitle("GameTranslator · تنظیمات / Preferences")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        title = QLabel("Welcome · خوش آمدید" if first_run else "Preferences · تنظیمات")
        title.setStyleSheet("font-size: 18px; font-weight: 600;")
        layout.addWidget(title)
        form = QFormLayout()
        layout.addLayout(form)
        self.language = QComboBox()
        self.language.addItems(["English", "فارسی"])
        self.language.setCurrentIndex(int(prefs["language"] == "fa"))
        form.addRow("Language · زبان", self.language)
        self.theme = QComboBox()
        self.theme.addItems(["Light · روشن", "Dark · تیره"])
        self.theme.setCurrentIndex(int(prefs["theme"] == "dark"))
        form.addRow("Theme · پوسته", self.theme)
        self.updates = QCheckBox("Check for updates on startup · بررسی نسخه هنگام اجرا")
        self.updates.setChecked(prefs["check_updates"])
        layout.addWidget(self.updates)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Save · ذخیره")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancel · انصراف")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return {"language": ("en", "fa")[self.language.currentIndex()],
                "theme": ("light", "dark")[self.theme.currentIndex()],
                "check_updates": self.updates.isChecked()}


class DesktopControl(Control):
    def __init__(self, prefs):
        super().__init__()
        self.prefs = prefs
        self.services = Services(self)
        self.services.progress.connect(self.download_progress)
        self.services.downloaded.connect(self.download_finished)
        self.services.updates.connect(self.update_finished)
        self.downloading = False
        self.checking = False
        self.setMinimumSize(570, 410)
        self.resize(740, 490)

        # Move the existing controls into focused pages.
        layout = self.layout()
        form = layout.itemAt(0).layout()
        rows = []
        while form.rowCount():
            row = form.takeRow(0)
            label = row.labelItem.widget() if row.labelItem else None
            field = row.fieldItem.widget() if row.fieldItem else None
            rows.append((label, field))
        layout.takeAt(0)
        tabs = QTabWidget()
        pages = []
        for name in ("Listening", "Translation", "Overlay"):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_form = QFormLayout()
            page_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
            page_layout.addLayout(page_form)
            pages.append((page_layout, page_form))
            tabs.addTab(page, name)
        for index, (label, field) in enumerate(rows):
            page_index = 0 if index in (0, 1, 2, 10, 11, 12) else 2 if index >= 13 else 1
            target = pages[page_index][1]
            if label:
                target.addRow(label, field)
            else:
                target.addRow(field)
        self.page_forms = [form for _, form in pages]
        self.row_fields = [field for _, field in rows]
        hint = QLabel("Model downloads are optional. Choose an engine, then download or select its folder.")
        hint.setWordWrap(True)
        pages[0][0].addWidget(hint)
        self.download_button = QPushButton("Download selected model")
        self.download_button.clicked.connect(self.download_selected)
        pages[0][0].addWidget(self.download_button)
        for page_layout, _ in pages:
            page_layout.addStretch()
        layout.insertWidget(0, tabs)
        heading = QLabel("GameTranslator")
        heading.setStyleSheet("font-size: 23px; font-weight: 600;")
        layout.insertWidget(0, heading)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)
        footer = QHBoxLayout()
        self.preferences_button = QPushButton("Preferences")
        self.preferences_button.clicked.connect(self.open_preferences)
        self.update_button = QPushButton("Check for updates")
        self.update_button.clicked.connect(lambda: self.check_updates(True))
        self.star_button = QPushButton("Star on GitHub")
        self.star_button.clicked.connect(lambda: self.open_url(REPOSITORY))
        self.repo_button = QPushButton("Repository")
        self.repo_button.clicked.connect(lambda: self.open_url(REPOSITORY))
        for button in (self.preferences_button, self.update_button, self.star_button, self.repo_button):
            footer.addWidget(button)
        footer.addStretch()
        footer.addWidget(QLabel(VERSION))
        layout.addLayout(footer)

        peel_dir = resource_root() / "native" / "peel-listen-1"
        tiny_dir = resource_root() / "native" / "tiny-models"
        self.peel_models.setText(str(peel_dir if model_ready("peel", peel_dir) else data_root() / "models" / "peel-listen-1"))
        self.models.setText(str(tiny_dir if model_ready("tiny", tiny_dir) else data_root() / "models" / "tinyasr"))
        self.asr_engine.setCurrentIndex(0)
        self._visibility_ready = True
        self.update_visibility()
        self.offline_fallback.toggled.connect(self.update_visibility)
        self.capture_labels()
        self.refresh_labels()
        if prefs["check_updates"]:
            self.check_updates(False)

    def capture_labels(self):
        for widget in self.findChildren(QLabel) + self.findChildren(QAbstractButton):
            widget.setProperty("originalText", widget.text())
        for widget in self.findChildren(QLineEdit):
            widget.setProperty("originalPlaceholder", widget.placeholderText())
            widget.setLayoutDirection(Qt.LeftToRight)
        for combo in self.findChildren(QComboBox):
            combo.setProperty("originalItems", [combo.itemText(i) for i in range(combo.count())])
        for tabs in self.findChildren(QTabWidget):
            tabs.setProperty("originalTabs", [tabs.tabText(i) for i in range(tabs.count())])

    def refresh_labels(self):
        for widget in self.findChildren(QLabel) + self.findChildren(QAbstractButton):
            original = widget.property("originalText")
            if original is not None:
                widget.setText(tr(original))
        for widget in self.findChildren(QLineEdit):
            widget.setPlaceholderText(tr(widget.property("originalPlaceholder") or ""))
        for combo in self.findChildren(QComboBox):
            blocked = combo.blockSignals(True)
            for i, text in enumerate(combo.property("originalItems") or []):
                combo.setItemText(i, tr(text))
            combo.blockSignals(blocked)
        for tabs in self.findChildren(QTabWidget):
            for i, text in enumerate(tabs.property("originalTabs") or []):
                tabs.setTabText(i, tr(text))
        self.edit.setText(tr("Done editing" if self.edit.isChecked() else "Edit overlay"))
        if hasattr(self, "_status_message"):
            self.status.setText(tr(self._status_message))

    def edit_overlay(self, enabled):
        super().edit_overlay(enabled)
        self.edit.setText(tr("Done editing" if enabled else "Edit overlay"))

    def asr_changed(self, index):
        super().asr_changed(index)
        if getattr(self, "_visibility_ready", False):
            self.update_visibility()

    def backend_changed(self, index):
        super().backend_changed(index)
        if getattr(self, "_visibility_ready", False):
            if index != 0:
                self.translate.setChecked(True)
            self.update_visibility()

    def browse(self, field, file=False):
        from PySide6.QtWidgets import QFileDialog
        if file:
            selected, _ = QFileDialog.getOpenFileName(self, tr("Select GGUF model"), field.text(),
                                                      tr("GGUF models (*.gguf)"))
        else:
            selected = QFileDialog.getExistingDirectory(self, tr("Select model folder"), field.text())
        if selected:
            field.setText(selected)

    def update_visibility(self, *_):
        listening, translation, _ = self.page_forms
        listening.setRowVisible(self.row_fields[1], self.asr_engine.currentIndex() == 0)
        listening.setRowVisible(self.row_fields[2], self.asr_engine.currentIndex() == 1)
        backend = self.backend.currentIndex()
        for index, visible in {3: backend == 0 or (backend == 2 and self.offline_fallback.isChecked()),
                               6: backend == 1, 7: backend == 3, 8: backend == 3,
                               9: backend == 2}.items():
            translation.setRowVisible(self.row_fields[index], visible)

    def set_status(self, message):
        self._status_message = message
        self.status.setText(tr(message))

    def open_preferences(self):
        dialog = PreferencesDialog(self.prefs, self)
        if dialog.exec() == QDialog.Accepted:
            self.prefs = dialog.values()
            save_preferences(self.prefs)
            apply_appearance(QApplication.instance(), self.prefs)
            self.refresh_labels()

    @staticmethod
    def open_url(url):
        QDesktopServices.openUrl(QUrl(url))

    def selected_model(self):
        return ("peel", Path(self.peel_models.text())) if self.asr_engine.currentIndex() == 0 else ("tiny", Path(self.models.text()))

    def download_selected(self):
        if self.downloading:
            self.services.cancel_download()
            return
        if self.pipeline:
            return
        engine, folder = self.selected_model()
        size = "71 MB" if engine == "peel" else "32 MB"
        prompt = (f"Download {size} from Hugging Face to:\n{folder}" if self.prefs["language"] == "en"
                  else f"دانلود {size} از Hugging Face در مسیر زیر؟\n{folder}")
        if QMessageBox.question(self, tr("Download selected model"), prompt) != QMessageBox.Yes:
            return
        self.downloading = True
        self.download_button.setProperty("originalText", "Cancel download")
        self.download_button.setText(tr("Cancel download"))
        self.asr_engine.setEnabled(False)
        self.set_status("Downloading model…")
        self.services.download(engine, folder)

    def download_progress(self, name):
        self.status.setText(tr("Downloading model…") + " " + name)

    def download_finished(self, ok, error):
        self.downloading = False
        self.download_button.setProperty("originalText", "Download selected model")
        self.download_button.setText(tr("Download selected model"))
        self.download_button.setEnabled(True)
        self.asr_engine.setEnabled(True)
        self.set_status("Model ready" if ok else error)
        if getattr(self, "_close_after_download", False):
            self.close()

    def start_pipeline(self):
        engine, folder = self.selected_model()
        if self.downloading or not model_ready(engine, folder):
            self.set_status("Select a model folder or download the selected speech model first.")
            return
        super().start_pipeline()
        if self.pipeline:
            self.download_button.setEnabled(False)

    def finished(self):
        super().finished()
        self.download_button.setEnabled(True)

    def check_updates(self, manual):
        if self.checking:
            return
        self.checking = True
        self.update_button.setEnabled(False)
        self.services.update(manual)

    def update_finished(self, release, error, manual):
        self.checking = False
        self.update_button.setEnabled(True)
        if error:
            if manual:
                QMessageBox.information(self, tr("Check for updates"), tr("Update check failed"))
            return
        if release:
            box = QMessageBox(self)
            box.setWindowTitle(tr("Check for updates"))
            box.setText(tr("A newer release is available") + " · " + release["tag_name"])
            open_button = box.addButton(tr("Open release"), QMessageBox.AcceptRole)
            box.addButton(tr("Close"), QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() == open_button:
                self.open_url(release.get("html_url", REPOSITORY + "/releases"))
        elif manual:
            QMessageBox.information(self, tr("Check for updates"), tr("No newer release found."))

    def closeEvent(self, event):
        if self.downloading:
            self._close_after_download = True
            self.services.cancel_download()
            event.ignore()
            return
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    prefs = load_preferences()
    if prefs is None:
        dialog = PreferencesDialog(DEFAULTS, first_run=True)
        if dialog.exec() != QDialog.Accepted:
            return 0
        prefs = dialog.values()
        save_preferences(prefs)
    apply_appearance(app, prefs)
    window = DesktopControl(prefs)
    window.show()
    return app.exec()
