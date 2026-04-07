import sys
from PyQt6.QtWidgets import QApplication, QTabWidget, QTabBar, QVBoxLayout, QWidget, QLabel
from PyQt6.QtCore import Qt

app = QApplication(sys.argv)
w = QWidget()
w.setStyleSheet("background-color: white;")
layout = QVBoxLayout(w)
layout.setContentsMargins(0, 0, 0, 0)

tw = QTabWidget()
tw.setDocumentMode(True)
tw.setStyleSheet("QTabWidget::pane { border: none; margin: 0; top: 0; background: red; } QTabWidget { background: blue; }")
tb = QTabBar()
tw.setTabBar(tb)

page = QLabel("Page Content")
page.setStyleSheet("background: green;")
tw.addTab(page, "Test")

layout.addWidget(tw)

# Reparent tab bar
dummy = QWidget()
tb.setParent(dummy)

w.show()
w.setGeometry(100, 100, 400, 300)
# We won't block on app.exec() since we can't see the window anyway,
# but we can print the geometry of the widget inside to see the gap.
print("TW Geometry:", tw.geometry())
print("Page Geometry:", page.geometry())
