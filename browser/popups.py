"""Custom in-browser popups for SSL info and Permissions."""

from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR
)


class BasePopup(QFrame):
    """Base class for modern overlay popups."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        self.setStyleSheet(f"""
            BasePopup {{
                background: {BG_TOOLBAR};
                border: 1px solid {BORDER_COLOR};
                border-radius: 8px;
            }}
            QLabel {{
                color: {TEXT_PRIMARY};
                font-size: 13px;
            }}
            QLabel#Title {{
                font-weight: bold;
                font-size: 14px;
                margin-bottom: 4px;
            }}
            QLabel#SubText {{
                color: {TEXT_SECONDARY};
                font-size: 12px;
            }}
            QPushButton {{
                background: {BG_INPUT};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR};
                border-radius: 6px;
                padding: 6px 16px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: {ACCENT};
                border-color: {ACCENT};
            }}
            QPushButton#PrimaryBtn {{
                background: {ACCENT};
                border-color: {ACCENT};
            }}
            QPushButton#PrimaryBtn:hover {{
                background: #FF7B33;
                border-color: #FF7B33;
            }}
        """)


class SSLPopup(BasePopup):
    """Popup showing site security information."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(320)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.title = QLabel("Site Information")
        self.title.setObjectName("Title")
        layout.addWidget(self.title)

        self.desc = QLabel("")
        self.desc.setWordWrap(True)
        self.desc.setObjectName("SubText")
        layout.addWidget(self.desc)
        
        layout.addSpacing(8)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_close = QPushButton("Got it")
        self.btn_close.clicked.connect(self.hide)
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

    def show_info(self, global_pos: QPoint, is_secure: bool, host: str):
        if is_secure:
            self.title.setText(f"🔒 Connection is secure")
            self.title.setStyleSheet(f"color: #28C840;")
            self.desc.setText(f"Site: {host}\n\nYour information (for example, passwords or credit card numbers) is private when it is sent to this site.")
        else:
            self.title.setText(f"🔓 Connection is NOT secure")
            self.title.setStyleSheet(f"color: #FF5F57;")
            self.desc.setText(f"Site: {host}\n\nYou should not enter any sensitive information on this site (for example, passwords or credit cards), because it could be stolen by attackers.")
        
        self.adjustSize()
        self.move(global_pos)
        self.show()


class PermissionPopup(BasePopup):
    """Popup asking for user permission (Camera, Mic, etc)."""
    
    permission_answered = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(320)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.title = QLabel("Permission Request")
        self.title.setObjectName("Title")
        layout.addWidget(self.title)

        self.desc = QLabel("")
        self.desc.setWordWrap(True)
        self.desc.setObjectName("SubText")
        layout.addWidget(self.desc)
        
        layout.addSpacing(8)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_deny = QPushButton("Block")
        self.btn_deny.clicked.connect(lambda: self._answer(False))
        btn_layout.addWidget(self.btn_deny)
        
        self.btn_allow = QPushButton("Allow")
        self.btn_allow.setObjectName("PrimaryBtn")
        self.btn_allow.clicked.connect(lambda: self._answer(True))
        btn_layout.addWidget(self.btn_allow)
        
        layout.addLayout(btn_layout)

    def _answer(self, allowed: bool):
        self.hide()
        self.permission_answered.emit(allowed)

    def ask(self, global_pos: QPoint, origin: str, feature_name: str):
        feature_display = feature_name.replace("Media", "").replace("Capture", "")
        if "Audio" in feature_display or "Microphone" in feature_display:
            feature_display = "Microphone"
        elif "Video" in feature_display or "Camera" in feature_display:
            feature_display = "Camera"
        elif "Geolocation" in feature_display:
            feature_display = "Location"
        
        self.desc.setText(f"{origin}\n\nwants to use your {feature_display}.")
        self.adjustSize()
        self.move(global_pos)
        self.show()
