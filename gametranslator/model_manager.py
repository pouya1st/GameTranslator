"""Explicit, checksum-verified downloads of the optional speech models."""
import hashlib
from pathlib import Path
from .http_client import DownloadCancelled, fetch_file

PEEL_BASE = "https://huggingface.co/BananaPeelLabs/peel-listen-1/resolve/e0b0d515b74bdc63f7ca8dd63a95493038d35392/"
TINY_BASE = "https://huggingface.co/TelegramMessenger/TinyASR/resolve/688bb321efd4609a4ff1378647faba0a6ce4e48e/models/"
MODELS = {
    "peel": (PEEL_BASE, {
        "71mb/encoder.int8.onnx": "1d4aebf88769c32a29b0c57a27b66cb6e857b2816a42543f44715a92bb903299",
        "71mb/decoder.int8.onnx": "f563130651337cc46c051b1610feca10c546efe0831d4a9e4add25b896543baa",
        "71mb/joiner.int8.onnx": "7aa80a0f34fc9892ced0786ca352e479462386dba265788535a198fa718b2cb7",
        "71mb/tokens.txt": "a238b7a0fa67aa6be998ca13dd129d69c50639970583e32232dd149e5448210a",
        "bpe.vocab": "61b1d1041920f2c48a351a62775aa03170a90dc1ba1ccbc5da600a8ea94863b1",
        "low-memory.cfg": "bb0501c263af84372a9f859cea1e24ce53ed53961c05002de341c54c8b2520bd",
        "silero_vad.onnx": "a35ebf52fd3ce5f1469b2a36158dba761bc47b973ea3382b3186ca15b1f5af28",
    }),
    "tiny": (TINY_BASE, {
        "en-fa.tzf.gz": "026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411",
        "silero_vad.onnx.gz": "4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13",
    }),
}


def model_files(engine, folder):
    """Accept the upstream layout or a folder containing the files together."""
    folder = Path(folder)
    if folder.is_file():
        folder = folder.parent
    result = {}
    for name in MODELS[engine][1]:
        relative = Path(name)
        options = [folder / relative]
        if engine == "peel":
            options.append(folder / relative.name)
            if folder.name.lower() == "71mb":
                options.append(folder.parent / relative)
        result[name] = next((path for path in options if path.is_file()), options[0])
    return result


def locate_model(engine, selected):
    if not str(selected):
        return None
    selected = Path(selected)
    base = selected.parent if selected.is_file() else selected
    candidates = [base.parent, base] if base.name.lower() == "71mb" else [base]
    candidates += [base / name for name in ("peel-listen-1", "tiny-models", "tinyasr", "71mb")]
    for folder in candidates:
        if all(path.is_file() for path in model_files(engine, folder).values()):
            return folder
    return None


def model_ready(engine, folder):
    return locate_model(engine, folder) is not None


def download_model(engine, folder, progress=lambda _: None, opener=None, cancelled=lambda: False,
                   transfer_progress=lambda *_: None):
    base, files = MODELS[engine]
    for index, (name, expected) in enumerate(files.items()):
        if cancelled():
            raise DownloadCancelled()
        target = Path(folder) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file():
            with target.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == expected:
                    transfer_progress(name, index + 1, len(files), 0, 0)
                    continue
        partial = target.with_name(target.name + ".part")
        digest = hashlib.sha256()
        try:
            progress(name)
            transfer_progress(name, index, len(files), 0, 0)
            if opener is None:
                fetch_file(base + name, partial, cancelled,
                           progress=lambda received, total: transfer_progress(name, index, len(files), received, total))
                with partial.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256")
            else:
                with opener(base + name, timeout=60) as response, partial.open("wb") as stream:
                    while chunk := response.read(1024 * 1024):
                        digest.update(chunk)
                        stream.write(chunk)
            if digest.hexdigest() != expected:
                raise ValueError(f"Model checksum mismatch: {name}")
            partial.replace(target)
            transfer_progress(name, index + 1, len(files), 0, 0)
        finally:
            partial.unlink(missing_ok=True)
