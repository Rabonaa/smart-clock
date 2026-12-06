"""Lecture / écriture de config.json (écriture atomique pour survivre à une coupure)."""
import copy
import json
import os

DEFAULTS = {
    "alarm": {
        "time": "07:30",
        "enabled": True,
        "days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
        "sound": "alarms/default.wav",
        "volume": 80,
        "fade_in_seconds": 45,
        "max_ring_minutes": 20,
    },
    "snooze_minutes": 9,
    "volume": 60,
    "brightness": 100,
    "night_mode": {"auto": True, "start": "22:30", "end": "07:00", "wake_seconds": 15},
    "city": {"name": "Bordeaux", "lat": 44.84, "lon": -0.58},
    "weather_refresh_minutes": 15,
    "mpd": {"host": "localhost", "port": 6600},
    "battery": {"enabled": True, "i2c_bus": 1, "address": "0x40", "charging_when_positive": True},
    "gpio": {"enabled": True, "snooze": 26, "mode": 5, "back": 6,
             "enc_a": 17, "enc_b": 27, "enc_button": 22, "encoder_invert": False},
}


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path):
    """Charge la config ; les clés manquantes prennent les valeurs par défaut."""
    try:
        with open(path, encoding="utf-8") as f:
            return _merge(DEFAULTS, json.load(f))
    except FileNotFoundError:
        save(path, DEFAULTS)
        return copy.deepcopy(DEFAULTS)
    except (json.JSONDecodeError, OSError) as e:
        print(f"[config] fichier illisible ({e}), valeurs par défaut utilisées")
        return copy.deepcopy(DEFAULTS)


def save(path, cfg):
    """Écrit dans un fichier temporaire puis le renomme : jamais de fichier à moitié écrit."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
