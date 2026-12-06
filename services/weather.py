"""Météo via Open-Meteo (gratuit, sans clé), rafraîchie en arrière-plan."""
import json
import threading
import time
import urllib.request

URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
       "&current=temperature_2m,weather_code,is_day"
       "&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=1")

# Démo (touche W sur PC) : (clé, libellé, temp, max, min)
DEMO = [
    ("clear", "Sunny", 24, 27, 15), ("partly", "Partly Cloudy", 17, 19, 10),
    ("cloudy", "Cloudy", 12, 13, 8), ("rain", "Rain", 9, 11, 6),
    ("storm", "Thunderstorm", 14, 16, 9), ("snow", "Snow", -2, 0, -5), ("night", "Clear", 6, 12, 3),
]


def from_wmo(code, is_day):
    """Code météo WMO -> (clé d'animation, libellé)."""
    if code in (0, 1):
        key, label = "clear", ("Sunny" if is_day else "Clear")
    elif code == 2:
        key, label = "partly", "Partly Cloudy"
    elif code in (3, 45, 48):
        key, label = "cloudy", ("Cloudy" if code == 3 else "Fog")
    elif 51 <= code <= 67 or 80 <= code <= 82:
        key, label = "rain", ("Drizzle" if code < 60 else "Rain")
    elif 71 <= code <= 77 or code in (85, 86):
        key, label = "snow", "Snow"
    elif code >= 95:
        key, label = "storm", "Thunderstorm"
    else:
        key, label = "cloudy", "Cloudy"
    if not is_day and key in ("clear", "partly"):
        key = "night"
    return key, label


class WeatherService:
    def __init__(self, cfg):
        self.cfg = cfg
        self.data = {"key": "clear", "label": "Loading...", "temp": None, "hi": None, "lo": None,
                     "city": cfg["city"]["name"]}
        self.demo_index = None
        self._lock = threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()

    def _fetch(self):
        c = self.cfg["city"]
        with urllib.request.urlopen(URL.format(lat=c["lat"], lon=c["lon"]), timeout=10) as r:
            j = json.load(r)
        cur = j["current"]
        key, label = from_wmo(cur["weather_code"], cur["is_day"])
        return {"key": key, "label": label, "temp": round(cur["temperature_2m"]),
                "hi": round(j["daily"]["temperature_2m_max"][0]),
                "lo": round(j["daily"]["temperature_2m_min"][0]), "city": c["name"]}

    def _loop(self):
        while True:
            try:
                d = self._fetch()
                with self._lock:
                    self.data = d
                wait = self.cfg["weather_refresh_minutes"] * 60
            except Exception as e:  # pas de réseau : on garde la dernière valeur
                print(f"[weather] {e}")
                wait = 60
            time.sleep(wait)

    def next_demo(self):
        self.demo_index = 0 if self.demo_index is None else (self.demo_index + 1) % len(DEMO)

    def get(self):
        if self.demo_index is not None:
            k, label, temp, hi, lo = DEMO[self.demo_index]
            return {"key": k, "label": label, "temp": temp, "hi": hi, "lo": lo,
                    "city": self.cfg["city"]["name"]}
        with self._lock:
            return dict(self.data)
