"""Address-bar suggestions: built-in sites, visited pages and fuzzy matching.

The ranking is intentionally simple and local (no network round-trip):

* exact/prefix host matches rank highest (``github`` -> github.com),
* title/url substring and token matches follow,
* a longest-common-prefix + difflib score catches neighbours such as
  ``github`` -> ``gitlab``,
* history gets a small bonus for visit count and recency.

Everything is returned as :class:`Suggestion` objects; the window turns them
into rows in a QCompleter popup.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import quote_plus, urlsplit

#: name, url, extra keywords
BUILTIN: list[tuple[str, str, str]] = [
    ("GitHub", "https://github.com", "git code repository github"),
    ("GitLab", "https://gitlab.com", "git code repository gitlab"),
    ("Google", "https://www.google.com", "search google"),
    ("Google Maps", "https://maps.google.com", "maps directions google maps"),
    ("YouTube", "https://www.youtube.com", "video youtube"),
    ("Gmail", "https://mail.google.com", "mail email gmail"),
    ("Wikipedia", "https://www.wikipedia.org", "wiki encyclopedia"),
    ("Reddit", "https://www.reddit.com", "forum reddit"),
    ("X", "https://x.com", "twitter social x"),
    ("Stack Overflow", "https://stackoverflow.com", "stackoverflow programming questions"),
    ("Arch Wiki", "https://wiki.archlinux.org", "arch linux wiki documentation"),
    ("Arch Linux", "https://archlinux.org", "arch linux distro"),
    ("AUR", "https://aur.archlinux.org", "arch user repository aur packages"),
    ("KDE", "https://kde.org", "kde plasma desktop"),
    ("NVazen", "https://azen.dev", "nvazen linux distro azen"),
    ("DeepSeek", "https://chat.deepseek.com", "deepseek ai chat"),
    ("Hugging Face", "https://huggingface.co", "huggingface ai models"),
    ("Bilibili", "https://www.bilibili.com", "bilibili video"),
    ("Azenium", "https://github.com/AzenDev2026/azenium", "azenium browser"),
    ("Azen Search", "https://github.com/AzenDev2026/azen-search", "azen search plasma widget"),
    ("DeepTerminal", "https://github.com/AzenDev2026/deepterminal", "deepterminal terminal"),
]

_SEARCH_URL = "https://www.google.com/search?q="
_WORD_RE = re.compile(r"[a-z0-9]+")


@dataclass
class Suggestion:
    kind: str          # "site" | "history" | "url" | "search"
    title: str
    subtitle: str
    url: str
    score: float = 0.0

    def key(self) -> str:
        return self.url.rstrip("/").lower()


def _host(url: str) -> str:
    try:
        host = urlsplit(url).netloc.lower()
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _subsequence(needle: str, haystack: str) -> bool:
    if not needle:
        return False
    it = iter(haystack)
    return all(char in it for char in needle)


def _common_prefix(a: str, b: str) -> int:
    count = 0
    for x, y in zip(a, b):
        if x != y:
            break
        count += 1
    return count


def _score(query: str, title: str, url: str, keywords: str = "") -> float:
    q = query.lower().strip()
    if not q:
        return 0.0
    host = _host(url)
    title_l = title.lower()
    url_l = url.lower()
    words = _WORD_RE.findall(f"{title_l} {host} {keywords.lower()}")

    score = 0.0
    if q == host:
        score = 130
    elif host.startswith(q):
        score = 120
    elif q in host:
        score = 110

    if title_l == q:
        score = max(score, 140)
    elif title_l.startswith(q):
        score = max(score, 100)
    elif q in title_l:
        score = max(score, 90)

    if q in url_l:
        score = max(score, 85)

    if any(word.startswith(q) for word in words):
        score = max(score, 75)
    elif any(q in word for word in words):
        score = max(score, 65)

    if _subsequence(q, title_l) or _subsequence(q, host):
        score = max(score, 55)

    # 邻居匹配：github -> gitlab 这种共享前缀的结果也保留
    prefix = _common_prefix(q, host)
    if prefix >= 3:
        score = max(score, 45 + prefix)

    if len(q) >= 3:
        score = max(score, SequenceMatcher(None, q, host).ratio() * 50)

    return score if score >= 42 else 0.0


def _history_score(row: dict) -> float:
    visits = int(row.get("visits") or 0)
    last = float(row.get("last_visit") or 0)
    bonus = min(12.0, math.log1p(visits) * 3.5)
    age_days = max(0.0, (time.time() - last) / 86400)
    if age_days < 1:
        bonus += 10
    elif age_days < 7:
        bonus += 6
    elif age_days < 30:
        bonus += 3
    return bonus


def _looks_like_address(text: str) -> str | None:
    text = text.strip()
    if not text or " " in text:
        return None
    if text.startswith(("http://", "https://")):
        return text
    if text == "localhost" or text.startswith("localhost:"):
        return "http://" + text
    if "." in text:
        return "https://" + text
    return None


def _display_url(url: str) -> str:
    return url.split("://", 1)[-1]


def suggest(
    query: str,
    history_rows: list[dict] | None = None,
    limit: int = 7,
) -> list[Suggestion]:
    """Return ranked suggestions for *query*, always ending with a search row."""
    query = query.strip()
    if not query:
        return []
    history_rows = history_rows or []
    candidates: list[Suggestion] = []

    for name, url, keywords in BUILTIN:
        score = _score(query, name, url, keywords)
        if score:
            # Prefer the curated site when the typed name is an exact/prefix
            # match; history should complement it, not bury it.
            lowered = name.lower()
            if lowered == query.strip().lower():
                score += 30
            elif lowered.startswith(query.strip().lower()):
                score += 20
            else:
                score += 10
            candidates.append(
                Suggestion("site", name, _display_url(url), url, score)
            )

    for row in history_rows:
        url = row.get("url") or ""
        title = (row.get("title") or "").strip() or _host(url)
        score = _score(query, title, url)
        if score:
            candidates.append(
                Suggestion(
                    "history",
                    title,
                    _display_url(url),
                    url,
                    score + _history_score(row),
                )
            )

    address = _looks_like_address(query)
    if address:
        candidates.append(
            Suggestion("url", f"Open {query}", _display_url(address), address, 135)
        )

    # Deduplicate: same URL may be both a built-in site and a history row.
    best: dict[str, Suggestion] = {}
    for item in candidates:
        key = item.key()
        current = best.get(key)
        if current is None:
            best[key] = item
        elif item.kind == "history" and current.kind == "site":
            # The curated site name is nicer than a history title that is
            # sometimes just the URL; keep it and inherit the history boost.
            current.score = max(current.score, item.score)
        elif current.kind == "history" and item.kind == "site":
            item.score = max(item.score, current.score)
            best[key] = item
        elif item.score > current.score:
            best[key] = item

    ranked = sorted(best.values(), key=lambda item: item.score, reverse=True)
    ranked = ranked[:limit]

    search_url = _SEARCH_URL + quote_plus(query)
    ranked.append(
        Suggestion("search", f"Search Google for “{query}”", "Google search", search_url)
    )
    return ranked
