"""Locations shared by source and installed builds."""
import os
from pathlib import Path
import sys


def resource_root():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def settings_file():
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        folder = base / "GameTranslator"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "settings.json"
    return resource_root() / "settings.json"


def default_tiny_models():
    bundled = resource_root() / "native" / "tiny-models"
    if bundled.is_dir():
        return bundled
    return Path.home() / "Downloads" / "game translation project"
