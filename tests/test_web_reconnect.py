from pathlib import Path
from threading import Event, Thread
import time

from gametranslator.google_web import WebTranslationError
from gametranslator.pipeline import Pipeline


def test_reconnect_probes_in_background_and_notifies():
    notices, probes = [], []
    connected, stop = Event(), Event()

    class Web:
        def translate(self, text, final=False):
            probes.append(text)
            if len(probes) == 1:
                raise WebTranslationError("Busy")
            return "آزمایش"

    pipe = Pipeline(Path("."), Path("."), None, lambda *a: None, lambda *a: None,
                    lambda: None, backend="google_web")
    pipe.WEB_RETRY_SECONDS = .01
    pipe.web_retry_at = time.monotonic() + .01

    def notice(ok, message):
        notices.append((ok, message))
        connected.set()

    pipe.connection_notice = notice
    thread = Thread(target=pipe.monitor_web, args=(Web(), stop))
    thread.start()
    try:
        assert connected.wait(3)
        assert pipe.web_retry_at == 0
        assert probes == ["Connection test", "Connection test"]
        assert notices == [(True, "Google reconnected")]
    finally:
        stop.set()
        thread.join(2)
