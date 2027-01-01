from pathlib import Path

from gametranslator.google_web import GoogleWeb, WebTranslationError
from gametranslator.pipeline import Pipeline


def test_web_failure_uses_offline_and_marks_source(monkeypatch):
    attempts, outputs, closed = [], [], []

    def online(self, text, final=False):
        attempts.append(text)
        if text == "second":
            raise WebTranslationError("Unavailable")
        return "online " + text

    class Offline:
        def __init__(self, *args):
            pass

        def translate(self, text, final=False):
            return "offline " + text

        def close(self):
            closed.append(True)

    monkeypatch.setattr(GoogleWeb, "translate", online)
    monkeypatch.setattr("gametranslator.pipeline.HYMT", Offline)
    pipe = Pipeline(Path("."), Path("."), None, lambda *a: None, lambda *a: None,
                    lambda: None, backend="google_web", fallback_model=Path("model.gguf"))

    def receive(*args):
        outputs.append(args)
        if len(outputs) == 3:
            pipe.stop()

    pipe.source_subtitle = receive
    for i, text in enumerate(["first", "second", "third"]):
        pipe.jobs.put((i, text, True))
    pipe.translate_loop(GoogleWeb())
    assert attempts == ["first", "second"]
    assert [item[3] for item in outputs] == ["Google Web", "Offline HY-MT", "Offline HY-MT"]
    assert closed == [True]


def test_web_without_fallback_does_not_load_model(monkeypatch):
    def fail(*args, **kwargs):
        raise WebTranslationError("Unavailable")

    monkeypatch.setattr(GoogleWeb, "translate", fail)
    pipe = Pipeline(Path("."), Path("."), None, lambda *a: None, lambda *a: None,
                    lambda: None, backend="google_web")
    class Jobs:
        def __init__(self):
            self.calls = 0

        def get(self, stop):
            self.calls += 1
            return (0, "hello", True) if self.calls == 1 else None

    pipe.jobs = Jobs()
    pipe.translate_loop(GoogleWeb())
    assert pipe.web_retry_at > 0
