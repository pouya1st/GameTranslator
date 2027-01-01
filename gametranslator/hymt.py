"""Local HY-MT GGUF translation through the bundled llama.cpp server."""
import json
from pathlib import Path
import socket
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def translation_prompt(text: str) -> str:
    return f"Translate the following segment into Persian, without additional explanation.\n\n{text}"


class HYMT:
    def __init__(self, model: Path, executable: Path, gpu_layers: int = 0):
        if not model.is_file():
            raise FileNotFoundError(f"GGUF model not found: {model}")
        if not executable.is_file():
            raise FileNotFoundError(f"llama.cpp runtime not found: {executable}")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(
            [str(executable.resolve()), "--model", str(model.resolve()), "--host", "127.0.0.1",
             "--port", str(port), "--gpu-layers", str(gpu_layers), "--ctx-size", "1024",
             "--threads", "4", "--threads-batch", "4", "--parallel", "1", "--no-webui", "--alias", "hy-mt"],
            cwd=executable.resolve().parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=flags,
        )
        try:
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(f"llama-server exited with code {self.process.returncode}.")
                try:
                    with urlopen(self.url + "/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    pass
                time.sleep(.25)
            else:
                raise TimeoutError("Timed out loading the HY-MT model.")
        except Exception:
            self.close()
            raise

    def translate(self, text: str, final: bool = False) -> str:
        if not text.strip():
            return ""
        payload = {"model": "hy-mt", "messages": [{"role": "user", "content": translation_prompt(text)}],
                   "temperature": 0, "top_p": .6,
                   "max_tokens": 192 if final else min(96, max(24, len(text.split()) * 6)), "stream": False,
                   "repeat_penalty": 1.05}
        request = Request(self.url + "/v1/chat/completions", data=json.dumps(payload).encode("utf-8"),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=60) as response:
            result = json.load(response)
        return result["choices"][0]["message"]["content"].strip()

    def stream_translate(self, text: str, final: bool = False):
        """Yield the growing Persian translation as llama.cpp generates tokens."""
        if not text.strip():
            return
        payload = {"model": "hy-mt", "messages": [{"role": "user", "content": translation_prompt(text)}],
                   "temperature": 0, "top_p": .6,
                   "max_tokens": 192 if final else min(96, max(24, len(text.split()) * 6)),
                   "stream": True, "repeat_penalty": 1.05}
        request = Request(self.url + "/v1/chat/completions", data=json.dumps(payload).encode("utf-8"),
                          headers={"Content-Type": "application/json"})
        result = ""
        with urlopen(request, timeout=60) as response:
            for line in response:
                if not line.startswith(b"data:"):
                    continue
                data = line[5:].strip()
                if data == b"[DONE]":
                    break
                choice = json.loads(data)["choices"][0]
                token = choice.get("delta", {}).get("content") or ""
                if token:
                    result += token
                    yield result.strip()

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
