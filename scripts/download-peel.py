"""Download the official Peel Listen 1 71 MB CPU model files."""
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent.parent / "native" / "peel-listen-1"
BASE = "https://huggingface.co/BananaPeelLabs/peel-listen-1/resolve/main/"
FILES = {
    "71mb/encoder.int8.onnx": 69150050,
    "71mb/decoder.int8.onnx": 1317934,
    "71mb/joiner.int8.onnx": 261395,
    "71mb/tokens.txt": 5180,
    "bpe.vocab": 12576,
    "low-memory.cfg": 39,
    "silero_vad.onnx": 1807522,
}

def download(item):
    name, size = item
    destination = ROOT / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and destination.stat().st_size == size:
        print("Present:", name, flush=True)
        return
    print("Downloading:", name, flush=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    subprocess.run(["curl.exe", "-L", "--fail", "--retry", "2", "--connect-timeout", "20",
                    "--max-time", "600", "--continue-at", "-", "--silent", "--show-error", "--output", str(temporary),
                    BASE + name], check=True)
    if temporary.stat().st_size != size:
        raise RuntimeError(f"Unexpected size for {name}: {temporary.stat().st_size}, expected {size}")
    temporary.replace(destination)
    print("Ready:", name, flush=True)


with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(download, FILES.items()))
