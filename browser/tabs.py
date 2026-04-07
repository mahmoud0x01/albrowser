"""Browser tab bar, tab widget, and custom web page with context menu."""

from PyQt6.QtCore import QUrl, Qt, QSize, pyqtSignal, QPoint
from PyQt6.QtGui import QAction, QCursor, QPainter, QColor, QPen, QFont, QFontMetrics
from PyQt6.QtWidgets import (
    QTabBar, QTabWidget, QMenu, QWidget, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
    QStackedWidget
)
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PyQt6.QtWebEngineWidgets import QWebEngineView

from browser.config import (
    CLOSE_ICON, CLOSE_HOVER_ICON, BG_TITLEBAR, BG_TABBAR, BG_INPUT, BG_TOOLBAR,
    TEXT_PRIMARY, TEXT_SECONDARY, ACCENT, BORDER_COLOR,
)
from browser.group_edit_popup import GroupEditPopup


# ── Tab Group Data ──

class TabGroup:
    """Represents a named, colored group of tabs."""
    _id_counter = 0

    def __init__(self, name: str, color: str):
        TabGroup._id_counter += 1
        self.id = TabGroup._id_counter
        self.name = name
        self.color = color
        self.collapsed = False
        self.tab_indices = []  # managed externally


# Group color presets (Chrome-like)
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


