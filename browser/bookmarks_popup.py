"""Chrome-style bookmarks dropdown popup from the toolbar button."""

from PyQt6.QtCore import Qt, pyqtSignal, QSize, QPoint
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QLineEdit, QScrollArea,
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, BG_DARK, BG_TITLEBAR,
    ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR, ASSETS_DIR,
)
import os


class BookmarkItem(QFrame):
    """A single bookmark entry in the dropdown."""
    clicked = pyqtSignal(str)
    delete_clicked = pyqtSignal(str)

    def __init__(self, title: str, url: str, parent=None):
        super().__init__(parent)
        self.url = url
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(36)
        self.setStyleSheet(f"""
            BookmarkItem {{
                background: transparent;
                border: none;
                border-radius: 6px;
                padding: 0;
            }}
            BookmarkItem:hover {{
                background: {BG_INPUT};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 6, 4)
        layout.setSpacing(8)

        # Favicon placeholder
        icon_lbl = QLabel("🌐")
        icon_lbl.setFixedSize(16, 16)
        icon_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_lbl)

        # Title
        title_lbl = QLabel(title[:40] + ("…" if len(title) > 40 else ""))
        title_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 12px; background: transparent;")
        layout.addWidget(title_lbl, 1)

        # Delete button
        del_btn = QPushButton("✕")
        del_btn.setFixedSize(18, 18)
        del_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none; color: {TEXT_SECONDARY};
                font-size: 10px; border-radius: 3px;
            }}
            QPushButton:hover {{ background: rgba(255,95,87,0.2); color: #FF5F57; }}
        """)
        del_btn.clicked.connect(lambda: self.delete_clicked.emit(self.url))
        layout.addWidget(del_btn)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.url)
        super().mousePressEvent(event)


class BookmarksDropdown(QFrame):
    """Chrome-like bookmarks dropdown popup."""
    navigate_to = pyqtSignal(str)
    delete_bookmark = pyqtSignal(str)
    open_manager = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.setFixedWidth(300)
        self.setMaximumHeight(420)
        self.setStyleSheet(f"""
            BookmarksDropdown {{
                background: {BG_TOOLBAR};
                border: 1px solid {BORDER_COLOR};
                border-radius: 10px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(4)

        # Header
        header = QHBoxLayout()
        title = QLabel("Bookmarks")
        title.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: 600; padding: 4px 6px;")
        header.addWidget(title)
        header.addStretch()

        manage_btn = QPushButton("Manage")
        manage_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {ACCENT}; border: none;
                font-size: 11px; padding: 4px 8px; border-radius: 4px;
            }}
            QPushButton:hover {{ background: {BG_INPUT}; }}
        """)
        manage_btn.clicked.connect(lambda: (self.hide(), self.open_manager.emit()))
        header.addWidget(manage_btn)

        root.addLayout(header)

        # Search
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search bookmarks…")
        self._search.setFixedHeight(28)
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background: {BG_INPUT}; color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR}; border-radius: 6px;
                padding: 4px 8px; font-size: 11px;
            }}
            QLineEdit:focus {{ border-color: {ACCENT}; }}
        """)
        self._search.textChanged.connect(self._filter)
        root.addWidget(self._search)

        # Scroll area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet(f"""
            QScrollArea {{ background: transparent; border: none; }}
            QWidget#BMInner {{ background: transparent; }}
        """)
        self._inner = QWidget()
        self._inner.setObjectName("BMInner")
        self._inner_layout = QVBoxLayout(self._inner)
        self._inner_layout.setContentsMargins(0, 4, 0, 0)
        self._inner_layout.setSpacing(2)
        self._inner_layout.addStretch()
        self._scroll.setWidget(self._inner)
        root.addWidget(self._scroll, 1)

        self._bookmarks = []

    def show_at(self, pos: QPoint, bookmarks: list):
        self._bookmarks = list(bookmarks)
        self._search.clear()
        self._populate(bookmarks)
        self.adjustSize()
        self.move(pos)
        self.show()

    def _clear(self):
        while self._inner_layout.count():
            item = self._inner_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _populate(self, data: list):
        self._clear()
        if not data:
            empty = QLabel("No bookmarks")
            empty.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; padding: 20px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._inner_layout.addWidget(empty)
        else:
            for entry in data:
                item = BookmarkItem(
                    entry.get("title", ""),
                    entry.get("url", ""),
                )
                item.clicked.connect(lambda u: (self.hide(), self.navigate_to.emit(u)))
                item.delete_clicked.connect(lambda u: self._on_delete(u))
                self._inner_layout.addWidget(item)
        self._inner_layout.addStretch()

    def _filter(self, text: str):
        q = text.lower().strip()
        if not q:
            self._populate(self._bookmarks)
            return
        filtered = [
            b for b in self._bookmarks
            if q in b.get("title", "").lower() or q in b.get("url", "").lower()
        ]
        self._populate(filtered)

    def _on_delete(self, url: str):
        self._bookmarks = [b for b in self._bookmarks if b.get("url") != url]
        self.delete_bookmark.emit(url)
        self._populate(self._bookmarks)
