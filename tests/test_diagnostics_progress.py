import io
import logging
from pathlib import Path

from gametranslator import diagnostics, http_client, model_manager


def test_logs_export_and_rotation_order(tmp_path, monkeypatch):
    monkeypatch.setenv("GAMETRANSLATOR_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(diagnostics, "_logger", None)
    diagnostics.event("Application started")
    logger = diagnostics._logger
    try:
        path = diagnostics.log_path()
        Path(str(path) + ".1").write_text("Earlier event", encoding="utf-8")
        diagnostics.status_event("Translation error: private service message")
        diagnostics.status_event("Listening | ASR RTF 0.5")
        destination = tmp_path / "export.txt"
        diagnostics.export_log(destination)
        text = destination.read_text(encoding="utf-8")
        assert text.index("Earlier event") < text.index("Application started")
        assert "Translation error occurred" in text
        assert "private service message" not in text
        assert "ASR RTF" not in text
    finally:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)


def test_stream_reports_bytes(tmp_path, monkeypatch):
    class Response(io.BytesIO):
        headers = {"Content-Length": "5"}
    monkeypatch.setattr(http_client.shutil, "which", lambda _: None)
    monkeypatch.setattr(http_client, "urlopen", lambda *a, **kw: Response(b"hello"))
    updates = []
    target = tmp_path / "file"
    http_client.fetch_file("https://example.invalid/file", target,
                           progress=lambda *values: updates.append(values))
    assert target.read_bytes() == b"hello"
    assert updates[-1] == (5, 5)


def test_download_reports_completed_files(tmp_path, monkeypatch):
    import hashlib
    data = b"example"
    digest = hashlib.sha256(data).hexdigest()
    monkeypatch.setitem(model_manager.MODELS, "test", ("https://example.invalid/", {"one": digest, "two": digest}))
    updates = []
    model_manager.download_model("test", tmp_path, opener=lambda *a, **kw: io.BytesIO(data),
                                 transfer_progress=lambda *values: updates.append(values))
    assert updates[-1] == ("two", 2, 2, 0, 0)
