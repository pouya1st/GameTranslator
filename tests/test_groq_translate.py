import io
import json
from urllib.error import HTTPError

import pytest

from gametranslator.groq_translate import GroqTranslate, GroqTranslationError, parse_keys


def test_key_groups_and_validation():
    assert parse_keys("Home|abc;Home|def") == [("home", "abc"), ("home", "def")]
    with pytest.raises(ValueError):
        parse_keys("missing-label")
    with pytest.raises(ValueError):
        parse_keys("a|same;b|same")


def test_quota_skips_same_org_and_uses_next(monkeypatch):
    sent = []

    def respond(request, timeout):
        key = request.get_header("Authorization")
        sent.append(key)
        if key == "Bearer first":
            raise HTTPError(request.full_url, 429, "Busy", {"Retry-After": "30"}, None)
        assert json.loads(request.data)["messages"][1]["content"] == "Are you serious?"
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "جدی می‌گی؟"}}]}).encode())

    monkeypatch.setattr("gametranslator.groq_translate.urlopen", respond)
    translator = GroqTranslate("home|first;home|second;work|third")
    assert translator.translate("Are you serious?") == "جدی می‌گی؟"
    assert sent == ["Bearer first", "Bearer third"]
    assert translator.translate("Are you serious?") == "جدی می‌گی؟"
    assert sent[-1] == "Bearer third"


def test_invalid_key_can_fail_over(monkeypatch):
    sent = []

    def respond(request, timeout):
        sent.append(request.get_header("Authorization"))
        if len(sent) == 1:
            raise HTTPError(request.full_url, 401, "Unauthorized", {}, None)
        return io.BytesIO(b'{"choices":[{"message":{"content":"ok"}}]}')

    monkeypatch.setattr("gametranslator.groq_translate.urlopen", respond)
    assert GroqTranslate("home|bad;home|good").translate("Hello") == "ok"


def test_exhausted_group_does_not_retry_other_keys(monkeypatch):
    calls = []

    def busy(request, timeout):
        calls.append(request)
        raise HTTPError(request.full_url, 429, "Busy", {"Retry-After": "60"}, None)

    monkeypatch.setattr("gametranslator.groq_translate.urlopen", busy)
    translator = GroqTranslate("home|one;home|two")
    with pytest.raises(GroqTranslationError):
        translator.translate("Hello")
    with pytest.raises(GroqTranslationError):
        translator.translate("Again")
    assert len(calls) == 1
