"""Main browser window — ties together titlebar, toolbar, tabs, and sidebar."""

import os
from datetime import datetime

from PyQt6.QtCore import QUrl, Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QCursor, QShortcut, QKeySequence, QDesktopServices, QPixmap, QIcon, QImage, QColor
from PyQt6.QtWidgets import (
    QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QMenu,
    QPushButton, QLineEdit, QLabel, QFileDialog,
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEngineProfile, QWebEngineSettings,
    QWebEnginePage, QWebEngineDownloadRequest,
)

try:
    from PyQt6.QtWebEngineCore import QWebEnginePermission
    _HAS_PERMISSION_API = True
except ImportError:
    _HAS_PERMISSION_API = False

from browser.config import (
    HOME_PAGE, BOOKMARKS_PAGE, HISTORY_FILE, BOOKMARKS_FILE, ACCENT,
    PROFILE_DIR, DOWNLOADS_DIR,
)
from browser.storage import load_json, save_json
from browser.styles import build_stylesheet
from browser.tabs import BrowserTabWidget, BrowserPage, BrowserWebView
from browser.titlebar import TitleBar
from browser.toolbar import Toolbar
from browser.sidebar import SidePanel
from browser.zoom_popup import ZoomPopup
from browser.downloads import DownloadsPanel
from browser.home_api import HomeApi
from browser.popups import SSLPopup, PermissionPopup
from browser.bookmarks_popup import BookmarksDropdown
from browser.profile_popup import ProfilePopup
import json
import urllib.request


