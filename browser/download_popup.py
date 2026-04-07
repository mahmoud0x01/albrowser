"""Custom in-browser popup to ask for download location."""

from PyQt6.QtCore import Qt, pyqtSignal, QEventLoop
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, ACCENT, ACCENT_HOVER, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR
)
from browser.popups import BasePopup


class DownloadLocationPopup(BasePopup):
    """Modern popup to ask the user where to save a file."""

    # Emits (directory_path, filename) or (None, None) if cancelled
    download_confirmed = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Title
        title_lbl = QLabel("Save File As")
        title_lbl.setObjectName("Title")
        layout.addWidget(title_lbl)

        # Filename input
        self.filename_input = QLineEdit()
        self.filename_input.setStyleSheet(f"""
            QLineEdit {{
                background: {BG_INPUT};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR};
                border-radius: 4px;
                padding: 6px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {ACCENT};
            }}
        """)
        layout.addWidget(self.filename_input)

        # Directory input + browse button
        dir_layout = QHBoxLayout()
        dir_layout.setContentsMargins(0, 0, 0, 0)
        dir_layout.setSpacing(8)

        self.dir_input = QLineEdit()
        self.dir_input.setReadOnly(True)
        self.dir_input.setStyleSheet(f"""
            QLineEdit {{
                background: {BG_INPUT};
                color: {TEXT_SECONDARY};
                border: 1px solid {BORDER_COLOR};
                border-radius: 4px;
                padding: 6px;
                font-size: 12px;
            }}
        """)
        dir_layout.addWidget(self.dir_input, 1)

        browse_btn = QPushButton("Browse…")
        browse_btn.setFixedHeight(30)
        browse_btn.clicked.connect(self._browse)
        dir_layout.addWidget(browse_btn)

        layout.addLayout(dir_layout)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 8, 0, 0)
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self._cancel)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._accept)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _browse(self):
        from PyQt6.QtWidgets import QFileDialog
        # Native OS dialog for folder selection
        directory = QFileDialog.getExistingDirectory(
            self, "Select Download Directory", self.dir_input.text()
        )
        if directory:
            self.dir_input.setText(directory)

    def _cancel(self):
        self.hide()
        self.download_confirmed.emit("", "")

    def _accept(self):
        self.hide()
        filename = self.filename_input.text().strip()
        directory = self.dir_input.text().strip()
        self.download_confirmed.emit(directory, filename)

    def prompt(self, parent_widget, default_dir, default_filename):
        self.dir_input.setText(default_dir)
        self.filename_input.setText(default_filename)
        
        # Center in parent widget
        if parent_widget:
            center = parent_widget.geometry().center()
            pos = parent_widget.mapToGlobal(center)
            pos.setX(pos.x() - self.width() // 2)
            pos.setY(pos.y() - self.height() // 2)
            self.move(pos)
            
        self.show()
        self.filename_input.setFocus()
        self.filename_input.selectAll()
        
        # Setup event loop to block locally until user chooses
        self._loop = QEventLoop(self)
        self._result_dir = ""
        self._result_file = ""
        
        def on_confirm(d, f):
            self._result_dir = d
            self._result_file = f
            self._loop.quit()
            
        try:
            self.download_confirmed.disconnect()
        except Exception:
            pass
            
        self.download_confirmed.connect(on_confirm)
        self._loop.exec()
        
        return self._result_dir, self._result_file
