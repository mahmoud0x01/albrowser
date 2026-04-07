"""Side panel for history and bookmarks — modern card layout."""

from datetime import datetime, date, timedelta

from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QLineEdit, QScrollArea,
)

from browser.config import (
    BG_TITLEBAR, BG_TOOLBAR, BG_INPUT, BG_DARK,
    ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR, ASSETS_DIR,
)
import os


class _HistoryCard(QFrame):
    """A single history entry card."""
    clicked = pyqtSignal(str)
    delete_clicked = pyqtSignal(str, str)  # url, time

    def __init__(self, title: str, url: str, ts: str, parent=None):
        super().__init__(parent)
        self.url = url
        self.ts = ts
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            _HistoryCard {{
                background: {BG_INPUT};
                border: 1px solid transparent;
                border-radius: 8px;
                padding: 0;
            }}
            _HistoryCard:hover {{
                border: 1px solid {BORDER_COLOR};
                background: {BG_TOOLBAR};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 6, 6)
        layout.setSpacing(8)

        # Favicon placeholder
        icon_label = QLabel("🌐")
        icon_label.setFixedSize(20, 20)
        icon_label.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 14px;")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        # Text
        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_lbl = QLabel(title[:50] + ("…" if len(title) > 50 else ""))
        title_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 12px; font-weight: 500; background: transparent; border: none;")
        title_lbl.setMinimumWidth(10)
        text_col.addWidget(title_lbl)

        domain = url.split("//")[-1].split("/")[0] if "//" in url else url[:40]
        url_lbl = QLabel(domain[:40])
        url_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 10px; background: transparent; border: none;")
        url_lbl.setMinimumWidth(10)
        text_col.addWidget(url_lbl)

        layout.addLayout(text_col, 1)

        # Time
        try:
            dt = datetime.fromisoformat(ts)
            time_str = dt.strftime("%H:%M")
        except Exception:
            time_str = ""
        if time_str:
            time_lbl = QLabel(time_str)
            time_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent; border: none;")
            layout.addWidget(time_lbl)

        # Delete button
        del_btn = QPushButton()
        del_btn.setFixedSize(22, 22)
        del_icon = os.path.join(ASSETS_DIR, "delete.svg")
        if os.path.exists(del_icon):
            del_btn.setIcon(QIcon(del_icon))
            del_btn.setIconSize(QSize(12, 12))
        else:
            del_btn.setText("✕")
        del_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; border-radius: 4px;
            }}
            QPushButton:hover {{
                background: rgba(255,95,87,0.2);
            }}
        """)
        del_btn.clicked.connect(lambda: self.delete_clicked.emit(self.url, self.ts))
        layout.addWidget(del_btn)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.url)
        super().mousePressEvent(event)


class SidePanel(QFrame):
    """Modern slide-in panel for history and bookmarks."""

    navigate_to = pyqtSignal(str)
    delete_history_entry = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(420)
        self.setObjectName("SidePanel")

        self._current_mode = "history"
        self._raw_data = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──
        header = QWidget()
        header.setFixedHeight(48)
        header.setObjectName("SidePanelHeader")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 0, 8, 0)

        self.title_label = QLabel("History")
        self.title_label.setObjectName("SidePanelTitle")
        hl.addWidget(self.title_label)
        hl.addStretch()

        self._clear_btn = QPushButton("Clear all")
        self._clear_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {ACCENT}; border: none;
                font-size: 12px; padding: 4px 8px; border-radius: 4px;
            }}
            QPushButton:hover {{ background: {BG_INPUT}; }}
        """)
        self._clear_btn.clicked.connect(self._on_clear)
        hl.addWidget(self._clear_btn)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("SidePanelClose")
        close_btn.setFixedSize(28, 28)
        close_btn.clicked.connect(self.hide)
        hl.addWidget(close_btn)

        root.addWidget(header)

        # ── Search bar ──
        search_row = QWidget()
        search_row.setStyleSheet(f"background: {BG_TITLEBAR};")
        sl = QHBoxLayout(search_row)
        sl.setContentsMargins(12, 8, 12, 8)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search history…")
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background: {BG_INPUT}; color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR}; border-radius: 6px;
                padding: 6px 10px; font-size: 12px;
            }}
            QLineEdit:focus {{ border-color: {ACCENT}; }}
        """)
        self._search.textChanged.connect(self._filter)
        sl.addWidget(self._search)

        root.addWidget(search_row)

        # ── Scroll area ──
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setStyleSheet(f"""
            QScrollArea {{ background: {BG_TITLEBAR}; border: none; }}
            QWidget#ScrollInner {{ background: {BG_TITLEBAR}; }}
        """)

        self._inner = QWidget()
        self._inner.setObjectName("ScrollInner")
        self._inner_layout = QVBoxLayout(self._inner)
        self._inner_layout.setContentsMargins(8, 4, 8, 8)
        self._inner_layout.setSpacing(2)
        self._inner_layout.addStretch()

        self._scroll.setWidget(self._inner)
        root.addWidget(self._scroll, 1)

        # Compat: keep a list_widget attr so old double-click code doesn't crash
        self.list_widget = _DummyListWidget()

        self.hide()

    # ── Public API ──
    def show_history(self, history_data: list) -> None:
        self._current_mode = "history"
        self._raw_data = list(history_data)
        self.title_label.setText("History")
        self._search.setPlaceholderText("Search history…")
        self._clear_btn.show()
        self._populate_history(self._raw_data)
        self.show()

    def show_bookmarks(self, bookmarks_data: list) -> None:
        self._current_mode = "bookmarks"
        self._raw_data = list(bookmarks_data)
        self.title_label.setText("Bookmarks")
        self._search.setPlaceholderText("Search bookmarks…")
        self._clear_btn.hide()
        self._populate_bookmarks(self._raw_data)
        self.show()

    # ── Internals ──
    def _clear_layout(self):
        while self._inner_layout.count():
            item = self._inner_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _populate_history(self, data: list):
        self._clear_layout()

        if not data:
            empty = QLabel("No history yet")
            empty.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 13px; padding: 40px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._inner_layout.addWidget(empty)
            self._inner_layout.addStretch()
            return

        today = date.today()
        yesterday = today - timedelta(days=1)

        grouped = {}
        for entry in reversed(data):
            ts = entry.get("time", "")
            try:
                d = datetime.fromisoformat(ts).date()
            except Exception:
                d = today
            if d == today:
                key = "Today"
            elif d == yesterday:
                key = "Yesterday"
            else:
                key = d.strftime("%B %d, %Y")
            grouped.setdefault(key, []).append(entry)

        for group_name, entries in grouped.items():
            header = QLabel(group_name)
            header.setStyleSheet(f"""
                color: {ACCENT}; font-size: 12px; font-weight: 600;
                padding: 8px 4px 4px 4px; background: transparent;
            """)
            self._inner_layout.addWidget(header)

            for entry in entries:
                card = _HistoryCard(
                    entry.get("title", ""),
                    entry.get("url", ""),
                    entry.get("time", ""),
                )
                card.clicked.connect(lambda url: self.navigate_to.emit(url))
                card.delete_clicked.connect(lambda u, t: self.delete_history_entry.emit(u, t))
                self._inner_layout.addWidget(card)

        self._inner_layout.addStretch()

    def _populate_bookmarks(self, data: list):
        self._clear_layout()

        if not data:
            empty = QLabel("No bookmarks yet")
            empty.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 13px; padding: 40px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._inner_layout.addWidget(empty)
            self._inner_layout.addStretch()
            return

        for entry in data:
            card = _HistoryCard(
                entry.get("title", ""),
                entry.get("url", ""),
                "",
            )
            card.clicked.connect(lambda url: self.navigate_to.emit(url))
            self._inner_layout.addWidget(card)

        self._inner_layout.addStretch()

    def _filter(self, text: str):
        text = text.lower().strip()
        if not text:
            if self._current_mode == "history":
                self._populate_history(self._raw_data)
            else:
                self._populate_bookmarks(self._raw_data)
            return

        filtered = [
            e for e in self._raw_data
            if text in e.get("title", "").lower() or text in e.get("url", "").lower()
        ]
        if self._current_mode == "history":
            self._populate_history(filtered)
        else:
            self._populate_bookmarks(filtered)

    def _on_clear(self):
        self._raw_data = []
        self._populate_history([])
        # Emit signal for the main window to clear history
        self.delete_history_entry.emit("__CLEAR_ALL__", "")


class _DummyListWidget:
    """Dummy to avoid AttributeError from old code referencing list_widget."""
    class _DummySignal:
        def connect(self, *a): pass
    itemDoubleClicked = _DummySignal()