class BrowserTabBar(QTabBar):
    """Custom tab bar with Chrome-like tab groups."""

    group_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMovable(True)
        self.setTabsClosable(True)
        self.setExpanding(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setDocumentMode(True)
        self.setDrawBase(False)
        self.setUsesScrollButtons(True)
        self.setIconSize(QSize(16, 16))
        self._min_tab_width = 60
        self._max_tab_width = 240

        # group_id -> TabGroup
        self._groups = {}
        # tab_index -> group_id (rebuilt dynamically)
        self._tab_group_map = {}
        # tab_index -> QColor (dominant favicon color)
        self._tab_colors = {}

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.tabMoved.connect(self._on_tab_moved)

    # ── Group management ──
    def create_group(self, name: str, color: str, tab_indices: list) -> TabGroup:
        g = TabGroup(name, color)
        g.tab_indices = list(tab_indices)
        self._groups[g.id] = g
        for idx in tab_indices:
            self._tab_group_map[idx] = g.id
        self.update()
        self.group_changed.emit()
        return g

    def get_group_for_tab(self, index: int):
        gid = self._tab_group_map.get(index)
        return self._groups.get(gid) if gid else None

    def add_tab_to_group(self, tab_index: int, group_id: int):
        g = self._groups.get(group_id)
        if g and tab_index not in g.tab_indices:
            g.tab_indices.append(tab_index)
            self._tab_group_map[tab_index] = group_id
            if g.collapsed and tab_index != g.tab_indices[0]:
                if hasattr(self, 'setTabVisible'):
                    self.setTabVisible(tab_index, False)
            self.update()

    def remove_tab_from_group(self, tab_index: int):
        gid = self._tab_group_map.pop(tab_index, None)
        if gid and gid in self._groups:
            g = self._groups[gid]
            if tab_index in g.tab_indices:
                g.tab_indices.remove(tab_index)
            if not g.tab_indices:
                del self._groups[gid]
            else:
                # If we removed the first tab, the new first tab must be visible
                if hasattr(self, 'setTabVisible'):
                    self.setTabVisible(g.tab_indices[0], True)
        if hasattr(self, 'setTabVisible'):
            self.setTabVisible(tab_index, True)
        if self.count() > 0:
            self.setTabText(0, self.tabText(0))
        self.updateGeometry()
        self.update()

    def rename_group(self, group_id: int, new_name: str):
        if group_id in self._groups:
            self._groups[group_id].name = new_name
            self._force_layout()

    def recolor_group(self, group_id: int, new_color: str):
        if group_id in self._groups:
            self._groups[group_id].color = new_color
            self._force_layout()

    def toggle_collapse(self, group_id: int):
        if group_id in self._groups:
            g = self._groups[group_id]
            g.collapsed = not g.collapsed
            # Explicitly hide/show tabs (except the first one)
            if g.tab_indices and len(g.tab_indices) > 1:
                is_visible = not g.collapsed
                for idx in g.tab_indices[1:]:
                    if hasattr(self, 'setTabVisible'):
                        self.setTabVisible(idx, is_visible)
            self._force_layout()
            self.group_changed.emit()

    def delete_group(self, group_id: int):
        g = self._groups.pop(group_id, None)
        if g:
            for idx in g.tab_indices:
                self._tab_group_map.pop(idx, None)
        self._force_layout()
        self.group_changed.emit()

    def set_tab_color(self, index: int, color: QColor):
        if color.isValid():
            # Darken the color slightly so it fits the dark theme and text remains readable
            color = color.darker(150)
            # Add some transparency so it acts as a subtle tint
            color.setAlpha(80)
            self._tab_colors[index] = color
            self.update()

    def _on_tab_moved(self, from_index: int, to_index: int):
        if from_index == to_index:
            return

        color = self._tab_colors.pop(from_index, None)
        remapped_colors = {}
        for idx, value in self._tab_colors.items():
            if from_index < to_index:
                if from_index < idx <= to_index:
                    remapped_colors[idx - 1] = value
                else:
                    remapped_colors[idx] = value
            else:
                if to_index <= idx < from_index:
                    remapped_colors[idx + 1] = value
                else:
                    remapped_colors[idx] = value
        if color is not None:
            remapped_colors[to_index] = color
        self._tab_colors = remapped_colors

        remapped_groups = {}
        for idx, gid in self._tab_group_map.items():
            new_idx = idx
            if idx == from_index:
                new_idx = to_index
            elif from_index < to_index and from_index < idx <= to_index:
                new_idx = idx - 1
            elif to_index < from_index and to_index <= idx < from_index:
                new_idx = idx + 1
            remapped_groups[new_idx] = gid
        self._tab_group_map = remapped_groups

        for group in self._groups.values():
            new_indices = []
            for idx in group.tab_indices:
                if idx == from_index:
                    new_indices.append(to_index)
                elif from_index < to_index and from_index < idx <= to_index:
                    new_indices.append(idx - 1)
                elif to_index < from_index and to_index <= idx < from_index:
                    new_indices.append(idx + 1)
                else:
                    new_indices.append(idx)
            group.tab_indices = new_indices

        self._force_layout()

    def _rebuild_indices_after_remove(self, removed_idx):
        new_map = {}
        for old_idx, gid in self._tab_group_map.items():
            if old_idx < removed_idx:
                new_map[old_idx] = gid
            elif old_idx > removed_idx:
                new_map[old_idx - 1] = gid
        self._tab_group_map = new_map
        
        new_colors = {}
        for old_idx, color in self._tab_colors.items():
            if old_idx < removed_idx:
                new_colors[old_idx] = color
            elif old_idx > removed_idx:
                new_colors[old_idx - 1] = color
        self._tab_colors = new_colors

        for g in self._groups.values():
            new_indices = []
            for idx in g.tab_indices:
                if idx < removed_idx:
                    new_indices.append(idx)
                elif idx > removed_idx:
                    new_indices.append(idx - 1)
            g.tab_indices = new_indices

    def _rebuild_indices_after_insert(self, insert_idx):
        new_map = {}
        for old_idx, gid in self._tab_group_map.items():
            if old_idx >= insert_idx:
                new_map[old_idx + 1] = gid
            else:
                new_map[old_idx] = gid
        self._tab_group_map = new_map
        
        new_colors = {}
        for old_idx, color in self._tab_colors.items():
            if old_idx >= insert_idx:
                new_colors[old_idx + 1] = color
            else:
                new_colors[old_idx] = color
        self._tab_colors = new_colors

        for g in self._groups.values():
            new_indices = []
            for idx in g.tab_indices:
                if idx >= insert_idx:
                    new_indices.append(idx + 1)
                else:
                    new_indices.append(idx)
            g.tab_indices = new_indices

    # ── Context menu ──
    def _show_context_menu(self, position):
        idx = self.tabAt(position)
        if idx < 0:
            return

        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background: {BG_TOOLBAR}; color: {TEXT_PRIMARY};
                border: 1px solid {BORDER_COLOR}; border-radius: 8px; padding: 6px;
            }}
            QMenu::item {{ padding: 6px 20px; border-radius: 4px; }}
            QMenu::item:selected {{ background: {ACCENT}; }}
            QMenu::separator {{ height: 1px; background: {BORDER_COLOR}; margin: 4px 8px; }}
        """)

        current_group = self.get_group_for_tab(idx)

        # ── Add to new group ──
        new_group_action = menu.addAction("Add to new group")
        new_group_action.triggered.connect(lambda: self._create_new_group_for_tab(idx))

        # ── Add to existing group ──
        if self._groups:
            existing_menu = menu.addMenu("Add to existing group")
            for gid, g in self._groups.items():
                act = QAction(f"  {g.name}", self)
                act.triggered.connect(lambda checked, gi=gid: self._add_to_existing(idx, gi))
                existing_menu.addAction(act)

        # ── Group-specific actions ──
        if current_group:
            menu.addSeparator()
            rename_act = menu.addAction(f"Rename group \"{current_group.name}\"")
            rename_act.triggered.connect(lambda: self._rename_group_dialog(current_group.id))

            color_act = menu.addAction("Change group color")
            color_act.triggered.connect(lambda: self._change_color_dialog(current_group.id))

            collapse_text = "Expand group" if current_group.collapsed else "Collapse group"
            collapse_act = menu.addAction(collapse_text)
            collapse_act.triggered.connect(lambda: self.toggle_collapse(current_group.id))

            remove_act = menu.addAction("Remove from group")
            remove_act.triggered.connect(lambda: self.remove_tab_from_group(idx))

            ungroup_act = menu.addAction("Ungroup all")
            ungroup_act.triggered.connect(lambda: self.delete_group(current_group.id))

        menu.addSeparator()
        menu.addAction("Close tab").triggered.connect(lambda: self.tabCloseRequested.emit(idx))

        menu.exec(self.mapToGlobal(position))

    def _create_new_group_for_tab(self, idx):
        # Pick a default color cycling through presets
        color_idx = len(self._groups) % len(GROUP_COLORS)
        name, color = GROUP_COLORS[color_idx]
        g = self.create_group(name, color, [idx])
        # Immediately let user rename
        self._rename_group_dialog(g.id)

    def _add_to_existing(self, tab_idx, group_id):
        # Remove from old group first
        self.remove_tab_from_group(tab_idx)
        self.add_tab_to_group(tab_idx, group_id)

    def _rename_group_dialog(self, group_id):
        g = self._groups.get(group_id)
        if not g:
            return
            
        if not hasattr(self, '_group_edit_popup'):
            self._group_edit_popup = GroupEditPopup(self.window())
            self._group_edit_popup.group_updated.connect(self._on_group_edited)
            
        # Find where to show it (near the first tab of the group)
        if g.tab_indices:
            rect = self.tabRect(g.tab_indices[0])
            pos = self.mapToGlobal(QPoint(rect.left(), rect.bottom()))
        else:
            pos = QCursor.pos()
            
        self._group_edit_popup.show_edit(group_id, g.name, g.color, pos)
        
    def _on_group_edited(self, group_id, new_name, new_color):
        self.rename_group(group_id, new_name)
        self.recolor_group(group_id, new_color)

    def _change_color_dialog(self, group_id):
        # We can just show the edit popup now since it handles both
        self._rename_group_dialog(group_id)

    def _pick_custom_color(self, group_id):
        pass # Replaced by GroupEditPopup

    # ── Painting ──
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(BG_TITLEBAR))

        for i in range(self.count()):
            g = self.get_group_for_tab(i)
            if g and g.collapsed and g.tab_indices and g.tab_indices[0] != i:
                continue

            rect = self.tabRect(i)
            if rect.width() <= 0 or rect.height() <= 0:
                continue

            base_color = self._tab_colors.get(i)
            if base_color is None:
                if i == self.currentIndex():
                    base_color = QColor(BG_TOOLBAR)
                else:
                    base_color = QColor(BG_TABBAR)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(base_color)
            painter.drawRoundedRect(rect.adjusted(0, 1, -1, -1), 6, 6)

        painter.end()

        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Store chip geometries for mouse clicks
        self._chip_rects = {}

        # Draw group indicators
        drawn_groups = set()
        for i in range(self.count()):
            g = self.get_group_for_tab(i)
            if not g:
                continue
                
            # If this tab is collapsed and not the first, don't draw its top bar
            if g.collapsed and g.tab_indices and g.tab_indices[0] != i:
                continue

            color = QColor(g.color)
            rect = self.tabRect(i)

            # Top colored bar on each grouped tab
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect.left() + 2, rect.top(), rect.width() - 4, 3, 1, 1)

            # Draw group label chip before the first tab in the group
            if g.id not in drawn_groups:
                drawn_groups.add(g.id)
                fm = QFontMetrics(QFont("", 10, QFont.Weight.Bold))
                label_text = g.name
                if g.collapsed:
                    label_text += f" ({len(g.tab_indices)})"
                text_w = fm.horizontalAdvance(label_text) + 12
                chip_h = 18
                
                # We'll paint the chip INSIDE the tab rectangle's left edge
                # and shift the tab text visually via stylesheet/margins if possible, 
                # but since we draw over the tab, we will rely on tabSizeHint to give us extra width.
                chip_x = rect.left() + 6
                chip_y = rect.top() + (rect.height() - chip_h) // 2

                from PyQt6.QtCore import QRectF
                chip_rect = QRectF(chip_x, chip_y, text_w, chip_h)
                self._chip_rects[g.id] = chip_rect

                # Chip background
                painter.setBrush(color)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(chip_rect, 4, 4)

                # Shift text over by drawing it manually or just let it overlap?
                # QTabBar handles text drawing, but we can fake left padding via stylesheets
                # if we have a way to target specific tabs. Since we can't easily,
                # we just accept that the chip might overlap the icon/text slightly, 
                # OR we implement it as a separate widget. 
                # A better way: in tabSizeHint we just make the tab wider, but the text is still centered.
                # Actually, Chrome draws the chip BEFORE the tab entirely, not inside it.
                # But QTabBar doesn't let us insert arbitrary space between tabs easily.
                # So painting inside the first tab's left edge is the best workaround.

                # Chip text
                painter.setPen(QColor("#000"))
                f = painter.font()
                f.setPointSize(9)
                f.setBold(True)
                painter.setFont(f)
                
                painter.drawText(chip_rect, Qt.AlignmentFlag.AlignCenter, label_text)

        for i in range(self.count()):
            g = self.get_group_for_tab(i)
            if g and g.collapsed and g.tab_indices and g.tab_indices[0] != i:
                continue

            rect = self.tabRect(i)
            if rect.width() <= 0 or rect.height() <= 0:
                continue

            if i == self.currentIndex():
                painter.setPen(QColor(TEXT_PRIMARY))
            else:
                painter.setPen(QColor(TEXT_SECONDARY))

            text_rect = rect.adjusted(28, 0, -24, 0)
            if g and g.tab_indices and g.tab_indices[0] == i:
                fm = QFontMetrics(QFont("", 10, QFont.Weight.Bold))
                label_text = g.name
                if g.collapsed:
                    label_text += f" ({len(g.tab_indices)})"
                text_rect.adjust(fm.horizontalAdvance(label_text) + 22, 0, 0, 0)

            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.tabText(i))

        painter.end()

    def mousePressEvent(self, event):
        # Check if a chip was clicked
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            pos = event.position()
            for gid, rect in getattr(self, '_chip_rects', {}).items():
                if rect.contains(pos):
                    if event.button() == Qt.MouseButton.LeftButton:
                        self.toggle_collapse(gid)
                    elif event.button() == Qt.MouseButton.RightButton:
                        self._rename_group_dialog(gid)
                    return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        pos = event.position()
        for gid, rect in getattr(self, '_chip_rects', {}).items():
            if rect.contains(pos):
                self._rename_group_dialog(gid)
                return
        super().mouseDoubleClickEvent(event)

    def tabSizeHint(self, index):
        """Auto-resize tabs to fill available space, clamped to min/max."""
        # If tab is in a collapsed group and not the first, make it zero-width
        g = self.get_group_for_tab(index)
        if g and g.collapsed:
            if g.tab_indices and g.tab_indices[0] != index:
                # To completely hide the tab, we return 0 size
                return QSize(0, 0)

        count = self.count()
        if count == 0:
            return super().tabSizeHint(index)
        # Count visible tabs
        visible = 0
        for i in range(count):
            gr = self.get_group_for_tab(i)
            if gr and gr.collapsed and gr.tab_indices and gr.tab_indices[0] != i:
                continue
            visible += 1
        visible = max(visible, 1)
        available = self.parent().width() if self.parent() else 800
        available -= 40
        
        width = max(self._min_tab_width, min(self._max_tab_width, available // visible))
        
        # Add extra width to the first tab of a group to fit the chip
        if g and g.tab_indices and g.tab_indices[0] == index:
            fm = QFontMetrics(QFont("", 10, QFont.Weight.Bold))
            label_text = g.name
            if g.collapsed:
                label_text += f" ({len(g.tab_indices)})"
            text_w = fm.horizontalAdvance(label_text) + 12
            width += text_w + 10

        return QSize(width, 32)


from PyQt6.QtWidgets import QTabBar, QMenu, QColorDialog, QTabWidget, QWidget, QVBoxLayout, QStackedWidget
from PyQt6.QtCore import pyqtSignal

class BrowserTabWidget(QWidget):
    """Tab widget using our custom tab bar and a QStackedWidget, avoiding QTabWidget's ghost space."""
    
    tabCloseRequested = pyqtSignal(int)
    currentChanged = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tab_bar = BrowserTabBar(self)
        self.tab_bar.tabCloseRequested.connect(self.tabCloseRequested.emit)
        self.tab_bar.currentChanged.connect(self._on_tab_changed)
        
        self.stack = QStackedWidget(self)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.stack)

    def _on_tab_changed(self, index):
        if index >= 0 and index < self.stack.count():
            self.stack.setCurrentIndex(index)
            self.currentChanged.emit(index)

    def addTab(self, widget, label):
        idx = self.stack.addWidget(widget)
        self.tab_bar.addTab(label)
        return idx

    def removeTab(self, index):
        widget = self.stack.widget(index)
        if widget:
            self.stack.removeWidget(widget)
        self.tab_bar.removeTab(index)

    def count(self):
        return self.tab_bar.count()

    def widget(self, index):
        return self.stack.widget(index)

    def currentWidget(self):
        return self.stack.currentWidget()

    def currentIndex(self):
        return self.tab_bar.currentIndex()

    def setCurrentIndex(self, index):
        self.tab_bar.setCurrentIndex(index)
        
    def setTabText(self, index, text):
        self.tab_bar.setTabText(index, text)
        
    def setTabToolTip(self, index, text):
        self.tab_bar.setTabToolTip(index, text)
        
    def setTabIcon(self, index, icon):
        self.tab_bar.setTabIcon(index, icon)
        
    def indexOf(self, widget):
        return self.stack.indexOf(widget)
        
    def tabBar(self):
        return self.tab_bar


