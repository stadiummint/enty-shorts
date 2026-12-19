"""Ejecútalo UNA vez en tu computadora para obtener el GOOGLE_REFRESH_TOKEN.

  pip install google-auth-oauthlib
  python autorizar_google.py client_secret.json

Se abre el navegador: entra con la cuenta dueña del canal de Enty y acepta.
Copia los tres valores que imprime a los Secrets del repositorio en GitHub.
"""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube",
          "https://www.googleapis.com/auth/drive.file",
          # para leer retención y minutos vistos de cada video (data/analisis); sin esto Analytics responde 403
          "https://www.googleapis.com/auth/yt-analytics.readonly"]

secret_file = sys.argv[1] if len(sys.argv) > 1 else "client_secret.json"
flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
info = json.load(open(secret_file))["installed"]
print("\nGOOGLE_CLIENT_ID =", info["client_id"])
print("GOOGLE_CLIENT_SECRET =", info["client_secret"])
print("GOOGLE_REFRESH_TOKEN =", creds.refresh_token)
