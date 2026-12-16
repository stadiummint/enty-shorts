# Enty · Cuentos y Stories: fábrica de Shorts

Cada día salen 3 Shorts originales y animados de Enty y sus amigos, listos en YouTube Studio para que los apruebes. No hay que descargar nada.

```
6:00 AM  Claude (tarea programada) escribe 3 cuentos → cuentos/*.json → push a main
         GitHub Actions: voz ES/EN con Chatterbox → escenas vectoriales animadas → video 1080x1920
         → sube a YouTube como privado y marcado "hecho para niños"
11 AM / 3 PM / 8 PM  los publicas desde Studio (o se publican solos si activas ENTY_AUTO_SCHEDULE=1)
```

Costo: $0. El guion lo escribe Claude con tu suscripción; voz, animación y GitHub Actions son gratis.

## Piezas

| Archivo | Qué hace |
|---|---|
| `GUIONISTA.md` | Reglas y formato que sigue Claude para escribir cada cuento |
| `enty/cast.py` | Elenco: Enty, Lumi, Nubi, Tito y Kiki, con 4 expresiones y parpadeo |
| `enty/scene.py` | 9 escenarios × 3 horas del día, clima y 15 objetos |
| `enty/animate.py` | Animación (respirar, saltar, caminar, volar, bailar), cámara y transiciones |
| `enty/voice.py`, `enty/tts_chatterbox.py` | Voces Chatterbox con el timbre de `assets/voces/` |
| `enty/render.py` | Mezcla voz y música, marca de agua; pista en inglés aparte |
| `enty/publish.py` | Subida a YouTube (privado o programado) |
| `enty/validar.py` | Revisa un cuento antes de subirlo |

## Probar en local

```bash
pip install -r requirements.txt
python -m enty.validar cuentos/001-kiki-fresa.json
python -m enty --cuento cuentos/001-kiki-fresa.json --no-publish
```

## Conexión con YouTube (una sola vez)

1. console.cloud.google.com con la cuenta del canal → nuevo proyecto "Enty Shorts".
2. APIs y servicios → Biblioteca → habilitar **YouTube Data API v3**.
3. Pantalla de consentimiento OAuth → Externo → publicarla (**En producción**, si no el permiso caduca cada 7 días).
4. Credenciales → Crear ID de cliente OAuth → tipo **App de escritorio** → descargar `client_secret.json`.
5. En tu computadora: `pip install google-auth-oauthlib` y `python autorizar_google.py client_secret.json`.
6. En GitHub → Settings → Secrets and variables → Actions, crea los secrets `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` y `GOOGLE_REFRESH_TOKEN`.
7. Pide la auditoría: formulario *YouTube API Services – Audit and Quota Extension*. Hasta que la aprueben, YouTube deja bloqueados como privados los videos subidos por la API.

## Aprobar

Studio → Contenido: los videos nuevos aparecen como privados. Revisa y cambia a Público (o Programar). La pista en inglés (`_audio_en.mp3`) está en el artefacto de cada corrida de Actions por si quieres agregarla como doblaje.

## Música

Pon 3 a 5 pistas sin atribución de la Biblioteca de audio de YouTube en `assets/music/`. Si la carpeta está vacía, el video sale sin música.
