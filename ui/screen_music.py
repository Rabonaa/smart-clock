"""Écran musique : pochette vinyle, titre, progression, contrôles, volume."""
import math

import pygame

from ui.drawing import blit_icon, circle, rrect, text
from ui.theme import WHITE
from ui.widgets import album_art, page_dots, progress_bar, status_bar

BUTTONS = ["shuffle", "prev", "play", "next", "repeat"]


def _fmt(sec):
    sec = int(max(0, sec))
    return f"{sec // 60}:{sec % 60:02d}"


def draw(surf, st, t, screen_count):
    status_bar(surf, st)
    m = st["music"]

    art = pygame.Rect(48, 72, 250, 250)
    album_art(surf, art, 30, st["disc"])
    if m["playing"]:  # petites barres animées
        for i in range(4):
            h = int(10 + 14 * (math.sin(t * (4 + i)) + 1) / 2)
            surf.blit(rrect(6, h, 3, WHITE), (art.right - 50 + i * 10, art.bottom - 18 - h))

    x = 336
    text(surf, m["title"] or "Nothing playing", 40, (x, 80), weight="bold")
    text(surf, m["artist"], 26, (x, 128), alpha=190)
    frac = m["elapsed"] / m["duration"] if m["duration"] else 0
    progress_bar(surf, pygame.Rect(x, 186, 420, 6), frac)
    text(surf, _fmt(m["elapsed"]), 15, (x, 200), alpha=170, weight="bold")
    text(surf, "-" + _fmt(m["duration"] - m["elapsed"]), 15, (x + 420, 200),
         anchor="topright", alpha=170, weight="bold")

    xs = [376, 461, 546, 631, 716]
    sizes = {"shuffle": 30, "prev": 34, "play": 44, "next": 34, "repeat": 32}
    for i, b in enumerate(BUTTONS):
        c = (xs[i], 268)
        if i == st["sel"]:
            circle(surf, *c, 36, (255, 255, 255, 55))
        name = ("pause" if m["playing"] else "play") if b == "play" else b
        active = (b == "shuffle" and m["random"]) or (b == "repeat" and m["repeat"])
        dim = b in ("shuffle", "repeat") and not active
        blit_icon(surf, name, sizes[b], c, alpha=120 if dim else 255)
        if active:
            circle(surf, c[0], c[1] + 24, 2, WHITE)

    vy = 340
    blit_icon(surf, "spk_low", 18, (x + 8, vy), alpha=190)
    progress_bar(surf, pygame.Rect(x + 28, vy - 3, 360, 6), m["volume"] / 100)
    blit_icon(surf, "spk_high", 20, (x + 412, vy), alpha=190)
    page_dots(surf, st, screen_count)
