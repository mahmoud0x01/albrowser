"""Downloads manager panel — tracks active and completed downloads."""

import os
from datetime import datetime

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QScrollArea, QFrame,
)

from browser.config import (
    BG_DARK, BG_TITLEBAR, BG_TOOLBAR, BG_INPUT,
    ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR, DOWNLOADS_DIR,
)


def _human_size(nbytes):
    """Convert bytes to a human-readable string."""
    for unit in ('B', 'KB', 'MB', 'GB'):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} TB"


class DownloadItemWidget(QFrame):
    """Single download entry with progress bar, name, and actions."""

    def __init__(self, download, parent=None):
        super().__init__(parent)
        self._download = download
        self.setObjectName("DownloadItem")
        self.setStyleSheet(f"""
            #DownloadItem {{
                background: {BG_INPUT};
                border-radius: 8px;
                border: 1px solid {BORDER_COLOR};
            }}
            #DlName {{
                color: {TEXT_PRIMARY};
                font-size: 13px;
                font-weight: 600;
            }}
            #DlInfo {{
                color: {TEXT_SECONDARY};
                font-size: 11px;
            }}
            #DlProgress {{
                background: {BG_DARK};
                border: none;
                border-radius: 2px;
                max-height: 4px;
            }}
            #DlProgress::chunk {{
                background: {ACCENT};
                border-radius: 2px;
            }}
            #DlBtn {{
                background: transparent;
                color: {TEXT_SECONDARY};
                border: none;
                border-radius: 4px;
                font-size: 12px;
                padding: 2px 8px;
            }}
            #DlBtn:hover {{
                background: {BG_TOOLBAR};
                color: {ACCENT};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        # Top row: filename + actions
        top = QHBoxLayout()
        top.setSpacing(8)

        self.name_label = QLabel(download.downloadFileName())
        self.name_label.setObjectName("DlName")
        self.name_label.setWordWrap(True)
        top.addWidget(self.name_label, 1)

        self.btn_open = QPushButton("Open")
        self.btn_open.setObjectName("DlBtn")
        self.btn_open.clicked.connect(self._open_file)
        self.btn_open.hide()
        top.addWidget(self.btn_open)

        self.btn_folder = QPushButton("📁")
        self.btn_folder.setObjectName("DlBtn")
        self.btn_folder.setToolTip("Show in folder")
        self.btn_folder.clicked.connect(self._open_folder)
        top.addWidget(self.btn_folder)

        self.btn_cancel = QPushButton("✕")
        self.btn_cancel.setObjectName("DlBtn")
        self.btn_cancel.setToolTip("Cancel")
        self.btn_cancel.clicked.connect(self._cancel)
        top.addWidget(self.btn_cancel)

        layout.addLayout(top)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setObjectName("DlProgress")
        self.progress.setFixedHeight(4)
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        # Info row: size + status
        self.info_label = QLabel("Starting…")
        self.info_label.setObjectName("DlInfo")
        layout.addWidget(self.info_label)

        # Connect download signals
        download.receivedBytesChanged.connect(self._on_progress)
        download.isFinishedChanged.connect(self._on_finished)

    def _on_progress(self):
        dl = self._download
        received = dl.receivedBytes()
        total = dl.totalBytes()
        if total > 0:
            pct = int(received * 100 / total)
            self.progress.setValue(pct)
            self.info_label.setText(
                f"{_human_size(received)} / {_human_size(total)}  —  {pct}%"
            )
        else:
            self.info_label.setText(f"{_human_size(received)} downloaded")

    def _on_finished(self):
        dl = self._download
        if dl.isFinished():
            total = dl.totalBytes()
            size_str = _human_size(total) if total > 0 else _human_size(dl.receivedBytes())
            self.progress.setValue(100)
            self.info_label.setText(f"Done — {size_str}")
            self.btn_cancel.hide()
            self.btn_open.show()

    def _open_file(self):
        dl = self._download
        path = os.path.join(dl.downloadDirectory(), dl.downloadFileName())
        if os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _open_folder(self):
        dl = self._download
        folder = dl.downloadDirectory()
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _cancel(self):
        if not self._download.isFinished():
            self._download.cancel()
            self.info_label.setText("Cancelled")
            self.progress.hide()
            self.btn_cancel.hide()


class DownloadsPanel(QWidget):
    """Side panel that lists all downloads with live progress."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DownloadsPanel")
        self.setFixedWidth(360)
        self.hide()

        self.setStyleSheet(f"""
            #DownloadsPanel {{
                background: {BG_TITLEBAR};
                border-left: 1px solid {BORDER_COLOR};
            }}
            #DlHeader {{
                background: {BG_TOOLBAR};
                border-bottom: 1px solid {BORDER_COLOR};
            }}
            #DlHeaderTitle {{
                color: {TEXT_PRIMARY};
                font-size: 14px;
                font-weight: 600;
            }}
            #DlHeaderClose {{
                background: transparent;
                color: {TEXT_SECONDARY};
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }}
            #DlHeaderClose:hover {{
                color: {ACCENT};
                background: {BG_INPUT};
            }}
            #DlEmpty {{
                color: {TEXT_SECONDARY};
                font-size: 13px;
            }}
            #DlOpenFolder {{
                background: {BG_INPUT};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: 6px;
                font-size: 12px;
                padding: 6px 16px;
            }}
            #DlOpenFolder:hover {{
                background: {ACCENT};
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        header = QWidget()
        header.setObjectName("DlHeader")
        header.setFixedHeight(40)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 0, 12, 0)

        title = QLabel("Downloads")
        title.setObjectName("DlHeaderTitle")
        h_layout.addWidget(title)
        h_layout.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setObjectName("DlHeaderClose")
        btn_close.setFixedSize(28, 28)
        btn_close.clicked.connect(self.hide)
        h_layout.addWidget(btn_close)
        root.addWidget(header)

        # Scroll area for download items
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"QScrollArea {{ background: {BG_TITLEBAR}; border: none; }}")

        self._container = QWidget()
        self._items_layout = QVBoxLayout(self._container)
        self._items_layout.setContentsMargins(10, 10, 10, 10)
        self._items_layout.setSpacing(8)
        self._items_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Empty state
        self._empty_label = QLabel("No downloads yet")
        self._empty_label.setObjectName("DlEmpty")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._items_layout.addWidget(self._empty_label)

        scroll.setWidget(self._container)
        root.addWidget(scroll, 1)

        # Footer: Open downloads folder
        footer = QWidget()
        footer.setFixedHeight(48)
        footer.setStyleSheet(f"background: {BG_TOOLBAR}; border-top: 1px solid {BORDER_COLOR};")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(12, 0, 12, 0)
        f_layout.addStretch()
        btn_folder = QPushButton("Open Downloads Folder")
        btn_folder.setObjectName("DlOpenFolder")
        btn_folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(DOWNLOADS_DIR)))
        f_layout.addWidget(btn_folder)
        f_layout.addStretch()
        root.addWidget(footer)

        self._download_widgets = []

    def add_download(self, download):
        """Track a new download and show the panel."""
        self._empty_label.hide()
        widget = DownloadItemWidget(download, self._container)
        self._items_layout.insertWidget(0, widget)
        self._download_widgets.append(widget)
        self.show()

    def toggle(self):
        """Toggle panel visibility."""
        if self.isVisible():
            self.hide()
        else:
            self.show()
