import sys
from PyQt6.QtWidgets import QApplication, QTabBar
from PyQt6.QtCore import QSize

class MyTabBar(QTabBar):
    def tabSizeHint(self, index):
        return QSize(0, 0) # Attempt to completely hide tab

app = QApplication(sys.argv)
tb = MyTabBar()
tb.addTab("Test")
print("Size hint works without crashing")
