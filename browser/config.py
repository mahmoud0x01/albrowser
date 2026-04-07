"""Paths, palette constants, and application-wide configuration."""

import os
from PyQt6.QtCore import QUrl

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
HOME_PAGE = QUrl.fromLocalFile(os.path.join(BASE_DIR, "home.html"))
BOOKMARKS_PAGE = QUrl.fromLocalFile(os.path.join(BASE_DIR, "bookmarks.html"))
HISTORY_FILE = os.path.join(BASE_DIR, "history.json")
BOOKMARKS_FILE = os.path.join(BASE_DIR, "bookmarks.json")
PROFILE_DIR = os.path.join(BASE_DIR, "profile")
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

# Ensure directories exist
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(PROFILE_DIR, exist_ok=True)

# Asset paths
CLOSE_ICON = os.path.join(ASSETS_DIR, "close.svg")
CLOSE_HOVER_ICON = os.path.join(ASSETS_DIR, "close_hover.svg")
LOGO_ICON = os.path.join(ASSETS_DIR, "logo.svg")

# ---------------------------------------------------------------------------
# Palette (Figma)
# ---------------------------------------------------------------------------
BG_DARK = "#0D0D0D"
BG_TITLEBAR = "#111113"
BG_TABBAR = "#18181A"
BG_TOOLBAR = "#1A1A1B"
BG_INPUT = "#252527"
ACCENT = "#FF5C00"
ACCENT_HOVER = "#E65200"
TEXT_PRIMARY = "#FFFFFF"
TEXT_SECONDARY = "#888888"
BORDER_COLOR = "#2A2A2C"

# ---------------------------------------------------------------------------
# App metadata
# ---------------------------------------------------------------------------
APP_NAME = "ALBrowser"
APP_VERSION = "1.2.0"

# ---------------------------------------------------------------------------
# Google Suggest endpoint
# ---------------------------------------------------------------------------
SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&q={}"
