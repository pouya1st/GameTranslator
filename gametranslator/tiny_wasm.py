"""Local TinyASR using its official single-thread WebAssembly build."""
import gzip
import json
from pathlib import Path
import time

import numpy as np
import wasmtime as wasm


class TinyWasm:
    def __init__(self, module_path: Path, model_dir: Path, low_cpu: bool = True):
        self.engine = wasm.Engine()
        self.store = wasm.Store(self.engine)
        preferred = module_path.with_name("tinyasr-relaxed.wasm")
        try:
            module = wasm.Module.from_file(self.engine, str(preferred if preferred.exists() else module_path))
        except wasm.WasmtimeError:
            module = wasm.Module.from_file(self.engine, str(module_path))
        clock = wasm.Func(self.store, wasm.FuncType([], [wasm.ValType.f64()]), time.perf_counter)
        self.instance = wasm.Instance(self.store, module, [clock])
        self.exports = self.instance.exports(self.store)
        self.memory = self.exports["memory"]
        self.model = self.session = 0
        if self.call("tinyasr_version") != 10:
            raise RuntimeError("Unsupported TinyASR WebAssembly API version.")
        allocated = []
        try:
            for name in ("en-fa.tzf.gz", "silero_vad.onnx.gz"):
                with gzip.open(model_dir / name, "rb") as stream:
                    data = stream.read()
                allocated.append(self.put(data))
            error = self.put(bytes(512))
            allocated.append(error)
            asr, vad = allocated[:2]
            self.model = self.call("tinyasr_load", asr[0], asr[1], vad[0], vad[1], error[0], error[1])
            if not self.model:
                raise RuntimeError(self.string(error[0]) or "TinyASR model could not be loaded.")
            lang = self.put(b"en\0")
            allocated.append(lang)
            self.session = self.call("tinyasr_session_new", self.model, lang[0],
                                     self.call("tinyasr_clock"), 1, int(low_cpu), error[0], error[1])
            if not self.session:
                raise RuntimeError(self.string(error[0]) or "TinyASR session could not be created.")
        except Exception:
            self.close()
            raise
        finally:
            for pointer, length in reversed(allocated):
                self.call("tinyasr_dealloc", pointer, length)

    def call(self, name, *args):
        return self.exports[name](self.store, *args)

    def put(self, data):
        pointer = self.call("tinyasr_alloc", len(data))
        self.memory.write(self.store, data, pointer)
        return pointer, len(data)

    def string(self, pointer):
        if not pointer:
            return ""
        # JSON and error strings are NUL terminated in linear memory.
        end = pointer
        while True:
            chunk = self.memory.read(self.store, end, min(end + 256, self.memory.data_len(self.store)))
            if 0 in chunk:
                end += chunk.index(0)
                break
            if not chunk:
                raise RuntimeError("Unterminated TinyASR string.")
            end += len(chunk)
        return bytes(self.memory.read(self.store, pointer, end)).decode("utf-8")

    def push(self, samples):
        data = np.ascontiguousarray(samples, dtype="<f4")
        pointer, length = self.put(data.tobytes())
        try:
            result = self.call("tinyasr_session_push", self.session, pointer, data.size)
            return json.loads(self.string(result) or "[]")
        finally:
            self.call("tinyasr_dealloc", pointer, length)

    def finish(self):
        return json.loads(self.string(self.call("tinyasr_session_finish", self.session)) or "[]")

    def close(self):
        if self.session:
            self.call("tinyasr_session_free", self.session)
            self.session = 0
        if self.model:
            self.call("tinyasr_free", self.model)
            self.model = 0
