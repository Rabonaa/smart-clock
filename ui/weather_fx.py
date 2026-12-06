"""Icônes météo animées et ambiance plein écran (pluie, neige, étoiles, nuages, soleil)."""
import math
import random

import pygame

from ui.drawing import _cache, circle, ellipse, rrect, _smooth_shape
from ui.theme import W, H, WHITE

def draw_cloud(surf, cx, cy, s, color=(250, 252, 255), shade=(196, 208, 228)):
    for col, dy in ((shade, 3 * s), (color, 0)):
        y = cy + dy
        circle(surf, cx - 19 * s, y + 2 * s, 15 * s, col)
        circle(surf, cx + 1 * s, y - 8 * s, 20 * s, col)
        circle(surf, cx + 19 * s, y + 1 * s, 16 * s, col)
        w, h = int(70 * s), int(17 * s)
        surf.blit(rrect(w, h, h // 2, col), (int(cx - 35 * s), int(y + 1 * s)))


def draw_sun(surf, cx, cy, s, t):
    pulse = 1 + 0.06 * math.sin(t * 2)
    for i, a in enumerate((30, 45, 70)):
        circle(surf, cx, cy, (30 - i * 5) * s * pulse, (255, 200, 60, a))
    circle(surf, cx, cy, 18 * s, (255, 204, 0))
    circle(surf, cx - 4 * s, cy - 4 * s, 9 * s, (255, 224, 90))


def moon_surface(size):
    key = ("moon", size)
    if key not in _cache:
        k = 3
        S = size * k
        m = pygame.Surface((S, S), pygame.SRCALPHA)
        pygame.draw.circle(m, (250, 244, 214), (S // 2, S // 2), S // 2)
        pygame.draw.circle(m, (0, 0, 0, 0), (int(S * 0.72), int(S * 0.32)), int(S * 0.42))
        _cache[key] = pygame.transform.smoothscale(m, (size, size))
    return _cache[key]


def draw_moon(surf, cx, cy, s, t):
    m = moon_surface(int(46 * s))
    surf.blit(m, m.get_rect(center=(int(cx - 4 * s), int(cy))))
    for i, (dx, dy) in enumerate(((22, -20), (30, 6), (-30, -22))):
        a = int(140 + 110 * math.sin(t * 2.5 + i * 2))
        circle(surf, cx + dx * s, cy + dy * s, 2 * s, (255, 255, 255, max(0, a)))


def draw_precip(surf, cx, top, s, t, kind):
    for i in range(4):
        x = cx - 18 * s + i * 12 * s
        if kind == "snow":
            ph = (t * 0.5 + (0.0, 0.55, 0.25, 0.8)[i]) % 1
            x += math.sin(t * 2 + i) * 3 * s
            a = int(255 * (1 - ph * 0.8))
            circle(surf, x + s, top + ph * 24 * s + s, 4 * s, (120, 140, 180, a // 2))  # ombre
            circle(surf, x, top + ph * 24 * s, 4 * s, (255, 255, 255, a))
        else:
            ph = (t * 1.4 + (0.0, 0.55, 0.25, 0.8)[i]) % 1
            ellipse(surf, x, top + ph * 24 * s, 2 * s, 5 * s, (120, 190, 255, int(255 * (1 - ph))))


def draw_bolt(surf, cx, cy, s):
    pts = [(0, 0), (-8, 14), (-1, 14), (-5, 28), (10, 9), (3, 9), (7, 0)]
    w, h = int(20 * s) + 2, int(30 * s) + 2

    def draw(sf, k):
        sf.fill((255, 214, 10, 0))
        pygame.draw.polygon(sf, (255, 214, 10), [((x + 9) * s * k, (y + 1) * s * k) for x, y in pts])

    img = _smooth_shape(("bolt", round(s, 2)), w, h, draw)
    surf.blit(img, (int(cx - 9 * s), int(cy - 1 * s)))


def weather_icon(surf, cx, cy, s, key, t, flash=False):
    drift = math.sin(t * 0.9) * 3 * s
    if key == "clear":
        draw_sun(surf, cx, cy, s, t)
    elif key == "night":
        draw_moon(surf, cx, cy, s, t)
    elif key == "partly":
        draw_sun(surf, cx + 14 * s, cy - 12 * s, s * 0.85, t)
        draw_cloud(surf, cx - 6 * s + drift, cy + 8 * s, s)
    elif key == "cloudy":
        draw_cloud(surf, cx + 12 * s - drift, cy - 8 * s, s * 0.8, (186, 196, 214), (150, 162, 186))
        draw_cloud(surf, cx - 6 * s + drift, cy + 8 * s, s)
    elif key in ("rain", "snow"):
        draw_cloud(surf, cx + drift, cy - 8 * s, s)
        draw_precip(surf, cx + drift, cy + 14 * s, s, t, key)
    elif key == "storm":
        draw_cloud(surf, cx + drift, cy - 8 * s, s, (150, 160, 182), (110, 120, 146))
        draw_precip(surf, cx + drift, cy + 14 * s, s, t, "rain")
        if flash or (t % 1.6) < 0.35:
            draw_bolt(surf, cx + drift, cy + 10 * s, s)


def sprite(name):
    if name in _cache:
        return _cache[name]
    if name == "streak":
        s = pygame.Surface((2, 26), pygame.SRCALPHA)
        for y in range(26):
            s.set_at((0, y), (255, 255, 255, int(110 * y / 26)))
            s.set_at((1, y), (255, 255, 255, int(60 * y / 26)))
    elif name == "flake":
        s = pygame.Surface((10, 10), pygame.SRCALPHA)
        for r, a in ((5, 50), (3, 140), (2, 230)):
            pygame.draw.circle(s, (255, 255, 255, a), (5, 5), r)
    elif name == "star":
        s = pygame.Surface((4, 4), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 255, 255, 220), (2, 2), 2)
    elif name == "glow":
        R = 220
        s = pygame.Surface((R * 2, R * 2), pygame.SRCALPHA)
        for r in range(R, 0, -4):
            a = int(120 * (1 - r / R) ** 2)
            pygame.draw.circle(s, (255, 226, 140, a), (R, R), r)
    elif name == "softcloud":
        k = 4
        s = pygame.Surface((90 * k, 50 * k), pygame.SRCALPHA)
        for x, y, r in ((24, 32, 16), (45, 22, 22), (66, 31, 17)):
            pygame.draw.circle(s, WHITE, (x * k, y * k), r * k)
        pygame.draw.rect(s, WHITE, (8 * k, 30 * k, 74 * k, 18 * k), border_radius=9 * k)
        s = pygame.transform.smoothscale(s, (360, 200))
    _cache[name] = s
    return s


class Ambient:
    def __init__(self):
        self.kind = None
        self.parts = []
        self.clouds = []
        self.flash_until = 0.0

    def set(self, kind):
        if kind == self.kind:
            return
        self.kind = kind
        n = {"rain": 80, "storm": 100, "snow": 60, "night": 60}.get(kind, 0)
        self.parts = [[random.uniform(0, W), random.uniform(0, H), random.uniform(0.5, 1.0)] for _ in range(n)]
        nc = {"partly": 2, "cloudy": 4, "rain": 3, "storm": 3, "snow": 3}.get(kind, 0)
        self.clouds = [[random.uniform(-200, W), random.uniform(-40, 200), random.uniform(6, 14)] for _ in range(nc)]

    def update(self, dt, t):
        for p in self.parts:
            if self.kind in ("rain", "storm"):
                p[1] += 520 * p[2] * dt
                p[0] -= 30 * dt
            elif self.kind == "snow":
                p[1] += 40 * p[2] * dt
                p[0] += math.sin(t + p[2] * 10) * 16 * dt
            if p[1] > H or p[0] < -20:
                p[0], p[1] = random.uniform(0, W + 60), -30
        for c in self.clouds:
            c[0] += c[2] * dt
            if c[0] > W + 20:
                c[0] = -380
        if self.kind == "storm" and t > self.flash_until and random.random() < 0.15 * dt:
            self.flash_until = t + 0.12

    def flashing(self, t):
        return t < self.flash_until

    def draw(self, surf, t):
        if self.kind in ("clear", "partly"):
            g = sprite("glow")
            g.set_alpha(int(200 + 40 * math.sin(t * 0.8)) if self.kind == "clear" else 120)
            surf.blit(g, (W - 300, -260))
        for c in self.clouds:
            sc = sprite("softcloud")
            sc.set_alpha(40 if self.kind != "storm" else 22)
            surf.blit(sc, (int(c[0]), int(c[1])))
        if self.kind in ("rain", "storm"):
            img = sprite("streak")
            for p in self.parts:
                surf.blit(img, (int(p[0]), int(p[1])))
        elif self.kind == "snow":
            img = sprite("flake")
            for p in self.parts:
                surf.blit(img, (int(p[0]), int(p[1])))
        elif self.kind == "night":
            img = sprite("star")
            for p in self.parts:
                if p[1] < H * 0.7:
                    img.set_alpha(int(110 + 110 * math.sin(t * 1.5 + p[2] * 40)))
                    surf.blit(img, (int(p[0]), int(p[1])))
        if self.flashing(t):
            fl = pygame.Surface((W, H), pygame.SRCALPHA)
            fl.fill((255, 255, 255, 70))
            surf.blit(fl, (0, 0))
