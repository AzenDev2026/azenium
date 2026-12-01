"""Persistent Chromium profile for Azenium.

Qt's implicit default profile is *off-the-record*: it has no storage name, keeps
the HTTP cache in memory and uses ``NoPersistentCookies``.  That is why a
Google/GitHub log-in made in Azenium was forgotten as soon as the window
closed - and why every page had to be downloaded again on each start.

This module builds an explicit, named profile that lives on disk instead:

* cookies (including session cookies) are written to ``~/.local/share/azenium``
* the HTTP cache goes to ``~/.cache/azenium``
* downloads go to ``~/Downloads``

Call :func:`create_profile` once, keep a reference to it for the whole run and
pass it to every tab.
"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings

PROFILE_NAME = "Azenium"


def _xdg_dir(env: str, fallback: Path) -> Path:
    value = os.environ.get(env, "").strip()
    return Path(value).expanduser() if value else fallback


DATA_DIR = _xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share") / "azenium"
CACHE_DIR = _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / "azenium"

#: Cookies, localStorage, IndexedDB, service workers ... (must survive restarts)
STORAGE_PATH = DATA_DIR / "storage"
#: HTTP cache (safe to delete, only affects speed)
HTTP_CACHE_PATH = CACHE_DIR / "cache"

HTTP_CACHE_MB = 256


def create_profile(parent=None) -> QWebEngineProfile:
    """Create the shared on-disk profile.  Call after QApplication exists."""
    profile = QWebEngineProfile(PROFILE_NAME, parent)

    STORAGE_PATH.mkdir(parents=True, exist_ok=True)
    HTTP_CACHE_PATH.mkdir(parents=True, exist_ok=True)

    # These have to be set before the first page is loaded.
    profile.setPersistentStoragePath(str(STORAGE_PATH))
    profile.setCachePath(str(HTTP_CACHE_PATH))
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
    profile.setHttpCacheMaximumSize(HTTP_CACHE_MB * 1024 * 1024)
    # ForcePersistentCookies also stores *session* cookies, so log-ins survive
    # a restart even when the site does not set an explicit expiry date.
    profile.setPersistentCookiesPolicy(
        QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
    )
    profile.setDownloadPath(str(Path.home() / "Downloads"))

    # 速度相关的小开关：提前解析 DNS、异步滚动、允许 2D canvas 加速
    settings = profile.settings()
    for attribute, enabled in (
        (QWebEngineSettings.WebAttribute.DnsPrefetchEnabled, True),
        (QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True),
        (QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True),
        (QWebEngineSettings.WebAttribute.WebGLEnabled, True),
    ):
        try:
            settings.setAttribute(attribute, enabled)
        except Exception:
            pass
    return profile


def clear_cache(profile: QWebEngineProfile) -> None:
    """Empty the HTTP cache.  Cookies (log-ins) are kept."""
    profile.clearHttpCache()


def clear_site_data(profile: QWebEngineProfile) -> None:
    """Forget cookies and per-site storage - this signs the user out."""
    profile.cookieStore().deleteAllCookies()
    profile.clearHttpCache()
    profile.clearAllVisitedLinks()
