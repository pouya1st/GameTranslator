from pathlib import Path
import sys

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from .pipeline import Pipeline
from .overlay import Overlay
from .groq_translate import parse_keys
from .paths import resource_root, settings_file, default_tiny_models
from .model_manager import model_ready


ROOT = resource_root()
DEFAULT_MODELS = default_tiny_models()


class Bridge(QObject):
    subtitle = Signal(int, str, bool)
    sourced_subtitle = Signal(int, str, bool, str)
    connection_notice = Signal(bool, str)
    status = Signal(str)
    done = Signal()
    metrics = Signal(object)


class Control(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GameTranslator")
        self.resize(650, 300)
        self.overlay = Overlay(settings_file())
        self.pipeline = None
        self.bridge = Bridge()
        self.bridge.subtitle.connect(self.receive_subtitle)
        self.bridge.sourced_subtitle.connect(self.receive_sourced_subtitle)
        self.bridge.connection_notice.connect(self.overlay.show_connection_notice)
        self.bridge.status.connect(self.set_status)
        self.bridge.done.connect(self.finished)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.asr_engine = QComboBox()
        self.asr_engine.addItems(["Peel Listen 1 (English, local)", "TinyASR (local)"])
        form.addRow("Speech recognition", self.asr_engine)
        self.peel_models = QLineEdit(str(ROOT / "native" / "peel-listen-1"))
        self.add_path(form, "Peel Listen model folder", self.peel_models)
        self.models = QLineEdit(str(DEFAULT_MODELS))
        self.add_path(form, "TinyASR models", self.models)
        if not (Path(self.peel_models.text()) / "71mb" / "encoder.int8.onnx").is_file():
            self.asr_engine.setCurrentIndex(1)
        self.peel_models.setEnabled(self.asr_engine.currentIndex() == 0)
        self.models.setEnabled(self.asr_engine.currentIndex() == 1)
        self.asr_engine.currentIndexChanged.connect(self.asr_changed)
        self.hymt = QLineEdit(str(Path.home() / "Downloads" / "translate model" / "HY-MT1.5-1.8B-Q8_0.gguf"))
        self.add_path(form, "HY-MT GGUF file", self.hymt, file=True)
        self.translate = QCheckBox("Translate to Persian")
        self.translate.setChecked(Path(self.hymt.text()).is_file())
        form.addRow(self.translate)
        self.backend = QComboBox()
        self.backend.addItems(["Local HY-MT (offline)", "Google Cloud Translation (online)",
                               "Google Web (no API key)", "Groq (online)", "Automatic selection"])
        form.addRow("Translator", self.backend)
        self.google_key = QLineEdit()
        self.google_key.setEchoMode(QLineEdit.Password)
        self.google_key.setPlaceholderText("Google Cloud API key (not saved)")
        self.google_key.setEnabled(False)
        form.addRow("Google API key", self.google_key)
        self.groq_keys = QLineEdit()
        self.groq_keys.setEchoMode(QLineEdit.Password)
        self.groq_keys.setPlaceholderText("org1|key1;org2|key2 (not saved)")
        self.groq_keys.setEnabled(False)
        form.addRow("Groq keys", self.groq_keys)
        self.groq_model = QLineEdit("openai/gpt-oss-20b")
        self.groq_model.setEnabled(False)
        form.addRow("Groq model", self.groq_model)
        self.offline_fallback = QCheckBox("Use offline HY-MT when Google Web fails")
        self.offline_fallback.setEnabled(False)
        form.addRow(self.offline_fallback)
        self.live_drafts = QCheckBox("Show changing live drafts")
        self.live_drafts.setChecked(False)
        form.addRow(self.live_drafts)
        self.refine = QCheckBox("Refine completed sentences with a second translation")
        self.refine.setChecked(False)
        self.refine.setEnabled(False)
        self.live_drafts.toggled.connect(self.refine.setEnabled)
        self.refine.toggled.connect(self.set_refinement)
        form.addRow(self.refine)
        self.backend.currentIndexChanged.connect(self.backend_changed)
        self.low_cpu = QCheckBox("Automatic low-power mode")
        self.low_cpu.setChecked(True)
        form.addRow(self.low_cpu)
        self.size = QSpinBox()
        self.size.setRange(14, 48)
        self.size.setValue(self.overlay.font_size)
        self.size.valueChanged.connect(self.style_changed)
        form.addRow("Subtitle font size", self.size)
        self.opacity = QSpinBox()
        self.opacity.setRange(20, 100)
        self.opacity.setValue(self.overlay.opacity)
        self.opacity.valueChanged.connect(self.style_changed)
        form.addRow("Background opacity (%)", self.opacity)
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        self.start = QPushButton("Start listening")
        self.start.clicked.connect(self.start_pipeline)
        self.stop = QPushButton("Stop")
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_pipeline)
        preview = QPushButton("Preview overlay")
        preview.clicked.connect(lambda: self.overlay.show_text("این یک نمونه زیرنویس فارسی است."))
        self.edit = QPushButton("Edit overlay")
        self.edit.setCheckable(True)
        self.edit.toggled.connect(self.edit_overlay)
        for button in (self.start, self.stop, preview, self.edit):
            buttons.addWidget(button)
        self.status = QLabel("Ready. Preview works without models.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def add_path(self, form, label, field, file=False):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(field)
        browse = QPushButton("Browse")
        browse.clicked.connect(lambda: self.browse(field, file))
        layout.addWidget(browse)
        form.addRow(label, row)

    def browse(self, field, file=False):
        if file:
            selected, _ = QFileDialog.getOpenFileName(self, "Select GGUF model", field.text(), "GGUF models (*.gguf)")
        else:
            selected = QFileDialog.getExistingDirectory(self, "Select model folder", field.text())
        if selected:
            field.setText(selected)

    def style_changed(self):
        self.overlay.font_size = self.size.value()
        self.overlay.opacity = self.opacity.value()
        self.overlay.update()
        self.overlay.save()

    def asr_changed(self, index):
        self.peel_models.setEnabled(index == 0)
        self.models.setEnabled(index == 1)

    def edit_overlay(self, enabled):
        self.edit.setText("Done editing" if enabled else "Edit overlay")
        self.overlay.set_editing(enabled)

    def set_refinement(self, enabled):
        if self.pipeline:
            self.pipeline.refine = enabled

    def backend_changed(self, index):
        online = index != 0
        self.google_key.setEnabled(index in (1, 4))
        self.groq_keys.setEnabled(index in (3, 4))
        self.groq_model.setEnabled(index in (3, 4))
        self.offline_fallback.setEnabled(index == 2)
        if online:
            self.live_drafts.setChecked(False)
        self.live_drafts.setEnabled(not online)

    def receive_subtitle(self, ident, text, final):
        if self.pipeline and self.pipeline.live:
            self.overlay.show_text(ident, text, final)
        elif self.pipeline:
            self.overlay.show_stable(text)

    def receive_sourced_subtitle(self, ident, text, final, source):
        if self.pipeline:
            self.overlay.set_source_badge(source)
            self.receive_subtitle(ident, text, final)

    def set_status(self, message):
        self.status.setText(message)

    def start_pipeline(self):
        if self.pipeline is not None:
            return
        peel = self.asr_engine.currentIndex() == 0
        runtime = ROOT / "native" / "tinyasr.wasm"
        if not peel and not runtime.is_file():
            self.set_status("TinyASR native/tinyasr.wasm is missing.")
            return
        if not model_ready("peel" if peel else "tiny", Path(self.peel_models.text() if peel else self.models.text())):
            self.set_status("Select a model folder or download the selected speech model first.")
            return
        index = self.backend.currentIndex()
        online = self.translate.isChecked() and index != 0
        if online and index == 1 and not self.google_key.text().strip():
            self.set_status("Enter a Google Cloud Translation API key first.")
            return
        if online and (index == 3 or (index == 4 and self.groq_keys.text().strip())):
            try:
                parse_keys(self.groq_keys.text())
                if not self.groq_model.text().strip():
                    raise ValueError("Enter a Groq model ID.")
            except ValueError as exc:
                self.set_status(str(exc))
                return
        use_fallback = online and index == 2 and self.offline_fallback.isChecked()
        if use_fallback and not Path(self.hymt.text()).is_file():
            self.set_status("HY-MT model missing. Select a GGUF file or disable offline fallback.")
            return
        if self.translate.isChecked() and not online and not Path(self.hymt.text()).is_file():
            self.set_status("HY-MT model missing. Select a GGUF file or uncheck translation.")
            return
        self.pipeline = Pipeline(ROOT, Path(self.models.text()),
                                 Path(self.hymt.text()) if self.translate.isChecked() and not online else None,
                                 self.bridge.subtitle.emit, self.bridge.status.emit, self.bridge.done.emit,
                                 refine=self.refine.isChecked(), low_cpu=self.low_cpu.isChecked(),
                                 live=self.live_drafts.isChecked(),
                                 backend={1: "google", 2: "google_web", 3: "groq", 4: "auto"}.get(index, "local") if online else "local",
                                 google_key=self.google_key.text() if online else "",
                                 fallback_model=Path(self.hymt.text()) if use_fallback else None,
                                 source_subtitle=self.bridge.sourced_subtitle.emit if use_fallback else None,
                                 connection_notice=self.bridge.connection_notice.emit if online and index == 2 else None,
                                 asr_engine="peel" if peel else "tiny",
                                 auto_model=Path(self.hymt.text()) if online and index == 4 and Path(self.hymt.text()).is_file() else None,
                                 metrics=self.bridge.metrics.emit,
                                 peel_models=Path(self.peel_models.text()) if peel else None,
                                 groq_keys=self.groq_keys.text() if online and index in (3, 4) else "",
                                 groq_model=self.groq_model.text().strip())
        self.asr_engine.setEnabled(False)
        self.live_drafts.setEnabled(False)
        self.backend.setEnabled(False)
        self.google_key.setEnabled(False)
        self.groq_keys.setEnabled(False)
        self.groq_model.setEnabled(False)
        self.offline_fallback.setEnabled(False)
        self.translate.setEnabled(False)
        self.start.setEnabled(False)
        self.stop.setEnabled(True)
        self.pipeline.start()

    def stop_pipeline(self):
        if self.pipeline:
            self.pipeline.stop()
            self.set_status("Stopping…")

    def finished(self):
        self.pipeline = None
        self.start.setEnabled(True)
        self.asr_engine.setEnabled(True)
        self.stop.setEnabled(False)
        self.live_drafts.setEnabled(self.backend.currentIndex() == 0)
        self.backend.setEnabled(True)
        self.google_key.setEnabled(self.backend.currentIndex() in (1, 4))
        self.groq_keys.setEnabled(self.backend.currentIndex() in (3, 4))
        self.groq_model.setEnabled(self.backend.currentIndex() in (3, 4))
        self.offline_fallback.setEnabled(self.backend.currentIndex() == 2)
        self.translate.setEnabled(True)
        self.overlay.clear()

    def closeEvent(self, event):
        if self.pipeline:
            self.stop_pipeline()
            event.ignore()
            self.bridge.done.connect(self.close)
        else:
            self.overlay.close()
            event.accept()


def main():
    app = QApplication(sys.argv)
    window = Control()
    window.show()
    return app.exec()
