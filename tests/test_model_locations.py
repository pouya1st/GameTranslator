from pathlib import Path

from gametranslator.model_locations import load_locations, remember_model
from gametranslator.model_manager import MODELS, locate_model, model_files


def make_model(folder, engine, flat=False):
    for name in MODELS[engine][1]:
        target = folder / (Path(name).name if flat else name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"test")
    return folder


def test_peel_accepts_upstream_and_flat_layouts(tmp_path):
    for flat in (False, True):
        folder = make_model(tmp_path / str(flat), "peel", flat)
        files = model_files("peel", folder)
        encoder = files["71mb/encoder.int8.onnx"]
        assert locate_model("peel", folder) == folder
        assert locate_model("peel", encoder) == folder
        assert all(path.is_file() for path in files.values())
        if not flat:
            assert locate_model("peel", encoder.parent) == folder


def test_remember_existing_without_copying(tmp_path, monkeypatch):
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path / "data"))
    folder = make_model(tmp_path / "external", "tiny")
    assert remember_model("tiny", folder / "en-fa.tzf.gz") == folder
    assert load_locations()["tiny"] == str(folder.resolve())
    assert list((tmp_path / "data").iterdir()) == [tmp_path / "data" / "model-locations.json"]
    assert remember_model("peel", tmp_path / "missing") is None
    assert "peel" not in load_locations()


def test_theme_switch_and_saved_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path / "data"))
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QApplication
    from gametranslator.interface import DesktopControl, apply_appearance
    from gametranslator.preferences import DEFAULTS

    app = QApplication.instance() or QApplication([])
    folder = make_model(tmp_path / "external", "peel")
    remember_model("peel", folder)
    prefs = {**DEFAULTS, "check_updates": False}
    lightness = []
    for theme in ("dark", "light", "dark", "light"):
        apply_appearance(app, {**prefs, "theme": theme})
        lightness.append(app.palette().color(QPalette.Window).lightness())
    assert lightness[1] > lightness[0] + 100
    assert lightness[3] == lightness[1]
    window = DesktopControl(prefs)
    assert Path(window.peel_models.text()) == folder
    assert window.existing_button.text() == "Use existing model file"
    window.close()
