"""Azenium 主题系统：三种强调色风格 × 深浅色，生成 Qt 样式表（QSS）与调色板。

v1.0.0 的界面基调是「极简」：
- 标签栏和工具栏共用一个底色，没有分隔线、没有整条的工具栏色块
- 标签是方块，无边框、无圆角；选中标签只是一块略亮的底色
- 地址栏是长方形（10px 圆角）：左侧放大镜、半透明底、细边框
"""

from string import Template

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import QApplication

# ---------------------------------------------------------------------------
# 深 / 浅 基础调色板
# ---------------------------------------------------------------------------

_DARK = {
    # 以 #202020 为基调的中性灰深色
    "window_bg": "#202020",
    "chrome_bg": "#202020",
    "surface": "#2c2c2c",
    "surface_hover": "#383838",
    "text": "#e6e6e6",
    "text_dim": "#9f9f9f",
    "border": "#383838",
    "urlbar_bg": "#2a2a2a",
    "urlbar_border": "#3a3a3a",
    "urlbar_focus_bg": "#2e2e2e",
    "tab_active": "#2b2b2b",
    "tab_hover": "rgba(255,255,255,0.05)",
}

_LIGHT = {
    "window_bg": "#f2f3f6",
    "chrome_bg": "#f2f3f6",
    "surface": "#e7eaef",
    "surface_hover": "#dce0e6",
    "text": "#1b1e23",
    "text_dim": "#60666e",
    "border": "#d3d7dd",
    "urlbar_bg": "#ffffff",
    "urlbar_border": "#d3d7dd",
    "urlbar_focus_bg": "#ffffff",
    "tab_active": "#ffffff",
    "tab_hover": "rgba(0,0,0,0.045)",
}

# ---------------------------------------------------------------------------
# 三种风格：只保留强调色与按钮圆角的区别（标签统一是方块）
# ---------------------------------------------------------------------------

_STYLES = {
    # 现代：冷蓝强调
    "modern": {
        "accent_dark": "#4d8dff",
        "accent_light": "#2f6fe4",
        "accent_soft_dark": "rgba(77,141,255,0.16)",
        "accent_soft_light": "rgba(47,111,228,0.13)",
        "btn_radius": "6px",
    },
    # 圆润：柔和紫色强调，对话框/按钮更圆
    "rounded": {
        "accent_dark": "#9d7bff",
        "accent_light": "#6d4fd8",
        "accent_soft_dark": "rgba(157,123,255,0.20)",
        "accent_soft_light": "rgba(109,79,216,0.14)",
        "btn_radius": "10px",
    },
    # 简洁：中性灰强调，几乎不引入第二种颜色
    "minimal": {
        "accent_dark": "#9aa4b0",
        "accent_light": "#56606c",
        "accent_soft_dark": "rgba(154,164,176,0.16)",
        "accent_soft_light": "rgba(86,96,108,0.12)",
        "btn_radius": "4px",
    },
}

