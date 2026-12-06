"""Kit graphique : polices, formes arrondies lissées, dégradés, icônes vectorielles.

Toutes les formes sont dessinées en x3 puis réduites (anti-aliasing) et mises en cache.
"""
import os

import pygame

from ui.theme import WHITE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache = {}
_fonts = {}

FONT_CANDIDATES = {
    "light": "sfprodisplay,helveticaneue,segoeuilight,segoeui,inter,roboto,dejavusans,arial",
    "regular": "sfprotext,sfprodisplay,helveticaneue,segoeui,inter,roboto,dejavusans,arial",
    "bold": "sfprodisplay,helveticaneue,segoeuisemibold,segoeui,inter,roboto,dejavusans,arial",
}


def font(size, weight="regular"):
    key = (size, weight)
    if key not in _fonts:
        try:
            local = os.path.join(ROOT, "font.ttf")
        except NameError:
            local = "font.ttf"
        if os.path.exists(local):
            f = pygame.font.Font(local, size)
            f.set_bold(weight == "bold")
        else:
            f = pygame.font.SysFont(FONT_CANDIDATES[weight], size, bold=(weight == "bold"))
        _fonts[key] = f
    return _fonts[key]


def text(surf, s, size, pos, anchor="topleft", weight="regular", alpha=255, color=WHITE):
    img = font(size, weight).render(s, True, color)
    if alpha < 255:
        img.set_alpha(alpha)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def rrect(w, h, r, color, width=0):
    """Rectangle arrondi anti-aliasé, mis en cache."""
    key = ("rr", w, h, r, color, width)
    if key not in _cache:
        k = 3
        s = pygame.Surface((w * k, h * k), pygame.SRCALPHA)
        s.fill(tuple(color[:3]) + (0,))  # évite un liseré sombre sur les bords
        pygame.draw.rect(s, color, (0, 0, w * k, h * k), width * k, border_radius=r * k)
        _cache[key] = pygame.transform.smoothscale(s, (w, h))
    return _cache[key]


def card(surf, rect, r=26, alpha=46):
    """Carte « verre dépoli » façon widget iOS."""
    surf.blit(rrect(rect.w, rect.h, r, (255, 255, 255, alpha)), rect.topleft)
    surf.blit(rrect(rect.w, rect.h, r, (255, 255, 255, 40), 1), rect.topleft)


def _smooth_shape(key, w, h, draw):
    """Dessine une forme en x3 puis la réduit (lissage compatible navigateur)."""
    if key not in _cache:
        k = 3
        s = pygame.Surface((w * k, h * k), pygame.SRCALPHA)
        draw(s, k)
        _cache[key] = pygame.transform.smoothscale(s, (w, h))
    return _cache[key]


def _blit_alpha(surf, img, center, alpha):
    if alpha < 255:
        img.set_alpha(alpha)
    surf.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))
    if alpha < 255:
        img.set_alpha(255)


def circle(surf, x, y, r, color):
    r = max(1, int(r))
    rgb, a = tuple(color[:3]), (color[3] if len(color) == 4 else 255)
    img = _smooth_shape(("ci", r, rgb), 2 * r + 2, 2 * r + 2,
                        lambda s, k: (s.fill(rgb + (0,)), pygame.draw.circle(s, rgb, ((r + 1) * k, (r + 1) * k), r * k)))
    _blit_alpha(surf, img, (x, y), a)


def ellipse(surf, x, y, rx, ry, color):
    rx, ry = max(1, int(rx)), max(1, int(ry))
    rgb, a = tuple(color[:3]), (color[3] if len(color) == 4 else 255)
    img = _smooth_shape(("el", rx, ry, rgb), 2 * rx + 2, 2 * ry + 2,
                        lambda s, k: (s.fill(rgb + (0,)), pygame.draw.ellipse(s, rgb, (k, k, 2 * rx * k, 2 * ry * k))))
    _blit_alpha(surf, img, (x, y), a)


