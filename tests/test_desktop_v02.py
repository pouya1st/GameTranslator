import hashlib
import io
from pathlib import Path

import numpy as np

from gametranslator.audio import to_mono_16k
from gametranslator import model_manager
from gametranslator.preferences import load_preferences, save_preferences
from gametranslator.updates import newest_release, version_key


def test_preferences_roundtrip(tmp_path):
    path = tmp_path / "preferences.json"
    assert load_preferences(path) is None
    prefs = {"language": "fa", "theme": "dark", "check_updates": False, "low_power": False}
    save_preferences(prefs, path)
    assert load_preferences(path) == prefs
    path.write_text("invalid", encoding="utf-8")
    assert load_preferences(path) is None


def test_release_order_and_drafts():
    releases = [{"tag_name": "v0.3.0", "draft": True},
                {"tag_name": "v0.2.0-beta"}, {"tag_name": "v0.2.0"}]
    assert newest_release(releases, current="0.2.0-beta")["tag_name"] == "v0.2.0"
    assert version_key("invalid") is None
    assert newest_release([{"tag_name": "v0.1.0"}]) is None
    assert newest_release([{"tag_name": "v0.4.0-beta", "prerelease": True}]) is None


def test_download_verifies_and_reuses_files(tmp_path, monkeypatch):
    data = b"example model"
    digest = hashlib.sha256(data).hexdigest()
    monkeypatch.setitem(model_manager.MODELS, "test", ("https://example.invalid/", {"model": digest}))
    calls = []
    def opener(url, timeout):
        calls.append(url)
        return io.BytesIO(data)
    model_manager.download_model("test", tmp_path, opener=opener)
    assert model_manager.model_ready("test", tmp_path)
    model_manager.download_model("test", tmp_path, opener=opener)
    assert len(calls) == 1
    assert (tmp_path / "model").read_bytes() == data


def test_bad_download_does_not_replace_existing(tmp_path, monkeypatch):
    monkeypatch.setitem(model_manager.MODELS, "test", ("https://example.invalid/", {"model": "0" * 64}))
    (tmp_path / "model").write_bytes(b"old")
    import pytest
    with pytest.raises(ValueError):
        model_manager.download_model("test", tmp_path, opener=lambda *a, **k: io.BytesIO(b"bad"))
    assert (tmp_path / "model").read_bytes() == b"old"
    assert not (tmp_path / "model.part").exists()


def test_resampling_preserves_voice_and_rejects_high_frequencies():
    rate = 48000
    time = np.arange(rate // 10) / rate
    def rms(frequency):
        raw = (12000 * np.sin(2 * np.pi * frequency * time)).astype("<i2")
        result = to_mono_16k(raw.tobytes(), 1, rate)
        assert len(result) == 1600
        return np.sqrt(np.mean(result[50:-50] ** 2))
    assert rms(1000) > .2
    assert rms(12000) < rms(1000) * .02


def test_desktop_language_and_tabs(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path))
    from PySide6.QtWidgets import QApplication, QTabWidget
    from gametranslator.interface import DesktopControl, apply_appearance
    from gametranslator.preferences import DEFAULTS
    app = QApplication.instance() or QApplication([])
    prefs = {**DEFAULTS, "language": "fa", "theme": "dark", "check_updates": False}
    apply_appearance(app, prefs)
    window = DesktopControl(prefs)
    assert window.start.text() == "شروع شنیدن"
    assert window.findChild(QTabWidget).count() == 5
    window.asr_engine.setCurrentIndex(1)
    window.backend.setCurrentIndex(2)
    window.offline_fallback.setChecked(True)
    window.close()
    apply_appearance(app, DEFAULTS)
