"""Azenium settings dialog: General / New Tab / Privacy tabs."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from . import history
from . import profile as profile_store
from . import wallpapers

STYLE_INFO = {
    "modern": "Cool blue accent on a neutral grey chrome",
    "rounded": "Soft purple accent with rounder buttons and dialogs",
    "minimal": "Monochrome grey accent, the quietest of the three",
}

STYLE_NAMES = {
    "modern": "Modern",
    "rounded": "Rounded",
    "minimal": "Minimal",
}

WIDGET_NAMES = {
    "weather": "Weather",
    "clock": "Clock",
    "system": "System info",
}


class SettingsDialog(QDialog):
    def __init__(self, cfg: dict, parent=None, web_profile=None):
        super().__init__(parent)
        self._web_profile = web_profile
        self.setWindowTitle("Azenium Settings")
        self.setModal(True)
        self._cfg = dict(cfg)

        outer = QVBoxLayout(self)
        outer.setSpacing(10)

        tabs = QTabWidget(self)
        outer.addWidget(tabs, 1)
        self._tabs = tabs

        general_page = QWidget(tabs)
        general_layout = QVBoxLayout(general_page)
        general_layout.setContentsMargins(12, 12, 12, 12)
        general_layout.setSpacing(14)
        tabs.addTab(general_page, "General")

        newtab_page = QWidget(tabs)
        newtab_layout = QVBoxLayout(newtab_page)
        newtab_layout.setContentsMargins(12, 12, 12, 12)
        newtab_layout.setSpacing(12)
        tabs.addTab(newtab_page, "New Tab")

        privacy_page = QWidget(tabs)
        privacy_layout = QVBoxLayout(privacy_page)
        privacy_layout.setContentsMargins(12, 12, 12, 12)
        privacy_layout.setSpacing(12)
        tabs.addTab(privacy_page, "Privacy")

        # ---------------- General: UI style / theme / toolbar / font -------
        style_box = QGroupBox("UI Style")
        style_layout = QVBoxLayout(style_box)
        self._style_group = QButtonGroup(self)
        self._style_radios: dict[str, QRadioButton] = {}
        for key in ("modern", "rounded", "minimal"):
            radio = QRadioButton(STYLE_NAMES[key], style_box)
            radio.setToolTip(STYLE_INFO[key])
            self._style_group.addButton(radio)
            style_layout.addWidget(radio)
            self._style_radios[key] = radio
            if self._cfg["style"] == key:
                radio.setChecked(True)
        general_layout.addWidget(style_box)

        theme_box = QGroupBox("Appearance")
        theme_layout = QHBoxLayout(theme_box)
        self._theme_group = QButtonGroup(self)
        light_radio = QRadioButton("Light", theme_box)
        dark_radio = QRadioButton("Dark", theme_box)
        self._theme_group.addButton(light_radio)
        self._theme_group.addButton(dark_radio)
        self._theme_radios = {"light": light_radio, "dark": dark_radio}
        (dark_radio if self._cfg["theme"] == "dark" else light_radio).setChecked(True)
        theme_layout.addWidget(light_radio)
        theme_layout.addWidget(dark_radio)
        theme_layout.addStretch(1)
        general_layout.addWidget(theme_box)

        toolbar_box = QGroupBox("Toolbar")
        toolbar_form = QFormLayout(toolbar_box)
        toolbar_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self._urlbar_mode = QComboBox(toolbar_box)
        self._urlbar_mode.addItem("Centered (max 720 px)", "centered")
        self._urlbar_mode.addItem("Full width", "full")
        self._urlbar_mode.setCurrentIndex(
            max(0, self._urlbar_mode.findData(self._cfg.get("urlbar_mode", "centered")))
        )
        toolbar_form.addRow("Address bar", self._urlbar_mode)
        general_layout.addWidget(toolbar_box)

        font_box = QGroupBox("General")
        font_form = QFormLayout(font_box)
        font_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self._font_spin = QSpinBox(font_box)
        self._font_spin.setRange(8, 20)
        self._font_spin.setValue(self._cfg["font_size"])
        self._font_spin.setSuffix(" px")
        font_form.addRow("UI font size", self._font_spin)
        general_layout.addWidget(font_box)
        general_layout.addStretch(1)

        # ---------------- New Tab: page / widgets / wallpaper --------------
        page_box = QGroupBox("New Tab Page")
        tab_layout = QVBoxLayout(page_box)
        self._newtab_group = QButtonGroup(self)
        self._builtin_radio = QRadioButton(
            "Built-in page (search, widgets and wallpaper)", page_box
        )
        self._custom_radio = QRadioButton("Custom URL", page_box)
        self._newtab_group.addButton(self._builtin_radio)
        self._newtab_group.addButton(self._custom_radio)
        (self._builtin_radio if self._cfg.get("new_tab") != "custom"
         else self._custom_radio).setChecked(True)
        tab_layout.addWidget(self._builtin_radio)
        tab_layout.addWidget(self._custom_radio)

        self._url_edit = QLineEdit(self._cfg["new_tab_url"], page_box)
        self._url_edit.setPlaceholderText("https://azen.dev/search")
        self._url_edit.setEnabled(self._cfg.get("new_tab") == "custom")
        self._custom_radio.toggled.connect(self._url_edit.setEnabled)
        tab_layout.addWidget(self._url_edit)

        self._ntp_options = QWidget(page_box)
        options = QVBoxLayout(self._ntp_options)
        options.setContentsMargins(24, 2, 0, 0)
        options.setSpacing(8)

        widgets_label = QLabel("Widgets", self._ntp_options)
        widgets_label.setProperty("class", "hint")
        options.addWidget(widgets_label)
        widgets_row = QHBoxLayout()
        widgets_row.setSpacing(16)
        self._widget_checks: dict[str, QCheckBox] = {}
        enabled_widgets = set(self._cfg.get("newtab_widgets", []))
        for key in ("weather", "clock", "system"):
            check = QCheckBox(WIDGET_NAMES[key], self._ntp_options)
            check.setChecked(key in enabled_widgets)
            widgets_row.addWidget(check)
            self._widget_checks[key] = check
        widgets_row.addStretch(1)
        options.addLayout(widgets_row)

        background_label = QLabel("Background", self._ntp_options)
        background_label.setProperty("class", "hint")
        options.addWidget(background_label)
        self._bg_combo = QComboBox(self._ntp_options)
        self._bg_combo.addItem("None — theme colour", "none")
        for category in wallpapers.CATEGORIES:
            for item in wallpapers.CATALOG:
                if item["category"] == category:
                    self._bg_combo.addItem(
                        f"{category} · {item['name']}", item["id"]
                    )
        self._bg_combo.setCurrentIndex(
            max(0, self._bg_combo.findData(self._cfg.get("newtab_background", "none")))
        )
        self._bg_combo.currentIndexChanged.connect(self._update_bg_preview)
        options.addWidget(self._bg_combo)

        self._bg_preview = QLabel(self._ntp_options)
        self._bg_preview.setObjectName("wallpaperPreview")
        self._bg_preview.setFixedSize(320, 180)
        self._bg_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._bg_preview.setScaledContents(True)
        options.addWidget(self._bg_preview)

        tab_layout.addWidget(self._ntp_options)
        self._builtin_radio.toggled.connect(self._ntp_options.setEnabled)
        self._ntp_options.setEnabled(self._cfg.get("new_tab") != "custom")
        newtab_layout.addWidget(page_box)
        newtab_layout.addStretch(1)

        # ---------------- Privacy & data ------------------------------------
        if self._web_profile is not None:
            privacy_box = QGroupBox("Privacy & Data")
            privacy_box_layout = QVBoxLayout(privacy_box)

            storage = QLabel(str(profile_store.STORAGE_PATH), privacy_box)
            storage.setProperty("class", "hint")
            storage.setWordWrap(True)
            storage.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            storage_data = QLabel(
                "Log-ins, cookies and site storage live here and are kept "
                "between runs.", privacy_box
            )
            storage_data.setProperty("class", "hint")
            storage_data.setWordWrap(True)
            privacy_box_layout.addWidget(storage_data)
            privacy_box_layout.addWidget(storage)

            buttons_row = QHBoxLayout()
            clear_cache_btn = QPushButton("Clear cache", privacy_box)
            clear_cache_btn.setToolTip("Delete cached files only; you stay signed in.")
            clear_cache_btn.clicked.connect(self._clear_cache)
            clear_data_btn = QPushButton("Clear cookies…", privacy_box)
            clear_data_btn.setToolTip("Delete cookies and site data; you get signed out.")
            clear_data_btn.clicked.connect(self._clear_site_data)
            clear_history_btn = QPushButton("Clear history", privacy_box)
            clear_history_btn.setToolTip(
                "Forget visited pages used by the address-bar suggestions."
            )
            clear_history_btn.clicked.connect(self._clear_history)
            buttons_row.addWidget(clear_cache_btn)
            buttons_row.addWidget(clear_data_btn)
            buttons_row.addWidget(clear_history_btn)
            buttons_row.addStretch(1)
            privacy_box_layout.addLayout(buttons_row)
            privacy_layout.addWidget(privacy_box)
        else:
            hint = QLabel("Open Settings from the browser window to manage "
                          "cookies and history.", privacy_page)
            hint.setProperty("class", "hint")
            hint.setWordWrap(True)
            privacy_layout.addWidget(hint)
        privacy_layout.addStretch(1)

        # ---------------- Buttons -------------------------------------------
        button_row = QHBoxLayout()
        button_row.addStretch(1)
        cancel_btn = QPushButton("Cancel", self)
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Save", self)
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.accept)
        button_row.addWidget(cancel_btn)
        button_row.addWidget(save_btn)
        outer.addLayout(button_row)

        self._update_bg_preview()
        self.resize(540, 660)

    # ------------------------------------------------------------------
    def _update_bg_preview(self) -> None:
        wallpaper_id = self._bg_combo.currentData()
        item = wallpapers.get(wallpaper_id) if wallpaper_id else None
        if item is None:
            self._bg_preview.setPixmap(QPixmap())
            self._bg_preview.setText("Theme colour")
            return
        thumb = wallpapers.thumb_for(wallpaper_id)
        pixmap = QPixmap(str(thumb)) if thumb else QPixmap()
        if pixmap.isNull():
            self._bg_preview.setText(item["name"])
        else:
            self._bg_preview.setText("")
            self._bg_preview.setPixmap(pixmap)

    def _clear_cache(self) -> None:
        profile_store.clear_cache(self._web_profile)
        QMessageBox.information(self, "Cache cleared",
                                "The HTTP cache is empty. Log-ins were kept.")

    def _clear_site_data(self) -> None:
        answer = QMessageBox.question(
            self,
            "Clear cookies?",
            "This deletes cookies and site data. You will be signed out of "
            "every website. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            profile_store.clear_site_data(self._web_profile)
            QMessageBox.information(self, "Site data cleared",
                                    "Cookies and site data have been deleted.")

    def _clear_history(self) -> None:
        history.clear()
        QMessageBox.information(
            self,
            "History cleared",
            "Address-bar suggestions will start from a clean slate.",
        )

    def result_config(self) -> dict:
        """Assemble the new config from the current selection."""
        style = next(
            (key for key, radio in self._style_radios.items() if radio.isChecked()),
            "modern",
        )
        theme = "dark" if self._theme_radios["dark"].isChecked() else "light"

        cfg = dict(self._cfg)
        cfg["style"] = style
        cfg["theme"] = theme
        cfg["font_size"] = self._font_spin.value()
        cfg["new_tab"] = "custom" if self._custom_radio.isChecked() else "builtin"
        url = self._url_edit.text().strip()
        cfg["new_tab_url"] = url if url else "https://azen.dev/search"
        cfg["urlbar_mode"] = self._urlbar_mode.currentData() or "centered"
        cfg["newtab_background"] = self._bg_combo.currentData() or "none"
        cfg["newtab_widgets"] = [
            key for key, check in self._widget_checks.items() if check.isChecked()
        ]
        return cfg
