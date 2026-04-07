import sys
from PyQt6.QtWidgets import QApplication, QTabBar, QWidget, QVBoxLayout
from PyQt6.QtCore import QSize

app = QApplication(sys.argv)
tb = QTabBar()
tb.addTab("1")
tb.addTab("2")
tb.addTab("3")
tb.setTabVisible(1, False) # Can QTabBar set tab visible? Wait, setTabVisible was added in Qt 5.15 but let's check
try:
    tb.setTabVisible(1, False)
    print("setTabVisible supported")
except Exception as e:
    print("setTabVisible error:", e)

