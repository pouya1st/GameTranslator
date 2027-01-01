"""Fetch the official TinyASR English/Persian and Silero model files."""
import hashlib
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent.parent / "native" / "tiny-models"
root.mkdir(parents=True, exist_ok=True)
base = "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/"
files = {
    "en-fa.tzf.gz": "026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411",
    "silero_vad.onnx.gz": "4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13",
}
for name, expected in files.items():
    target = root / name
    if not target.is_file() or hashlib.file_digest(target.open("rb"), "sha256").hexdigest() != expected:
        subprocess.run(["curl.exe", "-L", "--fail", "--retry", "3", "-o", str(target), base + name], check=True)
    with target.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise RuntimeError(f"SHA-256 mismatch: {name}")
    print("Ready:", target)
