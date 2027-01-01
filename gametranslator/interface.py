"""Desktop shell, preferences and first-run experience."""
from pathlib import Path
import sys

from PySide6.QtCore import Qt, QUrl, QTimer
from PySide6.QtGui import QColor, QDesktopServices, QPalette
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QComboBox, QFileDialog, QFrame,
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QColorDialog, QFontDialog, QInputDialog, QPlainTextEdit, QProgressBar, QPushButton, QTabWidget, QVBoxLayout, QWidget)

from .i18n import set_language, tr
from .diagnostics import event, status_event
from .log_dialog import LogDialog
from .model_manager import locate_model, model_ready
from .model_locations import load_locations, remember_model
from .paths import data_root, resource_root
from .preferences import DEFAULTS, load_preferences, save_preferences
from .services import Services
from .ui import Control
from .updates import REPOSITORY, VERSION


def apply_appearance(app, prefs):
    set_language(prefs["language"])
    app.setStyleSheet("")
    app.setStyle("Fusion")
    palette = app.style().standardPalette()
    dark = prefs["theme"] == "dark"
    colors = ({
        QPalette.Window: "#19212f", QPalette.WindowText: "#edf3ff",
        QPalette.Base: "#121b29", QPalette.AlternateBase: "#243145",
        QPalette.Text: "#edf3ff", QPalette.Button: "#273448",
        QPalette.ButtonText: "#edf3ff", QPalette.ToolTipBase: "#273448",
        QPalette.ToolTipText: "#edf3ff", QPalette.Highlight: "#427bd5",
        QPalette.HighlightedText: "#ffffff", QPalette.Link: "#94beff",
    } if dark else {
        QPalette.Window: "#f1f5fa", QPalette.WindowText: "#18263b",
        QPalette.Base: "#ffffff", QPalette.AlternateBase: "#e5edf7",
        QPalette.Text: "#18263b", QPalette.Button: "#ffffff",
        QPalette.ButtonText: "#23344d", QPalette.ToolTipBase: "#ffffff",
        QPalette.ToolTipText: "#18263b", QPalette.Highlight: "#2865bf",
        QPalette.HighlightedText: "#ffffff", QPalette.Link: "#235eae",
    })
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        palette.setColor(QPalette.Disabled, role, QColor("#8994a5" if dark else "#778397"))
    app.setPalette(palette)
    card_start, card_end, border = (("#324965", "#222d43", "#435674") if dark
                                    else ("#e3efff", "#f8faff", "#c4d6ed"))
    surface, field, text = (("#202c3e", "#151f30", "#edf3ff") if dark
                            else ("#ffffff", "#ffffff", "#18263b"))
    hover = "#35465e" if dark else "#e5efff"
    muted = "#b4c6df" if dark else "#465d7b"
    # Popup rows must not inherit the field colour as their highlight, or the
    # label turns white-on-white in the light theme.
    selection, selection_text = ("#427bd5", "#ffffff") if dark else ("#2865bf", "#ffffff")
    app.setStyleSheet(f"""
        QFrame#heroCard {{
            background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {card_start},stop:1 {card_end});
            border: 1px solid {border}; border-radius: 16px;
        }}
        QLabel#heroTitle, QLabel#heroSubtitle {{ background: transparent; border: none; }}
        QLabel#brandMark {{ background: #3569bb; color: white; border-radius: 12px;
            font-size: 19px; font-weight: 700; }}
        QLabel#heroTitle {{ color: {text}; font-size: 23px; font-weight: 600; }}
        QLabel#heroSubtitle {{ color: {muted}; font-size: 12px; }}
        QTabWidget::pane {{ background: {surface}; border: 1px solid {border}; border-radius: 12px; }}
        QTabBar::tab {{ padding: 9px 17px; margin: 2px; border-radius: 8px; color: {text}; }}
        QTabBar::tab:selected {{ background: {hover}; font-weight: 600; }}
        QTabBar::tab:hover {{ background: {hover}; }}
        QPushButton {{ padding: 7px 11px; border: 1px solid {border}; border-radius: 8px; }}
        QPushButton:hover {{ background: {hover}; }}
        QPushButton:pressed {{ background: {border}; }}
        QPushButton#primaryAction {{ background: #3569bb; color: white; border: 1px solid #3569bb; }}
        QPushButton#primaryAction:hover {{ background: #2858a5; }}
        QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 4px;
            border: 1px solid {border}; background: {field}; }}
        QCheckBox::indicator:checked {{ background: #3569bb; border: 2px solid #82a8e5; }}
        QLineEdit, QSpinBox {{ background: {field}; border: 1px solid {border};
            border-radius: 7px; padding: 5px 7px; }}
        QLineEdit:focus, QSpinBox:focus {{ border: 1px solid #487fd0; }}
        QComboBox {{ border: 1px solid {border}; border-radius: 7px; padding: 5px 7px; }}
        QComboBox:focus {{ border: 1px solid #487fd0; }}
        QComboBox QListView {{ background: {field}; border: 1px solid {border};
            selection-background-color: {selection}; selection-color: {selection_text}; }}
    """)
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
        layout.addWidget(QLabel("Updates are checked on every launch · بررسی نسخه در هر اجرا"))
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Save · ذخیره")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancel · انصراف")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        return {"language": ("en", "fa")[self.language.currentIndex()],
                "theme": ("light", "dark")[self.theme.currentIndex()],
                "check_updates": True}


