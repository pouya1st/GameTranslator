from gametranslator.adaptive import AdaptiveLoad
from gametranslator.auto_translate import AutoTranslator, AutoTranslationError
from gametranslator.translation_cache import TranslationCache
import pytest


def test_adaptive_hysteresis():
    mode = AdaptiveLoad()
    assert mode.observe(12, .2)
    assert mode.observe(1, .2)
    assert mode.observe(1, .2)
    assert not mode.observe(1, .2)
    assert mode.observe(0, .9)


def test_cache_is_bounded_and_recent():
    cache = TranslationCache(2)
    cache.put("one", "یک")
    cache.put("two", "دو")
    assert cache.get(" one ") == "یک"
    cache.put("three", "سه")
    assert cache.get("two") is None
    assert cache.get("three") == "سه"


class Provider:
    def __init__(self, result):
        self.result = result
        self.closed = False

    def translate(self, text, final=False):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

    def close(self):
        self.closed = True


def test_auto_fails_over_and_closes():
    first, second = Provider("اول"), Provider("دوم")
    selected = []
    auto = AutoTranslator({"first": first, "second": second}, notify=selected.append)
    auto.probe()
    first.result = second.result = RuntimeError("offline")
    with pytest.raises(AutoTranslationError):
        auto.translate("Hello")
    auto.close()
    assert first.closed and second.closed


def test_auto_uses_local_after_online_failure():
    online, local = Provider(RuntimeError()), Provider("سلام")
    auto = AutoTranslator({"online": online}, local_factory=lambda: local)
    auto.probe()
    assert auto.translate("Hello") == "سلام"
    auto.close()
    assert local.closed


def test_history_and_metrics_ui(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from gametranslator.interface import DesktopControl, apply_appearance
    from gametranslator.preferences import DEFAULTS
    app = QApplication.instance() or QApplication([])
    apply_appearance(app, DEFAULTS)
    window = DesktopControl(DEFAULTS)
    window.receive_subtitle(1, "سلام", True)
    window.receive_subtitle(1, "سلام!", True)
    window.receive_subtitle(2, "خداحافظ", True)
    assert window.history_view.toPlainText() == "سلام!\nخداحافظ"
    window.clear_dialogue_history()
    assert not window.history_view.toPlainText()
    window.show_metrics({"rtf": .4, "asr_ms": 8, "translation_ms": 120, "queue": 2, "low": True})
    assert "120 ms" in window.metrics_label.text()
    window.close()


def test_low_power_toggle_is_remembered(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from gametranslator.interface import DesktopControl, apply_appearance
    from gametranslator.preferences import DEFAULTS, load_preferences
    app = QApplication.instance() or QApplication([])
    apply_appearance(app, DEFAULTS)
    window = DesktopControl(dict(DEFAULTS))
    window.low_cpu.setChecked(False)
    assert load_preferences()["low_power"] is False
    window.close()
    window = DesktopControl(load_preferences())
    assert not window.low_cpu.isChecked()
    window.low_cpu.setChecked(True)
    assert load_preferences()["low_power"] is True
    window.close()
