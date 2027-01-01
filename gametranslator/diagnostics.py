"""Local application event log. Speech and translation content are never recorded."""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .paths import data_root
from .updates import VERSION

_logger = None


def log_path():
    return data_root() / "logs" / "application.log"


def event(message, level=logging.INFO):
    global _logger
    if _logger is None:
        logger = logging.getLogger("gametranslator.events")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        try:
            path = log_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(path, maxBytes=512 * 1024, backupCount=2, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logger.addHandler(handler)
        except OSError:
            logger.addHandler(logging.NullHandler())
        _logger = logger
    _logger.log(level, message)


def read_log():
    path = log_path()
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def export_log(destination):
    """Export the current log and its two rotated predecessors, oldest first."""
    path = log_path()
    parts = [f"GameTranslator {VERSION}\n"]
    for source in (Path(str(path) + ".2"), Path(str(path) + ".1"), path):
        if source.is_file():
            parts.append(source.read_text(encoding="utf-8", errors="replace"))
    Path(destination).write_text("\n".join(parts), encoding="utf-8")


def status_event(message):
    """Keep diagnostics useful while excluding arbitrary service error text."""
    for prefix in ("Audio error:", "Translation error:", "Pipeline error:", "Offline fallback error:"):
        if message.startswith(prefix):
            event(prefix.rstrip(":") + " occurred", logging.ERROR)
            return
    if message.startswith("Listening | ASR RTF"):
        return
    known = ("Loading ", "Using ", "Listening to Windows output", "Google Web reconnected",
             "Stopping…", "Model ready", "Downloading model…")
    if message.startswith(known):
        event(message)
    elif "reconnecting" in message or "retry" in message:
        event("Translation connection retry")


def self_test(report_path):
    """Check the frozen application without opening an audio device."""
    import json
    import os
    import traceback
    from .paths import resource_root

    results = {}
    try:
        import numpy as np
        import pyaudiowpatch
        from PySide6.QtWidgets import QApplication
        from .interface import DesktopControl
        from .preferences import DEFAULTS
        from .peel_asr import PeelASR
        from .tiny_wasm import TinyWasm

        root = resource_root()
        if os.environ.get("GAME_TRANSLATOR_TEST_PEEL"):
            peel = PeelASR(Path(os.environ["GAME_TRANSLATOR_TEST_PEEL"]), low_cpu=True)
            try:
                peel.decode(np.zeros(16000, dtype=np.float32))
                results["peel"] = "loaded and decoded"
            finally:
                peel.close()
        if os.environ.get("GAME_TRANSLATOR_TEST_MODELS"):
            tiny = TinyWasm(root / "native" / "tinyasr.wasm", Path(os.environ["GAME_TRANSLATOR_TEST_MODELS"]))
            try:
                tiny.push(np.zeros(320, dtype=np.float32))
                tiny.finish()
                results["tiny"] = "loaded and processed"
            finally:
                tiny.close()
        app = QApplication.instance() or QApplication([])
        window = DesktopControl(DEFAULTS)
        results["ui"] = "initialized"
        window.close()
        results["llama_runtime_present"] = (root / "runtime" / "llama" / "llama-server.exe").is_file()
        results["ok"] = results["llama_runtime_present"]
    except Exception:
        results["ok"] = False
        results["error"] = traceback.format_exc()
    Path(report_path).write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0 if results["ok"] else 1
