"""Couleurs, tailles et dégradés : modifie ce fichier pour changer l'ambiance du réveil."""

W, H = 800, 480          # résolution de l'écran
FPS = 30

WHITE = (255, 255, 255)
ORANGE = (255, 159, 10)  # pastilles, étiquette du vinyle, édition des réglages
GREEN = (52, 199, 89)    # interrupteurs activés
NIGHT_RED = (170, 42, 30)

# Icône musique : dégradé indigo -> cyan et étiquette du vinyle
APP_COLORS = ((88, 86, 214), (50, 173, 230))
LABEL_COLOR = ORANGE

# Dégradé du ciel (haut, bas) selon la météo
SKIES = {
    "clear": ((46, 116, 218), (122, 182, 240)),
    "partly": ((66, 120, 196), (150, 184, 224)),
    "cloudy": ((92, 106, 132), (150, 162, 180)),
    "rain": ((48, 60, 84), (98, 112, 136)),
    "storm": ((24, 26, 42), (66, 70, 92)),
    "snow": ((116, 136, 170), (194, 204, 222)),
    "night": ((6, 10, 32), (36, 46, 94)),
}
