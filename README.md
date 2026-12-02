# Azenium 🐋

Azen's first web browser — a lightweight multi-tab browser powered by the **Chromium engine** (QtWebEngine).

> Engine: Chromium 130+ (Qt 6.11 WebEngine) · Language: Python 3 + PyQt6

## ⚡ What's new in 1.1.0

- **Address-bar suggestions.** Type `github` and the dropdown shows
  **github.com** first, then fuzzy neighbours such as **GitLab**, plus pages
  you have visited before. Use `↑`/`↓` + `Enter`, or click a row. History is
  stored locally in `~/.azenium/history.db` — nothing leaves the machine.
- **Editable new tab page.** Settings → New Tab Page can show or hide the
  **Weather**, **Clock** and the new **System info** card (OS, desktop/session,
  kernel, CPU, RAM and a live uptime counter), and pick a background.
- **Wallpaper gallery.** Four wallpapers in the **NVazen** style and four
  free-license photos in **Other**; "None" keeps the theme colour.
- **Address-bar width.** Toolbar → Address bar: **Centered** (max 720 px) or
  **Full width**.
- **The middle search box is a rectangle too** — same 10 px radius as the
  address bar — and the blue focus ring is gone from both (neutral focus
  border instead).

## 🆕 What's new in 1.0.0

- **A genuinely minimal interface.** The redundant `标签页` menu bar is gone.
  Tabs are flat square blocks with no borders and no rounded corners, the
  toolbar and tab strip share the window colour (no divider lines), and the
  address bar is a clean **rectangle** (10 px radius, Azen Search-inspired):
  a magnifier on the left, a translucent fill, a thin border and a fine `×`
  to clear it. It sits in the middle of the toolbar at up to 720 px instead
  of stretching across the window.
- **New tabs appear where Chrome puts them.** The `＋` button sits right after
  the last tab, not at the far right of the toolbar. When the tabs fill the
  strip it parks at the right end, so it never covers a tab. `Ctrl+T` and
  double-clicking the empty strip still open a tab.
- **One reload/stop button.** It swaps between ↻ and the stop glyph while a
  page loads, so the navigation buttons no longer shift left and right.
- **New tabs focus the address bar.** Opening a tab (or `Ctrl+T`) puts the
  cursor straight into the URL field, so a search can be typed immediately
  without clicking anywhere first.
- **The window appears in ~150 ms instead of ~340 ms.** `QWebEngineProfile`
  costs ~180 ms to create and the first tab another ~100 ms, so both now happen
  *after* the window is shown (the window is just chrome + tab strip at first).
- **No white flash.** Every page is painted with the current theme colour
  (`#202020` dark / `#f2f3f6` light) until its first frame arrives, and the
  colour follows light/dark switches on open tabs.
- **Profile tuned for speed**: DNS prefetch, accelerated 2D canvas, WebGL and
  the scroll animator are enabled explicitly; the GL context is shared before
  `QApplication` is created.
- `tools/bench_load.py` measures load time, first-contentful paint and
  back/forward navigation, so the next round of tuning can be checked instead
  of guessed.

Measured on this machine (Wayland, Intel iGPU): first contentful paint
~0.5 s for a Google search and ~0.2 s for GitHub with a warm cache — the
remaining seconds are the sites' own background requests, not Azenium.

**1.0.0 is the first stable release**: persistent profile (log-ins and cache
survive restarts), on-disk privacy controls, the faster start-up above and the
address-bar focus.

## 🆕 What's new in 0.4.0

- **Persistent profile**: Qt's implicit default profile is off-the-record
  (memory-only cache, `NoPersistentCookies`), so every website log-in was lost
  on exit. Azenium now creates an explicit on-disk profile with
  `ForcePersistentCookies`, a 256 MB disk cache and a fixed storage path.
- **Privacy & Data settings**: see where the profile lives, clear the cache or
  wipe cookies/site data without deleting the whole `~/.azenium` folder.
- Verified by `tools/check_profile.py`: it seeds a cookie in one process and
  finds it in the SQLite cookie database from a second process.

## ✨ Features (v1.1.0)

- **Minimal chrome**
  - No menu bar; square, borderless tabs and a quiet toolbar that blends into
    the window background
  - Rectangular address bar (10 px radius, magnifier, neutral focus border),
    centered at up to 720 px or full width
  - One button doubles as reload and stop
- **Multi-tab browsing**
  - `＋` button right next to the last tab (Chrome style), or `Ctrl+T`,
    or double-click the empty tab strip → new tab
  - `Ctrl+W`, click ✕ or middle-click a tab → close tab
  - Drag tabs to reorder, `Ctrl+Tab` / `Ctrl+PgUp` to switch
- **Built-in new tab page (editable)**
  - Centered search box with the Azenium logo & name above
  - Widgets: **Weather** (Open-Meteo, no API key; Sydney by default, follows
    location when permitted), **Clock**, and **System info** (OS, desktop,
    kernel, CPU, RAM, live uptime) — toggle each in Settings
  - Wallpaper gallery: four **NVazen** wallpapers and four free-license photos
    in **Other**; theme colour when set to None
  - Follows the app theme (dark/light) and style accent color
  - Switchable to a custom URL in Settings
