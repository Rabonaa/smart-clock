#!/usr/bin/env bash
# Installation du réveil sur Raspberry Pi OS (Bookworm).
# À lancer depuis le dossier du projet :  bash deploy/install.sh
set -euo pipefail

DIR="$(cd "$(dirname "$0")/.." && pwd)"
USER_NAME="$(whoami)"
BOOT_CFG=/boot/firmware/config.txt
[ -f "$BOOT_CFG" ] || BOOT_CFG=/boot/config.txt

echo "==> Projet : $DIR  (utilisateur : $USER_NAME)"

echo "==> Paquets"
sudo apt-get update
sudo apt-get install -y python3-pygame python3-gpiozero python3-smbus python3-mpd \
                        mpd mpc i2c-tools bluez

echo "==> Matériel ($BOOT_CFG) : I2C (batterie / RTC) et ampli I2S MAX98357A"
add_line() { grep -qxF "$1" "$BOOT_CFG" || echo "$1" | sudo tee -a "$BOOT_CFG" >/dev/null; }
add_line "dtparam=i2c_arm=on"
add_line "dtoverlay=max98357a"

echo "==> Groupes (GPIO, I2C, audio, écran)"
for g in gpio i2c audio video input render; do
  getent group "$g" >/dev/null && sudo usermod -aG "$g" "$USER_NAME"
done

echo "==> mpd"
[ -f /etc/mpd.conf.orig ] || sudo cp /etc/mpd.conf /etc/mpd.conf.orig
sudo cp "$DIR/deploy/mpd.conf" /etc/mpd.conf
sudo mkdir -p /var/lib/mpd/music/alarms /var/lib/mpd/playlists
sudo cp "$DIR"/sounds/* /var/lib/mpd/music/alarms/
sudo chown -R mpd:audio /var/lib/mpd/playlists
sudo systemctl enable mpd
sudo systemctl restart mpd
sleep 2
mpc update || true

echo "==> Service de démarrage automatique"
sed -e "s#__USER__#$USER_NAME#g" -e "s#__DIR__#$DIR#g" "$DIR/deploy/reveil.service" \
  | sudo tee /etc/systemd/system/reveil.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable reveil

echo
echo "Installation terminée."
echo "  - Ajoute ta musique dans /var/lib/mpd/music puis lance : mpc update"
echo "  - Redémarre pour activer l'ampli et l'I2C :  sudo reboot"
echo "  - Logs du réveil :  journalctl -u reveil -f"
