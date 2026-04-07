import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPoint
from browser.group_edit_popup import GroupEditPopup

app = QApplication(sys.argv)
popup = GroupEditPopup()
popup.show_edit(1, "Test Group", "#8AB4F8", QPoint(100, 100))
# app.exec() # Don't block, just ensure it instantiates without error
print("Popup instantiated successfully")
