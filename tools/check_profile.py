"""Two-phase check that the Azenium profile really persists cookies.

    PYTHONPATH=. QT_QPA_PLATFORM=offscreen .venv/bin/python3 tools/check_profile.py seed
    PYTHONPATH=. QT_QPA_PLATFORM=offscreen .venv/bin/python3 tools/check_profile.py verify

`seed` writes a probe cookie through the profile; `verify` starts a *new*
process with the same profile and checks that the cookie is still there.
"""

import sys

from PyQt6.QtCore import QDateTime, QTimer, QUrl
from PyQt6.QtNetwork import QNetworkCookie
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView

from azenium import profile as profile_store

PROBE = "azenium_probe"


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    app = QApplication(sys.argv)
    store = profile_store.create_profile(app)

    # A page is needed before the cookie store is wired to disk.
    view = QWebEngineView()
    view.setPage(QWebEnginePage(store, view))
    view.resize(320, 240)

    print("offTheRecord:", store.isOffTheRecord(), flush=True)
    print("storage:", store.persistentStoragePath(), flush=True)
    print("cache:", store.cachePath(), flush=True)

    if mode == "seed":
        def seed(_ok: bool) -> None:
            cookie = QNetworkCookie(PROBE.encode(), b"alive")
            cookie.setDomain(".example.org")
            cookie.setPath("/")
            cookie.setExpirationDate(QDateTime.currentDateTime().addDays(1))
            store.cookieStore().setCookie(cookie)
            print("seeded probe cookie", flush=True)
            QTimer.singleShot(1500, app.quit)

        view.loadFinished.connect(seed)
        view.load(QUrl("about:blank"))
        app.exec()
        return 0

    view.load(QUrl("about:blank"))
    QTimer.singleShot(2500, app.quit)
    app.exec()

    # 直接从磁盘上的 Cookie 数据库确认（比 cookieAdded 信号可靠）
    import sqlite3

    db = profile_store.STORAGE_PATH / "Cookies"
    if not db.exists():
        print("cookies db missing:", db, flush=True)
        return 1
    con = sqlite3.connect(str(db))
    try:
        rows = con.execute(
            "select host_key, name, value, is_persistent from cookies"
        ).fetchall()
    finally:
        con.close()
    print("cookies on disk:", rows, flush=True)
    hit = any(r[1] == PROBE for r in rows)
    print("PROBE FOUND:", hit, flush=True)
    return 0 if hit else 1


if __name__ == "__main__":
    sys.exit(main())
