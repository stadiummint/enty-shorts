"""Configuración central del flujo de Enty. Todo se puede cambiar por variables de entorno."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
OUT = ROOT / "out"

MASCOT_IMAGE = ASSETS / "enty-mascota.png"
WATERMARK_IMAGE = ASSETS / "enty-marca-agua.png"
MUSIC_DIR = ASSETS / "music"
HISTORY_FILE = DATA / "historial.json"

# Modelos y proveedores
CLAUDE_MODEL = os.getenv("ENTY_CLAUDE_MODEL", "claude-opus-5-5")
IMAGE_MODEL = os.getenv("ENTY_IMAGE_MODEL", "gemini-2.5-flash-image")
TTS_PROVIDER = os.getenv("ENTY_TTS", "chatterbox")  # chatterbox | elevenlabs | demo
CHATTERBOX_PYTHON = os.getenv("ENTY_CHATTERBOX_PYTHON", sys.executable)
ELEVEN_MODEL = os.getenv("ENTY_ELEVEN_MODEL", "eleven_multilingual_v2")
VOICE_ES = os.getenv("ENTY_VOICE_ES", "")  # id de voz de ElevenLabs para español
VOICE_EN = os.getenv("ENTY_VOICE_EN", "")  # id de voz de ElevenLabs para inglés

# Video
WIDTH, HEIGHT, FPS = 1080, 1920, 30
SCENES = int(os.getenv("ENTY_SCENES", "6"))
SCENE_PAD_S = 0.6        # silencio después de cada frase
MAX_SECONDS = 58         # los Shorts deben durar menos de 60 s para ir seguros
MUSIC_VOLUME = 0.16
# Acabado "de cine" de los Shorts (profundidad, cámara suave, luz cálida y música que baja con la voz).
# Apagado mientras no se apruebe una vista previa: con ENTY_CINE=0 los videos salen exactamente como siempre.
CINE = os.getenv("ENTY_CINE", "0") == "1"
# Imagen «estudio» (enty/estudio.py): personajes que actúan, fondos en capas y encuadre más cercano, con el mismo elenco,
# colores y trazo. SM la aprobó el 24 dic; la enciende el flujo de los Shorts. Con 0, o si falla, sale la de antes.
ESTUDIO = os.getenv("ENTY_ESTUDIO", "0") == "1"
# Imagen en 3D (enty/tresd/). Apagada mientras SM no apruebe la muestra; con 1, cada Short usa sus pedazos 3D si están
# completos y si no sale en 2D. OBLIGADO es solo para la prueba manual: si falta un pedazo, el video no se arma.
TRESD = os.getenv("ENTY_3D", "0") == "1"
TRESD_OBLIGADO = os.getenv("ENTY_3D_OBLIGADO", "0") == "1"
MUSIC_VOLUME_CINE = 0.20  # base de la música cuando baja sola al hablar

# Entrega: "drive" (mientras YouTube audita la app) o "youtube" (subida directa como privado)
DELIVERY = os.getenv("ENTY_DELIVERY", "drive")
DRIVE_FOLDER_ID = os.getenv("ENTY_DRIVE_FOLDER_ID", "")
YOUTUBE_CATEGORY = "1"  # Film & Animation
# Horarios de publicación (hora local). Con ENTY_AUTO_SCHEDULE=1 el video sube programado
# para su horario; si no, sube privado y tú lo publicas o programas en Studio.
SCHEDULE = [h.strip() for h in os.getenv("ENTY_SCHEDULE", "07:00,09:00,11:00,15:00,17:00,19:00,21:00").split(",") if h.strip()]
TIMEZONE = os.getenv("ENTY_TZ", "America/Mexico_City")
AUTO_SCHEDULE = os.getenv("ENTY_AUTO_SCHEDULE", "0") == "1"
