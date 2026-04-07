"""Navigation toolbar with back/forward/reload/home, URL bar, progress bar, and action buttons."""

import json
import urllib.request
import urllib.parse

from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QThread, pyqtSignal
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QIcon
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLineEdit,
    QCompleter, QProgressBar,
)

from browser.config import SUGGEST_URL, ACCENT, BG_INPUT, BG_TOOLBAR, BORDER_COLOR, ASSETS_DIR
import os

def _nav_btn(icon_name: str, tooltip: str) -> QPushButton:
    """Create a small navigation button with an SVG icon."""
    btn = QPushButton()
    btn.setObjectName("NavBtn")
    btn.setFixedSize(32, 32)
    btn.setToolTip(tooltip)
    if icon_name:
        icon_path = os.path.join(ASSETS_DIR, icon_name)
        if os.path.exists(icon_path):
            btn.setIcon(QIcon(icon_path))
    return btn


class SuggestWorker(QThread):
    """Background thread that fetches Google suggestions."""
    results_ready = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._query = ""

    def set_query(self, query: str):
        self._query = query

    def run(self):
        if not self._query or len(self._query) < 2:
            self.results_ready.emit([])
            return
        try:
            url = SUGGEST_URL.format(urllib.parse.quote(self._query))
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=2) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                suggestions = data[1] if len(data) > 1 else []
                self.results_ready.emit(suggestions[:8])
        except Exception:
            self.results_ready.emit([])


class Toolbar(QWidget):
    """Browser toolbar: navigation buttons, URL bar, progress bar, bookmark/history/menu buttons."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ToolbarOuter")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Main toolbar row
        toolbar_row = QWidget()
        toolbar_row.setFixedHeight(42)
        toolbar_row.setObjectName("Toolbar")
        layout = QHBoxLayout(toolbar_row)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(6)

        # Navigation buttons
        self.btn_back = _nav_btn("back.svg", "Back")
        self.btn_forward = _nav_btn("forward.svg", "Forward")
        self.btn_reload = _nav_btn("reload.svg", "Reload")
        self.btn_home = _nav_btn("home.svg", "Home")

        for b in [self.btn_back, self.btn_forward, self.btn_reload, self.btn_home]:
            layout.addWidget(b)

        layout.addSpacing(4)

        # URL bar with autocomplete
        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("UrlBar")
        self.url_bar.setPlaceholderText("Search or enter address")
        self.url_bar.setFixedHeight(32)
        
        # Security icon action inside URL bar
        self.ssl_action = self.url_bar.addAction(QIcon(), QLineEdit.ActionPosition.LeadingPosition)

        # Completer model
        self._suggest_model = QStandardItemModel(self)
        self._completer = QCompleter(self._suggest_model, self)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setMaxVisibleItems(8)
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.url_bar.setCompleter(self._completer)

        # Suggestion fetcher
        self._suggest_worker = SuggestWorker(self)
        self._suggest_worker.results_ready.connect(self._on_suggestions)
        self._suggest_timer = QTimer(self)
        self._suggest_timer.setSingleShot(True)
        self._suggest_timer.setInterval(250)
        self._suggest_timer.timeout.connect(self._fetch_suggestions)
        self.url_bar.textEdited.connect(self._on_text_edited)

        layout.addWidget(self.url_bar, 1)

        layout.addSpacing(4)

        # Action buttons
        self.btn_bookmark = _nav_btn("bookmark.svg", "Bookmark this page")
        self.btn_zoom = _nav_btn("zoom.svg", "Zoom (Ctrl++/-)")
        self.btn_downloads = _nav_btn("downloads.svg", "Downloads")
        self.btn_history = _nav_btn("history.svg", "History")
        self.btn_bookmarks = _nav_btn("bookmarks_list.svg", "Bookmarks")
        self.btn_menu = _nav_btn("menu.svg", "Menu")

        for b in [self.btn_bookmark, self.btn_zoom, self.btn_downloads, self.btn_history, self.btn_bookmarks, self.btn_menu]:
            layout.addWidget(b)

        outer.addWidget(toolbar_row)

        # Progress bar (below the toolbar row)
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("LoadingBar")
        self.progress_bar.setFixedHeight(3)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        outer.addWidget(self.progress_bar)

    # ------------------------------------------------------------------
    # Suggestions
    # ------------------------------------------------------------------
    def _on_text_edited(self, text: str):
        self._suggest_timer.start()

    def _fetch_suggestions(self):
        text = self.url_bar.text().strip()
        if not text or len(text) < 2:
            self._suggest_model.clear()
            return
        if not self._suggest_worker.isRunning():
            self._suggest_worker.set_query(text)
            self._suggest_worker.start()

    def _on_suggestions(self, suggestions: list):
        self._suggest_model.clear()
        for s in suggestions:
            item = QStandardItem(s)
            self._suggest_model.appendRow(item)
        if suggestions:
            self._completer.complete()

    def add_history_suggestions(self, history_data: list):
        """Merge history URLs into suggestions (called externally)."""
        # This is called once; the completer mainly uses Google suggest
        pass

    # ------------------------------------------------------------------
    # Progress bar
    # ------------------------------------------------------------------
    def set_progress(self, value: int):
        """Update the loading bar. 0 = hide, 100 = done+hide, else show."""
        if value <= 0:
            self.progress_bar.hide()
            self.progress_bar.setValue(0)
        elif value >= 100:
            self.progress_bar.setValue(100)
            QTimer.singleShot(300, self._hide_progress)
        else:
            self.progress_bar.show()
            self.progress_bar.setValue(value)

    def _hide_progress(self):
        self.progress_bar.hide()
        self.progress_bar.setValue(0)
