"""Configuración de Enty Sports. Todo vive aparte de Enty Stories (carpeta enty/)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "sports"
DATA = ROOT / "data" / "sports"
GUIONES = ROOT / "guiones-sports"
OUT = ROOT / "out-sports"

FONT = ASSETS / "fonts" / "Anton-Regular.ttf"
WATERMARK_IMAGE = ASSETS / "enty-sports-marca-agua.png"
VOICES_DIR = ASSETS / "voces"
HISTORY_FILE = DATA / "historial.json"

TTS_PROVIDER = os.getenv("SPORTS_TTS", "chatterbox")  # chatterbox | demo
CHATTERBOX_PYTHON = os.getenv("ENTY_CHATTERBOX_PYTHON", sys.executable)
TTS_EXAGGERATION = os.getenv("SPORTS_TTS_EXAGGERATION", "0.75")

# Video
WIDTH, HEIGHT, FPS = 1080, 1920, 30
MARCA_X, MARCA_Y, MARCA_ANCHO = 48, 150, 194   # la marca de agua de los Shorts, arriba a la izquierda (px)
SCENE_PAD_S = 0.35       # ritmo más rápido que en Stories
MAX_SECONDS = 58
MUSIC_VOLUME = 0.13          # música fija (si no se usa la mezcla que baja con la voz)
MUSIC_VOLUME_DUCK = 0.22     # base cuando la música baja sola al hablar: más presente en las pausas, más discreta bajo la voz

# Colores de la marca
NAVY = (9, 22, 48)
NAVY_2 = (18, 40, 82)
TURQUOISE = (25, 200, 180)
YELLOW = (255, 201, 60)
ORANGE = (255, 122, 48)
WHITE = (255, 255, 255)

# Publicación (canal propio, con su propio token de Google)
YOUTUBE_CATEGORY = "17"  # Sports
SCHEDULE = [h.strip() for h in os.getenv("SPORTS_SCHEDULE", "01:00,07:00,09:00,11:00,15:00,17:00,19:00,21:00").split(",") if h.strip()]
TIMEZONE = os.getenv("SPORTS_TZ", "America/Mexico_City")
AUTO_SCHEDULE = os.getenv("SPORTS_AUTO_SCHEDULE", "1") == "1"
MAX_DIARIO = int(os.getenv("SPORTS_MAX_DIARIO", "8"))  # 8 Shorts al día (7:00, 9:00, 11:00, 15:00, 17:00, 19:00, 21:00 y 1:00 del día siguiente)
# Shorts por corrida: el 3D de 3 Shorts tarda unas 2 h 20 min por máquina; con 7 pasaría el límite de 5 h de
# GitHub. Por eso se producen en dos tandas (las horas están en salud/programa.py): 4 y 4.
MAX_CORRIDA = int(os.getenv("SPORTS_MAX_CORRIDA", "4"))
# Crédito que pide la licencia CC-BY 4.0 del personaje 3D (Blender Studio); va al final de cada descripción.
# Estilo de los Shorts: "3d" = 3D (desde el 2 ene, pedido de SM; lo pone sports-diario.yml); "ilustrado" = 2D, el respaldo
ESTILO = os.getenv("SPORTS_ESTILO", "ilustrado")

CREDITO_3D = "Personaje 3D: Rain © Blender Foundation | studio.blender.org (CC-BY 4.0)"
if os.getenv("ENTY_3D_LAB") == "1":        # el laboratorio 3D reparte la escena entre dos actores (sports/reparto_lab3d.py)
    CREDITO_3D = "Personajes 3D: Rain y Snow © Blender Foundation | studio.blender.org (CC-BY 4.0)"
