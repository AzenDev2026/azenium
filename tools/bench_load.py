"""Measure Azenium's page-load latency under different Chromium flags.

    .venv/bin/python tools/bench_load.py [URL ...]

Runs headless-ish (a real window is shown for a moment) and prints, for every
URL: time from loadStarted to loadFinished for a cold run and then a warm
reload, plus the process start-to-show time.  Compare runs by exporting
different ``QTWEBENGINE_CHROMIUM_FLAGS``.
"""

from __future__ import annotations

import os
import statistics
import sys
import time

START = time.monotonic()

from PyQt6.QtCore import QUrl, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile  # noqa: E402
from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: E402

DEFAULT_URLS = [
    "https://example.com/",
    "https://www.google.com/search?q=azen",
    "https://github.com/AzenDev2026",
]

ROUNDS = 2


def main() -> int:
    urls = [a for a in sys.argv[1:] if not a.startswith("-")] or DEFAULT_URLS

    app = QApplication(sys.argv[:1])
    app.setApplicationName("AzeniumBench")

    profile = QWebEngineProfile("bench", app)
    storage = "/tmp/azenium-bench-profile"
    profile.setPersistentStoragePath(storage)
    profile.setCachePath(storage + "/cache")
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)

    view = QWebEngineView()
    page = QWebEnginePage(profile, view)
    view.setPage(page)
    view.resize(1280, 800)
    view.show()
    shown = time.monotonic()
    print(f"flags: {os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS', '(none)')}")
    print(f"startup (import -> window shown): {(shown - START) * 1000:.0f} ms")

    samples: dict[str, list[float]] = {}
    state = {"url": "", "started": 0.0, "round": 0}

    def next_url() -> None:
        if not urls:
            report()
            return
        url = urls[0]
        state["url"] = url
        state["started"] = time.monotonic()
        view.load(QUrl(url))

    def on_finished(ok: bool) -> None:
        elapsed = (time.monotonic() - state["started"]) * 1000
        url = state["url"]
        samples.setdefault(url, []).append(elapsed)

        def report_paint(data) -> None:
            nav = data.get("nav", {})
            print(
                f"  {url}  round {len(samples[url])}: {elapsed:.0f} ms  (ok={ok})"
                f"  responseStart={nav.get('responseStart', -1):.0f}"
                f"  dcl={nav.get('domContentLoadedEventEnd', -1):.0f}"
                f"  loadEnd={nav.get('loadEventEnd', -1):.0f}"
                f"  fcp={data.get('fcp', -1):.0f}"
            )

        page.runJavaScript(
            "(() => { const n = performance.getEntriesByType('navigation')[0] || {};"
            " const p = performance.getEntriesByName('first-contentful-paint')[0] || {};"
            " return {nav: n.toJSON ? n.toJSON() : {}, fcp: p.startTime || -1}; })()",
            report_paint,
        )
        if len(samples[url]) < ROUNDS:
            QTimer.singleShot(150, view.reload)
            state["started"] = time.monotonic()
        else:
            urls.pop(0)
            QTimer.singleShot(150, next_url)

    def report() -> None:
        print("\nsummary (median of cold+warm):")
        for url, values in samples.items():
            print(f"  {url}: {statistics.median(values):.0f} ms  {[round(v) for v in values]}")
        app.quit()

    page.loadFinished.connect(on_finished)
    QTimer.singleShot(100, next_url)
    QTimer.singleShot(60000, app.quit)  # hard stop
    app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
