"""Azenium — 基于 Chromium 内核（QtWebEngine）的轻量浏览器。

主要功能：
- 多标签页浏览（新建 / 关闭 / 切换 / 拖动排序）
- 地址栏智能导航 + Google 搜索
- 新标签页默认打开内置极简页（可在设置里改为自定义网址）
- 极简界面：无菜单栏、方块无边框标签、长方形地址栏
- 地址栏补全：内置站点 + 历史记录 + 模糊匹配（github → GitLab 等）
- 新标签页可编辑：天气 / 时钟 / 系统信息小组件、壁纸库（NVazen / 其它）
- 设置面板：强调色风格（现代 / 圆润 / 简洁）、深色 / 浅色、地址栏宽度
- 配置持久化（~/.azenium/settings.json）
- 持久化 Chromium profile：cookie（登录状态）与 HTTP 缓存落盘，重启后仍保持登录
- 启动加速：窗口先显示、profile 与首个标签页延后创建；网页区用主题底色占位不闪白
"""

APP_NAME = "Azenium"
APP_VERSION = "1.1.0"
HOMEPAGE = "https://azen.dev/search"
