<p align="center">
  <img src="assets/logo.svg" width="80" alt="ALBrowser Logo" />
</p>

<h1 align="center">ALBrowser</h1>

<p align="center">
  A modern, privacy-focused web browser built from scratch with Python and PyQt6.<br/>
  Sleek dark UI · Chrome-like tab groups · Built-in weather &amp; news · Fully customizable.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/PyQt6-6.6%2B-green?logo=qt&logoColor=white" />
  <img src="https://img.shields.io/badge/platform-Linux-orange?logo=linux&logoColor=white" />
  <img src="https://img.shields.io/badge/license-MIT-lightgrey" />
</p>

---

## Features

### Core Browser
- **Chromium-based engine** — powered by QtWebEngine for full modern web compatibility
- **Frameless window** with custom macOS-style traffic-light controls and draggable title bar
- **Smart URL bar** with Google autocomplete suggestions, SSL indicator, and search fallback
- **Tab system** — closable, movable, auto-resizing tabs embedded in the title bar

### Chrome-like Tab Groups
- **Create groups** from the right-click context menu on any tab
- **Color picker** — 9 preset colors + custom color via color dialog
- **Rename groups** — inline rename dialog
- **Collapse / expand** — collapsed groups hide all tabs except the first, with a count badge
- **Visual group bar** — colored top strip and label chip painted on the tab bar

### Bookmarks
- **One-click bookmark** — toolbar button toggles bookmark with filled/outline icon feedback
- **Bookmarks dropdown** — Chrome-style popup from the toolbar with search and per-item delete
- **Bookmark Manager** — full-page `bookmarks.html` with folder tree, search, and hover actions

### History
- **Modern sidebar** — card-based layout with search, grouped by date (Today / Yesterday / older)
- **Per-item delete** — remove individual entries or clear all
- **Favicon display** — shows domain and timestamp for each entry

### New Tab Page
- **Live weather widget** — auto-detects your city via IP geolocation, or pick from **150+ worldwide cities** across all continents
- **Live news feed** — aggregated from BBC World and NY Times RSS, displayed as cards with images
- **Trending topics** — pulled from Google Suggest via JSONP
- **Google search bar** — front and center with autofocus
- **Quick links** — images, videos, maps, weather, calculator
- **Profile button** — Chrome-like account/profile popup with guest mode, profile switching, and sign-in prompt

### Developer & Power User
- **Zoom controls** — Ctrl+/- with popup indicator and reset
- **Downloads panel** — sidebar with progress tracking, open file, and open folder
- **Find in page** — Ctrl+F find bar with match highlighting
- **Context menus** — open link in new tab, copy URL, search selected text, view source
- **SSL info popup** — click the lock icon for connection security details
- **Permission handling** — camera, microphone, geolocation prompts
- **Keyboard shortcuts** — full set of browser shortcuts (see below)
- **Per-tab memory usage** — shown in tab tooltips via `/proc` stats

---

## Screenshots

| New Tab — Weather & News | Browsing (YouTube) |
|:---:|:---:|
| ![New Tab](screenshots/albrowser-newtab.png) | ![YouTube](screenshots/albrowser-youtube.png) |

| History Sidebar | Bookmark Manager | SSL Info Popup |
|:---:|:---:|:---:|
| ![History](screenshots/albrowser-history.png) | ![Bookmarks](screenshots/albrowser-bookmarks.png) | ![SSL](screenshots/albrowser-ssl.png) |

---

## Installation

### From source

```bash
# Clone the repository
git clone https://github.com/mahmoud0x01/albrowser.git
cd albrowser

# Install dependencies
pip install -r requirements.txt

# Run
python main.py
```

### From .deb package (Debian/Ubuntu)

```bash
sudo dpkg -i albrowser_1.2.0_amd64.deb
sudo apt-get install -f  # install any missing dependencies
albrowser
```

---

## Requirements

| Dependency | Version |
|---|---|
| Python | 3.10+ |
| PyQt6 | ≥ 6.6.0 |
| PyQt6-WebEngine | ≥ 6.6.0 |
| PyQt6-SvgWidgets | ≥ 6.6.0 |
| OS | Linux (tested on Ubuntu 22.04+, Debian 12+) |

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+T` | New tab |
| `Ctrl+W` | Close current tab |
| `Ctrl+L` | Focus URL bar |
| `Ctrl+R` / `F5` | Reload page |
| `Ctrl+Shift+R` | Hard reload (bypass cache) |
| `Alt+Left` / `Alt+Right` | Back / Forward |
| `Ctrl+F` | Find in page |
| `Ctrl+D` | Toggle bookmark |
| `Ctrl+H` | Open history sidebar |
| `Ctrl+J` | Toggle downloads panel |
| `Ctrl+P` | Print page |
| `Ctrl++` / `Ctrl+-` | Zoom in / out |
| `Ctrl+0` | Reset zoom |
| `Ctrl+1`–`Ctrl+9` | Switch to tab 1–9 |
| `F11` | Toggle fullscreen |
| `Escape` | Close popups / exit fullscreen |
| `Ctrl+Q` | Quit |

---

## Project Structure

```
albrowser/
├── main.py                 # Entry point
├── home.html               # New tab page (weather, news, search)
├── bookmarks.html          # Bookmark manager page
├── requirements.txt        # Python dependencies
├── assets/                 # SVG icons for toolbar, tabs, etc.
├── browser/
│   ├── __init__.py
│   ├── config.py           # Paths, palette, app metadata
│   ├── window.py           # Main browser window (orchestrates everything)
│   ├── titlebar.py         # Custom frameless title bar
│   ├── toolbar.py          # URL bar, nav buttons, suggestions
│   ├── tabs.py             # Tab bar, tab groups, web views
│   ├── sidebar.py          # History/bookmarks side panel
│   ├── bookmarks_popup.py  # Chrome-style bookmarks dropdown
│   ├── profile_popup.py    # Account/profile popup
│   ├── home_api.py         # Backend: weather + news fetching
│   ├── popups.py           # SSL info, permission prompts
│   ├── zoom_popup.py       # Zoom level indicator
│   ├── downloads.py        # Downloads panel
│   ├── styles.py           # QSS stylesheet
│   └── storage.py          # JSON persistence helpers
├── history.json            # Browsing history (auto-generated)
├── bookmarks.json          # Saved bookmarks (auto-generated)
└── profile/                # WebEngine profile data
```

---

## Building the .deb Package

```bash
# Make sure you're in the project root
chmod +x build_deb.sh
./build_deb.sh
```

This produces `albrowser_1.2.0_amd64.deb` in the project directory.

---

## Contributing

Contributions are welcome! Please open an issue or submit a pull request.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ using Python &amp; PyQt6
</p>
