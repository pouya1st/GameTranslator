"""Render desktop theme previews without starting audio or contacting services."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["GAMETRANSLATOR_DATA_DIR"] = str(ROOT / "work" / "ui-preview")

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication
from gametranslator.interface import DesktopControl, apply_appearance
from gametranslator.preferences import DEFAULTS


def main():
    app = QApplication([])
    font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
        app.setFont(QFont("Segoe UI", 10))
    output = ROOT / "outputs"
    output.mkdir(exist_ok=True)
    for theme in ("light", "dark"):
        prefs = {**DEFAULTS, "theme": theme, "language": "fa", "check_updates": False}
        apply_appearance(app, prefs)
        window = DesktopControl(prefs)
        window.show()
        app.processEvents()
        path = output / f"GameTranslator-Preview-{theme.capitalize()}.png"
        if not window.grab().save(str(path)):
            raise RuntimeError(f"Could not save {path}")
        window.close()
        app.processEvents()
        print(path)


if __name__ == "__main__":
    main()
