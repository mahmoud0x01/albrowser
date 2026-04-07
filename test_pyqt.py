from PyQt6.QtWidgets import QApplication
import sys
from browser.home_api import HomeApi
app = QApplication(sys.argv)
api = HomeApi()
print("HomeApi created successfully")