_QSS = Template(
    """
/* ---------- 全局 ---------- */
QWidget {
    font-size: ${font_size}px;
    color: $text;
}
QMainWindow, QDialog {
    background-color: $window_bg;
}
QLabel[class="hint"] {
    color: $text_dim;
}

/* ---------- 工具栏（和标签栏同色，没有分隔线） ---------- */
QToolBar {
    background: $chrome_bg;
    border: none;
    padding: 4px 8px;
    spacing: 2px;
}
QToolButton {
    background: transparent;
    border: none;
    border-radius: $btn_radius;
    padding: 6px;
    color: $text;
}
QToolButton:hover {
    background: $surface;
}
QToolButton:pressed {
    background: $surface_hover;
}
QToolButton:disabled {
    color: $text_dim;
    background: transparent;
}
QToolButton#settingsButton {
    font-size: 15px;
    padding: 4px 8px;
}

/* ---------- 地址栏：长方形（Azen Search 网页版那种 10px 小圆角） ---------- */
QLineEdit#urlbar {
    background: $urlbar_bg;
    border: 1px solid $urlbar_border;
    border-radius: 10px;
    padding: 0 12px;
    color: $text;
    selection-background-color: $accent;
    selection-color: $window_bg;
}
QLineEdit#urlbar:hover {
    border: 1px solid $border;
}
QLineEdit#urlbar:focus {
    background: $urlbar_focus_bg;
    border: 1px solid $border;   /* neutral: no blue focus ring */
}

/* ---------- 地址栏补全弹层 ---------- */
QListView#suggestionPopup {
    background: $surface;
    border: 1px solid $border;
    border-radius: 10px;
    padding: 4px;
    outline: 0;
}
QListView#suggestionPopup::item {
    background: transparent;
}

QLabel#wallpaperPreview {
    background: $window_bg;
    border: 1px solid $border;
    border-radius: 8px;
    color: $text_dim;
}

/* ---------- 标签栏：方块、无边框 ---------- */
QTabBar {
    background: $chrome_bg;
    border: none;
}
QTabBar::tab {
    background: transparent;
    color: $text_dim;
    border: none;
    border-radius: 0;
    padding: 8px 16px;
    margin: 0;
}
QTabBar::tab:hover {
    background: $tab_hover;
    color: $text;
}
QTabBar::tab:selected {
    background: $tab_active;
    color: $text;
}
QToolButton#newTabButton {
    background: transparent;
    border: none;
    border-radius: 5px;
    color: $text_dim;
    font-size: 17px;
    padding: 0;
}
QToolButton#newTabButton:hover {
    background: $tab_hover;
    color: $text;
}
QToolButton#newTabButton:pressed {
    background: $surface;
}
QToolButton#tabCloseButton {
    background: transparent;
    border: none;
    border-radius: 4px;
    color: $text_dim;
    font-size: 14px;
    padding: 0;
}
QToolButton#tabCloseButton:hover {
    background: $surface_hover;
    color: $text;
}

/* ---------- 菜单 ---------- */
QMenu {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 6px 0;
}
QMenu::item {
    padding: 6px 26px;
    border-radius: 5px;
    margin: 1px 6px;
}
QMenu::item:selected {
    background: $accent_soft;
    color: $accent;
}

/* ---------- 按钮 / 对话框控件 ---------- */
QPushButton {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    border-radius: $btn_radius;
    padding: 7px 18px;
}
QPushButton:hover {
    background: $surface_hover;
}
QPushButton:pressed {
    background: $surface;
}
QPushButton:default {
    background: $accent;
    color: $window_bg;
    border: 1px solid transparent;
    font-weight: 600;
}
QPushButton:default:hover {
    background: $accent;
}
QPushButton:disabled {
    color: $text_dim;
    background: transparent;
}

QRadioButton {
    color: $text;
    spacing: 8px;
    padding: 4px 0;
}
QRadioButton::indicator {
    width: 17px;
    height: 17px;
    border-radius: 9px;
    border: 2px solid $border;
    background: $urlbar_bg;
}
QRadioButton::indicator:checked {
    border: 5px solid $accent;
}

QSpinBox, QComboBox {
    background: $urlbar_bg;
    color: $text;
    border: 1px solid $border;
    border-radius: $btn_radius;
    padding: 4px 8px;
    selection-background-color: $accent;
}
QSpinBox:focus, QComboBox:focus {
    border: 1px solid $accent;
}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: $surface_hover;
    border-radius: 4px;
    min-height: 30px;
}
QScrollBar::add-line, QScrollBar::sub-line {
    height: 0;
}

/* ---------- 滚动区域（设置对话框） ---------- */
QScrollArea {
    background: transparent;
    border: none;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}

/* ---------- 工具提示 ---------- */
QToolTip {
    background: $surface;
    color: $text;
    border: 1px solid $border;
    padding: 5px 8px;
}
"""
)


def _resolve(template: str, values: dict, depth: int = 8) -> str:
    """递归替换：处理「值里再嵌套 $变量」的情况。

    例如 rounded 风格的 accent_soft 值本身可能带 rgba()，这里用迭代替换
    直到没有 $ 残留，避免留下非法 CSS。
    """
    result = template
    for _ in range(depth):
        result = Template(result).substitute(values)
        if "$" not in result:
            break
    return result


