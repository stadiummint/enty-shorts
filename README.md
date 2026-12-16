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
2. Habilitar **YouTube Data API v3**.
3. Google Auth Platform → app "Enty Shorts", público **Externo**, y **Publicar app** (En producción; si no, el permiso caduca cada 7 días).
4. Clientes → Crear cliente → **Aplicación web**, con el URI de redireccionamiento `https://developers.google.com/oauthplayground`.
5. developers.google.com/oauthplayground → ⚙️ "Use your own OAuth credentials" → scopes `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube` → Authorize APIs → Exchange → copiar el refresh token.
6. GitHub → Settings → Secrets and variables → Actions: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN`.
7. Pedir la auditoría (formulario *YouTube API Services – Audit and Quota Extension*). Hasta que la aprueben, YouTube deja bloqueados como privados los videos subidos por la API.

(`autorizar_google.py` es una alternativa al paso 5 si tienes Python en tu computadora y un cliente tipo "App de escritorio".)

## Aprobar

Studio → Contenido: los videos nuevos aparecen como privados. Revisa y cambia a Público (o Programar). La pista en inglés (`_audio_en.mp3`) está en el artefacto de cada corrida de Actions por si quieres agregarla como doblaje.

## Música

Pon 3 a 5 pistas sin atribución de la Biblioteca de audio de YouTube en `assets/music/`. Si la carpeta está vacía, el video sale sin música.

## Facebook e Instagram

Todo va programado: cada Short recibe un horario libre (11:00, 15:00 o 20:00, Ciudad de México), se sube a YouTube
programado a esa hora y se guarda como `publicar_en` en `data/historial.json`. El flujo **"Copiar a Facebook e Instagram"**
(`.github/workflows/redes.yml`) corre a esas horas y sube como Reel a la página de Facebook y a Instagram los que ya
llegaron a su hora (`python -m enty.redes`). Los .mp4 se guardan en el release `videos` del repositorio.
Para volver a la aprobación manual: variable de Actions `ENTY_AUTO_SCHEDULE=0`.

Necesita el secreto `META_PAGE_TOKEN` (token de página que no caduca, sacado del Explorador de la API Graph).
Para publicar un video a mano: Actions → "Copiar a Facebook e Instagram" → Run workflow → escribe el slug.

## Video largo educativo diario (12:00 pm)

- Guiones en `largos/NNN-slug.json` (formato y reglas en [LARGOS.md](LARGOS.md)). Una tarea programada de Claude escribe uno al día si hay menos de 3 en cola.
- El flujo **Producir video largo de Enty** (1:00 am, o al subir un guion) graba las voces en 8 máquinas a la vez, arma el video horizontal (Enty narrando junto a una pizarra animada) y lo programa en YouTube para las 12:00 pm (categoría Educación, hecho para niños, con capítulos y miniatura).
- A las 12:02 pm, **Copiar a Facebook e Instagram** lo sube a la página de Facebook como video normal.
- Probar sin voces: `python -m enty.largo voces largos/001-*.json --demo && python -m enty.largo montar largos/001-*.json --demo --limite 10`
