"""Regression: combo dropdown rows must keep readable text in both themes.

The light theme used to paint the selected and hovered rows with the field
colour (white) while the label kept HighlightededText (also white), so the
text disappeared under the mouse.
"""
from collections import Counter

from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from gametranslator.preferences import DEFAULTS


def _luminance(color):
    return 0.2126 * color.redF() + 0.7152 * color.greenF() + 0.0722 * color.blueF()


def _row_has_visible_text(image, rect):
    """True when the row holds a large, strongly contrasting, non-linear colour.

    A full-width separator line is ignored, so only glyph-like pixels count.
    """
    left, right = max(rect.left(), 0), min(rect.right(), image.width() - 1)
    top, bottom = max(rect.top(), 0), min(rect.bottom(), image.height() - 1)
    width = right - left + 1
    if width <= 0 or bottom < top:
        return False
    counts = Counter()
    columns = {}
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            name = image.pixelColor(x, y).name()
            counts[name] += 1
            columns.setdefault(name, set()).add(x)
    background = counts.most_common(1)[0][0]
    background_luminance = _luminance(QColor(background))
    return any(n >= 30 and name != background
               and len(columns[name]) <= 0.7 * width
               and abs(_luminance(QColor(name)) - background_luminance) > 0.3
               for name, n in counts.items())


def test_combo_popup_rows_stay_readable(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    from gametranslator.interface import PreferencesDialog, apply_appearance

    app = QApplication.instance() or QApplication([])
    for theme in ("light", "dark"):
        prefs = {**DEFAULTS, "theme": theme, "language": "en", "check_updates": False}
        apply_appearance(app, prefs)
        dialog = PreferencesDialog(prefs)
        dialog.show()
        app.processEvents()
        combo = dialog.theme
        combo.showPopup()
        app.processEvents()
        view = combo.view()
        current = combo.currentIndex()
        other = 1 - current
        # The mouse sits on the row that is not the current one.
        QTest.mouseMove(view.viewport(), view.visualRect(view.model().index(other, 0)).center())
        app.processEvents()
        image = view.viewport().grab().toImage()
        for row in (current, other):
            rect = view.visualRect(view.model().index(row, 0))
            assert _row_has_visible_text(image, rect), \
                f"{theme}: row {row} has no readable text under the mouse"
        combo.hidePopup()
        dialog.close()
        app.processEvents()
    apply_appearance(app, DEFAULTS)
