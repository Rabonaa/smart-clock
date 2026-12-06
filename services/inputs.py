"""Entrées : boutons GPIO sur la Pi, clavier sur PC. Les deux produisent les mêmes actions.

Actions :
  mode_down / mode_up  bouton Mode (appui court = écran suivant, 10 s = réglages)
  back                 bouton Retour
  ok                   clic de l'encodeur
  cw / ccw             rotation de l'encodeur (sens horaire / antihoraire)
  snooze / stop        bouton Snooze (appui court / appui long 2 s)
Raccourcis PC uniquement : next_screen (TAB), demo_weather (W), test_alarm (A).
"""
import queue

import pygame

KEYS_DOWN = {
    pygame.K_m: "mode_down", pygame.K_TAB: "next_screen", pygame.K_BACKSPACE: "back",
    pygame.K_RETURN: "ok", pygame.K_KP_ENTER: "ok",
    pygame.K_UP: "cw", pygame.K_RIGHT: "cw", pygame.K_DOWN: "ccw", pygame.K_LEFT: "ccw",
    pygame.K_SPACE: "snooze", pygame.K_x: "stop",
    pygame.K_w: "demo_weather", pygame.K_a: "test_alarm",
}
KEYS_UP = {pygame.K_m: "mode_up"}
SNOOZE_HOLD = 2.0


class Inputs:
    def __init__(self, cfg):
        self.q = queue.Queue()  # les callbacks GPIO arrivent depuis d'autres threads
        self.devices = []
        self.gpio = False
        g = cfg["gpio"]
        if g["enabled"]:
            try:
                self._setup_gpio(g)
                self.gpio = True
                print("[inputs] boutons GPIO actifs")
            except Exception as e:
                print(f"[inputs] GPIO indisponible ({e.__class__.__name__}) : clavier uniquement")

    def _setup_gpio(self, g):
        from gpiozero import Button, RotaryEncoder

        push = self.q.put
        mode = Button(g["mode"], bounce_time=0.03)
        mode.when_pressed = lambda: push("mode_down")
        mode.when_released = lambda: push("mode_up")

        back = Button(g["back"], bounce_time=0.05)
        back.when_pressed = lambda: push("back")

        enc_btn = Button(g["enc_button"], bounce_time=0.05)
        enc_btn.when_pressed = lambda: push("ok")

        enc = RotaryEncoder(g["enc_a"], g["enc_b"], max_steps=0)
        cw, ccw = ("ccw", "cw") if g["encoder_invert"] else ("cw", "ccw")
        enc.when_rotated_clockwise = lambda: push(cw)
        enc.when_rotated_counter_clockwise = lambda: push(ccw)

        snooze = Button(g["snooze"], bounce_time=0.03, hold_time=SNOOZE_HOLD)
        held = {"v": False}

        def on_held():
            held["v"] = True
            push("stop")

        def on_released():
            if not held["v"]:
                push("snooze")
            held["v"] = False

        snooze.when_held = on_held
        snooze.when_released = on_released
        self.devices = [mode, back, enc_btn, enc, snooze]  # garder les références

    def feed(self, ev):
        """Traduit un événement clavier pygame en action."""
        if ev.type == pygame.KEYDOWN and ev.key in KEYS_DOWN:
            self.q.put(KEYS_DOWN[ev.key])
        elif ev.type == pygame.KEYUP and ev.key in KEYS_UP:
            self.q.put(KEYS_UP[ev.key])

    def poll(self):
        while True:
            try:
                yield self.q.get_nowait()
            except queue.Empty:
                return
