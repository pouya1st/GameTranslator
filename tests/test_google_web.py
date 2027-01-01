import io
import json
from urllib.error import HTTPError
from urllib.parse import parse_qs

import pytest

from gametranslator.google_web import GoogleWeb, WebTranslationError


def test_chrome_response(monkeypatch):
    def respond(request, timeout):
        assert "dict-chrome-ex" in request.full_url
        assert parse_qs(request.data.decode()) == {"q": ["Are you ready?"]}
        return io.BytesIO(json.dumps([["آماده‌ای؟", "en"]]).encode())
    monkeypatch.setattr("gametranslator.google_web.urlopen", respond)
    assert GoogleWeb().translate("Are you ready?") == "آماده‌ای؟"


def test_fallback_when_busy(monkeypatch):
    calls = []
    def respond(request, timeout):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise HTTPError(request.full_url, 429, "Busy", {}, None)
        return io.BytesIO(json.dumps({"sentences": [{"trans": "سلام"}]}).encode())
    monkeypatch.setattr("gametranslator.google_web.urlopen", respond)
    assert GoogleWeb().translate("Hello") == "سلام"
    assert "/single?" in calls[1]


def test_bad_response(monkeypatch):
    monkeypatch.setattr("gametranslator.google_web.urlopen", lambda *a, **k: io.BytesIO(b"{}"))
    with pytest.raises(WebTranslationError, match="unexpected response"):
        GoogleWeb().translate("Hello")
