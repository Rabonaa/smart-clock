"""Infos système (WiFi, IP, enceinte Bluetooth connectée) et extinction propre."""
import socket
import subprocess
import threading
import time


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=4).stdout.strip()
    except Exception:
        return ""


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # aucun paquet envoyé, sert juste à choisir l'interface
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return ""


def wifi_ssid():
    ssid = _run(["iwgetid", "-r"])
    if not ssid:
        for line in _run(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"]).splitlines():
            if line.startswith("yes:"):
                return line[4:]
    return ssid


def bluetooth_device():
    out = _run(["bluetoothctl", "devices", "Connected"])
    for line in out.splitlines():
        parts = line.split(" ", 2)
        if len(parts) == 3 and parts[0] == "Device":
            return parts[2]
    return ""


class SystemService:
    def __init__(self):
        self.data = {"ssid": "", "ip": "", "bt": ""}
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            self.data = {"ssid": wifi_ssid(), "ip": local_ip(), "bt": bluetooth_device()}
            time.sleep(30)

    def get(self):
        return dict(self.data)


def shutdown():
    """Extinction propre (batterie presque vide)."""
    subprocess.run(["sudo", "shutdown", "-h", "now"])
