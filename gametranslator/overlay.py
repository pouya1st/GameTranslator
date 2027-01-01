"""Floating, adjustable subtitle panel with independent reading timers."""
import json
from pathlib import Path
import time

from PySide6.QtCore import QPoint, QRect, QTimer, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from .i18n import tr


def reading_seconds(text):
    return max(5.0, min(30.0, 1.5 + len(text) / 12.0))


class Overlay(QWidget):
    def __init__(self, settings_path: Path):
        super().__init__()
        self.settings_path = settings_path
        self.entries = {}
        self.font_size, self.opacity = 28, 75
        self.font_family = "Segoe UI"
        self.text_color = "#ffffff"
        self.background_color = "#0c1018"
        self.editing = False
        self.drag = None
        self.stable_key = None
        self.stable_started = self.stable_last = 0.0
        self.stable_reset_after = 5.0
        self.source_badge = ""
        self.next_stable_key = -2
        self.setMouseTracking(True)
        self.setMinimumSize(260, 80)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.apply_flags()
        area = QApplication.primaryScreen().availableGeometry()
        width = min(1000, int(area.width() * .85))
        self.setGeometry(area.x() + (area.width() - width) // 2, area.bottom() - 230, width, 180)
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
            rect = QRect(*settings["geometry"])
            if any(screen.availableGeometry().intersects(rect) for screen in QApplication.screens()):
                self.setGeometry(rect)
            self.font_size = max(14, min(48, int(settings.get("font_size", 28))))
            self.opacity = max(20, min(100, int(settings.get("opacity", 75))))
            self.font_family = str(settings.get("font_family", self.font_family))
            for attribute in ("text_color", "background_color"):
                color = QColor(str(settings.get(attribute, getattr(self, attribute))))
                if color.isValid():
                    setattr(self, attribute, color.name())
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.base_geometry = QRect(self.geometry())
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.expire)
        self.timer.start()
        self.connection_toast = QLabel()
        self.connection_toast.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint |
                                             Qt.WindowStaysOnTopHint | Qt.WindowTransparentForInput |
                                             Qt.WindowDoesNotAcceptFocus)
        self.connection_toast.setAttribute(Qt.WA_ShowWithoutActivating)
        self.toast_timer = QTimer(self)
        self.toast_timer.setSingleShot(True)
        self.toast_timer.timeout.connect(self.connection_toast.hide)

    def show_connection_notice(self, connected, message):
        color = "#46d67a" if connected else "#ffb454"
        self.connection_toast.setText("●  " + message)
        self.connection_toast.setStyleSheet(
            f"QLabel {{ color: {color}; background: #17202a; border: 1px solid {color};"
            " border-radius: 6px; padding: 5px 9px; font-size: 11pt; }")
        self.connection_toast.adjustSize()
        rect = self.geometry() if self.isVisible() else self.base_geometry
        self.connection_toast.move(rect.right() - self.connection_toast.width() - 8, rect.top() + 5)
        self.connection_toast.show()
        self.toast_timer.start(4000)

    def apply_flags(self):
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        if not self.editing:
            flags |= Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_ShowWithoutActivating, not self.editing)

    def save(self):
        r = self.geometry() if self.editing else self.base_geometry
        data = {"geometry": [r.x(), r.y(), r.width(), r.height()],
                "font_size": self.font_size, "opacity": self.opacity,
                "font_family": self.font_family, "text_color": self.text_color,
                "background_color": self.background_color}
        self.settings_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def set_editing(self, editing):
        rect = self.base_geometry if editing else self.geometry()
        self.editing = editing
        self.apply_flags()
        self.setGeometry(rect)
        if not editing:
            self.base_geometry = QRect(self.geometry())
        if editing or self.entries:
            self.show()
        else:
            self.hide()
        if not editing:
            self.save()
        self.update()

    def show_text(self, ident, text=None, final=True):
        if text is None:  # Preview button
            ident, text = -1, ident
        previous = self.entries.get(ident)
        if previous and not final and len(text) < min(12, len(previous[0]) * .45):
            return  # Avoid flashing a short prefix when a draft is retranslated.
        now = time.monotonic()
        lifetime = reading_seconds(text) if final else 10.0
        self.entries[ident] = (text, final, now + lifetime)
        while len(self.entries) > 3:
            del self.entries[next(iter(self.entries))]
        self.fit_panel()
        self.show()
        self.update()

    def show_stable(self, text):
        """Append a finished phrase without changing earlier Persian text."""
        if not text.strip():
            return
        now = time.monotonic()
        if self.stable_key in self.entries and now - self.stable_last >= self.stable_reset_after:
            self.entries.clear()
            self.stable_key = None
        if (self.stable_key not in self.entries or now - self.stable_started > 40
                or now - self.stable_last > 20):
            self.stable_key = self.next_stable_key
            self.next_stable_key -= 1
            self.stable_started = now
            combined = text.strip()
        else:
            previous = self.entries[self.stable_key][0]
            combined = previous + " " + text.strip()
        self.stable_last = now
        self.entries[self.stable_key] = (combined, True, now + max(30, reading_seconds(combined)))
        self.fit_panel()
        self.show()
        self.update()

    def set_source_badge(self, source):
        self.source_badge = source
        self.update()

    def fit_panel(self):
        if self.editing:
            return
        base = self.base_geometry
        screen = QApplication.screenAt(base.center()) or QApplication.primaryScreen()
        available = screen.availableGeometry()
        metrics = QFontMetrics(QFont(self.font_family, self.font_size))
        bounds = QRect(0, 0, max(1, base.width() - 36), 100000)
        flags = Qt.AlignCenter | Qt.TextWordWrap
        needed = sum(metrics.boundingRect(bounds, flags, item[0]).height() for item in self.entries.values()) + 25
        if self.source_badge:
            needed += 20
        limit = max(base.height(), int(available.height() * .45))
        height = min(max(base.height(), needed), limit, base.bottom() - available.top() + 1)
        height = max(self.minimumHeight(), height)
        self.setGeometry(base.x(), base.bottom() - height + 1, base.width(), height)

    def clear(self):
        self.entries.clear()
        self.connection_toast.hide()
        self.toast_timer.stop()
        self.source_badge = ""
        self.stable_key = None
        self.stable_started = self.stable_last = 0.0
        if not self.editing:
            self.setGeometry(self.base_geometry)
        if not self.editing:
            self.hide()
        self.update()

    def closeEvent(self, event):
        self.connection_toast.close()
        super().closeEvent(event)

    def expire(self):
        now = time.monotonic()
        expired = [key for key, (_, _, end) in self.entries.items() if end <= now]
        for key in expired:
            del self.entries[key]
        if expired:
            self.fit_panel()
            if not self.entries and not self.editing:
                self.hide()
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        background = QColor(self.background_color)
        background.setAlpha(int(255 * self.opacity / 100))
        painter.setBrush(background)
        painter.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 12, 12)
        items = [(text, final) for text, final, _ in self.entries.values()]
        if self.editing and not items:
            items = [(tr("Subtitle area · Drag to move · Resize from edges"), True)]
        if items:
            area = self.rect().adjusted(18, 10, -18, -10)
            if self.source_badge:
                area.adjust(0, 20, 0, 0)
            flags = Qt.AlignCenter | Qt.TextWordWrap
            size = self.font_size
            while True:
                font = QFont(self.font_family, size)
                metrics = QFontMetrics(font)
                bounds = QRect(0, 0, area.width(), 100000)
                heights = [metrics.boundingRect(bounds, flags, text).height() for text, _ in items]
                if sum(heights) + 5 * (len(items) - 1) <= area.height() or size <= 5:
                    break
                size -= 1
            painter.setFont(font)
            y = area.y() + max(0, (area.height() - sum(heights) - 5 * (len(items) - 1)) // 2)
            for (text, final), height in zip(items, heights):
                painter.setPen(QColor(self.text_color if final else "#c9e4ff"))
                painter.drawText(QRect(area.x(), y, area.width(), height), flags, text)
                y += height + 5
        if self.source_badge and self.entries:
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#ffd080" if self.source_badge == "Offline HY-MT" else "#a9d5ff"))
            painter.drawText(self.rect().adjusted(12, 3, -12, -3),
                             Qt.AlignRight | Qt.AlignTop, "Last: " + self.source_badge)
        if self.editing:
            painter.setPen(QPen(QColor("#66baff"), 2, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 12, 12)

    def edges(self, point):
        return (point.x() < 14, point.y() < 14,
                point.x() >= self.width() - 14, point.y() >= self.height() - 14)

    def mousePressEvent(self, event):
        if self.editing and event.button() == Qt.LeftButton:
            self.drag = (event.globalPosition().toPoint(), self.geometry(), self.edges(event.position().toPoint()))

    def mouseMoveEvent(self, event):
        if not self.editing:
            return
        if self.drag is None:
            left, top, right, bottom = self.edges(event.position().toPoint())
            self.setCursor(Qt.SizeFDiagCursor if (left and top) or (right and bottom) else
                           Qt.SizeBDiagCursor if (right and top) or (left and bottom) else
                           Qt.SizeHorCursor if left or right else Qt.SizeVerCursor if top or bottom else Qt.SizeAllCursor)
            return
        origin, rect, (left, top, right, bottom) = self.drag
        delta = event.globalPosition().toPoint() - origin
        if not any((left, top, right, bottom)):
            self.move(rect.topLeft() + delta)
            return
        result = QRect(rect)
        if left:
            result.setLeft(min(rect.right() - self.minimumWidth() + 1, rect.left() + delta.x()))
        if right:
            result.setRight(max(rect.left() + self.minimumWidth() - 1, rect.right() + delta.x()))
        if top:
            result.setTop(min(rect.bottom() - self.minimumHeight() + 1, rect.top() + delta.y()))
        if bottom:
            result.setBottom(max(rect.top() + self.minimumHeight() - 1, rect.bottom() + delta.y()))
        self.setGeometry(result)
        self.update()

    def mouseReleaseEvent(self, event):
        if self.drag is not None:
            self.drag = None
            self.save()
