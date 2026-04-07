import sys
from PyQt6.QtWidgets import QApplication, QTabBar
app = QApplication(sys.argv)
tb = QTabBar()
tb.addTab("Test")
print("Has setTabVisible:", hasattr(tb, "setTabVisible"))
