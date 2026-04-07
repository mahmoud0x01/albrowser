"""Backend API for fetching home page data to bypass CORS issues."""

import json
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from threading import Thread

from PyQt6.QtCore import QObject, pyqtSignal

# Worldwide cities for the city selector — sorted alphabetically
CITY_LIST = [
    {"name": "Auto-detect (IP)", "lat": None, "lon": None},
    # Africa
    {"name": "Abuja, Nigeria", "lat": 9.06, "lon": 7.49},
    {"name": "Accra, Ghana", "lat": 5.56, "lon": -0.19},
    {"name": "Addis Ababa, Ethiopia", "lat": 9.02, "lon": 38.75},
    {"name": "Algiers, Algeria", "lat": 36.75, "lon": 3.04},
    {"name": "Cairo, Egypt", "lat": 30.04, "lon": 31.24},
    {"name": "Cape Town, South Africa", "lat": -33.93, "lon": 18.42},
    {"name": "Casablanca, Morocco", "lat": 33.57, "lon": -7.59},
    {"name": "Dar es Salaam, Tanzania", "lat": -6.79, "lon": 39.28},
    {"name": "Johannesburg, South Africa", "lat": -26.20, "lon": 28.04},
    {"name": "Kampala, Uganda", "lat": 0.35, "lon": 32.58},
    {"name": "Khartoum, Sudan", "lat": 15.50, "lon": 32.56},
    {"name": "Kinshasa, DR Congo", "lat": -4.44, "lon": 15.27},
    {"name": "Lagos, Nigeria", "lat": 6.52, "lon": 3.38},
    {"name": "Luanda, Angola", "lat": -8.84, "lon": 13.23},
    {"name": "Nairobi, Kenya", "lat": -1.29, "lon": 36.82},
    {"name": "Tunis, Tunisia", "lat": 36.81, "lon": 10.18},
    # Asia
    {"name": "Almaty, Kazakhstan", "lat": 43.24, "lon": 76.95},
    {"name": "Amman, Jordan", "lat": 31.95, "lon": 35.93},
    {"name": "Ankara, Turkey", "lat": 39.93, "lon": 32.85},
    {"name": "Baghdad, Iraq", "lat": 33.31, "lon": 44.37},
    {"name": "Baku, Azerbaijan", "lat": 40.41, "lon": 49.87},
    {"name": "Bangkok, Thailand", "lat": 13.76, "lon": 100.50},
    {"name": "Beijing, China", "lat": 39.90, "lon": 116.40},
    {"name": "Beirut, Lebanon", "lat": 33.89, "lon": 35.50},
    {"name": "Bengaluru, India", "lat": 12.97, "lon": 77.59},
    {"name": "Chennai, India", "lat": 13.08, "lon": 80.27},
    {"name": "Chengdu, China", "lat": 30.57, "lon": 104.07},
    {"name": "Colombo, Sri Lanka", "lat": 6.93, "lon": 79.85},
    {"name": "Dhaka, Bangladesh", "lat": 23.81, "lon": 90.41},
    {"name": "Delhi, India", "lat": 28.61, "lon": 77.21},
    {"name": "Dubai, UAE", "lat": 25.20, "lon": 55.27},
    {"name": "Guangzhou, China", "lat": 23.13, "lon": 113.26},
    {"name": "Hanoi, Vietnam", "lat": 21.03, "lon": 105.85},
    {"name": "Ho Chi Minh City, Vietnam", "lat": 10.82, "lon": 106.63},
    {"name": "Hong Kong", "lat": 22.40, "lon": 114.11},
    {"name": "Islamabad, Pakistan", "lat": 33.69, "lon": 73.04},
    {"name": "Istanbul, Turkey", "lat": 41.01, "lon": 28.98},
    {"name": "Jakarta, Indonesia", "lat": -6.21, "lon": 106.85},
    {"name": "Jerusalem, Israel", "lat": 31.77, "lon": 35.23},
    {"name": "Karachi, Pakistan", "lat": 24.86, "lon": 67.01},
    {"name": "Kathmandu, Nepal", "lat": 27.72, "lon": 85.32},
    {"name": "Kolkata, India", "lat": 22.57, "lon": 88.36},
    {"name": "Kuala Lumpur, Malaysia", "lat": 3.14, "lon": 101.69},
    {"name": "Kuwait City, Kuwait", "lat": 29.38, "lon": 47.99},
    {"name": "Kyoto, Japan", "lat": 35.01, "lon": 135.77},
    {"name": "Manila, Philippines", "lat": 14.60, "lon": 120.98},
    {"name": "Mumbai, India", "lat": 19.08, "lon": 72.88},
    {"name": "Muscat, Oman", "lat": 23.59, "lon": 58.54},
    {"name": "Osaka, Japan", "lat": 34.69, "lon": 135.50},
    {"name": "Phnom Penh, Cambodia", "lat": 11.56, "lon": 104.92},
    {"name": "Pyongyang, North Korea", "lat": 39.02, "lon": 125.75},
    {"name": "Riyadh, Saudi Arabia", "lat": 24.69, "lon": 46.72},
    {"name": "Seoul, South Korea", "lat": 37.57, "lon": 126.98},
    {"name": "Shanghai, China", "lat": 31.23, "lon": 121.47},
    {"name": "Shenzhen, China", "lat": 22.54, "lon": 114.06},
    {"name": "Singapore", "lat": 1.35, "lon": 103.82},
    {"name": "Taipei, Taiwan", "lat": 25.03, "lon": 121.57},
    {"name": "Tashkent, Uzbekistan", "lat": 41.30, "lon": 69.28},
    {"name": "Tbilisi, Georgia", "lat": 41.72, "lon": 44.79},
    {"name": "Tehran, Iran", "lat": 35.69, "lon": 51.39},
    {"name": "Tel Aviv, Israel", "lat": 32.09, "lon": 34.77},
    {"name": "Tokyo, Japan", "lat": 35.68, "lon": 139.69},
    {"name": "Ulaanbaatar, Mongolia", "lat": 47.89, "lon": 106.91},
    {"name": "Yangon, Myanmar", "lat": 16.87, "lon": 96.20},
    {"name": "Yerevan, Armenia", "lat": 40.18, "lon": 44.51},
    # Europe
    {"name": "Amsterdam, Netherlands", "lat": 52.37, "lon": 4.90},
    {"name": "Athens, Greece", "lat": 37.98, "lon": 23.73},
    {"name": "Barcelona, Spain", "lat": 41.39, "lon": 2.17},
    {"name": "Belgrade, Serbia", "lat": 44.79, "lon": 20.47},
    {"name": "Berlin, Germany", "lat": 52.52, "lon": 13.41},
    {"name": "Bern, Switzerland", "lat": 46.95, "lon": 7.45},
    {"name": "Bratislava, Slovakia", "lat": 48.15, "lon": 17.11},
    {"name": "Brussels, Belgium", "lat": 50.85, "lon": 4.35},
    {"name": "Bucharest, Romania", "lat": 44.43, "lon": 26.10},
    {"name": "Budapest, Hungary", "lat": 47.50, "lon": 19.04},
    {"name": "Copenhagen, Denmark", "lat": 55.68, "lon": 12.57},
    {"name": "Dublin, Ireland", "lat": 53.35, "lon": -6.26},
    {"name": "Edinburgh, Scotland", "lat": 55.95, "lon": -3.19},
    {"name": "Frankfurt, Germany", "lat": 50.11, "lon": 8.68},
    {"name": "Geneva, Switzerland", "lat": 46.20, "lon": 6.14},
    {"name": "Hamburg, Germany", "lat": 53.55, "lon": 10.00},
    {"name": "Helsinki, Finland", "lat": 60.17, "lon": 24.94},
    {"name": "Kyiv, Ukraine", "lat": 50.45, "lon": 30.52},
    {"name": "Lisbon, Portugal", "lat": 38.72, "lon": -9.14},
    {"name": "Ljubljana, Slovenia", "lat": 46.06, "lon": 14.51},
    {"name": "London, UK", "lat": 51.51, "lon": -0.13},
    {"name": "Madrid, Spain", "lat": 40.42, "lon": -3.70},
    {"name": "Milan, Italy", "lat": 45.46, "lon": 9.19},
    {"name": "Minsk, Belarus", "lat": 53.90, "lon": 27.57},
    {"name": "Moscow, Russia", "lat": 55.76, "lon": 37.62},
    {"name": "Munich, Germany", "lat": 48.14, "lon": 11.58},
    {"name": "Oslo, Norway", "lat": 59.91, "lon": 10.75},
    {"name": "Paris, France", "lat": 48.86, "lon": 2.35},
    {"name": "Prague, Czech Republic", "lat": 50.08, "lon": 14.42},
    {"name": "Reykjavik, Iceland", "lat": 64.15, "lon": -21.94},
    {"name": "Riga, Latvia", "lat": 56.95, "lon": 24.11},
    {"name": "Rome, Italy", "lat": 41.90, "lon": 12.50},
    {"name": "Saint Petersburg, Russia", "lat": 59.93, "lon": 30.32},
    {"name": "Sofia, Bulgaria", "lat": 42.70, "lon": 23.32},
    {"name": "Stockholm, Sweden", "lat": 59.33, "lon": 18.07},
    {"name": "Tallinn, Estonia", "lat": 59.44, "lon": 24.75},
    {"name": "Vienna, Austria", "lat": 48.21, "lon": 16.37},
    {"name": "Vilnius, Lithuania", "lat": 54.69, "lon": 25.28},
    {"name": "Warsaw, Poland", "lat": 52.23, "lon": 21.01},
    {"name": "Zagreb, Croatia", "lat": 45.81, "lon": 15.98},
    {"name": "Zurich, Switzerland", "lat": 47.38, "lon": 8.54},
    # North America
    {"name": "Atlanta, USA", "lat": 33.75, "lon": -84.39},
    {"name": "Boston, USA", "lat": 42.36, "lon": -71.06},
    {"name": "Chicago, USA", "lat": 41.88, "lon": -87.63},
    {"name": "Dallas, USA", "lat": 32.78, "lon": -96.80},
    {"name": "Denver, USA", "lat": 39.74, "lon": -104.99},
    {"name": "Detroit, USA", "lat": 42.33, "lon": -83.05},
    {"name": "Guatemala City, Guatemala", "lat": 14.63, "lon": -90.51},
    {"name": "Havana, Cuba", "lat": 23.11, "lon": -82.37},
    {"name": "Honolulu, USA", "lat": 21.31, "lon": -157.86},
    {"name": "Houston, USA", "lat": 29.76, "lon": -95.37},
    {"name": "Kingston, Jamaica", "lat": 18.00, "lon": -76.79},
    {"name": "Las Vegas, USA", "lat": 36.17, "lon": -115.14},
    {"name": "Los Angeles, USA", "lat": 34.05, "lon": -118.24},
    {"name": "Mexico City, Mexico", "lat": 19.43, "lon": -99.13},
    {"name": "Miami, USA", "lat": 25.76, "lon": -80.19},
    {"name": "Montreal, Canada", "lat": 45.50, "lon": -73.57},
    {"name": "New York, USA", "lat": 40.71, "lon": -74.01},
    {"name": "Ottawa, Canada", "lat": 45.42, "lon": -75.70},
    {"name": "Panama City, Panama", "lat": 8.98, "lon": -79.52},
    {"name": "Philadelphia, USA", "lat": 39.95, "lon": -75.17},
    {"name": "Phoenix, USA", "lat": 33.45, "lon": -112.07},
    {"name": "Portland, USA", "lat": 45.52, "lon": -122.68},
    {"name": "San Diego, USA", "lat": 32.72, "lon": -117.16},
    {"name": "San Francisco, USA", "lat": 37.77, "lon": -122.42},
    {"name": "San José, Costa Rica", "lat": 9.93, "lon": -84.09},
    {"name": "San Juan, Puerto Rico", "lat": 18.47, "lon": -66.11},
    {"name": "Santo Domingo, DR", "lat": 18.49, "lon": -69.93},
    {"name": "Seattle, USA", "lat": 47.61, "lon": -122.33},
    {"name": "Toronto, Canada", "lat": 43.65, "lon": -79.38},
    {"name": "Vancouver, Canada", "lat": 49.28, "lon": -123.12},
    {"name": "Washington D.C., USA", "lat": 38.91, "lon": -77.04},
    # South America
    {"name": "Bogotá, Colombia", "lat": 4.71, "lon": -74.07},
    {"name": "Buenos Aires, Argentina", "lat": -34.60, "lon": -58.38},
    {"name": "Caracas, Venezuela", "lat": 10.48, "lon": -66.90},
    {"name": "Lima, Peru", "lat": -12.05, "lon": -77.04},
    {"name": "Montevideo, Uruguay", "lat": -34.88, "lon": -56.17},
    {"name": "Quito, Ecuador", "lat": -0.18, "lon": -78.47},
    {"name": "Rio de Janeiro, Brazil", "lat": -22.91, "lon": -43.17},
    {"name": "Santiago, Chile", "lat": -33.45, "lon": -70.67},
    {"name": "São Paulo, Brazil", "lat": -23.55, "lon": -46.63},
    # Oceania
    {"name": "Auckland, New Zealand", "lat": -36.85, "lon": 174.76},
    {"name": "Brisbane, Australia", "lat": -27.47, "lon": 153.03},
    {"name": "Melbourne, Australia", "lat": -37.81, "lon": 144.96},
    {"name": "Perth, Australia", "lat": -31.95, "lon": 115.86},
    {"name": "Sydney, Australia", "lat": -33.87, "lon": 151.21},
    {"name": "Wellington, New Zealand", "lat": -41.29, "lon": 174.78},
]


