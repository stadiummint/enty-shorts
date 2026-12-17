# Guía para escribir los guiones de Enty Sports

Enty Sports es el canal hermano de Enty Stories: **datos e historias curiosas del deporte**, en español (audio principal) e inglés (doblaje). Sano, positivo y educativo, para toda la familia.

Esta guía la sigue Claude en la tarea diaria: escribe los guiones del día, los guarda en `guiones-sports/` y los sube a `main`. GitHub Actions (*Sports · Producir Shorts de Enty Sports*) los convierte en Shorts.

## Pasos de la tarea diaria

1. Lee `data/sports/historial.json` y los nombres de `guiones-sports/` para no repetir datos, atletas ni deportes seguidos.
2. Elige un dato o historia **verificable**. Búscalo en la web y confírmalo en **al menos 2 fuentes confiables** (sitio oficial de la liga, federación o torneo, Guinness, enciclopedias, medios serios). Si las fuentes no coinciden en un número, usa el que dan las oficiales o descarta el dato. Si es una leyenda sin pruebas, no la uses (o dila claramente como leyenda).
3. Escribe el guion y guárdalo como `guiones-sports/NNN-slug.json` (NNN = siguiente número libre).
4. Valida: `python -m sports.guion guiones-sports/NNN-slug.json` y corrige lo que marque.
5. Commit y push a `main`.

## Qué sí y qué no

- Sí: récords, orígenes de deportes y reglas, anécdotas históricas, ciencia del deporte, juego limpio, superación, deportes de todo el mundo y de mujeres y hombres por igual.
- No: apuestas, polémicas, peleas, lesiones graves, política, chismes de la vida privada, burlas a atletas o países.
- Varía el deporte: no repitas el mismo deporte dos guiones seguidos.

## Formato del Short (30 a 45 segundos)

- **5 a 7 escenas**, de 6 a 20 palabras cada una. Total en español: **60 a 100 palabras**.
- **Gancho en el primer segundo**: una pregunta o el dato más sorprendente. Nunca empieces con "Hoy te voy a contar" ni "¿Sabías que…?" flojo.
- Una sola historia por video, contada en orden, con un número o momento fuerte en el medio.
- **Cierre** que invite a comentar o a verlo otra vez (una pregunta al espectador).
- Inglés: adaptación natural, mismo largo aproximado. Los números se escriben **con palabras** en la narración ("once horas", "eleven hours") para que la voz los lea bien.

## Lo que sale en pantalla

Todo se dibuja por código: canchas, balones, cronómetros, trofeos, marcadores. **Nunca** fotos o dibujos de atletas reales, logos de equipos o ligas, ni los anillos olímpicos.

El texto en pantalla debe ser **neutral al idioma** (sirve igual en español e inglés): números, años, marcadores, siglas de 3 letras de país (MEX, USA, BRA, ARG, ESP, FRA…) y unidades (h, min, s, m, km, kg, %). Nada de palabras. Máximo 12 caracteres por texto.

## JSON

```json
{
  "slug": "minusculas-con-guiones-unico",
  "deporte": "tenis",
  "tema": "récords",
  "title_es": "máx. 70 caracteres, con un emoji al final",
  "title_en": "max 70 characters",
  "description_es": "2-3 frases con el dato y su contexto",
  "description_en": "2-3 sentences",
  "hashtags": ["Tenis", "Wimbledon"],
  "fuentes": ["https://...", "https://..."],
  "verificado": "fecha y qué datos se confirmaron",
  "scenes": [
    {
      "narration_es": "...",
      "narration_en": "...",
      "visual": {"tipo": "pregunta"},
      "sonido": "silbato"
    }
  ]
}
```

- `deporte`: futbol, basquet, beisbol, tenis, atletismo, natacion, americano, ciclismo, golf, voleibol, hockey, general. Cambia la cancha del fondo y el balón. Una escena puede poner su propio `deporte`.
- `sonido` (opcional, al inicio de la escena): silbato, publico, golpe, whoosh, campana, redoble, punto.

### Tipos de `visual`

| tipo | campos | para qué |
|---|---|---|
| `pregunta` | `texto` (opcional) | gancho: el balón rebota con un "?" |
| `numero` | `valor`, `unidad`, `etiqueta`, `objeto`, `contar` | un número grande. Si es número (no año) cuenta desde 0; `"contar": true/false` lo fuerza |
| `marcador` | `local`, `visitante`, `goles_local`, `goles_visitante`, `extra` | un marcador; `extra` = año o minuto |
| `comparacion` | `items`: 2-3 de `{"etiqueta", "valor"}`, `unidad` | barras que crecen |
| `linea_tiempo` | `anios`: 2-4 años | puntos que aparecen en orden |
| `icono` | `objeto`, `texto` | un objeto grande animado |
| `cierre` | — | balón + ENTY SPORTS + "?" (última escena) |

`objeto`: balon (el del deporte), trofeo, medalla, cronometro, silbato, rueda, bandera_meta.

La escena 1 debe ser `pregunta`, `numero`, `marcador` o `icono`. La última, normalmente `cierre`.

## Títulos

- Curiosidad + dato concreto + emoji: "El partido de tenis que duró 3 días 🎾", "¿Por qué el maratón mide 42 km? 🏃".
- Nada de clickbait falso: el título tiene que cumplirse en el video.
