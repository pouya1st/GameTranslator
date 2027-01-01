"""Locations shared by source and installed builds."""
import os
from pathlib import Path
import sys


def resource_root():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def data_root():
    override = os.environ.get("GAMETRANSLATOR_DATA_DIR")
    if override:
        return Path(override)
    if getattr(sys, "frozen", False):
        if (Path(sys.executable).parent / "portable.flag").is_file():
            return Path(sys.executable).parent / "GameTranslator-data"
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "GameTranslator"
    return resource_root()


def settings_file():
    folder = data_root()
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "settings.json"


def default_tiny_models():
    bundled = resource_root() / "native" / "tiny-models"
    if bundled.is_dir():
        return bundled
    return Path.home() / "Downloads" / "game translation project"
