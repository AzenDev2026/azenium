"""Azenium 自定义标签栏。

标签栏本身只负责标签（双击空白处新建、中键关闭）；「＋」按钮由外面的
BrowserTabStrip 摆在最后一个标签旁边 —— 标签少时紧跟着最后一个标签，
标签多到放不下时自动贴到最右边，和 Chrome 的标签条一个行为。
"""

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QTabBar, QToolButton, QWidget


class BrowserTabBar(QTabBar):
    """独立标签栏（与 QStackedWidget 配合，标签栏位于工具栏上方）。"""

    new_tab_requested = pyqtSignal()
    layout_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setExpanding(False)          # 标签宽度按内容自适应
        self.setMovable(True)             # 可拖动排序
        self.setTabsClosable(False)       # 关闭按钮由窗口自己放（细「×」）
        self.setUsesScrollButtons(True)   # 标签过多时可滚动
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setDocumentMode(True)
        self.setDrawBase(False)

    # -- 布局变化时通知外层的「＋」重新定位 --------------------------------
    def tabLayoutChange(self):
        super().tabLayoutChange()
        self.layout_changed.emit()

    def tabInserted(self, index):
        super().tabInserted(index)
        self.layout_changed.emit()

    def tabRemoved(self, index):
        super().tabRemoved(index)
        self.layout_changed.emit()

    # -- 双击空白处 → 新建标签 ------------------------------------------------
    def mouseDoubleClickEvent(self, event):
        pos = event.position().toPoint()
        if self.tabAt(pos) == -1:
            self.new_tab_requested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # -- 中键点击标签 → 关闭 --------------------------------------------------
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            index = self.tabAt(event.position().toPoint())
            if index >= 0:
                self.tabCloseRequested.emit(index)
                event.accept()
                return
        super().mouseReleaseEvent(event)


class BrowserTabStrip(QWidget):
    """标签条：QTabBar + 紧跟其后的「＋」按钮。

    宽度是动态的：标签少时，标签栏只占标签本身需要的宽度，「＋」就在最后
    一个标签旁边；标签多到超出窗口时，标签栏占满可用宽度，「＋」贴在最右。
    """

    new_tab_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tabStrip")

        self.tabs = BrowserTabBar(self)
        self.plus = QToolButton(self)
        self.plus.setObjectName("newTabButton")
        self.plus.setText("+")
        self.plus.setToolTip("新建标签页 (Ctrl+T)")
        self.plus.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plus.setAutoRaise(True)
        self.plus.setFixedSize(26, 26)
        self.plus.clicked.connect(self.new_tab_requested)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.tabs)
        layout.addWidget(self.plus, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch(1)

        self.tabs.new_tab_requested.connect(self.new_tab_requested)
        self.tabs.layout_changed.connect(self.schedule_fit)
        self.tabs.tabMoved.connect(lambda *_: self.schedule_fit())
        QTimer.singleShot(0, self._fit)

    # -- 让标签栏宽度刚好包住标签，剩下的空间留给「＋」 --------------------
    def schedule_fit(self):
        QTimer.singleShot(0, self._fit)

    def _fit(self):
        count = self.tabs.count()
        if count:
            natural = sum(self.tabs.tabSizeHint(i).width() for i in range(count))
        else:
            natural = 0
        available = max(0, self.width() - self.plus.width() - 6)
        width = min(natural, available)
        if self.tabs.width() != width:
            self.tabs.setFixedWidth(width)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()

    def showEvent(self, event):
        super().showEvent(event)
        self._fit()

    # -- 双击右侧空白处也能新建标签 ----------------------------------------
    def mouseDoubleClickEvent(self, event):
        self.new_tab_requested.emit()
        event.accept()
