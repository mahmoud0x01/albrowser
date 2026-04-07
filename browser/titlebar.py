"""Custom frameless title bar with traffic-light buttons and tab area."""

from PyQt6.QtCore import Qt, QPoint, QSize
from PyQt6.QtGui import QPixmap, QIcon
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QLabel
from PyQt6.QtSvgWidgets import QSvgWidget

from browser.config import LOGO_ICON


class DragZone(QWidget):
    """Transparent spacer that catches mouse events for window dragging."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(12)
        self.setCursor(Qt.CursorShape.SizeAllCursor)


class TitleBar(QWidget):
    """Frameless title bar containing window controls, tab bar area, and new-tab button.

    Dragging is handled here: clicking empty space in the title bar
    (including the drag zones between buttons and tabs) moves the window.
    """

    def __init__(self, on_close, on_minimize, on_maximize, on_new_tab, parent=None):
        super().__init__(parent)
        self.setFixedHeight(40)
        self.setObjectName("TitleBar")
        self._drag_pos = None
        self._on_maximize = on_maximize
        self._tab_bar_ref = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(4)

        # Browser logo (visible when many tabs)
        self.logo_widget = QSvgWidget(LOGO_ICON)
        self.logo_widget.setFixedSize(24, 24)
        self.logo_widget.setToolTip("ALBrowser")
        self.logo_widget.setStyleSheet("background: transparent;")
        layout.addWidget(self.logo_widget)

        layout.addSpacing(4)

        # Window control buttons (traffic lights)
        for color, slot, tooltip in [
            ("#FF5F57", on_close, "Close"),
            ("#FEBC2E", on_minimize, "Minimize"),
            ("#28C840", on_maximize, "Maximize"),
        ]:
            btn = QPushButton()
            btn.setFixedSize(14, 14)
            btn.setObjectName("WinCtrl")
            btn.setToolTip(tooltip)
            btn.setStyleSheet(
                f"QPushButton#WinCtrl {{ background: {color}; border-radius: 7px; border: none; }}"
                f"QPushButton#WinCtrl:hover {{ opacity: 0.8; }}"
            )
            btn.clicked.connect(slot)
            layout.addWidget(btn)

        # Draggable spacer between traffic lights and tab area
        layout.addWidget(DragZone())

        # Tab-bar area (the actual QTabBar will be reparented here)
        self.tab_bar_area = QWidget()
        self.tab_area_layout = QHBoxLayout(self.tab_bar_area)
        self.tab_area_layout.setContentsMargins(0, 4, 0, 4)
        self.tab_area_layout.setSpacing(4)
        layout.addWidget(self.tab_bar_area, 1)

        # Draggable spacer between tabs and new-tab button
        layout.addWidget(DragZone())

        # New-tab button
        self.new_tab_btn = QPushButton("+")
        self.new_tab_btn.setObjectName("NewTabBtn")
        self.new_tab_btn.setFixedSize(28, 28)
        self.new_tab_btn.clicked.connect(on_new_tab)
        layout.addWidget(self.new_tab_btn)

    def embed_tab_bar(self, tab_bar):
        """Move an existing QTabBar into the title bar area."""
        tab_bar.setParent(self.tab_bar_area)
        self.tab_area_layout.insertWidget(0, tab_bar, 1)
        self._tab_bar_ref = tab_bar

    # ------------------------------------------------------------------
    # Dragging: any click on the title bar background moves the window
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None:
            win = self.window()
            if win.isMaximized():
                win.showNormal()
            delta = event.globalPosition().toPoint() - self._drag_pos
            win.move(win.x() + delta.x(), win.y() + delta.y())
            self._drag_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event):
        if self._on_maximize:
            self._on_maximize()
