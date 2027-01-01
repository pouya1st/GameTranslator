"""Copy installed distribution license texts into a frozen distribution."""
import importlib.metadata as metadata
from pathlib import Path
import shutil
import sys


destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=True)
packages = ("PySide6-Essentials", "shiboken6", "sherpa-onnx", "sherpa-onnx-core",
            "PyAudioWPatch", "wasmtime", "numpy", "scipy", "soundfile", "cffi",
            "pycparser", "sentencepiece", "PyYAML", "typing_extensions")
for name in packages:
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        continue
    for item in dist.files or ():
        parts = Path(str(item)).parts
        lower = str(item).lower()
        if ".." in parts or not any(word in lower for word in ("license", "copying", "notice")):
            continue
        source = Path(dist.locate_file(item))
        if source.is_file() and source.stat().st_size < 5_000_000:
            target = destination / name / Path(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.is_file():
    shutil.copy2(python_license, destination / "Python-LICENSE.txt")
