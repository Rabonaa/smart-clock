"""Éléments réutilisés par plusieurs écrans."""
import math

import pygame

from ui.drawing import (_cache, blit_icon, circle, font, gradient, rounded_gradient, rrect, text)
from ui.theme import APP_COLORS, GREEN, LABEL_COLOR, ORANGE, SKIES, W, H, WHITE

def progress_bar(surf, rect, frac):
    surf.blit(rrect(rect.w, rect.h, rect.h // 2, (255, 255, 255, 70)), rect.topleft)
    fw = max(rect.h, int(rect.w * frac))
    surf.blit(rrect(fw, rect.h, rect.h // 2, WHITE), rect.topleft)


def vinyl(d):
    """Disque vinyle (icône originale), mis en cache par taille."""
    key = ("vinyl", d)
    if key not in _cache:
        k = 3
        S = d * k
        c = S // 2
        s = pygame.Surface((S, S), pygame.SRCALPHA)
        s.fill((24, 24, 38, 0))
        pygame.draw.circle(s, (24, 24, 38), (c, c), c)
        for f in (0.9, 0.8, 0.7, 0.6):  # sillons
            pygame.draw.circle(s, (54, 54, 78), (c, c), int(c * f), max(1, k))
        sheen = pygame.Surface((S, S), pygame.SRCALPHA)  # reflets qui montrent la rotation
        for a0 in (0.35, 0.35 + math.pi):
            pts = [(c, c)] + [(c + c * math.cos(a0 + i * 0.05), c + c * math.sin(a0 + i * 0.05))
                              for i in range(11)]
            pygame.draw.polygon(sheen, (255, 255, 255, 38), pts)
        s.blit(sheen, (0, 0))
        pygame.draw.circle(s, LABEL_COLOR, (c, c), int(c * 0.34))
        pygame.draw.circle(s, (255, 196, 90), (c, c), int(c * 0.34), max(1, k))
        pygame.draw.circle(s, (24, 24, 38), (c, c), int(c * 0.07))
        _cache[key] = pygame.transform.smoothscale(s, (d, d))
    return _cache[key]


def album_art(surf, rect, r, angle=0.0):
    surf.blit(rrect(rect.w, rect.h, r, (0, 0, 0, 60)), (rect.x, rect.y + 6))  # ombre
    surf.blit(rounded_gradient(rect.w, rect.h, r, *APP_COLORS), rect.topleft)
    disc = pygame.transform.rotozoom(vinyl(int(rect.w * 0.68)), -angle, 1)
    surf.blit(disc, disc.get_rect(center=rect.center))


def toggle_switch(surf, x, y, on):
    surf.blit(rrect(50, 30, 15, GREEN if on else (255, 255, 255, 70)), (x, y))
    circle(surf, x + (35 if on else 15), y + 15, 13, WHITE)


def background(surf, st):
    """Ciel en dégradé, avec fondu quand la météo change."""
    cur = gradient(W, H, *SKIES[st["sky"]])
    if st["fade"] < 1 and st["prev_sky"]:
        surf.blit(gradient(W, H, *SKIES[st["prev_sky"]]), (0, 0))
        cur.set_alpha(int(255 * st["fade"]))
        surf.blit(cur, (0, 0))
        cur.set_alpha(None)
    else:
        surf.blit(cur, (0, 0))


def status_bar(surf, st):
    blit_icon(surf, "bell", 18, (40, 30), alpha=255 if st["alarm_on"] else 120)
    text(surf, st["alarm_label"], 20, (54, 30), anchor="midleft", weight="bold",
         alpha=255 if st["alarm_on"] else 140)
    x, y = 724, 21
    bat = st["battery"]
    if bat is not None:  # batterie façon iOS
        pct = bat["percent"]
        fill = (255, 69, 58) if pct <= 20 and not bat["charging"] else (GREEN if bat["charging"] else WHITE)
        surf.blit(rrect(36, 18, 6, (255, 255, 255, 140), 2), (x, y))
        surf.blit(rrect(max(3, int(26 * pct / 100)), 10, 3, fill), (x + 5, y + 4))
        surf.blit(rrect(3, 7, 1, (255, 255, 255, 140)), (x + 37, y + 6))
        label = f"{pct}%" + (" +" if bat["charging"] else "")
        text(surf, label, 18, (x - 6, 30), anchor="midright", weight="bold")
        x -= 70
    if st["net"].get("bt"):
        text(surf, "BT", 18, (x - 6, 30), anchor="midright", weight="bold")


def page_dots(surf, st, count, y=452):
    for i in range(count):
        a = 255 if i == st["screen"] else 90
        circle(surf, W // 2 - 8 * (count - 1) + i * 16, y, 4, (255, 255, 255, a))


def island(surf, st, t):
    """Pastille noire façon Dynamic Island pour les notifications."""
    msg, until = st["toast"]
    if not msg or t >= until:
        return
    w = font(18, "bold").size(msg)[0] + 60
    r = pygame.Rect(0, 0, w, 40)
    r.midtop = (W // 2, 10)
    surf.blit(rrect(r.w, r.h, 20, (0, 0, 0)), r.topleft)
    circle(surf, r.x + 22, r.centery, 5, ORANGE)
    text(surf, msg, 18, (r.x + 38, r.centery), anchor="midleft", weight="bold")


def hold_ring(surf, frac, seconds_left, label):
    """Anneau de progression (appui long)."""
    cx, cy = W // 2, H // 2 - 10
    surf.blit(rrect(W, H, 0, (0, 0, 0, 90)), (0, 0))
    circle(surf, cx, cy, 78, (0, 0, 0, 170))
    k, R, lw = 3, 58, 7
    S = (R + lw) * 2 * k
    ring = pygame.Surface((S, S), pygame.SRCALPHA)
    ring.fill((255, 255, 255, 0))
    c = S // 2
    for i in range(120):
        a = i / 120 * 2 * math.pi
        col = WHITE if i <= frac * 120 else (255, 255, 255, 50)
        pygame.draw.circle(ring, col, (c + R * k * math.sin(a), c - R * k * math.cos(a)), lw * k // 2)
    ring = pygame.transform.smoothscale(ring, (S // k, S // k))
    surf.blit(ring, ring.get_rect(center=(cx, cy)))
    text(surf, str(seconds_left), 40, (cx, cy), anchor="center", weight="bold")
    text(surf, label, 18, (cx, cy + 96), anchor="center", weight="bold")


def dim(surf, brightness):
    """Luminosité logicielle : assombrit l'image (brightness en %)."""
    if brightness < 100:
        surf.blit(rrect(W, H, 0, (0, 0, 0, int((100 - brightness) * 2.3))), (0, 0))
