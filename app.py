"""Application : relie les services (données) aux écrans (affichage) et gère les actions."""
from datetime import datetime

from services import config as config_mod
from services.alarm import AlarmService
from services.battery import BatteryService
from services.music import MusicService
from services.system import SystemService, shutdown
from services.weather import WeatherService
from ui import screen_alarm, screen_main, screen_music, screen_night, screen_settings
from ui.weather_fx import Ambient
from ui.widgets import background, dim, hold_ring, island

SCREENS = ["main", "music", "night"]
HOLD_SETTINGS = 10.0   # secondes d'appui sur Mode pour ouvrir les réglages
HOLD_SHOW_RING = 1.0   # l'anneau apparaît après 1 s
LOW_BATTERY = 20
SHUTDOWN_BATTERY = 5


def in_window(now, start, end):
    """True si l'heure actuelle est dans la plage start-end (qui peut passer minuit)."""
    cur = now.strftime("%H:%M")
    return start <= cur or cur < end if start > end else start <= cur < end


class App:
    def __init__(self, config_path, on_pi=False):
        self.config_path = config_path
        self.on_pi = on_pi
        self.cfg = config_mod.load(config_path)
        self.weather = WeatherService(self.cfg)
        self.music = MusicService(self.cfg)
        self.music.set_volume(self.cfg["volume"])
        self.battery = BatteryService(self.cfg)
        self.system = SystemService()
        self.alarm = AlarmService(self.cfg, self.music)
        self.amb = Ambient()
        self.t = 0.0
        self.hold_start = None
        self.wake_until = 0.0
        self.save_at = None
        self.low_battery_warned = False
        self.shutting_down = False
        self.st = {
            "screen": 0, "sel": 2, "toast": ("", 0.0), "disc": 0.0,
            "sky": "clear", "prev_sky": None, "fade": 1.0,
            "in_settings": False, "settings": {"sel": 0, "editing": False, "scroll": 0.0},
            "cfg": self.cfg,
        }

    # ---------- utilitaires ----------
    def toast(self, msg):
        self.st["toast"] = (msg, self.t + 1.6)

    def save_soon(self):
        self.save_at = self.t + 3  # on regroupe les écritures

    def save_now(self):
        config_mod.save(self.config_path, self.cfg)
        self.save_at = None

    # ---------- actions ----------
    def handle(self, action):
        now = datetime.now()
        self.wake_until = self.t + self.cfg["night_mode"]["wake_seconds"]

        # alarme qui sonne (ou snooze en cours) : priorité absolue
        if self.alarm.ringing or self.alarm.snooze_until:
            if action == "snooze" and self.alarm.ringing:
                self.alarm.snooze(now)
                self.toast(f"Snooze - {self.cfg['snooze_minutes']} min")
                return
            if action == "stop":
                self.alarm.stop()
                self.toast("Alarm off")
                return
            if self.alarm.ringing:
                return  # les autres boutons ne font rien pendant la sonnerie

        if action == "test_alarm":
            self.alarm.ring(now)
            return
        if action == "demo_weather":
            self.weather.next_demo()
            self.toast("Demo weather")
            return
        if action == "mode_down":
            if not self.st["in_settings"]:
                self.hold_start = self.t
            return
        if action == "mode_up":
            if self.hold_start is not None and self.t - self.hold_start < HOLD_SHOW_RING:
                self.st["screen"] = (self.st["screen"] + 1) % len(SCREENS)
            self.hold_start = None
            return
        if self.st["in_settings"]:
            self.settings_action(action)
            return

        screen = SCREENS[self.st["screen"]]
        if action == "next_screen":
            self.st["screen"] = (self.st["screen"] + 1) % len(SCREENS)
        elif screen == "music":
            if action in ("cw", "ccw"):
                self.st["sel"] = (self.st["sel"] + (1 if action == "cw" else -1)) % len(screen_music.BUTTONS)
            elif action == "ok":
                self.press_music(screen_music.BUTTONS[self.st["sel"]])
            elif action == "back":
                self.st["screen"] = 0
        else:
            if action in ("cw", "ccw"):
                vol = self.music.state["volume"] + (5 if action == "cw" else -5)
                self.music.set_volume(vol)
                self.cfg["volume"] = self.music.state["volume"]
                self.save_soon()
                self.toast(f"Volume {self.music.state['volume']}%")
            elif action == "ok":
                self.music.play_pause()
            elif action == "back":
                self.music.next()

    def press_music(self, b):
        if b == "play":
            self.music.play_pause()
        elif b == "next":
            self.music.next()
        elif b == "prev":
            self.music.prev()
        elif b == "repeat":
            self.toast("Repeat on" if self.music.toggle_repeat() else "Repeat off")
        elif b == "shuffle":
            self.toast("Shuffle on" if self.music.toggle_random() else "Shuffle off")

    def open_settings(self):
        self.st["in_settings"] = True
        self.st["settings"] = {"sel": 0, "editing": False, "scroll": 0.0}
        self.hold_start = None

    def settings_action(self, action):
        ss = self.st["settings"]
        path, label, kind = screen_settings.ROWS[ss["sel"]]
        view = self.view()
        if action in ("cw", "ccw"):
            d = 1 if action == "cw" else -1
            if not ss["editing"]:
                ss["sel"] = (ss["sel"] + d) % len(screen_settings.ROWS)
            elif kind == "time":
                h, m = map(int, screen_settings.get_value(view, path).split(":"))
                total = (h * 60 + m + d * 5) % (24 * 60)
                screen_settings.set_value(self.cfg, path, f"{total // 60:02d}:{total % 60:02d}")
            elif kind == "num":
                lo, hi, step, _ = screen_settings.NUM_RANGES[path]
                v = screen_settings.get_value(view, path) + d * step
                screen_settings.set_value(self.cfg, path, max(lo, min(hi, v)))
        elif action == "ok":
            if kind == "toggle":
                screen_settings.set_value(self.cfg, path, not screen_settings.get_value(view, path))
            elif kind in ("time", "num"):
                ss["editing"] = not ss["editing"]
            elif path == ("net", "ssid"):
                self.toast("Wi-Fi: use the setup hotspot or SSH")
            elif path == ("net", "bt"):
                self.toast("Pair speakers with bluetoothctl")
        elif action == "back":
            if ss["editing"]:
                ss["editing"] = False
            else:
                self.st["in_settings"] = False
                self.save_now()
                self.toast("Settings saved")

    # ---------- mise à jour ----------
    def update(self, dt):
        self.t += dt
        now = datetime.now()
        if self.hold_start is not None and self.t - self.hold_start >= HOLD_SETTINGS:
            self.open_settings()
        self.music.update(dt)
        self.battery.update()
        self.alarm.update(now)
        if self.music.state["playing"]:
            self.st["disc"] = (self.st["disc"] + 50 * dt) % 360

        sky = self.weather.get()["key"]
        if sky != self.st["sky"]:
            self.st["prev_sky"], self.st["sky"], self.st["fade"] = self.st["sky"], sky, 0.0
        self.st["fade"] = min(1.0, self.st["fade"] + dt / 0.6)
        self.amb.set(sky)
        self.amb.update(dt, self.t)

        if self.save_at is not None and self.t >= self.save_at:
            self.save_now()
        self._check_battery()

    def _check_battery(self):
        bat = self.battery.get()
        if bat is None or bat["charging"]:
            self.low_battery_warned = False
            return
        if bat["percent"] <= LOW_BATTERY and not self.low_battery_warned:
            self.low_battery_warned = True
            self.toast("Low battery")
        if bat["percent"] <= SHUTDOWN_BATTERY and self.on_pi and not self.shutting_down:
            self.shutting_down = True
            self.save_now()
            shutdown()

    # ---------- affichage ----------
    def view(self):
        """État complet passé aux écrans."""
        a = self.cfg["alarm"]
        st = self.st
        st.update({
            "now": datetime.now(), "weather": self.weather.get(), "music": dict(self.music.state),
            "battery": self.battery.get(), "net": self.system.get(),
            "alarm_on": a["enabled"], "alarm_label": a["time"] if a["enabled"] else "Off",
        })
        if self.alarm.snooze_until:
            st["alarm_on"] = True
            st["alarm_label"] = "Snooze " + self.alarm.snooze_until.strftime("%H:%M")
        return st

    def render(self, surf):
        st = self.view()
        t = self.t
        nm = self.cfg["night_mode"]
        auto_night = (nm["auto"] and in_window(st["now"], nm["start"], nm["end"])
                      and t > self.wake_until and not st["in_settings"])
        if self.alarm.ringing:
            background(surf, st)
            self.amb.draw(surf, t)
            screen_alarm.draw(surf, st, t)
        elif st["in_settings"]:
            background(surf, st)
            self.amb.draw(surf, t)
            screen_settings.draw(surf, st)
        elif SCREENS[st["screen"]] == "night" or auto_night:
            screen_night.draw(surf, st, t)
        else:
            background(surf, st)
            self.amb.draw(surf, t)
            if SCREENS[st["screen"]] == "main":
                screen_main.draw(surf, st, t, self.amb, len(SCREENS))
            else:
                screen_music.draw(surf, st, t, len(SCREENS))
        if not self.alarm.ringing:
            dim(surf, self.cfg["brightness"])
        if self.hold_start is not None and not st["in_settings"]:
            held = t - self.hold_start
            if held >= HOLD_SHOW_RING:
                left = max(1, int(HOLD_SETTINGS - held + 0.999))
                hold_ring(surf, min(1.0, held / HOLD_SETTINGS), left, "Hold to open settings")
        island(surf, st, t)
