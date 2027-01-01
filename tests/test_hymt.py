from gametranslator.hymt import translation_prompt
from gametranslator.hymt import HYMT
import io
import json


def test_translation_prompt_uses_tencent_format():
    assert translation_prompt("Open the door.") == (
        "Translate the following segment into Persian, without additional explanation.\n\nOpen the door."
    )


def test_streaming_accumulates_tokens(monkeypatch):
    pieces = ["در", " باز", " است."]
    lines = [b"data: " + json.dumps({"choices": [{"delta": {"content": p}}]}).encode() + b"\n\n" for p in pieces]
    response = b"".join(lines) + b"data: [DONE]\n\n"
    monkeypatch.setattr("gametranslator.hymt.urlopen", lambda *a, **kw: io.BytesIO(response))
    model = HYMT.__new__(HYMT)
    model.url = "http://127.0.0.1:1"
    assert list(model.stream_translate("The door is open.")) == ["در", "در باز", "در باز است."]
