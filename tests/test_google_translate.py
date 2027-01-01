import io
import json
from urllib.error import HTTPError

import pytest

from gametranslator.google_translate import GoogleTranslate


def test_google_translation_request_and_response(monkeypatch):
    def respond(request, timeout):
        assert request.full_url == "https://translation.googleapis.com/language/translate/v2"
        assert request.get_header("X-goog-api-key") == "test-key"
        assert json.loads(request.data) == {"q": "Are you serious?!", "source": "en", "target": "fa", "format": "text"}
        return io.BytesIO(json.dumps({"data": {"translations": [{"translatedText": "جدی می‌گی؟!"}]}}).encode())
    monkeypatch.setattr("gametranslator.google_translate.urlopen", respond)
    assert GoogleTranslate("test-key").translate("Are you serious?!") == "جدی می‌گی؟!"


def test_google_errors_are_reported(monkeypatch):
    def fail(request, timeout):
        raise HTTPError(request.full_url, 403, "Forbidden", {}, None)
    monkeypatch.setattr("gametranslator.google_translate.urlopen", fail)
    with pytest.raises(RuntimeError, match="HTTP 403"):
        GoogleTranslate("test-key").translate("Hello")


def test_google_requires_key():
    with pytest.raises(ValueError, match="API key"):
        GoogleTranslate(" ")