class DesktopControl(Control):
    def __init__(self, prefs):
        super().__init__()
        self.prefs = dict(prefs)
        self.low_cpu.setChecked(prefs.get("low_power", True))
        self.low_cpu.toggled.connect(self.set_low_power)
        self.services = Services(self)
        self.services.progress.connect(self.download_progress)
        self.services.transfer.connect(self.transfer_progress)
        self.services.downloaded.connect(self.download_finished)
        self.services.updates.connect(self.update_finished)
        self.downloading = False
        self.checking = False
        self.setMinimumSize(650, 460)
        self.resize(790, 540)
        self.start.setObjectName("primaryAction")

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
        self.history_items = []
        self._last_history_ident = None
        history_page = QWidget()
        history_layout = QVBoxLayout(history_page)
        self.history_view = QPlainTextEdit()
        self.history_view.setReadOnly(True)
        history_layout.addWidget(self.history_view)
        self.clear_history = QPushButton("Clear history")
        self.clear_history.clicked.connect(self.clear_dialogue_history)
        history_layout.addWidget(self.clear_history)
        tabs.addTab(history_page, "Dialogue history")
        developer_page = QWidget()
        developer_layout = QVBoxLayout(developer_page)
        self.metrics_label = QLabel("Waiting for listening metrics")
        self.metrics_label.setWordWrap(True)
        developer_layout.addWidget(self.metrics_label)
        developer_layout.addWidget(QLabel("Metrics refresh every 3 seconds while listening."))
        developer_layout.addStretch()
        tabs.addTab(developer_page, "Developer")
        self.bridge.metrics.connect(self.show_metrics)
        style_actions = QHBoxLayout()
        for title, callback in (("Subtitle font", self.choose_font), ("Text color", self.choose_text_color),
                                ("Background color", self.choose_background_color)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            style_actions.addWidget(button)
        pages[2][0].addLayout(style_actions)
        self.add_groq_button = QPushButton("Add Groq key")
        self.add_groq_button.clicked.connect(self.add_groq_key)
        pages[1][0].addWidget(self.add_groq_button)
        self.auto_hint = QLabel("Automatic selection tests Google Web and configured API providers with a sample phrase. Online tests may use quota.")
        self.auto_hint.setWordWrap(True)
        pages[1][0].addWidget(self.auto_hint)
        self.page_forms = [form for _, form in pages]
        self.row_fields = [field for _, field in rows]
        hint = QLabel("Model downloads are optional. Choose an engine, then download or select its folder.")
        hint.setWordWrap(True)
        pages[0][0].addWidget(hint)
        self.download_button = QPushButton("Download selected model")
        self.download_button.clicked.connect(self.download_selected)
        actions = QHBoxLayout()
        actions.addWidget(self.download_button)
        self.existing_button = QPushButton("Use existing model file")
        self.existing_button.clicked.connect(self.import_existing)
        actions.addWidget(self.existing_button)
        actions.addStretch()
        pages[0][0].addLayout(actions)
        for page_layout, _ in pages:
            page_layout.addStretch()
        layout.insertWidget(0, tabs)
        hero = QFrame()
        hero.setObjectName("heroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(16, 12, 16, 12)
        hero_layout.setSpacing(13)
        mark = QLabel("GT")
        mark.setObjectName("brandMark")
        mark.setFixedSize(48, 48)
        mark.setAlignment(Qt.AlignCenter)
        hero_layout.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        heading = QLabel("GameTranslator")
        heading.setObjectName("heroTitle")
        subtitle = QLabel("Live English to Persian subtitles")
        subtitle.setObjectName("heroSubtitle")
        titles.addWidget(heading)
        titles.addWidget(subtitle)
        hero_layout.addLayout(titles)
        hero_layout.addStretch()
        layout.insertWidget(0, hero)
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
        self.logs_button = QPushButton("Application logs")
        self.logs_button.clicked.connect(self.open_logs)
        footer.addWidget(self.logs_button)
        footer.addStretch()
        footer.addWidget(QLabel(VERSION))
        layout.addLayout(footer)
        self.download_bar = QProgressBar()
        self.download_bar.setRange(0, 1000)
        self.download_bar.hide()
        layout.insertWidget(layout.count() - 1, self.download_bar)

        saved = load_locations()
        defaults = {
            "peel": [resource_root() / "native" / "peel-listen-1", data_root() / "models" / "peel-listen-1"],
            "tiny": [resource_root() / "native" / "tiny-models", data_root() / "models" / "tinyasr"],
        }
        for engine, field in (("peel", self.peel_models), ("tiny", self.models)):
            candidates = ([Path(saved[engine])] if isinstance(saved.get(engine), str) else []) + defaults[engine]
            found = next((path for candidate in candidates if (path := locate_model(engine, candidate)) is not None), None)
            fallback = candidates[0] if isinstance(saved.get(engine), str) else defaults[engine][-1]
            field.setText(str(found or fallback))
        self.asr_engine.setCurrentIndex(0)
        self._visibility_ready = True
        self.update_visibility()
        self.offline_fallback.toggled.connect(self.update_visibility)
        self.capture_labels()
        self.refresh_labels()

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

    def show_metrics(self, values):
        mode = tr("Reduced drafts") if values["low"] else tr("Normal")
        self.metrics_label.setText(
            f'ASR: {values["asr_ms"]:.1f} ms/chunk  ·  RTF: {values["rtf"]:.2f}\n'
            f'{tr("Translation")}: {values["translation_ms"]:.0f} ms\n'
            f'{tr("Audio queue")}: {values["queue"]}  ·  {tr("Mode")}: {mode}')

    def receive_subtitle(self, ident, text, final):
        super().receive_subtitle(ident, text, final)
        if final and text.strip():
            if self.history_items and self._last_history_ident == ident:
                self.history_items[-1] = (ident, text)
            else:
                self.history_items.append((ident, text))
            self.history_items = self.history_items[-200:]
            self._last_history_ident = ident
            self.history_view.setPlainText("\n".join(item[1] for item in self.history_items))
            self.history_view.verticalScrollBar().setValue(self.history_view.verticalScrollBar().maximum())

    def clear_dialogue_history(self):
        self.history_items.clear()
        self._last_history_ident = None
        self.history_view.clear()

    def add_groq_key(self):
        group, ok = QInputDialog.getText(self, tr("Add Groq key"), tr("Organization label"))
        if not ok or not group.strip() or any(char in group for char in "|;"):
            return
        key, ok = QInputDialog.getText(self, tr("Add Groq key"), tr("API key"), QLineEdit.Password)
        if not ok or not key.strip() or ";" in key:
            return
        current = self.groq_keys.text().strip().rstrip(";")
        self.groq_keys.setText((current + ";" if current else "") + group.strip() + "|" + key.strip())

    def choose_font(self):
        from PySide6.QtGui import QFont
        font, ok = QFontDialog.getFont(QFont(self.overlay.font_family, self.overlay.font_size), self)
        if ok:
            self.overlay.font_family = font.family()
            self.size.setValue(font.pointSize())
            self.overlay.save()
            self.overlay.update()

    def choose_text_color(self):
        self.choose_overlay_color("text_color")

    def choose_background_color(self):
        self.choose_overlay_color("background_color")

    def choose_overlay_color(self, attribute):
        color = QColorDialog.getColor(QColor(getattr(self.overlay, attribute)), self)
        if color.isValid():
            setattr(self.overlay, attribute, color.name())
            self.overlay.save()
            self.overlay.update()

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

    def model_field(self, engine):
        return self.peel_models if engine == "peel" else self.models

    def accept_model(self, engine, selected):
        found = locate_model(engine, selected)
        if found is None:
            QMessageBox.warning(self, tr("Incomplete model"),
                tr("Required files were not found. Select the model folder or a file inside it."))
            return False
        try:
            remember_model(engine, found)
        except OSError as exc:
            QMessageBox.warning(self, tr("Could not save model location"), str(exc))
            return False
        self.model_field(engine).setText(str(found))
        self.set_status("Model ready")
        return True

    def import_existing(self):
        engine, folder = self.selected_model()
        start = str(folder if folder.is_dir() else Path.home())
        selected, _ = QFileDialog.getOpenFileName(self, tr("Select a speech model file"), start,
            tr("Speech model files (*.onnx *.gz *.txt *.vocab *.cfg);;All files (*)"))
        if selected:
            self.accept_model(engine, selected)

    def browse(self, field, file=False):
        if file:
            selected, _ = QFileDialog.getOpenFileName(self, tr("Select GGUF model"), field.text(),
                                                      tr("GGUF models (*.gguf)"))
            if selected:
                field.setText(selected)
            return
        engine = "peel" if field is self.peel_models else "tiny"
        start = Path(field.text())
        selected = QFileDialog.getExistingDirectory(self, tr("Select model folder"),
            str(start if start.is_dir() else Path.home()))
        if selected:
            self.accept_model(engine, selected)

    def update_visibility(self, *_):
        listening, translation, _ = self.page_forms
        listening.setRowVisible(self.row_fields[1], self.asr_engine.currentIndex() == 0)
        listening.setRowVisible(self.row_fields[2], self.asr_engine.currentIndex() == 1)
        backend = self.backend.currentIndex()
        self.add_groq_button.setVisible(backend in (3, 4))
        self.auto_hint.setVisible(backend == 4)
        for index, visible in {3: backend in (0, 4) or (backend == 2 and self.offline_fallback.isChecked()),
                               6: backend in (1, 4), 7: backend in (3, 4), 8: backend in (3, 4),
                               9: backend == 2}.items():
            translation.setRowVisible(self.row_fields[index], visible)

    def set_status(self, message):
        status_event(message)
        self._status_message = message
        self.status.setText(tr(message))

    def open_preferences(self):
        dialog = PreferencesDialog(self.prefs, self)
        if dialog.exec() == QDialog.Accepted:
            self.prefs = {**self.prefs, **dialog.values()}
            save_preferences(self.prefs)
            apply_appearance(QApplication.instance(), self.prefs)
            self.refresh_labels()

    def set_low_power(self, enabled):
        self.prefs["low_power"] = enabled
        try:
            save_preferences(self.prefs)
        except OSError:
            event("Could not save low-power preference")
        if self.pipeline:
            self.pipeline.low_cpu = enabled

    def open_logs(self):
        LogDialog(self).exec()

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
        event("Model download started: " + engine)
        self.download_bar.setValue(0)
        self.download_bar.show()
        self.download_button.setProperty("originalText", "Cancel download")
        self.download_button.setText(tr("Cancel download"))
        self.asr_engine.setEnabled(False)
        self.set_status("Downloading model…")
        self.services.download(engine, folder)

    def download_progress(self, name):
        self.status.setText(tr("Downloading model…") + " " + name)

    def transfer_progress(self, name, completed, count, received, total):
        fraction = min(1, received / total) if total else 0
        self.download_bar.setValue(int(1000 * (completed + fraction) / max(1, count)))
        size = f" · {received / 1048576:.1f} MiB" if received else ""
        self.download_bar.setFormat(f"{completed}/{count} · {name}{size}")

    def download_finished(self, ok, error):
        self.downloading = False
        self.download_bar.hide()
        event("Model download completed" if ok else "Model download stopped or failed")
        self.download_button.setProperty("originalText", "Download selected model")
        self.download_button.setText(tr("Download selected model"))
        self.download_button.setEnabled(True)
        self.asr_engine.setEnabled(True)
        if ok:
            engine, folder = self.selected_model()
            self.accept_model(engine, folder)
        self.set_status("Model ready" if ok else error)
        if getattr(self, "_close_after_download", False):
            self.close()

    def start_pipeline(self):
        if not self.pipeline:
            self._last_history_ident = None
        engine, folder = self.selected_model()
        if self.downloading or not model_ready(engine, folder):
            self.set_status("Select a model folder or download the selected speech model first.")
            return
        if not self.accept_model(engine, folder):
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
        event("Update check started")
        self.update_button.setEnabled(False)
        self.services.update(manual)

    def update_finished(self, release, error, manual):
        self.checking = False
        self.update_button.setEnabled(True)
        if error:
            event("Update check failed")
            if manual:
                QMessageBox.information(self, tr("Check for updates"), tr("Update check failed"))
            return
        event("Update check completed")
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
    event("Application started")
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
    QTimer.singleShot(0, lambda: window.check_updates(False))
    app.aboutToQuit.connect(lambda: event("Application closed"))
    return app.exec()
