"""Alarme : déclenchement à l'heure, volume progressif, snooze, arrêt automatique."""
from datetime import timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
START_VOLUME = 5


class AlarmService:
    def __init__(self, cfg, music):
        self.cfg = cfg
        self.music = music
        self.ringing = False
        self.snooze_until = None
        self.ring_started = None
        self.last_fired = None
        self.cur_vol = START_VOLUME

    def update(self, now):
        a = self.cfg["alarm"]
        if self.ringing:
            elapsed = (now - self.ring_started).total_seconds()
            target = START_VOLUME + (a["volume"] - START_VOLUME) * min(1.0, elapsed / max(1, a["fade_in_seconds"]))
            if abs(target - self.cur_vol) >= 2:  # montée progressive du volume
                self.cur_vol = target
                self.music.set_volume(target)
            if elapsed > a["max_ring_minutes"] * 60:
                self.stop()
            return
        if self.snooze_until and now >= self.snooze_until:
            self.snooze_until = None
            self.ring(now)
            return
        key = now.strftime("%Y-%m-%d %H:%M")
        if (a["enabled"] and now.strftime("%H:%M") == a["time"]
                and DAYS[now.weekday()] in a["days"] and self.last_fired != key):
            self.last_fired = key
            self.ring(now)

    def ring(self, now):
        if self.ringing:
            return
        self.ringing = True
        self.ring_started = now
        self.cur_vol = START_VOLUME
        self.music.start_alarm(self.cfg["alarm"]["sound"], START_VOLUME)

    def snooze(self, now):
        if self.ringing:
            self.music.stop_alarm()
            self.ringing = False
            self.snooze_until = now + timedelta(minutes=self.cfg["snooze_minutes"])

    def stop(self):
        if self.ringing:
            self.music.stop_alarm()
        self.ringing = False
        self.snooze_until = None
