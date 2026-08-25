"""Persistent application paths for source and frozen builds."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path


def application_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def data_dir() -> Path:
    directory = application_dir() / ("database" if getattr(sys, "frozen", False) else "folder")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def assets_dir() -> Path:
    target = application_dir() / "assets"
    target.mkdir(parents=True, exist_ok=True)
    bundled = Path(getattr(sys, "_MEIPASS", application_dir())) / "assets"
    if bundled.is_dir():
        for source in bundled.iterdir():
            destination = target / source.name
            if source.is_file() and not destination.exists():
                shutil.copy2(source, destination)
    return target
