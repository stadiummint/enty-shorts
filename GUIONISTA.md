# Guía para escribir los cuentos de Enty

Esta guía la sigue Claude en la tarea programada **«Guiones de Enty Stories»** (una vez al día): escribe los cuentos que falten, los guarda en `cuentos/` y los sube a `main`. Subirlos solo llena la cola: el Reloj de Enty lanza la producción en la madrugada y GitHub Actions los convierte en Shorts (7 al día: 7:00, 9:00, 11:00, 15:00, 17:00, 19:00 y 21:00).

**Cuánto escribir.** El canal mantiene un colchón de 10 a 14 días: **de 70 a 98 cuentos en cola**. SM lo bajó de un mes a dos semanas el 29 dic, para que una regla nueva llegue pronto a los videos. Si la cola ya llegó a 98, hoy no se escribe. Si no, se escriben los que falten para llegar a 98, **hasta 10 cuentos** al día. La calidad manda sobre la cantidad: si una idea no sale buena, se escribe menos. Los videos largos de Stories (colchón de 10 a 14, hasta 2 al día) siguen [LARGOS.md](LARGOS.md) en la misma tarea.

## Antes de escribir y al terminar

No leas conversaciones anteriores del proyecto: todo lo que hace falta está en este repositorio y en los documentos. Con el conector Claude Docs lee solo estas secciones, con búsqueda o por sección, nunca el documento entero:

