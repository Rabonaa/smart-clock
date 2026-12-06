# Réveil Raspberry Pi

Réveil fait maison : heure, météo animée, musique, alarme avec snooze, interface façon iOS.
Matériel prévu : Raspberry Pi Zero 2 W, écran HDMI 800×480, ampli I2S MAX98357A + haut-parleur,
carte UPS avec 2 accus 18650 (puce INA219), boutons + encodeur rotatif.

## Structure

```
reveil/
├── main.py              point d'entrée (boucle pygame)
├── app.py               relie les services et les écrans, gère les boutons
├── config.json          réglages (alarme, volume, ville, broches GPIO…)
├── requirements.txt     dépendances pour tester sur PC
├── ui/                  affichage
│   ├── theme.py         couleurs, dégradés, résolution  ← pour changer le style
│   ├── drawing.py       formes arrondies, polices, icônes
│   ├── weather_fx.py    icônes météo animées, pluie, neige, étoiles
│   ├── widgets.py       barre d'état, notifications, anneau d'appui long…
│   └── screen_*.py      un fichier par écran (main, music, night, alarm, settings)
├── services/            données et matériel
│   ├── config.py        lecture / écriture de config.json
│   ├── weather.py       Open-Meteo
│   ├── music.py         mpd (ou lecteur de démo sur PC)
│   ├── alarm.py         déclenchement, volume progressif, snooze
│   ├── battery.py       niveau de batterie (INA219)
│   ├── inputs.py        boutons GPIO / clavier
│   └── system.py        Wi-Fi, IP, Bluetooth, extinction
├── sounds/default.wav   son d'alarme par défaut
└── deploy/              installation sur la Pi (install.sh, service systemd, mpd.conf)
```

## 1. Tester sur PC

```bash
pip install pygame
python main.py
```

Sans mpd ni boutons, le programme passe en mode démo (fausse musique, clavier).

| Touche | Action |
|---|---|
| M (court) | écran suivant |
| M (maintenu 10 s) | réglages cachés |
| ↑ / → et ↓ / ← | encodeur (volume, navigation, valeurs) |
| Entrée | clic de l'encodeur |
| Retour arrière | bouton Retour |
| Espace | snooze |
| X | arrêter l'alarme (= snooze maintenu) |
| A | déclencher l'alarme pour tester |
| W | changer la météo (démo) |
| Échap | quitter |

Entre 22:30 et 07:00, le mode nuit s'active tout seul : n'importe quel bouton réveille l'écran
15 secondes (réglable dans `config.json` → `night_mode`).

## 2. Installer sur la Raspberry Pi

1. **Raspberry Pi Imager** : Raspberry Pi OS **Lite (64 bits)**. Dans les options, renseigne le Wi-Fi,
   le nom d'hôte `reveil`, ton utilisateur et **active SSH**.
2. **Copier le dossier** depuis ton PC :
   ```bash
   scp -r reveil/ utilisateur@reveil.local:~/
   ```
   (ou mieux : mets le projet sur GitHub et fais `git clone` sur la Pi, puis `git pull` pour chaque mise à jour)
3. **Installer** :
   ```bash
   ssh utilisateur@reveil.local
   cd ~/reveil
   bash deploy/install.sh
   sudo reboot
   ```
4. Au redémarrage, le réveil se lance tout seul en plein écran.

Commandes utiles :
```bash
journalctl -u reveil -f            # voir les messages du réveil
sudo systemctl restart reveil      # relancer après une modification
sudo systemctl stop reveil         # l'arrêter pour tester à la main : python3 main.py --fullscreen
```

## 3. Musique et sons

- Ta musique : copie tes MP3 dans `/var/lib/mpd/music/` puis `mpc update`.
  Pour remplir la file de lecture : `mpc add /` (tout) puis contrôle depuis l'écran musique.
- Son d'alarme : fichier relatif à `/var/lib/mpd/music/`, réglé dans `config.json` → `alarm.sound`
  (par défaut `alarms/default.wav`). Si le fichier est introuvable, un bip de secours sonne.

## 4. Câblage

| Élément | GPIO | Broche |
|---|---|---|
| Snooze (appui = snooze, 2 s = stop) | 26 | 37 |
| Mode (appui = écran, 10 s = réglages) | 5 | 29 |
| Retour | 6 | 31 |
| Encodeur CLK / DT | 17 / 27 | 11 / 13 |
| Encodeur clic (SW) | 22 | 15 |
| Encodeur + | **3,3 V** (jamais 5 V) | 1 |
| Ampli MAX98357A BCLK / LRC / DIN | 18 / 19 / 21 | 12 / 35 / 40 |
| Ampli VIN / GND | 5 V / GND | 2 / 6 |
| UPS (I2C SDA / SCL) | 2 / 3 | 3 / 5 |

Chaque bouton se branche entre sa broche GPIO et GND (pas de résistance : pull-up interne).
Les broches se changent dans `config.json` → `gpio`. Si l'encodeur tourne à l'envers :
`"encoder_invert": true`.

## 5. Boutons selon l'écran

| | Principal | Musique | Réglages | Alarme qui sonne |
|---|---|---|---|---|
| Tourner l'encodeur | volume | choisir un contrôle | ligne / valeur | — |
| Clic encodeur | lecture / pause | activer le contrôle | modifier / valider | — |
| Retour | morceau suivant | revenir à l'écran principal | annuler / quitter (et enregistrer) | — |
| Mode | écran suivant (10 s = réglages) | écran suivant | — | — |
| Snooze | réveille l'écran la nuit | — | — | snooze ; maintenu 2 s = stop |

## 6. Batterie

Le niveau s'affiche si la carte UPS a une puce **INA219**. Vérifie son adresse avec `i2cdetect -y 1`
et mets-la dans `config.json` → `battery.address` (souvent `0x40`, `0x41`, `0x42` ou `0x43`).
Si l'éclair de charge s'affiche à l'envers, inverse `charging_when_positive`.
Sous 20 % : notification. Sous 5 % sans chargeur : extinction propre automatique.

## 7. Personnaliser

- **Couleurs, ciel, icône musique** : `ui/theme.py`.
- **Police** : pose un fichier `font.ttf` à la racine du projet (par exemple Inter, gratuite sur
  Google Fonts) pour un rendu identique sur PC et sur la Pi.
- **Ville** : `config.json` → `city` (nom, latitude, longitude).
- **Résolution** : le programme dessine en 800×480 et agrandit si l'écran est différent.
  Pour la meilleure netteté, choisis un écran 800×480.

## Pas encore inclus

- **Sortie audio Bluetooth** : l'association d'une enceinte se fait avec `bluetoothctl`, mais envoyer
  le son de mpd vers l'enceinte demande d'installer BlueALSA ou PipeWire. L'écran affiche déjà
  l'enceinte connectée.
- **Point d'accès Wi-Fi de secours** (page de configuration depuis le téléphone) : à ajouter avec
  `comitup` ou NetworkManager. En attendant : `sudo nmtui` en SSH.
- **Plusieurs alarmes** et **page web de configuration** : `config.json` est déjà prévu pour.