def window_bg(theme: str) -> str:
    """Window background for a theme name ("dark" / "light")."""
    return (_LIGHT if theme == "light" else _DARK)["window_bg"]


def accent_color(style: str, theme: str) -> str:
    """当前风格/主题的主色（含 #，如 "#5170ff"）。"""
    s = _STYLES.get(style, _STYLES["modern"])
    return s["accent_dark"] if theme == "dark" else s["accent_light"]


def search_icon(theme: str, size: int = 16) -> QIcon:
    """画一个细线条放大镜（地址栏左侧），颜色跟随深浅色。

    和内置新标签页里的 SVG 放大镜同一套比例（24 视图框、圆角线帽），
    用 QPainter 现画，省得为两种主题各存一份图标文件。
    """
    color = (_LIGHT if theme == "light" else _DARK)["text_dim"]
    scale = size / 24.0
    pm = QPixmap(size * 2, size * 2)  # 2x，高分屏不糊
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color), 2.2 * scale)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawEllipse(QPointF(11 * scale, 11 * scale), 7 * scale, 7 * scale)
    p.drawLine(
        QPointF(16.5 * scale, 16.5 * scale),
        QPointF(21 * scale, 21 * scale),
    )
    p.end()
    return QIcon(pm)


def clear_icon(theme: str, size: int = 14) -> QIcon:
    """地址栏右侧的细「×」清除按钮（替代系统那枚方框叉）。"""
    color = (_LIGHT if theme == "light" else _DARK)["text_dim"]
    scale = size / 24.0
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(QColor(color), 2.0 * scale)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(
        QPointF(7 * scale, 7 * scale),
        QPointF(17 * scale, 17 * scale),
    )
    p.drawLine(
        QPointF(17 * scale, 7 * scale),
        QPointF(7 * scale, 17 * scale),
    )
    p.end()
    return QIcon(pm)


def build_qss(style: str, theme: str, font_size: int = 13) -> str:
    """根据风格与主题生成完整样式表。"""
    base = _DARK if theme == "dark" else _LIGHT
    s = _STYLES.get(style, _STYLES["modern"])
    values = dict(base)
    values.update(s)
    values["accent"] = s["accent_dark"] if theme == "dark" else s["accent_light"]
    values["accent_soft"] = (
        s["accent_soft_dark"] if theme == "dark" else s["accent_soft_light"]
    )
    values["font_size"] = font_size
    return _resolve(_QSS.template, values)


def apply_palette(app: QApplication, theme: str) -> None:
    """同步设置 QPalette，让未被 QSS 覆盖的默认图标等也适配深浅色。"""
    dark = theme == "dark"
    p = QPalette()

    p.setColor(QPalette.ColorRole.Window, QColor("#202020" if dark else "#f2f3f6"))
    p.setColor(QPalette.ColorRole.WindowText, QColor("#e6e6e6" if dark else "#1b1e23"))
    p.setColor(QPalette.ColorRole.Base, QColor("#282828" if dark else "#ffffff"))
    p.setColor(QPalette.ColorRole.AlternateBase, QColor("#262626" if dark else "#fafbfd"))
    p.setColor(QPalette.ColorRole.Text, QColor("#e6e6e6" if dark else "#1b1e23"))
    p.setColor(QPalette.ColorRole.Button, QColor("#2d2d2d" if dark else "#e7eaef"))
    p.setColor(QPalette.ColorRole.ButtonText, QColor("#e6e6e6" if dark else "#1b1e23"))
    p.setColor(QPalette.ColorRole.Highlight, QColor("#4d8dff" if dark else "#2f6fe4"))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor("#202020" if dark else "#ffffff"))
    p.setColor(QPalette.ColorRole.ToolTipBase, QColor("#2d2d2d" if dark else "#fafbfd"))
    p.setColor(QPalette.ColorRole.ToolTipText, QColor("#e6e6e6" if dark else "#1b1e23"))
    p.setColor(QPalette.ColorRole.PlaceholderText, QColor("#9f9f9f" if dark else "#60666e"))
    p.setColor(QPalette.ColorRole.Link, QColor("#4d8dff" if dark else "#2f6fe4"))

    app.setPalette(p)
