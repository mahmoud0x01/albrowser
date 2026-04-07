from browser.home_api import HomeApi
from PyQt6.QtCore import QCoreApplication
import sys

app = QCoreApplication(sys.argv)
api = HomeApi()
def on_news(n):
    print(f"News ready: {len(n)}")
def on_weather(w):
    print(f"Weather ready: {w}")
    app.quit()
api.news_ready.connect(on_news)
api.weather_ready.connect(on_weather)
api.fetch_all()
app.exec()
