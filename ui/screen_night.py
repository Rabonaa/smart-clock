"""Écran de nuit : heure seule en rouge sombre, légèrement décalée chaque minute."""
from ui.drawing import blit_icon, text
from ui.theme import NIGHT_RED, W


def draw(surf, st, t):
    surf.fill((0, 0, 0))
    now = st["now"]
    sh = (now.minute % 5 - 2) * 6  # décalage anti-marquage
    text(surf, now.strftime("%H:%M"), 190, (W // 2 + sh, 96 + sh), anchor="midtop", weight="light",
         color=NIGHT_RED)
    text(surf, f"{now:%A} {now.day} {now:%B}", 26, (W // 2 + sh, 300 + sh), anchor="midtop",
         color=NIGHT_RED, alpha=150)
    if st["alarm_on"]:
        blit_icon(surf, "bell", 16, (W // 2 - 30 + sh, 352 + sh), color=NIGHT_RED, alpha=150)
        text(surf, st["alarm_label"], 20, (W // 2 - 18 + sh, 352 + sh), anchor="midleft",
             color=NIGHT_RED, alpha=150)
