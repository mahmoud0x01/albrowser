"""Custom dialog for editing tab groups (rename and change color)."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QLineEdit
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, ACCENT, TEXT_PRIMARY, BORDER_COLOR
)

# Duplicating GROUP_COLORS to avoid circular import with tabs.py
GROUP_COLORS = [
    ("Grey", "#9AA0A6"),
    ("Blue", "#8AB4F8"),
    ("Red", "#F28B82"),
    ("Yellow", "#FDD663"),
    ("Green", "#81C995"),
    ("Pink", "#FF8BCB"),
    ("Purple", "#D7AEFB"),
    ("Cyan", "#78D9EC"),
    ("Orange", "#FCAD70"),
]

class GroupEditPopup(QFrame):
    """A sleek frameless popup to rename a tab group and pick its color."""
    
    group_updated = pyqtSignal(int, str, str)  # group_id, new_name, new_color

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.setFixedWidth(240)
        self.setStyleSheet(f"""
            GroupEditPopup {{
                background: {BG_TOOLBAR};
                border: 1px solid {BORDER_COLOR};
                border-radius: 8px;
            }}
        """)

        self._current_group_id = None
        self._current_color = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Name Input
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Name this group")
        self.name_input.setStyleSheet(f"""
            QLineEdit {{
                background: {BG_INPUT};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR};
                border-radius: 4px;
                padding: 6px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        self.name_input.returnPressed.connect(self._accept)
        layout.addWidget(self.name_input)

        # Color picker grid
        grid = QWidget()
        gl = QHBoxLayout(grid)
        gl.setContentsMargins(0, 0, 0, 0)
        gl.setSpacing(6)
        
        self.color_btns = []
        for name, color in GROUP_COLORS:
            btn = QPushButton()
            btn.setFixedSize(16, 16)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("color_val", color)
            btn.clicked.connect(lambda checked, c=color: self._select_color(c))
            gl.addWidget(btn)
            self.color_btns.append(btn)
            
        gl.addStretch()
        layout.addWidget(grid)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.addStretch()

        apply_btn = QPushButton("Apply")
        apply_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        apply_btn.setStyleSheet(f"""
            QPushButton {{
                background: {ACCENT};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: 6px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background: {ACCENT};
            }}
        """)
        apply_btn.clicked.connect(self._accept)
        actions.addWidget(apply_btn)

        layout.addLayout(actions)

    def _select_color(self, color_hex):
        self._current_color = color_hex
        for btn in self.color_btns:
            c = btn.property("color_val")
            if c == color_hex:
                btn.setStyleSheet(f"background: {c}; border: 2px solid #fff; border-radius: 8px;")
            else:
                btn.setStyleSheet(f"background: {c}; border: none; border-radius: 8px;")

    def _accept(self):
        new_name = self.name_input.text().strip()
        if new_name and self._current_group_id is not None:
            self.group_updated.emit(self._current_group_id, new_name, self._current_color)
        self.hide()

    def show_edit(self, group_id: int, current_name: str, current_color: str, pos):
        self._current_group_id = group_id
        self.name_input.setText(current_name)
        self._select_color(current_color)
        
        self.move(pos)
        self.show()
        self.name_input.setFocus()
        self.name_input.selectAll()
