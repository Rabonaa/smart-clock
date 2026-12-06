"""Écran principal : date, heure, widget météo et widget musique."""
import pygame

from ui.drawing import blit_icon, card, circle, text
from ui.weather_fx import weather_icon
from ui.widgets import album_art, page_dots, progress_bar, status_bar


def draw(surf, st, t, amb, screen_count):
    now = st["now"]
    wx = st["weather"]
    status_bar(surf, st)

    cx = 272
    text(surf, f"{now:%A} {now.day} {now:%B}", 26, (cx, 64), anchor="midtop", weight="bold", alpha=225)
    text(surf, now.strftime("%H:%M"), 150, (cx, 100), anchor="midtop", weight="light")

    wc = pygame.Rect(528, 60, 240, 246)
    card(surf, wc, r=28)
    text(surf, wx["city"], 22, (wc.x + 20, wc.y + 18), weight="bold")
    if wx["temp"] is None:
        text(surf, "--°", 76, (wc.x + 16, wc.y + 46), weight="light")
        text(surf, "No weather data", 18, (wc.x + 20, wc.bottom - 50), alpha=200)
    else:
        text(surf, f"{wx['temp']}°", 76, (wc.x + 16, wc.y + 46), weight="light")
        weather_icon(surf, wc.right - 62, wc.y + 76, 1.1, wx["key"], t, amb.flashing(t))
        text(surf, wx["label"], 20, (wc.x + 20, wc.bottom - 64), weight="bold")
        text(surf, f"H:{wx['hi']}°  L:{wx['lo']}°", 18, (wc.x + 20, wc.bottom - 38), alpha=200)

    m = st["music"]
    mc = pygame.Rect(32, 330, 736, 98)
    card(surf, mc, r=28)
    album_art(surf, pygame.Rect(mc.x + 16, mc.y + 15, 68, 68), 14, st["disc"])
    text(surf, m["title"] or "Nothing playing", 24, (mc.x + 100, mc.y + 16), weight="bold")
    text(surf, m["artist"], 19, (mc.x + 100, mc.y + 46), alpha=190)
    frac = m["elapsed"] / m["duration"] if m["duration"] else 0
    progress_bar(surf, pygame.Rect(mc.x + 100, mc.y + 76, 500, 5), frac)
    pc = (mc.right - 64, mc.centery)
    circle(surf, *pc, 28, (255, 255, 255, 60))
    blit_icon(surf, "pause" if m["playing"] else "play", 26, pc)
    page_dots(surf, st, screen_count)
