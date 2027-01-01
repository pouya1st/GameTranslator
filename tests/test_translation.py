import sys
from types import SimpleNamespace

from gametranslator.translation import QuickMT


def test_quickmt_uses_source_target_and_end_token(tmp_path, monkeypatch):
    for name in ("model.bin", "src.spm.model", "tgt.spm.model"):
        (tmp_path / name).touch()
    calls = []

    class Tokenizer:
        def __init__(self, model_file):
            self.name = model_file

        def encode(self, text, out_type):
            return ["▁Hello"]

        def decode(self, tokens):
            assert self.name.endswith("tgt.spm.model")
            return "سلام"

    class Engine:
        def __init__(self, *args, **kwargs):
            assert kwargs["device"] == "cpu"

        def translate_batch(self, batch, **kwargs):
            calls.append(batch)
            return [SimpleNamespace(hypotheses=[["سلام"]])]

    monkeypatch.setitem(sys.modules, "sentencepiece", SimpleNamespace(SentencePieceProcessor=Tokenizer))
    monkeypatch.setitem(sys.modules, "ctranslate2", SimpleNamespace(Translator=Engine))
    translator = QuickMT(tmp_path)
    assert translator.translate("") == ""
    assert translator.translate("Hello") == "سلام"
    assert calls == [[["▁Hello", "</s>"]]]
