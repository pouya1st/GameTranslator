"""Local installation check. Writes results without using the audio device."""
import json
import os
from pathlib import Path
import traceback


def self_test(report_path):
    results = {}
    try:
        import numpy as np
        import pyaudiowpatch
        from .paths import resource_root
        from .peel_asr import PeelASR
        from .tiny_wasm import TinyWasm

        root = resource_root()
        if os.environ.get("GAME_TRANSLATOR_TEST_PEEL"):
            peel = PeelASR(Path(os.environ["GAME_TRANSLATOR_TEST_PEEL"]), low_cpu=True)
            peel.decode(np.zeros(16000, dtype=np.float32))
            results["peel"] = "loaded and decoded"
        if os.environ.get("GAME_TRANSLATOR_TEST_MODELS"):
            tiny = TinyWasm(root / "native" / "tinyasr.wasm", Path(os.environ["GAME_TRANSLATOR_TEST_MODELS"]))
            try:
                tiny.push(np.zeros(320, dtype=np.float32))
                tiny.finish()
                results["tiny"] = "loaded and processed"
            finally:
                tiny.close()
        from PySide6.QtWidgets import QApplication
        from .interface import DesktopControl
        from .preferences import DEFAULTS
        app = QApplication.instance() or QApplication([])
        window = DesktopControl({**DEFAULTS, "check_updates": False})
        results["ui"] = "initialized"
        results["llama_runtime_present"] = (root / "runtime" / "llama" / "llama-server.exe").is_file()
        results["ok"] = results["llama_runtime_present"]
    except Exception:
        results["ok"] = False
        results["error"] = traceback.format_exc()
    Path(report_path).write_text(json.dumps(results, indent=2), encoding="utf-8")
    return 0 if results["ok"] else 1
