"""Niveau de batterie via une puce INA219 (I2C) présente sur la plupart des UPS pour Pi Zero.

Vérifie l'adresse I2C de ta carte avec : i2cdetect -y 1
Si la carte n'a pas d'INA219, ou sans I2C (sur PC), le service renvoie None et rien n'est affiché.
"""
import time

try:
    from smbus2 import SMBus
except ImportError:
    try:
        from smbus import SMBus
    except ImportError:
        SMBus = None

# courbe approximative d'un accu Li-ion (tension -> %)
CURVE = [(4.20, 100), (4.10, 90), (4.00, 80), (3.90, 70), (3.80, 60), (3.75, 50),
         (3.70, 40), (3.65, 30), (3.60, 20), (3.50, 10), (3.30, 5), (3.00, 0)]


def voltage_to_percent(v):
    if v >= CURVE[0][0]:
        return 100
    for (v1, p1), (v2, p2) in zip(CURVE, CURVE[1:]):
        if v >= v2:
            return round(p2 + (p1 - p2) * (v - v2) / (v1 - v2))
    return 0


def _swap(word):
    return ((word << 8) & 0xFF00) | (word >> 8)


class BatteryService:
    def __init__(self, cfg):
        b = cfg["battery"]
        self.enabled = b["enabled"] and SMBus is not None
        self.bus_id = b["i2c_bus"]
        self.addr = int(b["address"], 16)
        self.positive_is_charging = b["charging_when_positive"]
        self.voltage = None
        self.charging = False
        self.next_read = 0.0
        self.failures = 0

    def _read(self):
        with SMBus(self.bus_id) as bus:
            raw_v = _swap(bus.read_word_data(self.addr, 0x02))      # tension du bus
            raw_s = _swap(bus.read_word_data(self.addr, 0x01))      # tension de shunt (signée)
        volts = (raw_v >> 3) * 0.004
        if raw_s > 32767:
            raw_s -= 65536
        return volts, raw_s

    def update(self):
        if not self.enabled or time.time() < self.next_read:
            return
        self.next_read = time.time() + 10
        try:
            volts, shunt = self._read()
            # lissage pour éviter les sauts quand la consommation varie
            self.voltage = volts if self.voltage is None else self.voltage * 0.7 + volts * 0.3
            self.charging = (shunt > 20) if self.positive_is_charging else (shunt < -20)
            self.failures = 0
        except OSError as e:
            self.failures += 1
            if self.failures >= 3:
                print(f"[battery] INA219 introuvable ({e}) : affichage de la batterie désactivé")
                self.enabled = False

    def get(self):
        if self.voltage is None:
            return None
        return {"percent": voltage_to_percent(self.voltage), "charging": self.charging,
                "voltage": round(self.voltage, 2)}