class BrowserPage(QWebEnginePage):
    """Web page that opens new-window requests in a new browser tab."""

    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(profile, parent)

    def createWindow(self, _type):
        main = self.view().window()
        if hasattr(main, "add_new_tab"):
            view = main.add_new_tab(QUrl(), switch=True)
            return view.page()
        return super().createWindow(_type)


class BrowserWebView(QWebEngineView):
    """QWebEngineView with a custom right-click context menu."""

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        page = self.page()
        hit = self.lastContextMenuRequest()

        link_url = hit.linkUrl() if hit else QUrl()
        has_link = link_url.isValid() and not link_url.isEmpty()

        # Link actions
        if has_link:
            menu.addAction("Open Link in New Tab", lambda: self._open_in_new_tab(link_url))
            menu.addAction("Copy Link Address", lambda: self._copy_to_clipboard(link_url.toString()))
            menu.addSeparator()

        # Standard page actions
        menu.addAction(page.action(QWebEnginePage.WebAction.Back))
        menu.addAction(page.action(QWebEnginePage.WebAction.Forward))
        menu.addAction(page.action(QWebEnginePage.WebAction.Reload))
        menu.addSeparator()

        # Selection actions
        if hit and hit.selectedText():
            menu.addAction("Copy", lambda: page.triggerAction(QWebEnginePage.WebAction.Copy))
            menu.addAction(
                "Search Google for \"%s\"" % hit.selectedText()[:30],
                lambda: self._search_selection(hit.selectedText()),
            )
            menu.addSeparator()

        # Image actions
        media_url = hit.mediaUrl() if hit else QUrl()
        if media_url.isValid() and not media_url.isEmpty():
            menu.addAction("Open Image in New Tab", lambda: self._open_in_new_tab(media_url))
            menu.addAction("Copy Image URL", lambda: self._copy_to_clipboard(media_url.toString()))
            menu.addSeparator()

        menu.addAction("Select All", lambda: page.triggerAction(QWebEnginePage.WebAction.SelectAll))

        # View source
        menu.addSeparator()
        menu.addAction("View Page Source", lambda: self._view_source())

        menu.exec(event.globalPos())

    def _open_in_new_tab(self, url):
        main = self.window()
        if hasattr(main, "add_new_tab"):
            main.add_new_tab(url, switch=False)

    def _copy_to_clipboard(self, text):
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(text)

    def _search_selection(self, text):
        url = QUrl(f"https://www.google.com/search?q={text}")
        main = self.window()
        if hasattr(main, "add_new_tab"):
            main.add_new_tab(url, switch=True)

    def _view_source(self):
        url = self.url()
        if url.isValid():
            source_url = QUrl(f"view-source:{url.toString()}")
            main = self.window()
            if hasattr(main, "add_new_tab"):
                main.add_new_tab(source_url, switch=True)
