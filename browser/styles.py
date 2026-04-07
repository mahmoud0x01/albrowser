"""Centralised QSS stylesheet for the entire browser UI."""

import os
from browser.config import (
    BG_DARK, BG_TITLEBAR, BG_TABBAR, BG_TOOLBAR, BG_INPUT,
    ACCENT, ACCENT_HOVER, TEXT_PRIMARY, TEXT_SECONDARY, BORDER_COLOR,
    CLOSE_ICON, CLOSE_HOVER_ICON,
)


def _path(p: str) -> str:
    """Convert OS path to QSS-compatible URL."""
    return p.replace("\\", "/")


def build_stylesheet() -> str:
    """Return the full application stylesheet."""
    close_icon = _path(CLOSE_ICON)
    close_hover = _path(CLOSE_HOVER_ICON)

    return f"""
        /* --------------------------------------------------------- */
        /* Main container                                            */
        /* --------------------------------------------------------- */
        #MainWidget {{
            background-color: {BG_DARK};
            border: 1px solid {BORDER_COLOR};
            border-radius: 10px;
        }}

        /* --------------------------------------------------------- */
        /* Title bar                                                 */
        /* --------------------------------------------------------- */
        #TitleBar {{
            background-color: {BG_TITLEBAR};
            border-top-left-radius: 10px;
            border-top-right-radius: 10px;
        }}

        /* --------------------------------------------------------- */
        /* Tab bar                                                   */
        /* --------------------------------------------------------- */
        QTabWidget::pane {{
            border: none;
            margin: 0px;
            padding: 0px;
            top: -1px;
        }}
        QTabBar {{
            background: transparent;
        }}
        QTabWidget::tab-bar {{
            left: 0px;
        }}
        QTabBar::tab {{
            background: transparent;
            color: {TEXT_SECONDARY};
            border: none;
            padding: 6px 14px 6px 10px;
            margin-right: 1px;
            border-radius: 6px 6px 0 0;
            font-size: 12px;
        }}
        QTabBar::tab:selected {{
            background: transparent;
            color: {TEXT_PRIMARY};
        }}
        QTabBar::tab:hover {{
            background: transparent;
            color: {TEXT_PRIMARY};
        }}
        QTabBar::close-button {{
            image: url({close_icon});
            subcontrol-position: right;
            border: none;
            background: transparent;
            padding: 4px;
            margin-right: 4px;
        }}
        QTabBar::close-button:hover {{
            image: url({close_hover});
            background: rgba(255,92,0,0.15);
            border-radius: 4px;
        }}
        QTabBar QToolButton {{
            background: {BG_TABBAR};
            border: none;
            color: {TEXT_SECONDARY};
            padding: 2px;
            border-radius: 4px;
        }}
        QTabBar QToolButton:hover {{
            background: {BG_INPUT};
            color: {ACCENT};
        }}

        /* --------------------------------------------------------- */
        /* New-tab button                                            */
        /* --------------------------------------------------------- */
        #NewTabBtn {{
            background: {BG_TABBAR};
            color: {TEXT_SECONDARY};
            border: none;
            border-radius: 6px;
            font-size: 18px;
            font-weight: 600;
        }}
        #NewTabBtn:hover {{
            background: {BG_INPUT};
            color: {ACCENT};
        }}

        /* --------------------------------------------------------- */
        /* Toolbar                                                   */
        /* --------------------------------------------------------- */
        #Toolbar {{
            background-color: {BG_TOOLBAR};
            border-bottom: 1px solid {BORDER_COLOR};
        }}
        #ToolbarOuter {{
            background: transparent;
        }}

        /* --------------------------------------------------------- */
        /* Loading progress bar                                      */
        /* --------------------------------------------------------- */
        #LoadingBar {{
            background: transparent;
            border: none;
        }}
        #LoadingBar::chunk {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 {ACCENT}, stop:1 {ACCENT_HOVER}
            );
            border-radius: 1px;
        }}

        /* --------------------------------------------------------- */
        /* Nav buttons                                               */
        /* --------------------------------------------------------- */
        #NavBtn {{
            background: transparent;
            color: {TEXT_SECONDARY};
            border: none;
            border-radius: 6px;
            font-size: 16px;
        }}
        #NavBtn:hover {{
            background: {BG_INPUT};
            color: {ACCENT};
        }}
        #NavBtn:pressed {{
            background: {ACCENT};
            color: {TEXT_PRIMARY};
        }}

        /* --------------------------------------------------------- */
        /* URL bar                                                   */
        /* --------------------------------------------------------- */
        #UrlBar {{
            background: {BG_INPUT};
            color: {TEXT_PRIMARY};
            border: 2px solid transparent;
            border-radius: 8px;
            padding: 4px 12px;
            font-size: 13px;
            selection-background-color: {ACCENT};
        }}
        #UrlBar:focus {{
            border: 2px solid {ACCENT};
        }}

        /* --------------------------------------------------------- */
        /* Autocomplete popup                                        */
        /* --------------------------------------------------------- */
        QListView {{
            background: {BG_TOOLBAR};
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER_COLOR};
            border-radius: 6px;
            padding: 4px;
            font-size: 13px;
            outline: none;
        }}
        QListView::item {{
            padding: 6px 12px;
            border-radius: 4px;
        }}
        QListView::item:hover,
        QListView::item:selected {{
            background: {BG_INPUT};
            color: {TEXT_PRIMARY};
        }}

        /* --------------------------------------------------------- */
        /* Find bar                                                  */
        /* --------------------------------------------------------- */
        #FindBar {{
            background: {BG_TOOLBAR};
            border-top: 1px solid {BORDER_COLOR};
        }}
        #FindInput {{
            background: {BG_INPUT};
            color: {TEXT_PRIMARY};
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 4px 10px;
            font-size: 13px;
        }}
        #FindInput:focus {{
            border: 1px solid {ACCENT};
        }}
        #FindLabel {{
            color: {TEXT_SECONDARY};
            font-size: 12px;
        }}

        /* --------------------------------------------------------- */
        /* Side panel                                                */
        /* --------------------------------------------------------- */
        #SidePanel {{
            background: {BG_TITLEBAR};
            border-left: 1px solid {BORDER_COLOR};
        }}
        #SidePanelHeader {{
            background: {BG_TOOLBAR};
            border-bottom: 1px solid {BORDER_COLOR};
        }}
        #SidePanelTitle {{
            color: {TEXT_PRIMARY};
            font-size: 14px;
            font-weight: 600;
        }}
        #SidePanelClose {{
            background: transparent;
            color: {TEXT_SECONDARY};
            border: none;
            border-radius: 4px;
            font-size: 14px;
        }}
        #SidePanelClose:hover {{
            color: {ACCENT};
            background: {BG_INPUT};
        }}
        #SidePanelList {{
            background: {BG_TITLEBAR};
            color: {TEXT_SECONDARY};
            border: none;
            font-size: 12px;
            padding: 4px;
        }}
        #SidePanelList::item {{
            padding: 8px 12px;
            border-bottom: 1px solid {BORDER_COLOR};
            border-radius: 4px;
        }}
        #SidePanelList::item:hover {{
            background: {BG_INPUT};
            color: {TEXT_PRIMARY};
        }}
        #SidePanelList::item:selected {{
            background: {ACCENT};
            color: {TEXT_PRIMARY};
        }}

        /* --------------------------------------------------------- */
        /* Menus                                                     */
        /* --------------------------------------------------------- */
        QMenu {{
            background: {BG_TOOLBAR};
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            padding: 6px;
        }}
        QMenu::item {{
            padding: 8px 24px;
            border-radius: 4px;
        }}
        QMenu::item:selected {{
            background: {ACCENT};
        }}
        QMenu::separator {{
            height: 1px;
            background: {BORDER_COLOR};
            margin: 4px 8px;
        }}

        /* --------------------------------------------------------- */
        /* Scrollbars                                                */
        /* --------------------------------------------------------- */
        QScrollBar:vertical {{
            background: {BG_DARK};
            width: 8px;
            border-radius: 4px;
        }}
        QScrollBar::handle:vertical {{
            background: #333;
            border-radius: 4px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: #555;
        }}
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0;
        }}

        /* --------------------------------------------------------- */
        /* Tooltip                                                   */
        /* --------------------------------------------------------- */
        QToolTip {{
            background: {BG_TOOLBAR};
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER_COLOR};
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
        }}
    """
