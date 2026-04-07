"""Chrome-like profile/account dropdown popup."""

from PyQt6.QtCore import Qt, pyqtSignal, QPoint
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel,
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, BG_DARK, ACCENT, ACCENT_HOVER,
    TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR, APP_NAME,
)


class _ProfileCard(QFrame):
    """A single profile entry."""
    clicked = pyqtSignal(str)

    def __init__(self, name: str, avatar_letter: str, color: str, profile_id: str, is_active: bool = False, parent=None):
        super().__init__(parent)
        self.profile_id = profile_id
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        border = f"2px solid {ACCENT}" if is_active else "1px solid transparent"
        self.setStyleSheet(f"""
            _ProfileCard {{
                background: {BG_INPUT};
                border: {border};
                border-radius: 8px;
            }}
            _ProfileCard:hover {{
                background: {BG_DARK};
                border: 1px solid {BORDER_COLOR};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        # Avatar circle
        avatar = QLabel(avatar_letter)
        avatar.setFixedSize(32, 32)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(f"""
            background: {color}; color: #fff; font-size: 14px; font-weight: 700;
            border-radius: 16px; border: none;
        """)
        layout.addWidget(avatar)

        # Name + status
        info = QVBoxLayout()
        info.setContentsMargins(0, 0, 0, 0)
        info.setSpacing(1)
        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: 500; border: none; background: transparent;")
        info.addWidget(name_lbl)
        status = QLabel("Active" if is_active else "Switch")
        status.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 10px; border: none; background: transparent;")
        info.addWidget(status)
        layout.addLayout(info, 1)

        if is_active:
            check = QLabel("✓")
            check.setStyleSheet(f"color: {ACCENT}; font-size: 14px; font-weight: bold; border: none; background: transparent;")
            layout.addWidget(check)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.profile_id)
        super().mousePressEvent(event)


class ProfilePopup(QFrame):
    """Chrome-like profile/account dropdown."""
    profile_switched = pyqtSignal(str)
    guest_mode = pyqtSignal()
    manage_profiles = pyqtSignal()

    DEFAULT_PROFILES = [
        {"id": "default", "name": "Default Profile", "letter": "D", "color": "#8AB4F8"},
        {"id": "guest", "name": "Guest", "letter": "G", "color": "#9AA0A6"},
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.setFixedWidth(300)
        self.setStyleSheet(f"""
            ProfilePopup {{
                background: {BG_TOOLBAR};
                border: 1px solid {BORDER_COLOR};
                border-radius: 12px;
            }}
        """)

        self._active_profile = "default"

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        # Header
        header_lbl = QLabel(f"{APP_NAME} Profiles")
        header_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 14px; font-weight: 600; padding: 2px 4px;")
        root.addWidget(header_lbl)

        # Divider
        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {BORDER_COLOR};")
        root.addWidget(div)

        # Profile list container
        self._profiles_container = QVBoxLayout()
        self._profiles_container.setContentsMargins(0, 0, 0, 0)
        self._profiles_container.setSpacing(4)
        root.addLayout(self._profiles_container)

        # Divider
        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet(f"background: {BORDER_COLOR};")
        root.addWidget(div2)

        # Action buttons
        actions = QVBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(2)

        guest_btn = self._action_btn("👤  Browse as Guest")
        guest_btn.clicked.connect(lambda: (self.hide(), self.guest_mode.emit()))
        actions.addWidget(guest_btn)

        add_btn = self._action_btn("➕  Add Profile")
        add_btn.clicked.connect(lambda: (self.hide(), self.manage_profiles.emit()))
        actions.addWidget(add_btn)

        manage_btn = self._action_btn("⚙️  Manage Profiles")
        manage_btn.clicked.connect(lambda: (self.hide(), self.manage_profiles.emit()))
        actions.addWidget(manage_btn)

        root.addLayout(actions)

        # Divider
        div3 = QFrame()
        div3.setFixedHeight(1)
        div3.setStyleSheet(f"background: {BORDER_COLOR};")
        root.addWidget(div3)

        # Sign in prompt
        signin_box = QFrame()
        signin_box.setStyleSheet(f"background: {BG_INPUT}; border-radius: 8px;")
        signin_layout = QVBoxLayout(signin_box)
        signin_layout.setContentsMargins(12, 10, 12, 10)
        signin_layout.setSpacing(6)

        signin_title = QLabel(f"Sign in to {APP_NAME}")
        signin_title.setStyleSheet(f"color: {TEXT_PRIMARY}; font-size: 12px; font-weight: 600; border: none;")
        signin_layout.addWidget(signin_title)

        signin_desc = QLabel("Sync your bookmarks, history, and settings across devices.")
        signin_desc.setWordWrap(True)
        signin_desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; border: none;")
        signin_layout.addWidget(signin_desc)

        signin_btn = QPushButton("Sign In")
        signin_btn.setFixedHeight(32)
        signin_btn.setStyleSheet(f"""
            QPushButton {{
                background: {ACCENT}; color: #fff; border: none;
                border-radius: 6px; font-size: 12px; font-weight: 600;
            }}
            QPushButton:hover {{ background: {ACCENT_HOVER}; }}
        """)
        signin_layout.addWidget(signin_btn)

        root.addWidget(signin_box)

    def _action_btn(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setFixedHeight(32)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {TEXT_PRIMARY}; border: none;
                border-radius: 6px; font-size: 12px; text-align: left;
                padding: 4px 8px;
            }}
            QPushButton:hover {{ background: {BG_INPUT}; }}
        """)
        return btn

    def _rebuild_profiles(self):
        while self._profiles_container.count():
            item = self._profiles_container.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for p in self.DEFAULT_PROFILES:
            card = _ProfileCard(
                name=p["name"],
                avatar_letter=p["letter"],
                color=p["color"],
                profile_id=p["id"],
                is_active=(p["id"] == self._active_profile),
            )
            card.clicked.connect(self._on_profile_clicked)
            self._profiles_container.addWidget(card)

    def _on_profile_clicked(self, profile_id: str):
        self._active_profile = profile_id
        self.profile_switched.emit(profile_id)
        self.hide()

    def show_at(self, pos: QPoint):
        self._rebuild_profiles()
        self.adjustSize()
        self.move(pos)
        self.show()