class FaviconFetcher(QThread):
    """Proactively fetch favicon via Google's service for fast tab icon updates."""
    favicon_ready = pyqtSignal(object, QIcon, QColor)  # view, icon, dominant_color

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = None
        self._domain = ""

    def fetch(self, view, domain: str):
        self._view = view
        self._domain = domain
        if not self.isRunning():
            self.start()

    def _get_dominant_color(self, image: QImage) -> QColor:
        """Calculate a basic average color from the center area of the icon."""
        if image.isNull():
            return QColor()
            
        # Sample the center 16x16 square if possible
        cx = image.width() // 2
        cy = image.height() // 2
        
        r, g, b = 0, 0, 0
        count = 0
        
        for x in range(max(0, cx-8), min(image.width(), cx+8)):
            for y in range(max(0, cy-8), min(image.height(), cy+8)):
                color = QColor(image.pixel(x, y))
                if color.alpha() > 50:  # ignore mostly transparent pixels
                    r += color.red()
                    g += color.green()
                    b += color.blue()
                    count += 1
                    
        if count > 0:
            return QColor(r // count, g // count, b // count)
        return QColor()

    def run(self):
        if not self._domain:
            return
        try:
            url = f"https://www.google.com/s2/favicons?domain={self._domain}&sz=32"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = resp.read()
                img = QImage()
                if img.loadFromData(data):
                    pixmap = QPixmap.fromImage(img)
                    icon = QIcon(pixmap)
                    dom_color = self._get_dominant_color(img)
                    self.favicon_ready.emit(self._view, icon, dom_color)
        except Exception:
            pass


class FigmaBrowser(QMainWindow):
    """The main frameless browser window."""

    def __init__(self):
        super().__init__()

        # Frameless window
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1280, 860)
        self.setMinimumSize(800, 500)

        # Resize state (dragging is now in TitleBar)
        self._resizing = False
        self._resize_edge = None
        self._resize_pos = None
        self._resize_margin = 8

        # Persistent data
        self.history_data = load_json(HISTORY_FILE)
        self.bookmarks_data = load_json(BOOKMARKS_FILE)

        # Persistent web engine profile (cookies, sessions, cache)
        self.profile = QWebEngineProfile("ModernBrowser", self)
        self.profile.setPersistentStoragePath(os.path.join(PROFILE_DIR, "storage"))
        self.profile.setCachePath(os.path.join(PROFILE_DIR, "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)

        # Downloads
        self.profile.downloadRequested.connect(self._on_download_requested)
        from browser.download_popup import DownloadLocationPopup
        self.download_popup = DownloadLocationPopup(self)

        # --- Build UI ---
        self.central_widget = QWidget()
        self.central_widget.setObjectName("MainWidget")
        self.setCentralWidget(self.central_widget)

        self._root = QVBoxLayout(self.central_widget)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)

        # Title bar
        self.title_bar = TitleBar(
            on_close=self.close,
            on_minimize=self.showMinimized,
            on_maximize=self._toggle_maximize,
            on_new_tab=lambda: self.add_new_tab(HOME_PAGE, switch=True),
        )
        self._root.addWidget(self.title_bar)

        # Toolbar
        self.toolbar = Toolbar()
        self._connect_toolbar()
        self._root.addWidget(self.toolbar)

        # Content area (tabs + optional sidebar)
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.tabs = BrowserTabWidget()
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        content_layout.addWidget(self.tabs)

        self.side_panel = SidePanel()
        self.side_panel.navigate_to.connect(self._side_panel_navigate_url)
        self.side_panel.delete_history_entry.connect(self._delete_history_entry)
        content_layout.addWidget(self.side_panel)

        # Downloads panel (right side, hidden by default)
        self.downloads_panel = DownloadsPanel()
        content_layout.addWidget(self.downloads_panel)

        self._root.addWidget(content, 1)

        # Find bar (hidden by default)
        self._build_find_bar()

        # Popups (floating)
        self.zoom_popup = ZoomPopup(self)
        self.zoom_popup.btn_plus.clicked.connect(self._zoom_in_with_popup)
        self.zoom_popup.btn_minus.clicked.connect(self._zoom_out_with_popup)
        self.zoom_popup.btn_reset.clicked.connect(self._zoom_reset_with_popup)

        self.ssl_popup = SSLPopup(self)
        self.permission_popup = PermissionPopup(self)
        self._current_permission_request = None
        self.permission_popup.permission_answered.connect(self._on_permission_answered)

        self.bookmarks_dropdown = BookmarksDropdown(self)
        self.bookmarks_dropdown.navigate_to.connect(
            lambda url: (self._current_view().setUrl(QUrl(url))))
        self.bookmarks_dropdown.delete_bookmark.connect(self._delete_bookmark)
        self.bookmarks_dropdown.open_manager.connect(self._open_bookmark_manager)

        # Proactive favicon fetcher
        self._favicon_fetcher = FaviconFetcher(self)
        self._favicon_fetcher.favicon_ready.connect(self._on_favicon_fetched)

        # Profile popup
        self.profile_popup = ProfilePopup(self)

        # Stylesheet
        self.setStyleSheet(build_stylesheet())

        # Keyboard shortcuts
        self._setup_shortcuts()

        # Fullscreen state
        self._is_fullscreen = False
        self._pre_fullscreen_flags = self.windowFlags()

        # Backend API for home page data
        self.home_api = HomeApi(self)
        self.home_api.news_ready.connect(self._inject_news)
        self.home_api.weather_ready.connect(self._inject_weather)

        # First tab
        self.add_new_tab(HOME_PAGE)

    # ------------------------------------------------------------------
    # Toolbar wiring
    # ------------------------------------------------------------------
    def _connect_toolbar(self):
        tb = self.toolbar
        tb.btn_back.clicked.connect(lambda: self._current_view().back())
        tb.btn_forward.clicked.connect(lambda: self._current_view().forward())
        tb.btn_reload.clicked.connect(lambda: self._current_view().reload())
        tb.btn_home.clicked.connect(lambda: self._current_view().setUrl(HOME_PAGE))
        tb.url_bar.returnPressed.connect(self._navigate_url)
        tb.btn_bookmark.clicked.connect(self._toggle_bookmark)
        tb.btn_zoom.clicked.connect(self._show_zoom_popup)
        tb.btn_downloads.clicked.connect(self._toggle_downloads)
        tb.btn_history.clicked.connect(self._show_history)
        tb.btn_bookmarks.clicked.connect(self._show_bookmarks)
        tb.btn_menu.clicked.connect(self._show_menu)
        tb.ssl_action.triggered.connect(self._show_ssl_info)

    # ------------------------------------------------------------------
    # Tab management
    # ------------------------------------------------------------------
    def add_new_tab(self, url=None, switch=True):
        if url is None:
            url = HOME_PAGE

        view = BrowserWebView()
        page = BrowserPage(self.profile, view)
        view.setPage(page)

        # Enable settings for a real browser experience
        settings = page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.WebRTCPublicInterfacesOnly, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)

        # Fullscreen requests
        page.fullScreenRequested.connect(self._handle_fullscreen)

        # Permission requests (camera, mic, geolocation, notifications)
        if _HAS_PERMISSION_API:
            try:
                page.permissionRequested.connect(self._handle_permission)
            except AttributeError:
                pass
        else:
            try:
                page.featurePermissionRequested.connect(
                    lambda origin, feature, p=page: self._handle_feature_permission(p, origin, feature)
                )
            except AttributeError:
                pass

        view.setUrl(url)

        # Shift group indices before inserting
        self.tabs.tab_bar._rebuild_indices_after_insert(self.tabs.count())
        idx = self.tabs.addTab(view, "New Tab")
        if switch:
            self.tabs.setCurrentIndex(idx)

        view.titleChanged.connect(lambda t, v=view: self._update_tab_title(v, t))
        view.iconChanged.connect(lambda icon, v=view: self._update_tab_icon(v, icon))
        view.urlChanged.connect(lambda u, v=view: self._on_url_changed(v, u))
        view.loadStarted.connect(lambda v=view: self._on_load_started(v))
        view.loadProgress.connect(lambda p, v=view: self._on_load_progress(v, p))
        view.loadFinished.connect(lambda ok, v=view: self._on_load_finished(v, ok))

        # Embed tab bar in title bar on first tab
        if self.tabs.count() == 1:
            self.title_bar.embed_tab_bar(self.tabs.tabBar())

        return view

    def close_tab(self, index):
        if self.tabs.count() > 1:
            self.tabs.tab_bar.remove_tab_from_group(index)
            widget = self.tabs.widget(index)
            self.tabs.removeTab(index)
            self.tabs.tab_bar._rebuild_indices_after_remove(index)
            widget.deleteLater()
        else:
            self.close()

    def _on_tab_changed(self, index):
        view = self.tabs.widget(index)
        if view and isinstance(view, QWebEngineView):
            url = view.url()
            self.toolbar.url_bar.setText(url.toString() if url != HOME_PAGE else "")
            self._update_bookmark_btn(url)

    def _update_tab_title(self, view, title):
        # Intercept city selection from home page
        if title.startswith("__CITY__"):
            try:
                data = json.loads(title[8:])
                self.home_api.set_city(data["name"], data.get("lat"), data.get("lon"))
                self.home_api.fetch_weather_only()
            except Exception:
                pass
            view.page().runJavaScript("document.title = 'New Tab';")
            return

        # Intercept profile popup request from home page
        if title == "__PROFILE__":
            view.page().runJavaScript("document.title = 'New Tab';")
            self._show_profile_popup()
            return

        # Intercept bookmark manager commands
        if title.startswith("__BM_DELETE__"):
            url = title[13:]
            self._delete_bookmark(url)
            self._inject_bookmarks_into_manager(view)
            view.page().runJavaScript("document.title = 'Bookmark Manager';")
            return

        if title.startswith("__BM_FOLDER__"):
            folder_name = title[13:]
            # For now, store folder info (future: full folder support)
            view.page().runJavaScript("document.title = 'Bookmark Manager';")
            return

        idx = self.tabs.indexOf(view)
        if idx >= 0:
            display = title[:25] + "\u2026" if len(title) > 25 else title
            self.tabs.setTabText(idx, display or "New Tab")
            self._update_tab_tooltip(view, title)

    def _update_tab_tooltip(self, view, title):
        idx = self.tabs.indexOf(view)
        if idx >= 0:
            pid = view.page().renderProcessPid()
            ram_mb = 0
            if pid > 0:
                try:
                    import os
                    with open(f"/proc/{pid}/statm", "r") as f:
                        pages = int(f.read().split()[1])
                        ram_mb = pages * os.sysconf("SC_PAGE_SIZE") // (1024 * 1024)
                except Exception:
                    pass
            
            tooltip = f"{title}\n"
            if ram_mb > 0:
                tooltip += f"Memory Usage: {ram_mb} MB"
            self.tabs.setTabToolTip(idx, tooltip.strip())

    def _update_tab_icon(self, view, icon):
        idx = self.tabs.indexOf(view)
        if idx >= 0 and not icon.isNull():
            self.tabs.setTabIcon(idx, icon)

    def _on_url_changed(self, view, url):
        if view == self.tabs.currentWidget():
            self.toolbar.url_bar.setText(url.toString() if url != HOME_PAGE else "")
            self._update_bookmark_btn(url)
            self._update_ssl_icon(url)
        # Proactive favicon fetch
        if url.scheme() in ("http", "https"):
            domain = url.host()
            if domain:
                self._favicon_fetcher.fetch(view, domain)

    def _on_favicon_fetched(self, view, icon, dom_color):
        idx = self.tabs.indexOf(view)
        if idx >= 0 and not icon.isNull():
            self.tabs.setTabIcon(idx, icon)
            # Send the dominant color to the tab bar
            if hasattr(self.tabs.tabBar(), "set_tab_color") and dom_color.isValid():
                self.tabs.tabBar().set_tab_color(idx, dom_color)

    def _update_ssl_icon(self, url):
        from PyQt6.QtGui import QIcon
        from browser.config import ASSETS_DIR
        import os
        
        scheme = url.scheme()
        if scheme == "https":
            icon_path = os.path.join(ASSETS_DIR, "lock.svg")
            self.toolbar.ssl_action.setIcon(QIcon(icon_path))
            self.toolbar.ssl_action.setToolTip("Secure connection")
        elif scheme == "http":
            icon_path = os.path.join(ASSETS_DIR, "unlock.svg")
            self.toolbar.ssl_action.setIcon(QIcon(icon_path))
            self.toolbar.ssl_action.setToolTip("Not secure")
        else:
            self.toolbar.ssl_action.setIcon(QIcon())
            self.toolbar.ssl_action.setToolTip("")

    def _show_ssl_info(self):
        view = self._current_view()
        url = view.url()
        scheme = url.scheme()
        
        # Position right under the lock icon
        btn = self.toolbar.url_bar
        pos = btn.mapToGlobal(btn.rect().bottomLeft())
        pos.setY(pos.y() + 4)
        
        if scheme == "https":
            self.ssl_popup.show_info(pos, True, url.host())
        elif scheme == "http":
            self.ssl_popup.show_info(pos, False, url.host())

    def _on_load_started(self, view):
        if view == self.tabs.currentWidget():
            self.toolbar.set_progress(5)

    def _on_load_progress(self, view, progress):
        if view == self.tabs.currentWidget():
            self.toolbar.set_progress(progress)

    def _on_load_finished(self, view, ok):
        if view == self.tabs.currentWidget():
            self.toolbar.set_progress(100)
        if ok:
            url = view.url().toString()
            title = view.title() or url
            
            # Fetch backend data if this is the home page
            if url.endswith("home.html"):
                self.home_api.fetch_all()
                QTimer.singleShot(500, self._inject_city_list)

            # Inject bookmarks into the manager page
            if url.endswith("bookmarks.html"):
                QTimer.singleShot(300, lambda: self._inject_bookmarks_into_manager(view))
                
            if url and not url.startswith("file://"):
                entry = {
                    "url": url,
                    "title": title,
                    "time": datetime.now().isoformat(timespec="seconds"),
                }
                self.history_data.append(entry)
                save_json(HISTORY_FILE, self.history_data)

    # ------------------------------------------------------------------
    # Home Page Data Injection
    # ------------------------------------------------------------------
    def _inject_news(self, articles):
        view = self._current_view()
        if view and view.url().toString().endswith("home.html"):
            js = f"if(window.updateNews) window.updateNews({json.dumps(articles)});"
            view.page().runJavaScript(js)

    def _inject_weather(self, weather):
        view = self._current_view()
        if view and view.url().toString().endswith("home.html"):
            js = f"if(window.updateWeather) window.updateWeather({json.dumps(weather)});"
            view.page().runJavaScript(js)

    def _inject_city_list(self):
        """Inject the city list and city-selection callback into the home page."""
        from browser.home_api import CITY_LIST
        view = self._current_view()
        if not view or not view.url().toString().endswith("home.html"):
            return
        cities_json = json.dumps(CITY_LIST)
        js = f"""
        if(window.setCityList) window.setCityList({cities_json});
        window._onCitySelected = function(name, lat, lon) {{
            document.title = '__CITY__' + JSON.stringify({{name: name, lat: lat, lon: lon}});
        }};
        """
        view.page().runJavaScript(js)

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------
    def _navigate_url(self):
        text = self.toolbar.url_bar.text().strip()
        if not text:
            return
        if "." in text and " " not in text:
            if not text.startswith(("http://", "https://")):
                text = "https://" + text
            url = QUrl(text)
        else:
            url = QUrl(f"https://www.google.com/search?q={text}")
        self._current_view().setUrl(url)

    def _current_view(self):
        view = self.tabs.currentWidget()
        if view is None:
            view = self.add_new_tab(HOME_PAGE)
        return view

    # ------------------------------------------------------------------
    # Bookmarks
    # ------------------------------------------------------------------
    def _toggle_bookmark(self):
        view = self._current_view()
        url = view.url().toString()
        title = view.title() or url

        existing = [b for b in self.bookmarks_data if b["url"] == url]
        if existing:
            self.bookmarks_data = [b for b in self.bookmarks_data if b["url"] != url]
        else:
            self.bookmarks_data.append({"url": url, "title": title})
        save_json(BOOKMARKS_FILE, self.bookmarks_data)
        self._update_bookmark_btn(view.url())

    def _update_bookmark_btn(self, url):
        url_str = url.toString()
        is_bookmarked = any(b["url"] == url_str for b in self.bookmarks_data)
        import os
        from PyQt6.QtGui import QIcon
        from browser.config import ASSETS_DIR
        if is_bookmarked:
            icon_path = os.path.join(ASSETS_DIR, "bookmark_filled.svg")
        else:
            icon_path = os.path.join(ASSETS_DIR, "bookmark.svg")
        if os.path.exists(icon_path):
            self.toolbar.btn_bookmark.setIcon(QIcon(icon_path))

    def _delete_bookmark(self, url: str):
        self.bookmarks_data = [b for b in self.bookmarks_data if b.get("url") != url]
        save_json(BOOKMARKS_FILE, self.bookmarks_data)
        self._update_bookmark_btn(self._current_view().url())

    def _open_bookmark_manager(self):
        view = self.add_new_tab(BOOKMARKS_PAGE, switch=True)
        # Inject bookmarks data after a short delay
        QTimer.singleShot(500, lambda: self._inject_bookmarks_into_manager(view))

    def _inject_bookmarks_into_manager(self, view=None):
        if view is None:
            view = self._current_view()
        if view and view.url().toString().endswith("bookmarks.html"):
            js = f"if(window.setBookmarks) window.setBookmarks({json.dumps(self.bookmarks_data)});"
            view.page().runJavaScript(js)

    # ------------------------------------------------------------------
    # Side-panel actions
    # ------------------------------------------------------------------
    def _show_history(self):
        self.side_panel.show_history(self.history_data)

    def _show_bookmarks(self):
        """Show the bookmarks dropdown near the bookmarks toolbar button."""
        btn = self.toolbar.btn_bookmarks
        pos = btn.mapToGlobal(btn.rect().bottomLeft())
        pos.setX(pos.x() - 200)
        pos.setY(pos.y() + 4)
        self.bookmarks_dropdown.show_at(pos, self.bookmarks_data)

    def _side_panel_navigate_url(self, url_str: str):
        if url_str:
            self._current_view().setUrl(QUrl(url_str))
            self.side_panel.hide()

    def _delete_history_entry(self, url: str, ts: str):
        if url == "__CLEAR_ALL__":
            self.history_data = []
        else:
            self.history_data = [
                e for e in self.history_data
                if not (e.get("url") == url and e.get("time") == ts)
            ]
        save_json(HISTORY_FILE, self.history_data)
        self.side_panel.show_history(self.history_data)

    # ------------------------------------------------------------------
    # Profile popup
    # ------------------------------------------------------------------
    def _show_profile_popup(self):
        """Show the profile/account popup centered in the window."""
        center = self.geometry().center()
        pos = self.mapToGlobal(center)
        pos.setX(pos.x() - 150)
        pos.setY(pos.y() - 200)
        self.profile_popup.show_at(pos)

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------
    def _show_menu(self):
        menu = QMenu(self)
        menu.setObjectName("MainMenu")
        menu.addAction("New Tab                Ctrl+T",
                        lambda: self.add_new_tab(HOME_PAGE, switch=True))
        menu.addSeparator()
        menu.addAction("Find in Page      Ctrl+F", self._show_find_bar)
        menu.addAction("Print                    Ctrl+P", self._print_page)
        menu.addSeparator()
        menu.addAction("Zoom In              Ctrl++", self._zoom_in)
        menu.addAction("Zoom Out            Ctrl+-", self._zoom_out)
        menu.addAction("Reset Zoom         Ctrl+0", self._zoom_reset)
        menu.addSeparator()
        menu.addAction("Fullscreen            F11", self._toggle_fullscreen)
        menu.addSeparator()
        menu.addAction("History", self._show_history)
        menu.addAction("Bookmarks", self._show_bookmarks)
        menu.addAction("Bookmark Manager", self._open_bookmark_manager)
        menu.addAction("Downloads", self._toggle_downloads)
        menu.addAction("Open Downloads Folder", self._open_downloads)
        menu.addSeparator()
        menu.addAction("Clear History", self._clear_history)
        menu.addSeparator()
        menu.addAction("Quit                     Ctrl+Q", self.close)
        menu.exec(QCursor.pos())

    def _clear_history(self):
        self.history_data = []
        save_json(HISTORY_FILE, self.history_data)

    # ------------------------------------------------------------------
    # Find in page
    # ------------------------------------------------------------------
    def _build_find_bar(self):
        self.find_bar = QWidget()
        self.find_bar.setObjectName("FindBar")
        self.find_bar.setFixedHeight(40)
        self.find_bar.hide()

        layout = QHBoxLayout(self.find_bar)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)

        self.find_input = QLineEdit()
        self.find_input.setObjectName("FindInput")
        self.find_input.setPlaceholderText("Find in page…")
        self.find_input.setFixedWidth(260)
        self.find_input.returnPressed.connect(self._find_next)
        self.find_input.textChanged.connect(self._find_live)
        layout.addWidget(self.find_input)

        self.find_label = QLabel()
        self.find_label.setObjectName("FindLabel")
        layout.addWidget(self.find_label)

        layout.addStretch()

        btn_prev = QPushButton("▲")
        btn_prev.setObjectName("NavBtn")
        btn_prev.setFixedSize(28, 28)
        btn_prev.setToolTip("Previous")
        btn_prev.clicked.connect(self._find_prev)
        layout.addWidget(btn_prev)

        btn_next = QPushButton("▼")
        btn_next.setObjectName("NavBtn")
        btn_next.setFixedSize(28, 28)
        btn_next.setToolTip("Next")
        btn_next.clicked.connect(self._find_next)
        layout.addWidget(btn_next)

        btn_close = QPushButton("✕")
        btn_close.setObjectName("NavBtn")
        btn_close.setFixedSize(28, 28)
        btn_close.clicked.connect(self._hide_find_bar)
        layout.addWidget(btn_close)

        self._root.addWidget(self.find_bar)

    def _show_find_bar(self):
        self.find_bar.show()
        self.find_input.setFocus()
        self.find_input.selectAll()

    def _hide_find_bar(self):
        self.find_bar.hide()
        self._current_view().findText("")

    def _find_live(self, text):
        self._current_view().findText(text)

    def _find_next(self):
        text = self.find_input.text()
        self._current_view().findText(text)

    def _find_prev(self):
        text = self.find_input.text()
        self._current_view().findText(text, QWebEnginePage.FindFlag.FindBackward)

    # ------------------------------------------------------------------
    # Zoom
    # ------------------------------------------------------------------
    def _zoom_in(self):
        view = self._current_view()
        view.setZoomFactor(min(view.zoomFactor() + 0.1, 3.0))
        self._show_zoom_popup()

    def _zoom_out(self):
        view = self._current_view()
        view.setZoomFactor(max(view.zoomFactor() - 0.1, 0.25))
        self._show_zoom_popup()

    def _zoom_reset(self):
        self._current_view().setZoomFactor(1.0)
        self._show_zoom_popup()

    def _zoom_in_with_popup(self):
        self._zoom_in()

    def _zoom_out_with_popup(self):
        self._zoom_out()

    def _zoom_reset_with_popup(self):
        self._zoom_reset()

    def _show_zoom_popup(self):
        """Show the zoom popup near the toolbar zoom button area."""
        view = self._current_view()
        factor = view.zoomFactor()
        # Position near the right side of the toolbar
        btn = self.toolbar.btn_zoom
        pos = btn.mapToGlobal(btn.rect().bottomLeft())
        pos.setX(pos.x() - 40)
        pos.setY(pos.y() + 4)
        self.zoom_popup.show_at(pos, factor)

    # ------------------------------------------------------------------
    # Fullscreen
    # ------------------------------------------------------------------
    def _toggle_fullscreen(self):
        if self._is_fullscreen:
            self._exit_fullscreen()
        else:
            self._enter_fullscreen()

    def _enter_fullscreen(self):
        self._is_fullscreen = True
        self.title_bar.hide()
        self.toolbar.hide()
        self.find_bar.hide()
        self.showFullScreen()

    def _exit_fullscreen(self):
        self._is_fullscreen = False
        self.title_bar.show()
        self.toolbar.show()
        self.showNormal()

    def _handle_fullscreen(self, request):
        request.accept()
        if request.toggleOn():
            self._enter_fullscreen()
        else:
            self._exit_fullscreen()

    # ------------------------------------------------------------------
    # Downloads
    # ------------------------------------------------------------------
    def _on_download_requested(self, download: QWebEngineDownloadRequest):
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)
        default_filename = download.downloadFileName()
        
        # Prompt user using our modern inner popup
        directory, filename = self.download_popup.prompt(self, DOWNLOADS_DIR, default_filename)
        
        if not directory or not filename:
            download.cancel()
            return
            
        download.setDownloadDirectory(directory)
        download.setDownloadFileName(filename)
        download.accept()
        # Track in downloads panel
        self.downloads_panel.add_download(download)

    def _toggle_downloads(self):
        self.downloads_panel.toggle()

    def _open_downloads(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(DOWNLOADS_DIR))

    # ------------------------------------------------------------------
    # Keyboard shortcuts
    # ------------------------------------------------------------------
    def _setup_shortcuts(self):
        shortcuts = {
            "Ctrl+T": lambda: self.add_new_tab(HOME_PAGE, switch=True),
            "Ctrl+W": lambda: self.close_tab(self.tabs.currentIndex()),
            "Ctrl+L": lambda: (self.toolbar.url_bar.setFocus(),
                                self.toolbar.url_bar.selectAll()),
            "Ctrl+R": lambda: self._current_view().reload(),
            "F5": lambda: self._current_view().reload(),
            "Ctrl+Shift+R": lambda: self._current_view().triggerPageAction(
                QWebEnginePage.WebAction.ReloadAndBypassCache),
            "Alt+Left": lambda: self._current_view().back(),
            "Alt+Right": lambda: self._current_view().forward(),
            "Ctrl+F": self._show_find_bar,
            "Escape": self._on_escape,
            "Ctrl++": self._zoom_in,
            "Ctrl+=": self._zoom_in,
            "Ctrl+-": self._zoom_out,
            "Ctrl+0": self._zoom_reset,
            "F11": self._toggle_fullscreen,
            "Ctrl+Q": self.close,
            "Ctrl+H": self._show_history,
            "Ctrl+D": self._toggle_bookmark,
            "Ctrl+J": self._toggle_downloads,
            "Ctrl+P": self._print_page,
            "Ctrl+Shift+T": lambda: self.add_new_tab(HOME_PAGE, switch=True),
        }
        for key, callback in shortcuts.items():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)

        # Tab switching: Ctrl+1 through Ctrl+9
        for i in range(1, 10):
            idx = i - 1
            sc = QShortcut(QKeySequence(f"Ctrl+{i}"), self)
            sc.activated.connect(lambda x=idx: self._switch_to_tab(x))

    def _on_escape(self):
        if self._is_fullscreen:
            self._exit_fullscreen()
        elif self.bookmarks_dropdown.isVisible():
            self.bookmarks_dropdown.hide()
        elif self.zoom_popup.isVisible():
            self.zoom_popup.hide()
        elif self.ssl_popup.isVisible():
            self.ssl_popup.hide()
        elif self.permission_popup.isVisible():
            self.permission_popup.hide()
        elif self.downloads_panel.isVisible():
            self.downloads_panel.hide()
        elif self.find_bar.isVisible():
            self._hide_find_bar()

    def _switch_to_tab(self, index):
        if index == 8:
            index = self.tabs.count() - 1
        if 0 <= index < self.tabs.count():
            self.tabs.setCurrentIndex(index)

    # ------------------------------------------------------------------
    # Window resizing (dragging moved to TitleBar)
    # ------------------------------------------------------------------
    def _toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def _edge_at(self, pos):
        rect = self.rect()
        m = self._resize_margin
        edges = []
        if pos.x() < m:
            edges.append("left")
        elif pos.x() > rect.width() - m:
            edges.append("right")
        if pos.y() < m:
            edges.append("top")
        elif pos.y() > rect.height() - m:
            edges.append("bottom")
        return tuple(edges) if edges else None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            edge = self._edge_at(event.pos())
            if edge:
                self._resizing = True
                self._resize_edge = edge
                self._resize_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self._resizing and self._resize_pos:
            delta = event.globalPosition().toPoint() - self._resize_pos
            geo = self.geometry()
            if "right" in self._resize_edge:
                geo.setRight(geo.right() + delta.x())
            if "bottom" in self._resize_edge:
                geo.setBottom(geo.bottom() + delta.y())
            if "left" in self._resize_edge:
                geo.setLeft(geo.left() + delta.x())
            if "top" in self._resize_edge:
                geo.setTop(geo.top() + delta.y())
            if geo.width() >= self.minimumWidth() and geo.height() >= self.minimumHeight():
                self.setGeometry(geo)
            self._resize_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self._resizing = False
        self._resize_edge = None
        self._resize_pos = None

    # ------------------------------------------------------------------
    # Permissions
    # ------------------------------------------------------------------
    def _handle_permission(self, permission):
        """Prompt user for permissions (Qt 6.8+ QWebEnginePermission API)."""
        origin = permission.origin().toString()
        p_type = permission.permissionType().name
        
        self._current_permission_request = {"type": "new", "perm": permission}
        self._show_permission_popup(origin, p_type)

    def _handle_feature_permission(self, page, origin, feature):
        """Prompt user for feature permissions (Qt <6.8 featurePermissionRequested)."""
        self._current_permission_request = {"type": "old", "page": page, "origin": origin, "feature": feature}
        self._show_permission_popup(origin.toString(), feature.name)
        
    def _show_permission_popup(self, origin: str, feature_name: str):
        # Position centered under the URL bar
        bar_rect = self.toolbar.url_bar.rect()
        global_pos = self.toolbar.url_bar.mapToGlobal(bar_rect.topLeft())
        global_pos.setX(global_pos.x() + bar_rect.width() // 2 - 160) # center the 320px popup
        global_pos.setY(global_pos.y() + bar_rect.height() + 4)
        
        self.permission_popup.ask(global_pos, origin, feature_name)
        
    def _on_permission_answered(self, allowed: bool):
        req = self._current_permission_request
        if not req:
            return
            
        if req["type"] == "new":
            if allowed:
                req["perm"].grant()
            else:
                req["perm"].deny()
        elif req["type"] == "old":
            policy = QWebEnginePage.PermissionPolicy.PermissionGrantedByUser if allowed else QWebEnginePage.PermissionPolicy.PermissionDeniedByUser
            req["page"].setFeaturePermission(req["origin"], req["feature"], policy)
            
        self._current_permission_request = None

    # ------------------------------------------------------------------
    # Print
    # ------------------------------------------------------------------
    def _print_page(self):
        """Trigger the browser's built-in print dialog via JavaScript."""
        self._current_view().page().runJavaScript('window.print();')
