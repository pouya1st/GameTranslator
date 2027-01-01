from pathlib import Path
import os

import numpy as np
import pytest

from gametranslator.tiny_wasm import TinyWasm


def test_local_tinyasr_models():
    directory = os.environ.get("GAME_TRANSLATOR_TEST_MODELS")
    if not directory:
        pytest.skip("Set GAME_TRANSLATOR_TEST_MODELS to the local TinyASR folder.")
    root = Path(__file__).resolve().parents[1]
    engine = TinyWasm(root / "native" / "tinyasr.wasm", Path(directory))
    try:
        assert isinstance(engine.push(np.zeros(320, dtype=np.float32)), list)
        assert isinstance(engine.finish(), list)
    finally:
        engine.close()
