"""Écran affiché quand l'alarme sonne."""
import math

from ui.drawing import blit_icon, circle, rrect, text
from ui.theme import ORANGE, W, H


def draw(surf, st, t):
    surf.blit(rrect(W, H, 0, (0, 0, 0, 110)), (0, 0))
    now = st["now"]
    pulse = (math.sin(t * 4) + 1) / 2
    cx, cy = W // 2, 150
    circle(surf, cx, cy, 44 + 10 * pulse, (255, 159, 10, int(60 + 60 * pulse)))
    circle(surf, cx, cy, 40, ORANGE)
    blit_icon(surf, "bell", 40, (cx, cy))
    text(surf, now.strftime("%H:%M"), 120, (cx, 210), anchor="midtop", weight="light")
    text(surf, "Alarm", 28, (cx, 340), anchor="midtop", weight="bold")
    text(surf, "Press snooze to sleep a bit more  -  hold it to stop", 18, (cx, 386),
         anchor="midtop", alpha=200)
