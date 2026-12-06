"""Écran de réglages caché (Mode maintenu 10 s)."""
import pygame

from ui.drawing import font, rrect, text
from ui.theme import ORANGE, W, H
from ui.widgets import toggle_switch

# (chemin dans config, libellé, type)
GROUPS = [
    ("ALARM", [(("alarm", "time"), "Alarm", "time"),
               (("alarm", "enabled"), "Enabled", "toggle"),
               (("snooze_minutes",), "Snooze", "num"),
               (("alarm", "volume"), "Alarm volume", "num")]),
    ("DISPLAY", [(("brightness",), "Brightness", "num"),
                 (("night_mode", "auto"), "Auto night mode", "toggle")]),
    ("CONNECTIONS", [(("net", "ssid"), "Wi-Fi", "info"),
                     (("net", "bt"), "Bluetooth", "info"),
                     (("city", "name"), "Location", "info")]),
    ("ABOUT", [(("battery",), "Battery", "info"),
               (("net", "ip"), "IP address", "info")]),
]
ROWS = [row for _, rows in GROUPS for row in rows]
NUM_RANGES = {  # chemin : (min, max, pas, format)
    ("snooze_minutes",): (1, 30, 1, "{} min"),
    ("alarm", "volume"): (0, 100, 10, "{}%"),
    ("brightness",): (10, 100, 10, "{}%"),
}


def get_value(st, path):
    if path[0] == "net":
        return st["net"].get(path[1]) or "-"
    if path[0] == "battery":
        b = st["battery"]
        return "-" if b is None else f"{b['percent']}%" + (" (charging)" if b["charging"] else "")
    v = st["cfg"]
    for p in path:
        v = v[p]
    return v


def set_value(cfg, path, value):
    d = cfg
    for p in path[:-1]:
        d = d[p]
    d[path[-1]] = value


def value_text(st, path, kind):
    v = get_value(st, path)
    if kind == "num":
        return NUM_RANGES[path][3].format(v)
    return str(v)


def draw(surf, st):
    ss = st["settings"]
    surf.blit(rrect(W, H, 0, (0, 0, 0, 120)), (0, 0))
    ROW, GAP, TITLE_H = 46, 18, 26
    groups, y = [], 0
    for title, rows in GROUPS:
        groups.append((title, rows, y))
        y += TITLE_H + len(rows) * ROW + GAP
    total = y
    sel_path = ROWS[ss["sel"]][0]
    sel_y = next(gy + TITLE_H + i * ROW for _, rows, gy in groups
                 for i, row in enumerate(rows) if row[0] == sel_path)
    target = max(0, min(sel_y - 160, total - (H - 90)))
    ss["scroll"] += (target - ss["scroll"]) * 0.3

    text(surf, "Settings", 34, (40, 22), weight="bold")
    top = 78 - int(ss["scroll"])
    surf.set_clip(pygame.Rect(0, 70, W, H - 70))
    x, w = 40, 720
    for title, rows, gy in groups:
        text(surf, title, 14, (x + 16, top + gy + 4), weight="bold", alpha=160)
        cy = top + gy + TITLE_H
        surf.blit(rrect(w, len(rows) * ROW, 16, (255, 255, 255, 46)), (x, cy))
        for i, (path, label, kind) in enumerate(rows):
            ry = cy + i * ROW
            if i > 0:
                surf.blit(rrect(w - 40, 1, 0, (255, 255, 255, 40)), (x + 20, ry))
            selected = path == sel_path
            if selected:
                surf.blit(rrect(w - 8, ROW - 6, 12, (255, 255, 255, 50)), (x + 4, ry + 3))
            text(surf, label, 20, (x + 20, ry + ROW // 2), anchor="midleft")
            right = x + w - 20
            if kind == "toggle":
                toggle_switch(surf, right - 50, ry + 8, get_value(st, path))
                continue
            val = value_text(st, path, kind)
            if selected and ss["editing"]:
                tw = font(20, "bold").size(val)[0] + 28
                surf.blit(rrect(tw, 30, 15, ORANGE), (right - tw, ry + 8))
                text(surf, val, 20, (right - tw // 2, ry + ROW // 2), anchor="center", weight="bold")
            else:
                if path in (("net", "ssid"), ("net", "bt")):
                    text(surf, ">", 20, (right, ry + ROW // 2), anchor="midright", alpha=110, weight="bold")
                    right -= 22
                text(surf, val, 20, (right, ry + ROW // 2), anchor="midright", alpha=170)
    surf.set_clip(None)
