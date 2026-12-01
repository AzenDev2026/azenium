"""Azenium 标签页：封装 QWebEngineView（Chromium 内核）并提供状态信号。"""

from urllib.parse import quote

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QVBoxLayout, QWidget
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView


def resolve_url(text: str, fallback_url: str) -> QUrl:
    """把地址栏输入转成可导航的 URL。

    规则：
    - 空输入 → 打开新标签页地址（https://azen.dev/search）
    - 已带协议（http/https/file/about）→ 原样使用
    - localhost → http://localhost
    - 含点且无空格（像域名）→ 自动补 https://
    - 其余 → Google 搜索（与 azen.dev/search 网页的搜索行为一致）
    """
    t = text.strip()
    if not t:
        return QUrl(fallback_url)
    if t == "localhost" or t.startswith("localhost:"):
        return QUrl("http://" + t)
    if t.startswith(("http://", "https://", "file://", "about:", "data:")):
        return QUrl(t)
    if "." in t and " " not in t:
        return QUrl("https://" + t)
    return QUrl("https://www.google.com/search?q=" + quote(t))


class BrowserTab(QWidget):
    """一个标签页：内部是一个 Chromium 内核的网页视图。"""

    title_changed = pyqtSignal(object, str)     # (tab, 标题)
    icon_changed = pyqtSignal(object, object)   # (tab, QIcon)
    url_changed = pyqtSignal(object, object)    # (tab, QUrl)
    loading_changed = pyqtSignal(object, bool)  # (tab, 是否加载中)

    def __init__(self, profile=None, parent=None, background: str = "#202020"):
        super().__init__(parent)
        self._loading = False
        self._background = background
        self.view = QWebEngineView(self)
        if profile is not None:
            # 用共享的持久化 profile 建页面：cookie / 缓存才会落到磁盘上。
            # （QWebEngineView 构造时会先挂一个默认 profile 的临时页面，
            #   这里立刻换成持久化页，临时页面随 view 一起销毁。）
            page = QWebEnginePage(profile, self.view)
            # 先用窗口底色铺满，首帧到来前不会闪一下白屏
            page.setBackgroundColor(QColor(background))
            self.view.setPage(page)
        else:
            self.view.page().setBackgroundColor(QColor(background))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.view)

        self.view.titleChanged.connect(lambda t: self.title_changed.emit(self, t))
        self.view.iconChanged.connect(lambda i: self.icon_changed.emit(self, i))
        self.view.urlChanged.connect(lambda u: self.url_changed.emit(self, u))
        self.view.loadStarted.connect(self._on_load_started)
        self.view.loadFinished.connect(self._on_load_finished)

    # ------------------------------------------------------------------
    def _on_load_started(self):
        self._loading = True
        self.loading_changed.emit(self, True)

    def _on_load_finished(self, _ok: bool):
        self._loading = False
        self.loading_changed.emit(self, False)

    def is_loading(self) -> bool:
        """是否正在加载（QWebEngineView 本身没有 isLoading 接口）。"""
        return self._loading

    def load(self, url):
        """加载 QUrl 或字符串地址（防御：绝不把 bool 等杂值传给 QUrl）。"""
        if isinstance(url, QUrl):
            self.view.load(url)
        elif isinstance(url, str):
            self.view.load(QUrl(url))
        # 其他类型（None/False 等）静默忽略，由调用方保证传入合法地址

    def set_background(self, color: str) -> None:
        """Follow the app theme (called when the user switches light/dark)."""
        self._background = color
        try:
            self.view.page().setBackgroundColor(QColor(color))
        except RuntimeError:
            pass

    def zoom_factor(self) -> float:
        return self.view.zoomFactor()

    def set_zoom_factor(self, factor: float) -> None:
        self.view.setZoomFactor(factor)
