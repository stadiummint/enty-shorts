# Enty · Cuentos y Stories: fábrica de Shorts

Cada día crea un Short original y bilingüe de Enty y lo deja listo para que lo apruebes.

```
Claude (cuento ES/EN, sin repetir) → Gemini "Nano Banana" (6 escenas con Enty)
→ ElevenLabs (voz ES y EN) → ffmpeg (video 1080x1920, movimiento suave, música, marca de agua)
→ Drive (mientras YouTube audita la app) o YouTube como privado + hecho para niños
```

Salida de cada corrida:
- `slug.mp4`: el Short con la voz en español.
- `slug_audio_en.mp3`: la pista en inglés, del mismo largo, para *Studio → Idiomas → Doblaje*.
- `slug_textos.txt`: títulos, descripciones, guion y los pasos para aprobar.

## Probar sin llaves

```bash
pip install -r requirements.txt
python -m enty --demo
```

## Puesta en marcha (una sola vez)

| Qué | Dónde | Va en GitHub como |
|---|---|---|
| Llave de Claude | console.anthropic.com → API Keys | secret `ANTHROPIC_API_KEY` |
| Llave de Gemini | aistudio.google.com → Get API key (con facturación activa) | secret `GEMINI_API_KEY` |
| Llave de ElevenLabs + 2 voces | elevenlabs.io (plan Starter o Creator) → API Keys; Voice Library | secret `ELEVENLABS_API_KEY`, variables `ENTY_VOICE_ES`, `ENTY_VOICE_EN` |
| App de Google (YouTube + Drive) | console.cloud.google.com → nuevo proyecto → habilitar *YouTube Data API v3* y *Google Drive API* → pantalla de consentimiento (Externo, **En producción**) → credencial *OAuth client ID* tipo *Desktop* → descargar `client_secret.json` → `python autorizar_google.py client_secret.json` | secrets `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN` |
| Carpeta de entrega | Crear una carpeta en Drive y copiar el id de su URL | variable `ENTY_DRIVE_FOLDER_ID` |
| Auditoría de YouTube | Formulario *YouTube API Services – Audit and Quota Extension* | cuando aprueben: variable `ENTY_DELIVERY=youtube` |

Importante: si la pantalla de consentimiento se queda en "Testing", el token caduca a los 7 días. Pásala a "En producción".

## Música

Pon 3 a 5 pistas en `assets/music/` (mp3 o wav) de la Biblioteca de audio de YouTube con licencia que no pida atribución. Si la carpeta está vacía, el video sale sin música.

## Uso diario

- Corre solo todos los días a las 12:00 UTC (`.github/workflows/short-diario.yml`).
- Para pedir una idea concreta: GitHub → Actions → *Short diario de Enty* → *Run workflow* → escribe la idea.
- `data/historial.json` guarda cada cuento para que Claude no repita tramas, lugares ni moralejas.

## Aprobar un Short

1. Abre el video en Studio (privado, ya marcado como hecho para niños).
2. Idiomas → Agregar idioma → Inglés → Doblaje: Agregar → sube `_audio_en.mp3`.
3. Si te gusta, cámbialo a Público o prográmalo. Si no, bórralo.

Mientras la app no pase la auditoría, el flujo deja los tres archivos en Drive y tú subes el `.mp4` desde Studio o la app de YouTube (marca "Sí, es para niños").
