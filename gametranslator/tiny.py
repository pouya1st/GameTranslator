import ctypes as c
import gzip
import hashlib
from pathlib import Path
import json

import numpy as np


def unpack(source: Path, cache: Path) -> Path:
    """Cache an uncompressed model without changing the original."""
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / (digest.hexdigest()[:16] + "-" + source.name.removesuffix(".gz"))
    if not target.exists():
        temporary = target.with_suffix(target.suffix + ".tmp")
        try:
            with gzip.open(source, "rb") as src, temporary.open("wb") as dst:
                import shutil
                shutil.copyfileobj(src, dst)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return target


class TinyASR:
    """Single-thread-owned wrapper for the official TinyASR C API (version 10)."""

    def __init__(self, dll: Path, model_dir: Path, cache: Path):
        self.lib = c.CDLL(str(dll.resolve()))
        ptr, size, string = c.c_void_p, c.c_size_t, c.c_char_p
        signatures = {
            "tinyasr_version": (c.c_uint32, []),
            "tinyasr_load_file": (ptr, [string, string, string, size]),
            "tinyasr_set_threads": (None, [ptr, c.c_uint32]),
            "tinyasr_free": (None, [ptr]),
            "tinyasr_session_new": (ptr, [ptr, string, ptr, c.c_uint32, c.c_int, string, size]),
            "tinyasr_session_push": (string, [ptr, c.POINTER(c.c_float), size]),
            "tinyasr_session_finish": (string, [ptr]),
            "tinyasr_session_free": (None, [ptr]),
        }
        for name, (result, args) in signatures.items():
            fn = getattr(self.lib, name)
            fn.restype, fn.argtypes = result, args
        if self.lib.tinyasr_version() != 10:
            raise RuntimeError("TinyASR DLL must implement C API version 10.")
        asr = unpack(model_dir / "en-fa.tzf.gz", cache)
        vad = unpack(model_dir / "silero_vad.onnx.gz", cache)
        error = c.create_string_buffer(512)
        self.model = self.lib.tinyasr_load_file(str(asr.resolve()).encode(), str(vad.resolve()).encode(), error, len(error))
        if not self.model:
            raise RuntimeError(error.value.decode(errors="replace"))
        self.session = None
        try:
            self.lib.tinyasr_set_threads(self.model, 2)
            self.session = self.lib.tinyasr_session_new(self.model, b"en", None, 1, 1, error, len(error))
            if not self.session:
                raise RuntimeError(error.value.decode(errors="replace"))
        except Exception:
            self.close()
            raise

    def push(self, samples: np.ndarray) -> list:
        data = np.ascontiguousarray(samples, dtype=np.float32)
        result = self.lib.tinyasr_session_push(self.session, data.ctypes.data_as(c.POINTER(c.c_float)), data.size)
        return json.loads(result or b"[]")

    def finish(self) -> list:
        return json.loads(self.lib.tinyasr_session_finish(self.session) or b"[]")

    def close(self):
        if self.session:
            self.lib.tinyasr_session_free(self.session)
            self.session = None
        if self.model:
            self.lib.tinyasr_free(self.model)
            self.model = None