- **Smart address bar with suggestions**
  - Type a domain → `https://` is added automatically
  - Type plain text → searches Google (same behavior as the new tab search box)
  - Fuzzy local suggestions: built-in sites (`github` → github.com, `github` →
    GitLab below), history, and an "Open …" row for typed addresses; keyboard
    and mouse
  - Suggestions are styled as a two-line dropdown and never leave the machine
- **Appearance settings** (⚙ button)
  - Accent styles: **Modern** (blue) / **Rounded** (purple, rounder buttons) /
    **Minimal** (monochrome grey) — the tabs stay square in all three
  - Color mode: **Dark** (#202020-based) / **Light**, applied instantly
  - UI font size adjustable (8–20px)
  - Toolbar → **Address bar**: Centered (max 720 px) / Full width
  - New Tab Page → widget toggles, wallpaper picker with preview
- **Persistent profile — log-ins and cache survive a restart** (v0.4.0)
  - Cookies (including session cookies) are stored in
    `~/.local/share/azenium/storage`, the HTTP cache in `~/.cache/azenium/cache`
  - Sign in to Google/GitHub once and Azenium remembers it, instead of starting
    from a fresh, logged-out profile on every launch
  - Settings → **Privacy & Data** shows the profile folder and offers
    *Clear cache* (keeps log-ins), *Clear cookies…* (signs you out) and
    *Clear history* (forgets address-bar suggestions)
- **Persistent settings**: everything is stored in `~/.azenium/settings.json`
- **Desktop integration**: bundled icon, installable into the app menu

## 🚀 Running

```bash
cd ~/Desktop/azenium
./run.sh          # creates .venv and installs dependencies on first run
```

`run.sh` uses the project's own virtual environment (`.venv`) with a matching
**PyQt6 6.11 + QtWebEngine 6.11 (Chromium)** toolchain.

> ⚠️ Versions must match: the system `python-pyqt6 6.12` (Qt 6.12) cannot be mixed
> with pip's WebEngine — the pip wheel ships its own Qt libraries whose private
> APIs are incompatible with the system Qt, which crashes the Chromium child
> process ("Invalid file descriptor to ICU data received"). This project
> therefore pins the full Qt 6.11.2 toolchain inside `.venv` via
> `requirements.txt` — **do not upgrade**.

If you hit rendering issues on Wayland (flicker / black page), edit `run.sh`
and uncomment `export QT_QPA_PLATFORM=xcb` to use XWayland compatibility mode.

## 📦 Install to the app menu (use it like a normal app)

```bash
cd ~/Desktop/azenium
./install.sh      # no sudo needed, installs to your user directory only
```

You will find **Azenium** in your KDE app menu (Internet category). You can also
right-click the desktop → Create link to application → Azenium. To uninstall,
just delete `~/.local/share/applications/azenium.desktop`.

### Regenerating the icon

```bash
.venv/bin/python tools/make_icon.py   # then re-run ./install.sh
```

## ⌨️ Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+T` | New tab |
| `Ctrl+W` | Close current tab |
| `Ctrl+L` | Focus address bar |
| `Ctrl+Tab` / `Ctrl+PgDown` | Next tab |
| `Ctrl+Shift+Tab` / `Ctrl+PgUp` | Previous tab |
| `Ctrl+1` … `Ctrl+8` | Jump to tab N |
| `F5` / `Ctrl+R` | Reload |
| `Esc` | Stop loading |
| `Alt+←` / `Alt+→` | Back / Forward |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | Zoom in / out / reset |

## 📁 Project structure

```
azenium/
├── main.py                 # Entry point (window icon / desktop integration)
├── run.sh                  # Launcher (manages .venv)
├── install.sh              # Installer for the app menu
├── requirements.txt
├── assets/
│   ├── azenium.png         # Window icon (designed by AzenDev2026)
│   ├── icons/hicolor/…     # Multi-size icons (for installation)
│   ├── wallpapers/         # NVazen + free-license wallpapers (1920x1080)
│   └── newtab/index.html   # Built-in new tab page (widgets + wallpaper)
├── tools/
│   └── make_icon.py        # Icon resizer (multi-size from assets/azenium.png)
└── azenium/
    ├── __init__.py         # App name & version
    ├── config.py           # Settings persistence (~/.azenium/settings.json)
    ├── history.py          # Visit history (SQLite) for address-bar suggestions
    ├── suggestions.py      # Fuzzy site/history ranking + Google fallback
    ├── sysinfo.py          # /proc snapshot for the new tab system card
    ├── wallpapers.py       # Bundled wallpaper catalogue
    ├── theme.py            # Minimal QSS: 3 accent styles × dark/light, icons
    ├── tabbar.py           # Tab strip: square tabs, Chrome-style + button
    ├── browser_tab.py      # Tab wrapper (QWebEngineView + URL resolution)
    ├── settings_dialog.py  # Settings dialog
    └── window.py           # Main window
```

## 🗺️ Roadmap

- Bookmarks
- Full history manager (`history.db` already powers the address-bar suggestions)
- Download manager
- Extension support
- Dark mode for web content (prefers-color-scheme injection)
