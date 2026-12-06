"""Musique : pilote mpd (python-mpd2). Sans mpd (sur PC), un lecteur de démo prend le relais."""
import array
import math
import random
import time

try:
    from mpd import MPDClient
except ImportError:
    MPDClient = None

DEMO_TRACKS = [("Morning Light", "Lo-fi Beats", 185), ("Pixel Dreams", "Chiptune Club", 142),
               ("Slow Sunday", "Cafe Jazz", 204)]
BACKUP_PLAYLIST = "_before_alarm"


class Beeper:
    """Bip d'alarme de secours (fichier introuvable ou pas de mpd)."""

    def __init__(self):
        self.sound = None
        try:
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1)
            rate = 22050
            buf = array.array("h")
            for chunk in range(4):  # bip bip ... silence
                on = chunk in (0, 2)
                for i in range(int(rate * 0.15)):
                    buf.append(int(12000 * math.sin(2 * math.pi * 880 * i / rate)) if on else 0)
            buf.extend([0] * int(rate * 0.5))
            self.sound = pygame.mixer.Sound(buffer=buf.tobytes())
        except Exception as e:
            print(f"[beeper] audio indisponible : {e}")

    def start(self, volume):
        if self.sound:
            self.sound.set_volume(volume / 100)
            self.sound.play(loops=-1)

    def set_volume(self, volume):
        if self.sound:
            self.sound.set_volume(volume / 100)

    def stop(self):
        if self.sound:
            self.sound.stop()


class MusicService:
    def __init__(self, cfg):
        self.cfg = cfg
        self.client = None
        self.next_retry = 0.0
        self.beeper = Beeper()
        self.alarm_mode = None  # None, "mpd" ou "beep"
        self.saved = {}
        # état affiché
        self.state = {"title": "", "artist": "", "elapsed": 0.0, "duration": 0.0, "playing": False,
                      "repeat": False, "random": False, "volume": cfg["volume"], "available": False}
        self.demo = {"track": 0, "elapsed": 42.0, "playing": True, "repeat": False, "random": False}
        self.last_poll = 0.0

    # ---------- connexion ----------
    def _connect(self):
        if MPDClient is None or time.time() < self.next_retry:
            return False
        try:
            c = MPDClient()
            c.timeout = 3
            c.connect(self.cfg["mpd"]["host"], self.cfg["mpd"]["port"])
            self.client = c
            return True
        except Exception:
            self.client = None
            self.next_retry = time.time() + 10
            return False

    def _call(self, name, *args):
        """Appelle une commande mpd ; renvoie None si mpd est indisponible."""
        if self.client is None and not self._connect():
            return None
        try:
            return getattr(self.client, name)(*args)
        except Exception as e:
            print(f"[mpd] {name}: {e}")
            self.client = None
            return None

    @property
    def available(self):
        return self.client is not None or self._connect()

    # ---------- mise à jour ----------
    def update(self, dt):
        if not self.available:
            self._update_demo(dt)
            return
        if time.time() - self.last_poll < 0.5:
            if self.state["playing"]:
                self.state["elapsed"] += dt
            return
        self.last_poll = time.time()
        st = self._call("status")
        song = self._call("currentsong")
        if st is None:
            return
        song = song or {}
        title = song.get("title") or (song.get("file", "").rsplit("/", 1)[-1].rsplit(".", 1)[0])
        vol = int(st.get("volume", -1))
        self.state.update({
            "title": title, "artist": song.get("artist", ""),
            "elapsed": float(st.get("elapsed", 0)), "duration": float(st.get("duration", song.get("time", 0)) or 0),
            "playing": st.get("state") == "play", "repeat": st.get("repeat") == "1",
            "random": st.get("random") == "1", "volume": vol if vol >= 0 else self.state["volume"],
            "available": True,
        })

    def _update_demo(self, dt):
        d = self.demo
        title, artist, length = DEMO_TRACKS[d["track"]]
        if d["playing"]:
            d["elapsed"] += dt
            if d["elapsed"] >= length:
                d["elapsed"] = 0.0
                if not d["repeat"]:
                    self._demo_skip(1)
        title, artist, length = DEMO_TRACKS[d["track"]]
        self.state.update({"title": title, "artist": artist, "elapsed": d["elapsed"], "duration": length,
                           "playing": d["playing"], "repeat": d["repeat"], "random": d["random"],
                           "available": False})

    def _demo_skip(self, step):
        d = self.demo
        d["track"] = random.randrange(len(DEMO_TRACKS)) if d["random"] else (d["track"] + step) % len(DEMO_TRACKS)
        d["elapsed"] = 0.0

    # ---------- commandes ----------
    def play_pause(self):
        if self.available:
            st = self._call("status") or {}
            if st.get("state") == "play":
                self._call("pause", 1)
            elif st.get("state") == "pause":
                self._call("pause", 0)
            else:
                self._call("play")
            self.last_poll = 0
        else:
            self.demo["playing"] = not self.demo["playing"]

    def next(self):
        if self.available:
            self._call("next")
            self.last_poll = 0
        else:
            self._demo_skip(1)

    def prev(self):
        if self.available:
            self._call("previous")
            self.last_poll = 0
        else:
            self._demo_skip(-1)

    def toggle_repeat(self):
        new = not self.state["repeat"]
        if self.available:
            self._call("repeat", int(new))
            self.last_poll = 0
        else:
            self.demo["repeat"] = new
        return new

    def toggle_random(self):
        new = not self.state["random"]
        if self.available:
            self._call("random", int(new))
            self.last_poll = 0
        else:
            self.demo["random"] = new
        return new

    def set_volume(self, vol):
        vol = max(0, min(100, int(vol)))
        self.state["volume"] = vol
        if self.alarm_mode == "beep":
            self.beeper.set_volume(vol)
        elif self.available:
            self._call("setvol", vol)

    # ---------- alarme ----------
    def start_alarm(self, uri, volume):
        """Joue le son d'alarme en boucle. Sauvegarde la file d'attente pour la restaurer ensuite."""
        self.saved = {"volume": self.state["volume"], "repeat": "0"}
        if self.available:
            st = self._call("status") or {}
            self.saved["repeat"] = st.get("repeat", "0")
            self._call("stop")
            if BACKUP_PLAYLIST in [p.get("playlist") for p in (self._call("listplaylists") or [])]:
                self._call("rm", BACKUP_PLAYLIST)
            self._call("save", BACKUP_PLAYLIST)
            self._call("clear")
            self._call("add", uri)
            if self._call("playlistinfo"):  # le fichier a bien été ajouté
                self._call("repeat", 1)
                self._call("single", 1)
                self._call("setvol", volume)
                self._call("play")
                self.alarm_mode = "mpd"
                return
            print(f"[alarm] son introuvable dans mpd : {uri} -> bip")
            self._restore_queue()
        self.alarm_mode = "beep"
        self.beeper.start(volume)

    def stop_alarm(self):
        if self.alarm_mode == "mpd":
            self._call("stop")
            self._call("single", 0)
            self._call("repeat", int(self.saved.get("repeat", "0")))
            self._restore_queue()
            self._call("setvol", self.saved.get("volume", self.cfg["volume"]))
        elif self.alarm_mode == "beep":
            self.beeper.stop()
        self.alarm_mode = None
        self.state["volume"] = self.saved.get("volume", self.cfg["volume"])

    def _restore_queue(self):
        self._call("clear")
        self._call("load", BACKUP_PLAYLIST)
        self._call("rm", BACKUP_PLAYLIST)
