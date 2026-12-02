"""Azenium 主窗口：标签栏 + 工具栏（导航/地址栏）+ 网页区。"""

import json
from pathlib import Path
from urllib.parse import quote

from PyQt6.QtCore import QEvent, QModelIndex, QSize, Qt, QTimer, QUrl
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QKeySequence,
    QPainter,
    QPalette,
    QShortcut,
    QStandardItem,
    QStandardItemModel,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCompleter,
    QLineEdit,
    QMainWindow,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QTabBar,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, APP_VERSION
from . import config, history, profile, suggestions, sysinfo, theme, wallpapers

from .settings_dialog import SettingsDialog
from .tabbar import BrowserTabStrip

# 内置新标签页（本地 HTML）
NEWTAB_INDEX = (
    Path(__file__).resolve().parent.parent / "assets" / "newtab" / "index.html"
)


class SuggestionDelegate(QStyledItemDelegate):
    """Two-line address-bar suggestion row (title + URL)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._accent = QColor("#4d8dff")

    def set_accent(self, color: str) -> None:
        self._accent = QColor(color)

    def sizeHint(self, option, index):
        width = option.rect.width() if option.rect.width() > 0 else 360
        return QSize(width, 52)

    def paint(self, painter: QPainter, option, index: QModelIndex):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setClipRect(option.rect)

        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        rect = option.rect.adjusted(3, 2, -3, -2)
        if selected:
            fill = QColor(self._accent)
            fill.setAlpha(30)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, 6, 6)

        title = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        subtitle = str(index.data(Qt.ItemDataRole.UserRole + 1) or "")
        text_color = option.palette.color(QPalette.ColorRole.WindowText)
        dim_color = option.palette.color(QPalette.ColorRole.PlaceholderText)

        title_font = QFont(option.font)
        title_font.setWeight(QFont.Weight.Medium)
        sub_font = QFont(option.font)
        if sub_font.pointSizeF() > 0:
            sub_font.setPointSizeF(max(7.5, sub_font.pointSizeF() - 1.5))
        elif sub_font.pixelSize() > 0:
            sub_font.setPixelSize(max(10, sub_font.pixelSize() - 2))

        title_rect = rect.adjusted(12, 5, -12, -26)
        sub_rect = rect.adjusted(12, 27, -12, -5)

        painter.setFont(title_font)
        painter.setPen(text_color)
        title_metrics = QFontMetrics(title_font)
        painter.drawText(
            title_rect,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            title_metrics.elidedText(
                title, Qt.TextElideMode.ElideRight, title_rect.width()
            ),
        )

        if subtitle:
            painter.setFont(sub_font)
            painter.setPen(dim_color)
            sub_metrics = QFontMetrics(sub_font)
            painter.drawText(
                sub_rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                sub_metrics.elidedText(
                    subtitle, Qt.TextElideMode.ElideRight, sub_rect.width()
                ),
            )
        painter.restore()


class BrowserWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = config.load()
        self._urlbar_editing = False  # 用户正在地址栏里输入时，不覆盖文本
        # 持久化 profile：cookie（登录状态）和缓存都存到磁盘，重启后仍然有效。
        # 但 QWebEngineProfile 的构造要 ~180 ms，所以推迟到第一次开标签页再建，
        # 让窗口本身先秒开（Chrome 也是先出框、再填内容）。
        self.profile = None

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.resize(1200, 780)

        # ---------- 中央布局：标签栏 / 工具栏 / 网页堆栈 -------------------
        central = QWidget(self)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.tab_strip = BrowserTabStrip(central)
        self.tab_bar = self.tab_strip.tabs
        self.stack = QStackedWidget(central)

        self.toolbar = self._build_toolbar(central)

        root.addWidget(self.tab_strip)
        root.addWidget(self.toolbar)
        root.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        # ---------- 信号连接 ------------------------------------------------
        self.tab_bar.currentChanged.connect(self._on_current_changed)
        self.tab_bar.tabCloseRequested.connect(self._close_tab)
        self.tab_bar.tabMoved.connect(self._on_tab_moved)
        self.tab_strip.new_tab_requested.connect(self._new_tab)

        self.urlbar.returnPressed.connect(self._navigate)
        self._setup_suggestions()

        self._setup_shortcuts()
        self._apply_theme()
        self._sync_urlbar_width()

        # 启动顺序：窗口先出来，首标签页放到下一轮事件循环。
        # QWebEngineView + 渲染进程初始化要 ~300 ms，放在 show() 之后能让
        # 窗口“立刻”出现，网页区先由主题底色占位（Chrome 也是这个套路）。
        QTimer.singleShot(0, self._create_first_tab)

    def _ensure_profile(self):
        if self.profile is None:
            self.profile = profile.create_profile(self)
        return self.profile

    def _create_first_tab(self) -> None:
        if self.stack.count() == 0:
            self._new_tab()

    # ==================================================================
    # 工具栏
    # ==================================================================
    def _build_toolbar(self, parent) -> QToolBar:
        toolbar = QToolBar(parent)
        toolbar.setObjectName("mainToolbar")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setIconSize(QSize(20, 20))

        style = self.style()

        def nav_button(sp, tip):
            btn = QToolButton(toolbar)
            btn.setIcon(style.standardIcon(sp))
            btn.setToolTip(tip)
            btn.setAutoRaise(True)
            toolbar.addWidget(btn)
            return btn

        self.back_btn = nav_button(QStyle.StandardPixmap.SP_ArrowBack, "后退 (Alt+←)")
        self.fwd_btn = nav_button(QStyle.StandardPixmap.SP_ArrowForward, "前进 (Alt+→)")
        # 刷新/停止共用一个按钮：加载中显示「停止」，加载完显示「刷新」。
        # 两个按钮来回隐藏会让整条工具栏左右跳，单按钮最干净。
        self.reload_btn = nav_button(
            QStyle.StandardPixmap.SP_BrowserReload, "刷新 (F5 / Ctrl+R)"
        )

        self.back_btn.clicked.connect(lambda: self._current_view().back())
        self.fwd_btn.clicked.connect(lambda: self._current_view().forward())
        self.reload_btn.clicked.connect(self._reload_or_stop)

        # 两个弹性空白夹住地址栏：地址栏最多 720px，宽窗口下居中，
        # 像 Azen Search 的搜索框那样悬在中间，而不是拉满整条工具栏。
        left_spacer = QWidget(toolbar)
        left_spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        toolbar.addWidget(left_spacer)

        # 地址栏：长方形（10px 小圆角）—— 左侧放大镜、半透明底、细边框
        self.urlbar = QLineEdit(toolbar)
        self.urlbar.setObjectName("urlbar")
        self.urlbar.setPlaceholderText("Search or enter URL")
        self.urlbar.setClearButtonEnabled(False)  # 用自己的细「×」，不用系统方框叉
        self.urlbar.setFixedHeight(36)
        # 宽度在 resizeEvent 里按窗口宽度算：窗口宽时最多 720px，窄时按比例收
        self.urlbar.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self.urlbar.textEdited.connect(self._on_urlbar_edited)
        self._search_action = self.urlbar.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition
        )
        self._clear_action = self.urlbar.addAction(
            QIcon(), QLineEdit.ActionPosition.TrailingPosition
        )
        self._clear_action.setToolTip("清空")
        self._clear_action.triggered.connect(self.urlbar.clear)
        self._clear_action.setVisible(False)
        self.urlbar.textChanged.connect(
            lambda text: self._clear_action.setVisible(bool(text))
        )
        toolbar.addWidget(self.urlbar)

        right_spacer = QWidget(toolbar)
        right_spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        toolbar.addWidget(right_spacer)

        # 右侧只剩设置：新建标签页的「＋」已经搬到标签栏最后一个标签旁边
        self.settings_btn = QToolButton(toolbar)
        self.settings_btn.setObjectName("settingsButton")
        self.settings_btn.setText("⚙")
        self.settings_btn.setToolTip("设置")
        self.settings_btn.setAutoRaise(True)
        self.settings_btn.setFixedSize(34, 34)
        self.settings_btn.clicked.connect(self._open_settings)
        toolbar.addWidget(self.settings_btn)

        return toolbar

    # ==================================================================
    # 标签页管理
    # ==================================================================
    def _default_tab_url(self) -> QUrl:
        """新标签页目标：内置极简页（带主题/组件/壁纸参数）或自定义网址。

        参数放在 fragment（#...）里而不是 query——QtWebEngine 对带 query 的
        file:// 地址处理有坑（可能崩溃），fragment 是纯客户端行为，安全。
        """
        if self.cfg.get("new_tab") == "custom":
            return QUrl(self.cfg["new_tab_url"])
        url = QUrl.fromLocalFile(str(NEWTAB_INDEX))
        accent = theme.accent_color(self.cfg["style"], self.cfg["theme"]).lstrip("#")
        widgets = ",".join(self.cfg.get("newtab_widgets", []))
        fragments = [
            f"theme={self.cfg['theme']}",
            f"accent={accent}",
            f"widgets={widgets}",
        ]
        background = self.cfg.get("newtab_background", "none")
        if background != "none":
            relpath = wallpapers.newtab_relpath(background)
            if relpath:
                fragments.append("bg=" + quote(relpath, safe="/"))
        snapshot = quote(json.dumps(sysinfo.collect(), ensure_ascii=False), safe="")
        fragments.append("sys=" + snapshot)
        url.setFragment("&".join(fragments))
        return url

    def _new_tab(self, url: str | None = None):
        """新建标签页。

        注意：QToolButton.clicked / QAction.triggered 会传布尔参数
        （False），这里用 falsy 归一化——False、None、空串都走默认页。
        """
        # 延迟到第一次开标签页才 import QtWebEngine：它初始化要 ~200 ms，
        # 放到窗口显示之后，启动时窗口能先“唰”地出来。
        from .browser_tab import BrowserTab

        tab = BrowserTab(self._ensure_profile(), self.stack, theme.window_bg(self.cfg["theme"]))
        self.stack.addWidget(tab)
        index = self.tab_bar.addTab("新标签页")
        close_btn = QToolButton()
        close_btn.setObjectName("tabCloseButton")
        close_btn.setText("×")
        close_btn.setToolTip("关闭标签页 (Ctrl+W)")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setAutoRaise(True)
        close_btn.setFixedSize(20, 20)
        close_btn.clicked.connect(
            lambda _checked=False, btn=close_btn: self._close_tab_by_button(btn)
        )
        self.tab_bar.setTabButton(
            index, QTabBar.ButtonPosition.RightSide, close_btn
        )
        self.tab_bar.setCurrentIndex(index)

        tab.title_changed.connect(self._on_tab_title)
        tab.icon_changed.connect(self._on_tab_icon)
        tab.url_changed.connect(self._on_tab_url)
        tab.loading_changed.connect(self._on_tab_loading)

        tab.load(url or self._default_tab_url())
        # 新标签页把光标直接放进地址栏：打开就能打字（等这轮事件循环，
        # 否则网页视图创建/挂载时会把焦点抢走）。
        QTimer.singleShot(0, self._focus_urlbar)

    def _close_tab_by_button(self, btn) -> None:
        """Custom close button → find the tab it currently belongs to."""
        for i in range(self.tab_bar.count()):
            if self.tab_bar.tabButton(i, QTabBar.ButtonPosition.RightSide) is btn:
                self._close_tab(i)
                return

    def _close_tab(self, index: int):
        if index < 0 or index >= self.stack.count():
            return
        widget = self.stack.widget(index)
        self.tab_bar.removeTab(index)
        self.stack.removeWidget(widget)
        widget.setParent(None)  # 立即脱离界面，避免 deleteLater 前的僵尸引用
        widget.deleteLater()
        if self.tab_bar.count() == 0:
            # 最后一个标签被关掉时，自动开一个新标签页而不是退出
            self._new_tab()

    def _on_tab_moved(self, frm: int, to: int):
        widget = self.stack.widget(frm)
        self.stack.removeWidget(widget)
        self.stack.insertWidget(to, widget)

    def _current_view(self):
        widget = self.stack.currentWidget()
        return widget.view if widget is not None else None

    def _current_tab(self):
        return self.stack.currentWidget()

    # ==================================================================
    # 标签状态 → 界面同步
    # ==================================================================
    def _on_tab_title(self, tab, title: str):
        index = self.stack.indexOf(tab)
        if index < 0:
            return
        text = title if title else "新标签页"
        self.tab_bar.setTabText(index, text)
        self.tab_bar.setTabToolTip(index, text)
        self.tab_strip.schedule_fit()
        if index == self.tab_bar.currentIndex():
            self.setWindowTitle(f"{text} — {APP_NAME}")

    def _on_tab_icon(self, tab, icon):
        index = self.stack.indexOf(tab)
        if index >= 0:
            self.tab_bar.setTabIcon(index, icon)
            self.tab_strip.schedule_fit()

    def _on_tab_url(self, tab, url: QUrl):
        if tab is not self._current_tab() or self._urlbar_editing:
            return
        if url.isLocalFile():
            text = ""  # 内置新标签页不把本地路径显示到地址栏
        else:
            text = url.toString()
            if text == "about:blank":
                text = ""
        self.urlbar.setText(text)

    def _on_tab_loading(self, tab, loading: bool, record: bool = True):
        if not loading and record:
            try:
                history.record(tab.view.url().toString(), tab.view.title())
            except RuntimeError:
                pass
        if tab is not self._current_tab():
            return
        style = self.style()
        if loading:
            self.reload_btn.setIcon(
                style.standardIcon(QStyle.StandardPixmap.SP_BrowserStop)
            )
            self.reload_btn.setToolTip("停止 (Esc)")
        else:
            self.reload_btn.setIcon(
                style.standardIcon(QStyle.StandardPixmap.SP_BrowserReload)
            )
            self.reload_btn.setToolTip("刷新 (F5 / Ctrl+R)")
        self._sync_nav_state(tab)

    def _on_current_changed(self, index: int):
        if index < 0:
            return
        tab = self.stack.widget(index)
        self.stack.setCurrentIndex(index)
        self._hide_suggestions()
        # 同一个按钮在「刷新 / 停止」之间切换，切标签时也要把它同步过来；
        # record=False：切标签不算一次新访问，别把历史次数刷成假的。
        self._on_tab_loading(tab, tab.is_loading(), record=False)
        if not self._urlbar_editing:
            url = tab.view.url()
            if url.isLocalFile() or url.toString() == "about:blank":
                self.urlbar.setText("")
            else:
                self.urlbar.setText(url.toString())
        self.setWindowTitle(f"{tab.view.title() or '新标签页'} — {APP_NAME}")

    def _sync_nav_state(self, tab):
        view = tab.view
        view_history = view.history()
        self.back_btn.setEnabled(view_history.canGoBack())
        self.fwd_btn.setEnabled(view_history.canGoForward())

    # ==================================================================
    # 地址栏补全
    # ==================================================================
    def _setup_suggestions(self):
        self._suggestion_model = QStandardItemModel(self)
        self._suggestion_delegate = SuggestionDelegate(self)
        self._suggestion_delegate.set_accent(
            theme.accent_color(self.cfg["style"], self.cfg["theme"])
        )
        self.completer = QCompleter(self._suggestion_model, self)
        self.completer.setWidget(self.urlbar)
        self.completer.setCompletionRole(Qt.ItemDataRole.UserRole)
        self.completer.setCompletionMode(
            QCompleter.CompletionMode.UnfilteredPopupCompletion
        )
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setMaxVisibleItems(8)
        self.completer.setModelSorting(QCompleter.ModelSorting.UnsortedModel)

        popup = self.completer.popup()
        popup.setObjectName("suggestionPopup")
        popup.setItemDelegate(self._suggestion_delegate)
        popup.setUniformItemSizes(True)
        popup.setMouseTracking(True)
        popup.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # QCompleter's own activation matches the completionRole (the URL),
        # which never starts with a typed word such as "github".  Handle
        # Up/Down/Enter/Esc and clicks ourselves instead.
        popup.clicked.connect(self._activate_suggestion)
        self.urlbar.installEventFilter(self)
        self.urlbar.textEdited.connect(self._update_suggestions)
        self.urlbar.textChanged.connect(self._on_urlbar_text_changed)

    def _on_urlbar_text_changed(self, _text: str):
        # 切标签/点补全时文本会被程序改写；输入框和弹出列表都没焦点就收起
        if not hasattr(self, "completer"):
            return
        popup = self.completer.popup()
        if not self.urlbar.hasFocus() and not popup.hasFocus():
            popup.hide()

    def _hide_suggestions(self):
        if hasattr(self, "completer"):
            self.completer.popup().hide()

    def _update_suggestions(self, text: str):
        if not text.strip() or not self.urlbar.hasFocus():
            self._hide_suggestions()
            return
        rows = history.recent(250)
        items = suggestions.suggest(text, rows, limit=7)
        self._suggestion_model.clear()
        for suggestion in items:
            item = QStandardItem(suggestion.title)
            item.setData(suggestion.url, Qt.ItemDataRole.UserRole)
            item.setData(suggestion.subtitle, Qt.ItemDataRole.UserRole + 1)
            item.setData(suggestion.kind, Qt.ItemDataRole.UserRole + 2)
            item.setEditable(False)
            self._suggestion_model.appendRow(item)
        if self._suggestion_model.rowCount() == 0:
            self._hide_suggestions()
            return
        self.completer.setCompletionPrefix("")
        self.completer.complete()
        popup = self.completer.popup()
        popup.setMinimumWidth(max(420, self.urlbar.width()))
        popup.raise_()
        QTimer.singleShot(0, self._select_first_suggestion)

    def _select_first_suggestion(self):
        popup = self.completer.popup()
        model = popup.model()
        if model is not None and model.rowCount() > 0:
            popup.setCurrentIndex(model.index(0, 0))

    def _move_suggestion(self, delta: int):
        popup = self.completer.popup()
        model = popup.model()
        if model is None or model.rowCount() == 0:
            return
        row = popup.currentIndex().row()
        if row < 0:
            row = 0
        row = max(0, min(model.rowCount() - 1, row + delta))
        popup.setCurrentIndex(model.index(row, 0))

    def _activate_current_suggestion(self) -> bool:
        popup = self.completer.popup()
        index = popup.currentIndex()
        if not index.isValid() and popup.model() is not None and popup.model().rowCount():
            index = popup.model().index(0, 0)
        if not index.isValid():
            return False
        self._activate_suggestion(index)
        return True

    def eventFilter(self, obj, event):
        if obj is self.urlbar and event.type() == QEvent.Type.KeyPress:
            popup = self.completer.popup()
            if popup.isVisible():
                key = event.key()
                if key == Qt.Key.Key_Down:
                    self._move_suggestion(1)
                    return True
                if key == Qt.Key.Key_Up:
                    self._move_suggestion(-1)
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._activate_current_suggestion()
                    return True
                if key == Qt.Key.Key_Escape:
                    popup.hide()
                    return True
        return super().eventFilter(obj, event)

    def _activate_suggestion(self, index: QModelIndex):
        url = index.data(Qt.ItemDataRole.UserRole) or ""
        if not url:
            return
        self._hide_suggestions()
        self._urlbar_editing = False
        self.urlbar.setText(url)
        view = self._current_view()
        if view is not None:
            view.load(QUrl(url))

    def _on_urlbar_edited(self, _text: str):
        self._urlbar_editing = True

    def _reload_or_stop(self):
        tab = self._current_tab()
        view = self._current_view()
        if tab is None or view is None:
            return
        if tab.is_loading():
            view.stop()
        else:
            view.reload()

    def _navigate(self):
        from .browser_tab import resolve_url

        self._hide_suggestions()
        view = self._current_view()
        if view is None:
            return
        url = resolve_url(self.urlbar.text(), self.cfg["new_tab_url"])
        view.load(url)
        self._urlbar_editing = False

    # ==================================================================
    # 快捷键
    # ==================================================================
    def _setup_shortcuts(self):
        def bind(seq, slot):
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(slot)

        bind("Ctrl+T", self._new_tab)
        bind("Ctrl+W", lambda: self._close_tab(self.tab_bar.currentIndex()))
        bind("Ctrl+L", self._focus_urlbar)
        bind("Ctrl+Tab", self._next_tab)
        bind("Ctrl+PgDown", self._next_tab)
        bind("Ctrl+Shift+Tab", self._prev_tab)
        bind("Ctrl+PgUp", self._prev_tab)
        bind("F5", lambda: self._current_view().reload())
        bind("Ctrl+R", lambda: self._current_view().reload())
        bind("Esc", lambda: self._current_view().stop())
        bind("Alt+Left", lambda: self._current_view().back())
        bind("Alt+Right", lambda: self._current_view().forward())
        bind("Ctrl+=", lambda: self._zoom(0.25))
        bind("Ctrl+-", lambda: self._zoom(-0.25))
        bind("Ctrl+0", lambda: self._set_zoom(1.0))
        for i in range(1, 9):
            bind(f"Ctrl+{i}", lambda i=i: self.tab_bar.setCurrentIndex(i - 1))

    def _focus_urlbar(self):
        self._hide_suggestions()
        self.urlbar.setFocus()
        self.urlbar.selectAll()

    def _next_tab(self):
        count = self.tab_bar.count()
        if count:
            self.tab_bar.setCurrentIndex((self.tab_bar.currentIndex() + 1) % count)

    def _prev_tab(self):
        count = self.tab_bar.count()
        if count:
            self.tab_bar.setCurrentIndex((self.tab_bar.currentIndex() - 1) % count)

    def _zoom(self, delta: float):
        view = self._current_view()
        if view is not None:
            view.setZoomFactor(max(0.25, min(4.0, view.zoomFactor() + delta)))

    def _set_zoom(self, factor: float):
        view = self._current_view()
        if view is not None:
            view.setZoomFactor(factor)

    # ==================================================================
    # 设置与主题
    # ==================================================================
    def _open_settings(self):
        dialog = SettingsDialog(self.cfg, self, self._ensure_profile())
        if dialog.exec() == SettingsDialog.DialogCode.Accepted:
            self.cfg = dialog.result_config()
            config.save(self.cfg)
            self._apply_theme()
            self._sync_urlbar_width()

    def _apply_theme(self):
        app = QApplication.instance()
        theme.apply_palette(app, self.cfg["theme"])
        qss = theme.build_qss(self.cfg["style"], self.cfg["theme"], self.cfg["font_size"])
        app.setStyleSheet(qss)
        # 地址栏的放大镜 / 清除「×」跟着主题换颜色
        self._search_action.setIcon(theme.search_icon(self.cfg["theme"], 16))
        self._clear_action.setIcon(theme.clear_icon(self.cfg["theme"], 14))
        self.tab_strip.schedule_fit()
        # Widgets created before setPalette() can keep a white Base; force the
        # URL bar and suggestion popup onto the current palette so translucent
        # backgrounds/placeholder text don't render against white.
        self.urlbar.setPalette(app.palette())
        if hasattr(self, "completer"):
            self.completer.popup().setPalette(app.palette())
        if hasattr(self, "_suggestion_delegate"):
            self._suggestion_delegate.set_accent(
                theme.accent_color(self.cfg["style"], self.cfg["theme"])
            )
            self.completer.popup().viewport().update()
        # 网页底色跟着主题走，切浅色/深色时不会留一块旧颜色的白/黑底
        self._apply_page_background()
        self._reload_newtab_tabs()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "urlbar"):
            self._sync_urlbar_width()

    def _sync_urlbar_width(self):
        """Address-bar width: centered (max 720 px) or full toolbar width."""
        if self.cfg.get("urlbar_mode") == "full":
            target = max(280, self.width() - 210)
        else:
            target = max(280, min(720, int(self.width() * 0.56)))
        self.urlbar.setFixedWidth(target)

    def _apply_page_background(self):
        color = theme.window_bg(self.cfg["theme"])
        for i in range(self.stack.count()):
            tab = self.stack.widget(i)
            if tab is not None:
                tab.set_background(color)

    def _reload_newtab_tabs(self):
        """主题切换后，刷新仍停在内置新标签页的标签（同步配色）。"""
        for i in range(self.stack.count()):
            tab = self.stack.widget(i)
            if tab is None:
                continue
            try:
                path = tab.view.url().toLocalFile()
                if path and path.endswith("index.html"):
                    tab.load(self._default_tab_url())
            except RuntimeError:
                # 已删除（deleteLater 待回收）的标签跳过
                continue
