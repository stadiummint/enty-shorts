# Enty: dos canales, una fábrica de Shorts

| | **Enty Stories** | **Enty Sports** |
|---|---|---|
| Qué es | Cuentos originales para niños de 3 a 7 años | Datos e historias curiosas del deporte, para toda la familia |
| Código | `enty/` | `sports/` |
| Guiones | `cuentos/` (guía: `GUIONISTA.md`) | `guiones-sports/` (guía: `GUIONISTA-SPORTS.md`) |
| Historial | `data/historial.json` | `data/sports/historial.json` |
| Arte y voces | `assets/` | `assets/sports/` |
| Flujos de GitHub Actions | los que empiezan con **Stories ·** | los que empiezan con **Sports ·** |
| YouTube | hecho para niños, categoría Film & Animation | no es para niños, categoría Deportes |
| Token de Google | `GOOGLE_REFRESH_TOKEN` | `SPORTS_GOOGLE_REFRESH_TOKEN` |

Los dos usan la misma voz gratis (Chatterbox), el mismo montaje con ffmpeg y el mismo método: audio en español dentro del video y pista en inglés para *Studio → Idiomas → Doblaje*.

## Funciona solo: reloj, reintentos y chequeo de salud

- **Reloj de Enty** (`reloj.yml`): es el **único arrancador**. Lanza a su hora los flujos de los dos canales y se vuelve a lanzar a sí mismo. Los horarios están en un solo archivo, `salud/programa.py` (`python -m salud.programa --tabla` los imprime); ningún flujo de producción tiene horario propio ni arranca al subir guiones, porque el horario de GitHub llega horas tarde y repetía lo que el Reloj ya había lanzado. Si la cadena se rompe, la retoma un respaldo cada hora y el chequeo de salud. El porqué de cada horario está en el documento [Programación](https://claude.ai/artifact/H1sSmiA8KjpidByTQW7hG5).
- **Reglas de la programación** (`python -m salud.programa --comprobar` y `python -m unittest discover -s tests`): corren en cada pull request (`programacion-calidad.yml`) para que un flujo no vuelva a tener dos arrancadores ni dos archivos digan horas distintas (catálogo en «Programación» de `CALIDAD.md`).
- **Límite de subidas de YouTube** (`salud/limites.py`): cuando YouTube dice que el canal ya no puede subir más videos hoy, se anota en `data/limites.json`, la corrida se detiene y durante 3 horas nadie produce ni sube en ese canal (antes se producía y fallaba video por video).
- **Reintentos**: la subida a YouTube reintenta sola si YouTube o la red fallan un momento; si un guion falla al producirse se reintenta y, si vuelve a fallar, se pasa al siguiente para no dejar un horario vacío; las subidas al release y los relanzamientos del reloj también reintentan.
- **Historial sin choques** (`salud/guardar.py`): cuando dos flujos guardan el historial al mismo tiempo, se fusiona por video en lugar de fallar. Así nunca se pierde el registro de lo subido (evita videos duplicados y cuota gastada).
- **Chequeo de salud** (`salud.yml`, 7 veces al día por el Reloj y 3 por su propio horario, que es el vigilante independiente): revisa que el reloj siga vivo, que las llaves de YouTube y Meta sirvan y no estén por caducar, que cada horario de hoy tenga su video (también la compilación de Stories, cuando ya hay cuentos para armarla), que YouTube los haya aceptado y que lo publicado esté en Facebook e Instagram. Lo que puede, lo repara solo (vuelve a lanzar el flujo que toca). Si algo necesita a SM, abre el issue **"⚠️ Enty necesita tu ayuda"** asignado al dueño (GitHub manda correo) y lo cierra solo cuando todo vuelve a estar bien. Una alarma conocida se avisa una sola vez: si la llave de Meta no puede publicar hay un aviso por canal (no uno por video) y la copia a redes termina sin intentar nada hasta que haya llave nueva.
- Probar sin tocar nada: Actions → Chequeo de salud de Enty → Run workflow → marcar "Solo revisar".

---

## Enty Sports: puesta en marcha

1. Crea el canal **Enty Sports** en YouTube (puede ser un canal de marca en la misma cuenta de Google).
2. En tu computadora: `python autorizar_google.py client_secret.json` y, al elegir cuenta, **elige el canal Enty Sports**. Guarda el token que imprime como secret `SPORTS_GOOGLE_REFRESH_TOKEN` en GitHub.
3. Cuota de YouTube: los dos canales comparten la misma app de Google (10,000 unidades al día; según la guía de cuotas de YouTube, las subidas ya se cuentan en una cuota diaria aparte). Stories sube **7 Shorts al día** (7:00, 9:00, 11:00, 15:00, 17:00, 19:00 y 21:00; `ENTY_MAX_DIARIO`) y Sports **8** (las mismas más la 1:00 AM del día siguiente, a prueba desde el 28 dic; `SPORTS_MAX_DIARIO`), más su video largo (13:00). Sports produce sus Shorts en dos tandas, de 4 y de 4 (`SPORTS_MAX_CORRIDA`; las horas están en `salud/programa.py`) para no pasar el límite de tiempo de GitHub. Sports puede usar su propia app de Google con `SPORTS_GOOGLE_CLIENT_ID` y `SPORTS_GOOGLE_CLIENT_SECRET`.
4. Probar sin subir: `python -m sports --guion guiones-sports/001-el-partido-de-tres-dias.json --no-publish` (con `--voz-demo` para no cargar el modelo de voz).
5. La marca (logo, perfil, banner, marca de agua) se genera con `python -m sports.marca`.

**Laboratorio de arranque (desde el 31 dic).** Cada día la mitad de los Shorts de Sports sale como está escrito el guion y la otra mitad con la variante de la prueba de la semana (`variantes` en el guion; calendario en `data/sports/laboratorio.json`; reglas en `GUIONISTA-SPORTS.md`). No tiene flujo propio: `sports.preparar` decide a cuál mitad va cada Short según el horario que le toca (se turnan por horario y por día), graba la voz de esa versión y lo deja en `plan.json`; `sports` lo produce así y lo anota en el historial (`laboratorio`), y `sports.analisis` arma cada noche la tabla de las dos mitades dentro de `data/sports/analisis/<fecha>.json`. `python -m sports.laboratorio` dice qué prueba corre y qué guiones de la cola no traen su variante; `python -m sports --guion … --variante afirma --no-publish` produce un Short con su variante sin subirlo. Si algo del laboratorio falla, el Short sale como está escrito, a su hora.

---

# Enty Stories · fábrica de Shorts de cuentos

Cada día salen 7 Shorts originales y animados de Enty y sus amigos, listos en YouTube Studio para que los apruebes. No hay que descargar nada.

```
Tarde    Claude (tarea programada «Guiones de Enty Stories») escribe los cuentos que falten → cuentos/*.json
         → push a main (solo llena la cola)
1:00 AM  El Reloj de Enty lanza la producción: voz ES/EN con Chatterbox → escenas vectoriales animadas → video 1080x1920
         → sube a YouTube como privado y marcado "hecho para niños"
7 AM / 9 AM / 11 AM / 3 PM / 5 PM / 7 PM / 9 PM  los publicas desde Studio (o se publican solos si activas ENTY_AUTO_SCHEDULE=1)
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
| `enty/indice.py` | Índice corto de guiones y cola (`python -m enty.indice cuentos\|largos\|sports\|largos-sports`), para que las tareas de guion no lean cada archivo |
| `enty/revision_tecnica.py` | Resolución, fps, LUFS, pico y una hoja de contacto por video, para la revisión diaria |

## Probar en local

```bash
pip install -r requirements.txt
python -m enty.validar cuentos/001-kiki-fresa.json
python -m enty --cuento cuentos/001-kiki-fresa.json --no-publish
```

### Shorts en 3D

`enty/tresd/` dibuja en Blender la misma puesta en escena del 2D (`enty/estudio.py`). La tarde anterior, `stories-3d.yml` toma los cuentos que salen mañana, graba sus voces, mide las fallas (el que tenga una sale en 2D) y reparte el render entre 14 máquinas; en la noche repite solo los cuentos que se corrigieron después y los pedazos que faltaron. Lo hecho queda en GitHub (artefacto `stories-3d-listo`). A la 1 AM `short-diario.yml` lo baja y arma cada video: con `ENTY_3D=1` usa el 3D solo si están todos los pedazos y el cuento no cambió; si no, sale en 2D. La miniatura de un Short en 3D sale de su propio video, y el historial dice cómo salió cada uno (`estilo`: `3d` o `2d`).

Para probar sin publicar: Actions → «Stories · Renderizar en 3D los Shorts de mañana» → Run workflow, con «ensayo» marcado; los videos quedan en el release `pruebas-stories`. El control de fallas es `python -m enty.tresd.calidad --cola` (Python 3.13 y `bpy==5.2.6`); el catálogo está en «Reglas del 3D de Stories» de `CALIDAD.md`.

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

Todo va programado: cada Short recibe un horario libre (7:00, 9:00, 11:00, 15:00, 17:00, 19:00 o 21:00, Ciudad de México), se sube a YouTube
programado a esa hora y se guarda como `publicar_en` en `data/historial.json`. El flujo **"Copiar a Facebook e Instagram"**
(`.github/workflows/redes.yml`) corre un minuto después y sube como Reel a Instagram el que
acaba de salir (`python -m enty.redes`). A Facebook van 4 videos al día por canal, solo los nuevos de las 9 AM, 1, 5 y 9 PM
(`HORAS_FACEBOOK` en `salud/programa.py`): con más, Facebook frena la página. Los .mp4 se guardan en el release `videos` del repositorio, y de ahí
los baja Instagram con su enlace público; si falla, se le sube el archivo.
Para volver a la aprobación manual: variable de Actions `ENTY_AUTO_SCHEDULE=0`.

Necesita el secreto `META_PAGE_TOKEN` (token de página que no caduca, sacado del Explorador de la API Graph).
Para publicar un video a mano: Actions → "Copiar a Facebook e Instagram" → Run workflow → escribe el slug.

## Miniaturas de Enty Stories

`enty/portada.py` dibuja la miniatura de cada Short (una escena del cuento con el título encima) y la pone con el flujo
**Stories · Poner miniaturas** (`stories-miniaturas.yml`), que el Reloj lanza 35 y 20 minutos antes de cada publicación:
una por corrida, primero la del video que está por salir. Los largos y las compilaciones la llevan desde que se suben y,
si YouTube la rechazó, la pone este flujo con la imagen del release `videos`. YouTube limita cuántas acepta al día (a
Stories le puso el alto después de 10), así que las de videos ya publicados van de a poco: una al día, una más por cada
5 días sin rechazos y ninguna en las 24 horas que siguen a uno. Para verlas sin subirlas:
`python -m enty.portada --muestra cuentos/052-*.json --salida /tmp/portadas`. El guion puede traer `miniatura` (texto corto).

## Video largo educativo diario (1:00 pm)

- Guiones en `largos/NNN-slug.json` (formato y reglas en [LARGOS.md](LARGOS.md)). Los escribe la tarea programada de Claude «Guiones de Enty Stories» (colchón de 10 a 14 en cola, hasta 2 al día).
- El flujo **Producir video largo de Enty** (lo lanza el Reloj en la madrugada; subir un guion solo llena la cola) graba las voces en 8 máquinas a la vez, arma el video horizontal (Enty narrando junto a una pizarra animada) y lo programa en YouTube para la 1:00 pm (categoría Educación, hecho para niños, con capítulos y miniatura).
- A la 1:02 pm, **Copiar a Facebook e Instagram** lo sube a la página de Facebook como video normal.
- Probar sin voces: `python -m enty.largo voces largos/001-*.json --demo && python -m enty.largo montar largos/001-*.json --demo --limite 10`
