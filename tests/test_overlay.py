from types import SimpleNamespace

from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QApplication

from gametranslator.overlay import Overlay


def mouse(local, global_pos):
    return SimpleNamespace(button=lambda: Qt.LeftButton,
                           position=lambda: QPointF(*local),
                           globalPosition=lambda: QPointF(*global_pos))


def test_overlay_move_resize_and_restore(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    path = tmp_path / "settings.json"
    panel = Overlay(path)
    panel.set_editing(True)
    before = panel.geometry()
    panel.mousePressEvent(mouse((50, 35), (100, 100)))
    panel.mouseMoveEvent(mouse((70, 45), (120, 110)))
    panel.mouseReleaseEvent(None)
    assert panel.x() == before.x() + 20
    width = panel.width()
    panel.mousePressEvent(mouse((width - 2, panel.height() - 2), (100, 100)))
    panel.mouseMoveEvent(mouse((width + 38, panel.height() + 18), (140, 120)))
    panel.mouseReleaseEvent(None)
    assert panel.width() == width + 40
    panel.set_editing(False)
    panel.show_text(0, "این یک جمله بلند برای آزمایش اندازه خودکار زیرنویس است. " * 4, True)
    app.processEvents()
    assert not panel.grab().isNull()
    restored = Overlay(path)
    assert restored.geometry() == panel.base_geometry
    panel.close()
    restored.close()


def test_stable_dialogue_appends_and_holds(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    now = [0.0]
    monkeypatch.setattr("gametranslator.overlay.time", SimpleNamespace(monotonic=lambda: now[0]))
    panel = Overlay(tmp_path / "settings.json")
    panel.show_stable("در باز است.")
    now[0] = 4
    panel.show_stable("باید همین حالا برویم.")
    text, _, expiry = panel.entries[panel.stable_key]
    assert text == "در باز است. باید همین حالا برویم."
    assert expiry >= 34
    now[0] = 23
    panel.expire()
    assert panel.entries
    now[0] = 35
    panel.expire()
    assert not panel.entries
    panel.close()


def test_new_dialogue_replaces_old_after_five_seconds(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    now = [0.0]
    monkeypatch.setattr("gametranslator.overlay.time", SimpleNamespace(monotonic=lambda: now[0]))
    panel = Overlay(tmp_path / "settings.json")
    panel.show_stable("اول")
    now[0] = 4.9
    panel.show_stable("دوم")
    assert panel.entries[panel.stable_key][0] == "اول دوم"
    now[0] = 9.9
    panel.show_stable("گفت‌وگوی تازه")
    assert len(panel.entries) == 1
    assert panel.entries[panel.stable_key][0] == "گفت‌وگوی تازه"
    panel.close()
