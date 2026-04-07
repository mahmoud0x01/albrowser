"""Chrome-style zoom indicator popup that appears near the toolbar."""

from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QLabel, QFrame,
)

from browser.config import (
    BG_TOOLBAR, BG_INPUT, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR,
)


class ZoomPopup(QFrame):
    """Floating zoom indicator with -, percentage, +, and Reset button."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ZoomPopup")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Popup)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedHeight(40)

        self.setStyleSheet(f"""
            #ZoomPopup {{
                background: {BG_TOOLBAR};
                border: 1px solid {BORDER_COLOR};
                border-radius: 8px;
            }}
            #ZoomBtn {{
                background: transparent;
                color: {TEXT_SECONDARY};
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: 600;
            }}
            #ZoomBtn:hover {{
                background: {BG_INPUT};
                color: {ACCENT};
            }}
            #ZoomLabel {{
                color: {TEXT_PRIMARY};
                font-size: 13px;
                font-weight: 600;
                min-width: 50px;
            }}
            #ZoomReset {{
                background: {BG_INPUT};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 600;
                padding: 4px 12px;
            }}
            #ZoomReset:hover {{
                background: {ACCENT};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)

        # Minus button
        self.btn_minus = QPushButton("−")
        self.btn_minus.setObjectName("ZoomBtn")
        self.btn_minus.setFixedSize(28, 28)
        self.btn_minus.setToolTip("Zoom out (Ctrl+-)")
        layout.addWidget(self.btn_minus)

        # Percentage label
        self.zoom_label = QLabel("100%")
        self.zoom_label.setObjectName("ZoomLabel")
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.zoom_label)

        # Plus button
        self.btn_plus = QPushButton("+")
        self.btn_plus.setObjectName("ZoomBtn")
        self.btn_plus.setFixedSize(28, 28)
        self.btn_plus.setToolTip("Zoom in (Ctrl++)")
        layout.addWidget(self.btn_plus)

        layout.addSpacing(4)

        # Reset button
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setObjectName("ZoomReset")
        self.btn_reset.setToolTip("Reset to 100%")
        layout.addWidget(self.btn_reset)

        # Auto-hide timer
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.setInterval(4000)
        self._hide_timer.timeout.connect(self.hide)

        self.adjustSize()

    def show_at(self, global_pos: QPoint, zoom_factor: float):
        """Show the popup at a given global position with current zoom."""
        self.update_zoom(zoom_factor)
        self.move(global_pos)
        self.show()
        self._hide_timer.start()

    def update_zoom(self, zoom_factor: float):
        """Update the displayed zoom percentage."""
        pct = round(zoom_factor * 100)
        self.zoom_label.setText(f"{pct}%")
        # Disable reset if already at 100%
        self.btn_reset.setEnabled(abs(zoom_factor - 1.0) > 0.01)

    def enterEvent(self, event):
        """Pause auto-hide when mouse enters."""
        self._hide_timer.stop()

    def leaveEvent(self, event):
        """Restart auto-hide when mouse leaves."""
        self._hide_timer.start()
