"""Background jobs keep network requests off the Qt event loop."""
from threading import Event, Thread
from PySide6.QtCore import QObject, Signal
from .model_manager import download_model
from .updates import check_updates
from .http_client import DownloadCancelled
from .diagnostics import event
import logging


class Services(QObject):
    progress = Signal(str)
    transfer = Signal(str, int, int, object, object)
    downloaded = Signal(bool, str)
    updates = Signal(object, str, bool)

    def download(self, engine, folder):
        self.cancel_event = Event()
        def run():
            try:
                download_model(engine, folder, self.progress.emit, cancelled=self.cancel_event.is_set,
                               transfer_progress=self.transfer.emit)
                self.downloaded.emit(True, "")
            except DownloadCancelled:
                self.downloaded.emit(False, "Download cancelled")
            except Exception as exc:
                event("Model download failed (" + type(exc).__name__ + ")", logging.ERROR)
                self.downloaded.emit(False, str(exc))
        Thread(target=run, daemon=True).start()

    def cancel_download(self):
        self.cancel_event.set()

    def update(self, manual=False):
        def run():
            try:
                self.updates.emit(check_updates(), "", manual)
            except Exception as exc:
                event("Update request failed (" + type(exc).__name__ + ")", logging.WARNING)
                self.updates.emit(None, str(exc), manual)
        Thread(target=run, daemon=True).start()
