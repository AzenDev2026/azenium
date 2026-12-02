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
import re
from pathlib import Path

from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings

from . import APP_VERSION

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


def build_user_agent(default_ua: str) -> str:
    """把 QtWebEngine 的默认 UA 改成 Azenium 的。

    默认值是（Qt 6.11 / Chromium 140）：
        Mozilla/5.0 (...) AppleWebKit/537.36 (KHTML, like Gecko)
        QtWebEngine/6.11.2 Chrome/140.0.0.0 Safari/537.36

    网站（包括 WhatIsMyBrowser 这类检测站）看到 QtWebEngine 就会把浏览器
    标成「QtWebEngine 140」。这里把引擎令牌换成 Azenium，并保留 Chrome
    令牌（网站靠它判断内核兼容性），得到：
        ... Azenium/140.0.0.0 Chrome/140.0.0.0 Safari/537.36

    注意：Azenium 版本取 Chromium 版本（140），所以检测站若认识自定义
    Azenium 令牌，会显示「Azenium 140」；不认识时通常回落到 Chrome 140，
    至少不再是 QtWebEngine。
    """
    chrome = re.search(r"Chrome/([\d.]+)", default_ua)
    version = chrome.group(1) if chrome else APP_VERSION
    ua = re.sub(r"QtWebEngine/[\d.]+", f"Azenium/{version}", default_ua)
    if "Azenium/" not in ua:
        # 万一上游换了 UA 格式，至少把 Azenium 塞到 Chrome 前面
        if "Chrome/" in ua:
            ua = ua.replace("Chrome/", f"Azenium/{version} Chrome/", 1)
        else:
            ua = f"{ua} Azenium/{version}".strip()
    return ua


def create_profile(parent=None) -> QWebEngineProfile:
    """Create the shared on-disk profile.  Call after QApplication exists."""
    profile = QWebEngineProfile(PROFILE_NAME, parent)

    # 让网站看到 Azenium 而不是 QtWebEngine（Chrome 令牌保留给兼容性判断）
    profile.setHttpUserAgent(build_user_agent(profile.httpUserAgent()))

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