def gradient(w, h, c1, c2, diagonal=False):
    key = ("gr", w, h, c1, c2, diagonal)
    if key not in _cache:
        if diagonal:
            base = pygame.Surface((2, 2))
            mid = tuple((a + b) // 2 for a, b in zip(c1, c2))
            base.set_at((0, 0), c1)
            base.set_at((1, 0), mid)
            base.set_at((0, 1), mid)
            base.set_at((1, 1), c2)
            g = pygame.transform.smoothscale(base, (w, h))
        else:
            col = pygame.Surface((1, h))
            for y in range(h):
                f = y / (h - 1)
                col.set_at((0, y), tuple(int(a + (b - a) * f) for a, b in zip(c1, c2)))
            g = pygame.transform.scale(col, (w, h))
        _cache[key] = g.convert()
    return _cache[key]


def rounded_gradient(w, h, r, c1, c2):
    key = ("rg", w, h, r, c1, c2)
    if key not in _cache:
        g = gradient(w, h, c1, c2, diagonal=True).convert_alpha()
        g.blit(rrect(w, h, r, (255, 255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        _cache[key] = g
    return _cache[key]


def icon(name, size, color=WHITE):
    key = ("ic", name, size, color)
    if key in _cache:
        return _cache[key]
    S = size * 3
    s = pygame.Surface((S, S), pygame.SRCALPHA)

    def P(*pts):
        return [(int(x * S), int(y * S)) for x, y in pts]

    lw = max(3, int(S * 0.11))
    if name == "play":
        pygame.draw.polygon(s, color, P((0.24, 0.12), (0.24, 0.88), (0.88, 0.5)))
    elif name == "pause":
        for x0 in (0.2, 0.58):
            pygame.draw.rect(s, color, (int(x0 * S), int(0.12 * S), int(0.22 * S), int(0.76 * S)),
                             border_radius=int(0.06 * S))
    elif name in ("next", "prev"):
        pygame.draw.polygon(s, color, P((0.06, 0.2), (0.06, 0.8), (0.5, 0.5)))
        pygame.draw.polygon(s, color, P((0.48, 0.2), (0.48, 0.8), (0.92, 0.5)))
        if name == "prev":
            s = pygame.transform.flip(s, True, False)
    elif name == "repeat":
        pygame.draw.rect(s, color, P((0.1, 0.28))[0] + (int(0.8 * S), int(0.46 * S)), lw,
                         border_radius=int(0.2 * S))
        pygame.draw.polygon(s, color, P((0.5, 0.12), (0.5, 0.44), (0.72, 0.28)))
    elif name == "shuffle":
        pygame.draw.line(s, color, *P((0.08, 0.28), (0.72, 0.72)), lw)
        pygame.draw.line(s, color, *P((0.08, 0.72), (0.72, 0.28)), lw)
        pygame.draw.polygon(s, color, P((0.68, 0.14), (0.68, 0.42), (0.94, 0.28)))
        pygame.draw.polygon(s, color, P((0.68, 0.58), (0.68, 0.86), (0.94, 0.72)))
    elif name == "note":
        pygame.draw.circle(s, color, P((0.34, 0.74))[0], int(0.15 * S))
        pygame.draw.rect(s, color, (int(0.42 * S), int(0.16 * S), int(0.08 * S), int(0.58 * S)))
        pygame.draw.polygon(s, color, P((0.46, 0.16), (0.8, 0.26), (0.8, 0.4), (0.46, 0.3)))
    elif name == "bell":
        pygame.draw.polygon(s, color, P((0.24, 0.72), (0.3, 0.36), (0.5, 0.16), (0.7, 0.36), (0.76, 0.72)))
        pygame.draw.circle(s, color, P((0.5, 0.36))[0], int(0.2 * S))
        pygame.draw.rect(s, color, (int(0.14 * S), int(0.66 * S), int(0.72 * S), int(0.1 * S)),
                         border_radius=int(0.05 * S))
        pygame.draw.circle(s, color, P((0.5, 0.86))[0], int(0.08 * S))
    elif name in ("spk_low", "spk_high"):
        pygame.draw.rect(s, color, (int(0.08 * S), int(0.38 * S), int(0.18 * S), int(0.24 * S)))
        pygame.draw.polygon(s, color, P((0.24, 0.38), (0.5, 0.16), (0.5, 0.84), (0.24, 0.62)))
        arcs = (0.18,) if name == "spk_low" else (0.18, 0.32)
        for a in arcs:
            r = pygame.Rect(0, 0, int(a * 2 * S), int(a * 2 * S))
            r.center = (int(0.52 * S), int(0.5 * S))
            pygame.draw.arc(s, color, r, -0.9, 0.9, max(2, lw // 2))
    s = pygame.transform.smoothscale(s, (size, size))
    _cache[key] = s
    return s


def blit_icon(surf, name, size, center, color=WHITE, alpha=255):
    img = icon(name, size, color)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    surf.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))