class HomeApi(QObject):
    news_ready = pyqtSignal(list)
    weather_ready = pyqtSignal(dict)  # {temperature, city, weathercode, ...}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._city_lat = None
        self._city_lon = None
        self._city_name = None

    def set_city(self, name: str, lat: float, lon: float):
        self._city_name = name
        self._city_lat = lat
        self._city_lon = lon

    def fetch_all(self):
        Thread(target=self._fetch_weather, daemon=True).start()
        Thread(target=self._fetch_news, daemon=True).start()

    def fetch_weather_only(self):
        Thread(target=self._fetch_weather, daemon=True).start()

    def _fetch_weather(self):
        try:
            lat, lon = self._city_lat, self._city_lon
            city_name = self._city_name or ""

            if lat is None or lon is None:
                # Auto-detect via IP
                req = urllib.request.Request("https://ipapi.co/json/", headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=5) as r:
                    geo = json.loads(r.read().decode())
                    lat = geo.get("latitude", 52.52)
                    lon = geo.get("longitude", 13.41)
                    city_name = geo.get("city", "Unknown")

            w_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
            w_req = urllib.request.Request(w_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(w_req, timeout=5) as r:
                weather = json.loads(r.read().decode())
                data = weather.get("current_weather", {})
                data["city"] = city_name
                self.weather_ready.emit(data)
        except Exception as e:
            print("Weather fetch error:", e)

    def _fetch_news(self):
        feeds = [
            ("NY Times", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
            ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml")
        ]
        articles = []
        for source, url in feeds:
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=5) as r:
                    xml_data = r.read()
                    root = ET.fromstring(xml_data)
                    for item in root.findall(".//item")[:4]:
                        title = item.findtext("title") or ""
                        link = item.findtext("link") or "#"
                        desc = item.findtext("description") or ""
                        
                        # Try to find image
                        img = ""
                        media = item.find("{http://search.yahoo.com/mrss/}content")
                        if media is not None:
                            img = media.get("url", "")
                        if not img:
                            enc = item.find("enclosure")
                            if enc is not None:
                                img = enc.get("url", "")

                        articles.append({
                            "title": title,
                            "link": link,
                            "desc": desc[:120],
                            "img": img,
                            "source": source
                        })
            except Exception as e:
                print(f"News fetch error ({source}):", e)
        
        if articles:
            import random
            random.shuffle(articles)
            self.news_ready.emit(articles[:8])
