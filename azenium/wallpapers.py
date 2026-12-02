"""Wallpaper catalogue for the new tab page.

All files live under ``assets/wallpapers`` and are resized to 1920x1080 so the
repository stays small.  The "NVazen" category collects the wallpapers shipped
with NVazen Linux / drawn for it; "Other" collects free-license photos.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WALLPAPER_DIR = ROOT / "assets" / "wallpapers"
NEWTAB_DIR = ROOT / "assets" / "newtab"

#: id, display name, category, image file, thumbnail file, credit / license
CATALOG = [
    {
        "id": "nvazen-azen-blue",
        "name": "Azen Blue",
        "category": "NVazen",
        "file": "nvazen/azen-bluemtn.jpg",
        "thumb": "thumbs/azen-bluemtn.jpg",
        "credit": "NVazen / Azen wallpaper",
        "license": "NVazen",
    },
    {
        "id": "nvazen-horos",
        "name": "Horos Bubbles",
        "category": "NVazen",
        "file": "nvazen/horos.jpg",
        "thumb": "thumbs/horos.jpg",
        "credit": "KDE Horos wallpaper",
        "license": "KDE",
    },
    {
        "id": "nvazen-ultra",
        "name": "Azen Ultra",
        "category": "NVazen",
        "file": "nvazen/ultra.jpg",
        "thumb": "thumbs/ultra.jpg",
        "credit": "NVazen wallpaper",
        "license": "NVazen",
    },
    {
        "id": "nvazen-fluent",
        "name": "Azen Fluent",
        "category": "NVazen",
        "file": "nvazen/fluent-bubbles.jpg",
        "thumb": "thumbs/fluent-bubbles.jpg",
        "credit": "NVazen wallpaper",
        "license": "NVazen",
    },
    {
        "id": "other-misty-peaks",
        "name": "Misty Peaks",
        "category": "Other",
        "file": "other/misty-peaks.jpg",
        "thumb": "thumbs/misty-peaks.jpg",
        "credit": "Unsplash photo 1506905925346-21bda4d32df4",
        "license": "Unsplash License",
    },
    {
        "id": "other-forest-light",
        "name": "Forest Light",
        "category": "Other",
        "file": "other/forest-light.jpg",
        "thumb": "thumbs/forest-light.jpg",
        "credit": "Unsplash photo 1441974231531-c6227db76b6e",
        "license": "Unsplash License",
    },
    {
        "id": "other-bubble-nebula",
        "name": "Bubble Nebula",
        "category": "Other",
        "file": "other/bubble-nebula.jpg",
        "thumb": "thumbs/bubble-nebula.jpg",
        "credit": "Unsplash photo 1462331940025-496dfbfc7564",
        "license": "Unsplash License",
    },
    {
        "id": "other-desert-mesa",
        "name": "Desert Mesa",
        "category": "Other",
        "file": "other/desert-mesa.jpg",
        "thumb": "thumbs/desert-mesa.jpg",
        "credit": "Unsplash photo 1509316785289-025f5b846b35",
        "license": "Unsplash License",
    },
]

BY_ID = {item["id"]: item for item in CATALOG}
CATEGORIES = ("NVazen", "Other")


def ids() -> set[str]:
    return set(BY_ID)


def get(wallpaper_id: str) -> dict | None:
    return BY_ID.get(wallpaper_id)


def path_for(wallpaper_id: str) -> Path | None:
    item = BY_ID.get(wallpaper_id)
    return WALLPAPER_DIR / item["file"] if item else None


def thumb_for(wallpaper_id: str) -> Path | None:
    item = BY_ID.get(wallpaper_id)
    return WALLPAPER_DIR / item["thumb"] if item else None


def newtab_relpath(wallpaper_id: str) -> str:
    """Path relative to assets/newtab/index.html (what the page can load)."""
    item = BY_ID.get(wallpaper_id)
    if not item:
        return ""
    return Path(os.path.relpath(WALLPAPER_DIR / item["file"], NEWTAB_DIR)).as_posix()