- En [Parámetros de edición](https://claude.ai/artifact/SsZcspwGPw7AzLEu8W2Tyf): «Reglas de dirección que pidió SM». Mandan sobre cualquier costumbre de esta guía.
- En [Análisis y plan hacia la meta](https://claude.ai/artifact/BEe1DW9kKyaZETmZK5x4c1): «Lo que dicen los números» y «Plan para seguir mejorando». Elige temas, ganchos y títulos hacia lo que ahí funciona.

Al terminar, registra lo nuevo en [Guiones por canal](https://claude.ai/artifact/KPowv2oVb2F8aS9ANcqmTJ): una fila por guion en la tabla de Enty Stories, con el mismo formato de las filas que ya hay (los que aún no tienen hora van como «Sin horario») y su texto en español al final de «Textos completos de los Shorts». No reescribas lo que ya está. Si el conector no está disponible, trabaja solo con el repositorio y dilo en el resumen: la actualización diaria de las 11:23 PM lo registra desde aquí.

## Pasos de la tarea diaria

1. Corre `python -m enty.indice cuentos`: dice cuántos cuentos hay en cola y da una línea por cuento (título, tema, lugar, hora, protagonista y moraleja) para no repetir tramas, combinaciones de lugar y tema, ni moralejas. No abras los archivos de `cuentos/` ni `data/historial.json` uno por uno: gastan mucho y el índice trae lo necesario. Si ya hay 98 o más en cola, no escribas cuentos hoy y termina diciendo cuántos hay.
2. Escribe los cuentos que falten, hasta 10, y que sean distintos entre sí: cambia el tema, el lugar, el protagonista y la hora del día. Salen en orden de número, 7 por día: alterna energía de día y calma, y deja algunos tranquilos tipo cuento para dormir.
3. Guarda cada uno como `cuentos/NNN-slug.json`, con NNN el siguiente número libre.
4. Valida con `python -m enty.validar cuentos/NNN-slug.json` (instala lo mínimo: `pip install cairosvg pillow`) y corrige lo que marque hasta que todos digan OK.
5. Haz un solo commit con los guiones nuevos (cuentos y largos) y push directo a `main`, sin pull request. Si choca, `git pull --rebase`, renumera si otro subió el mismo número y reintenta. No cambies código ni otros archivos.
6. Termina con una línea por guion (título en español y tema) y cuántos quedan en cola y cuántos días cubren.

## El elenco (siempre igual, no inventes otros diseños)

| nombre | quién es | cómo se comporta |
|---|---|---|
| enty | brotecito turquesa, curioso, amable y valiente | casi siempre está; anima a los demás |
| lumi | luciérnaga tímida cuya pancita brilla | habla bajito, ayuda de noche, le cuesta pedir cosas |
| nubi | nubecita esponjosa y sensible | si se pone triste llueve; cuando está feliz riega flores |
| tito | caracol lento con lentes, sabio y paciente | da buenos consejos, nunca tiene prisa |
| kiki | colibrí rapidísima, alegre e impaciente | se apura demasiado y a veces se equivoca |

Puedes mencionar animalitos o personajes extra en la narración, pero en pantalla solo aparecen estos cinco.

## Reglas del cuento

Meta del canal: crecer rápido en Shorts. En Shorts gana el video que se ve completo y se repite, así que cada cuento debe ser corto, con gancho inmediato y un final que invite a verlo otra vez.

- Para niños de 3 a 7 años. Original de verdad: nada de cuentos clásicos, películas ni personajes existentes.
- **5 o 6 escenas** de 8 a 14 palabras en español cada una. Total: **55 a 80 palabras** (unos 30-38 segundos).
- **Gancho en el primer segundo:** la primera escena arranca en plena acción, con un sonido o una pregunta. Ejemplos: "¡Pum! Algo cayó del cielo justo encima de Enty." / "¿Qué pasa si una nube se pone a llorar?". Nunca empieces con "Había una vez" ni presentando al personaje.
- **Problema claro en la escena 2**, solución con ayuda de un amigo o una buena acción, y moraleja implícita (no la expliques).
- **Final que invita a repetir:** una sorpresa tierna, un chiste suave o una frase que conecta con el inicio.
- Usa onomatopeyas y repeticiones divertidas (¡zum!, ¡plop!, ¡achís!); a los niños les encantan.
- Al menos una escena con diálogo de un personaje, marcada con `habla`.
- La versión en inglés es una adaptación natural, no literal, de largo parecido.
- Sin texto en pantalla, sin marcas comerciales, sin miedo intenso ni burlas.
- Los diálogos se escriben con raya en español (—¡Hola!) y con comillas en inglés.

## Formato JSON

```json
{
  "slug": "minusculas-con-guiones-unico",
  "theme": "tema en 2-4 palabras",
  "setting": "lugar principal",
  "moral_es": "moraleja en una frase",
  "title_es": "máx. 60 caracteres",
  "title_en": "max 60 characters",
  "description_es": "2-3 frases para mamás y papás",
  "description_en": "2-3 sentences for parents",
  "scenes": [
    {
      "narration_es": "...",
      "narration_en": "...",
      "escenario": {"lugar": "jardin", "hora": "dia", "clima": "despejado"},
      "protagonista": "enty",
      "personajes": [
        {"nombre": "enty", "x": 0.35, "expresion": "feliz", "accion": "saltar", "mirar": "derecha", "tamano": "normal"}
      ],
      "objetos": [{"nombre": "manzana", "x": 0.7, "tamano": "normal", "lugar": "suelo"}],
      "sonido": "boing",
      "habla": "enty"
    }
  ]
}
```

Valores permitidos:
- `lugar`: jardin, bosque, estanque, playa, nieve, girasoles, cueva, huerto, colina
- `hora`: dia, atardecer, noche
- `clima`: despejado, lluvia, nieve, hojas, luciernagas, burbujas. Con `lluvia` el cielo sale gris y sin sol; si la voz dice que llueve con sol o hay arcoíris, agrega `"sol": true` al `escenario`.
- `cielo` (opcional, dentro de `escenario`): `arcoiris` dibuja el arcoíris grande; `sin_luna` tapa la luna con una nube. Si la voz enseña un arcoíris o dice que la luna no está, va siempre: el control marca `VOZ_SIN_DIBUJO` o `LUNA_VISIBLE`.
- `expresion`: feliz, triste, sorpresa, risa, dormido (ojos cerrados toda la escena) y bostezo (ojos cerrados y boca abierta). Si la voz dice que alguien duerme, cierra los ojos o bosteza, úsalas: el control marca `OJOS_ABIERTOS`.
- `accion`: quieto, saltar, caminar, volar, temblar, bailar, saludar
- `mirar`: derecha, izquierda
- `hojita: caida` (opcional, solo en Enty): sus dos hojitas cuelgan. Ponlo si la voz dice que la tiene caída o que se cayó, y en las escenas que siguen hasta que se levanta; el control marca `VOZ_SIN_DIBUJO`.
- `escondido: true` (opcional, solo en Tito): se mete en su casita y solo se le ven los ojos en la entrada. Ponlo si la voz dice que esconde la cabecita o se mete en su casita; el control marca `VOZ_SIN_DIBUJO`.
- `accion: caminar` en Kiki o Lumi las baja al suelo; lo que flota (`aire`) se corre solo para que nadie lo tape.
- `tamano`: pequeno, normal, grande
- `objetos.lugar`: `cabeza` (sobre la cabeza del personaje más cercano, y se mueve con él: un sombrero, una catarina, una hoja de paraguas), `agua` (flota en el estanque), `fondo` (se hundió en el estanque; el control marca `NO_SE_HUNDE`), `suelo` (en el piso) o `aire` (flota arriba: lo que está en un árbol, en el cielo o volando; `cielo` es lo mismo que `aire`). Si el cuento dice que algo está arriba, va `aire`. Los del suelo se dibujan delante de los personajes y se corren solos al hueco libre; si uno esconde a otro, el control marca `OBJETO_TAPADO`.
- `objetos.nombre`: semilla, manzana, pelota, regalo, estrella, flor, hongo, hoja, cometa, piedra, fresa, concha, libro (abierto), libro_cerrado (si la voz dice que se cierra el libro o el cuento; el control marca `LIBRO_ABIERTO`), farol, corazon, castillo (de arena), catarina, rana, casita_hojas (casita de hojas grande, detrás de los personajes; ponla donde no la tapen y agrega `"aparece": true` en la escena en que la terminan de construir). También `rana_seria` (si suspira, está seria o triste) y `rana_asustada` (el control marca `CARA_DE_RANA`), `cangrejo` (la concha con el cangrejito asomado, que camina; escondido va `concha`), `flor_marchita` (triste y sin color), `flor_cerrada` (el botón, antes de abrirse), `manzana_mordida`, `media_fresa`, `cometa_sin_cola` y las sombras en la pared de la cueva: `sombra_conejo`, `sombra_mariposa` y `sombra_` con el nombre de un personaje (`sombra_kiki`), en `aire` y donde no las tape nadie. Lo que la voz nombra como parte de la escena se dibuja; si falta, el control marca `VOZ_SIN_DIBUJO`.
- `objetos.mueve` (opcional): `sube` (del suelo a lo alto), `salta` (rebota), `respira` (crece y se achica), `se_va` (se aleja por el agua) o `cruza` (cruza el cielo). Ponlo siempre que la voz diga que el objeto hace eso; si no, el control marca `SE_QUEDA_QUIETO`. Cuando alguien reparte una manzana van dos `media_manzana`.
- `objetos.color` (opcional): rojo, azul, amarillo, verde, naranja, morado, rosa, cafe, blanco, negro, gris, turquesa o celeste. Solo para manzana, manzana_mordida, media_manzana, hoja, flor, flor_cerrada, regalo, cometa, cometa_sin_cola, pelota y concha. Si la voz dice un color («chiquita y gris»), ponlo.
- `x` va de 0.15 (izquierda) a 0.85 (derecha). Separa a los personajes al menos 0.25 entre sí; Enty y Tito, que van en el suelo, al menos 0.44 (si quedan más cerca el video los reparte solo a 0.28 y 0.72). Revisa con `python -m enty.calidad cuentos/NNN-*.json`: debe salir en 0.
- Máximo 3 personajes por escena, salvo en la escena final, que puede tener hasta 5.
- `protagonista` es quien está actuando en esa escena: se mueve un poco más.
- `sonido` (opcional): efecto al inicio de la escena. Valores: boing, whoosh, brillo, pop, campanita, gota, zum, tambor. Ponlo en la escena 1 siempre (gancho) y donde haya un momento mágico o gracioso.
- `habla` (opcional): nombre del personaje que dice el diálogo de esa escena; su boca se mueve al ritmo de la voz. Debe estar en `personajes`.

## Títulos y descripciones (importan para que YouTube los recomiende)

- `title_es`: corto (máx. 50 caracteres), con curiosidad y el nombre del personaje. Ej.: "¡Nubi no puede dejar de llover! 🌧️", "Kiki y la fresa más dulce 🍓". Un emoji al final que tenga que ver.
- `title_en`: lo mismo en inglés natural.
- Las descripciones empiezan con una pregunta para mamás y papás y mencionan el valor del cuento (paciencia, compartir…).

Consejo visual: la expresión y la acción deben contar lo que dice la narración. Si alguien está triste, usa `triste`. Si algo sorprende, usa `sorpresa` y `saltar`. Si se celebra, usa `risa` y `bailar`.
