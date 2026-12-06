"""Réveil - point d'entrée.

Sur PC :  python main.py                 (fenêtre 800x480, clavier)
Sur Pi :  python3 main.py --fullscreen   (lancé automatiquement par le service systemd)

Touches PC : M (court = écran suivant, 10 s = réglages), TAB écran suivant,
haut/droite et bas/gauche = encodeur, ENTRÉE = clic, RETOUR ARRIÈRE = Retour,
ESPACE = snooze, X = stop alarme, A = tester l'alarme, W = météo de démo, ÉCHAP = quitter.
"""
import os
import platform
import sys

import pygame

from app import App
from services.inputs import Inputs
from ui.theme import FPS, H, W

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    os.chdir(HERE)
    fullscreen = "--fullscreen" in sys.argv
    on_pi = platform.machine().startswith(("arm", "aarch64"))

    pygame.init()
    if fullscreen:
        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(False)
    else:
        screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Reveil")
    # on dessine toujours en 800x480 ; si l'écran a une autre résolution, on agrandit
    canvas = screen if screen.get_size() == (W, H) else pygame.Surface((W, H)).convert()

    app = App(os.path.join(HERE, "config.json"), on_pi=on_pi)
    inputs = Inputs(app.cfg)
    clock = pygame.time.Clock()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
            else:
                inputs.feed(ev)
        for action in inputs.poll():
            app.handle(action)
        app.update(dt)
        app.render(canvas)
        if canvas is not screen:
            pygame.transform.scale(canvas, screen.get_size(), screen)
        pygame.display.flip()

    app.save_now()
    pygame.quit()


if __name__ == "__main__":
    main()
