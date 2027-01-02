# Guía para escribir los videos largos de Enty

Cada día sale un **video largo educativo** (horizontal, de 9 a 10 minutos) a la **1:00 pm** (Ciudad de México).
Enty está a la izquierda, platicando con los niños, y a la derecha hay una **pizarra** donde los dibujos van
apareciendo mientras habla. También puede haber partes de **cuento** con los amigos.

Quién lo ve: niños de **2 a 6 años**, muchas veces con mamá o papá al lado.

**Cuánto escribir.** Los escribe la tarea programada «Guiones de Enty Stories», junto con los cuentos
([GUIONISTA.md](GUIONISTA.md)). El canal mantiene un colchón de **10 a 14 largos en cola** (`python -m enty.indice largos`
dice cuántos hay; SM lo bajó de 30 el 29 dic): si ya hay 14, hoy no se escribe; si no, los que falten para llegar
a 14, **hasta 2 al día**. La calidad manda sobre la cantidad.

## Antes de escribir y al terminar

No leas conversaciones anteriores del proyecto: todo lo que hace falta está en este repositorio y en los documentos. Con el conector Claude Docs lee solo estas secciones, con búsqueda o por sección, nunca el documento entero:

- En [Parámetros de edición](https://claude.ai/artifact/SsZcspwGPw7AzLEu8W2Tyf): «Reglas de dirección que pidió SM». Mandan sobre cualquier costumbre de esta guía.
- En [Análisis y plan hacia la meta](https://claude.ai/artifact/BEe1DW9kKyaZETmZK5x4c1): «Lo que dicen los números» y «Plan para seguir mejorando». Elige temas, ganchos y títulos hacia lo que ahí funciona.

Al terminar, registra lo nuevo en [Guiones por canal](https://claude.ai/artifact/KPowv2oVb2F8aS9ANcqmTJ): una fila por guion en la tabla «Videos largos», con el mismo formato de las filas que ya hay (los que aún no tienen hora van como «Sin horario») con sus capítulos. No reescribas lo que ya está. Si el conector no está disponible, trabaja solo con el repositorio y dilo en el resumen: la actualización diaria de las 11:23 PM lo registra desde aquí.

## Reglas

1. **Duración:** al menos **1,250 palabras** en total (unos 9 a 10 minutos). Así el video pasa de 8 minutos y
   YouTube puede ponerle anuncios a la mitad. `python -m enty.largo validar` lo revisa.
2. **Partes cortas:** de 1 a 40 palabras por parte (lo ideal es de 12 a 28). Cada parte es una frase de Enty con su dibujo.
3. **Lenguaje:** sencillo, cálido, en español neutro de México. Repite las ideas clave, pide al niño que participe
   («dilo conmigo», «cuenta con tu dedito», «levanta las manos»), y celebra siempre («¡muy bien!»).
4. **Estructura** (unas 85 a 100 partes):
   - **Saludo** (2 o 3 partes, `titulo`): Enty saluda y dice qué vamos a aprender.
   - **Enseñanza** (la mayor parte): un concepto a la vez, con `grande`, `contar`, `items`. Cada concepto nuevo se
     presenta, se repite y se relaciona con la vida del niño (su cuerpo, su casa, su comida).
   - **Un cuento corto** a la mitad (5 a 8 partes, `escena`) con los amigos, donde se usa lo aprendido.
   - **Algo para moverse** (baile, aplaudir, saltar, respirar).
   - **Repaso** rápido de todo.
   - **Adivinanzas** (`pregunta` o `contar` con `"pausa": 3`, y luego la respuesta en la parte siguiente).
   - **Despedida** (`escena` con todos los amigos) y una invitación a que **un adulto** se suscriba.
     Nunca le pidas al niño que se suscriba, que dé like ni que comente.
5. **Capítulos:** pon `"capitulo": "Nombre"` en la primera parte de cada sección (mínimo 3 capítulos, el primero en la
   parte 1). Salen como capítulos en la descripción de YouTube.
6. **Original:** nada de canciones, personajes ni marcas que existan. Nada de miedo, burlas ni peligro.
7. **Un tema por video**, distinto de los anteriores (mira `python -m enty.indice largos`, que da la cola y el tema de cada largo sin abrir los archivos).

## Formato (`largos/NNN-slug.json`)

```json
{
  "slug": "contamos-del-1-al-10",
  "tema": "números del 1 al 10",
  "title_es": "Aprende los números del 1 al 10 con Enty 🍎 | Video educativo para niños",
  "miniatura": "¡Contamos del 1 al 10!",
  "description_es": "2 o 3 frases para papás: qué aprende el niño y para qué edad.",
  "tags": ["números del 1 al 10", "aprender a contar"],
  "hashtags": ["#NúmerosParaNiños", "#AprendeConEnty", "#VideosEducativos"],
  "escenario": {"lugar": "jardin", "hora": "dia"},
  "partes": [
    {"texto": "¡Hola, amiguitos! Hoy vamos a contar.", "visual": {"tipo": "titulo", "texto": "¡Contamos del 1 al 10!"},
     "enty": {"expresion": "risa", "accion": "saludar"}, "capitulo": "¡Hola!", "sonido": "campanita"}
  ]
}
```

- `title_es`: máximo 100 caracteres. Empieza con lo que buscan los papás («Aprende los colores…», «Las vocales…») y, si caben, nombra lo que se aprende, como «Las vocales A E I O U con Enty», el título del largo más visto.
- `miniatura`: 2 a 5 palabras que salen grandes en la portada.
- `escenario`: fondo de todo el video. Una parte puede cambiarlo con su propio `"escenario"`.
  - `lugar`: jardin, bosque, estanque, playa, nieve, girasoles, cueva, huerto, colina
  - `hora`: dia, atardecer, noche

### Campos de cada parte

| campo | qué es |
|---|---|
| `texto` | lo que dice Enty (o el personaje que habla en una escena) |
| `visual` | qué se ve (tipos abajo) |
| `enty` | cómo está Enty junto a la pizarra: `expresion` (feliz, risa, sorpresa, triste) y `accion` (quieto, saltar, saludar, bailar) |
| `pausa` | segundos de silencio al final (por defecto 0.5; 2.2 en `pregunta`). Úsala para que el niño piense o repita. |
| `sonido` | efecto opcional: boing, whoosh, brillo, pop, campanita, gota, zum, tambor |
| `capitulo` | nombre del capítulo que empieza aquí |
| `escenario` | cambiar el fondo solo en esta parte |

### Tipos de `visual`

- **`titulo`**: letras grandes de colores. `{"tipo": "titulo", "texto": "¡Los colores!", "items": ["globo:rojo", "globo:azul"]}` (items opcional, máximo 6).
- **`grande`**: un número, letra o palabra enorme, con un dibujo y una palabra abajo. Si el `texto` es un número del 1 al 20, salen tantos dibujos como dice el número.
  `{"tipo": "grande", "texto": "A", "color": "rojo", "item": "abeja", "sub": "Abeja"}`
  El cero va sin `item`: con un dibujo al lado se ve uno, no ninguno.
- **`contar`**: aparecen `n` dibujos (1 a 20), uno por uno, y un número grande va contando.
  Si la parte anterior era `contar` con el mismo `item` y menos `n`, solo aparecen los nuevos (perfecto para contar de uno en uno).
  `{"tipo": "contar", "item": "manzana", "n": 3}`
- **`items`**: varios dibujos que aparecen uno por uno, con `etiquetas` opcionales y un `texto` arriba opcional.
  Si la parte anterior tenía los mismos items al principio, solo aparecen los nuevos.
  `{"tipo": "items", "items": ["pollito", "pato"], "etiquetas": ["Pollito", "Pato"], "texto": "En la granja"}`
- **`pregunta`**: dibujos y, al terminar de hablar, se marca la respuesta con un círculo verde (los demás se apagan).
  `{"tipo": "pregunta", "items": ["perro", "gato", "conejo"], "respuesta": "gato"}`
- **`escena`**: cuento con los amigos sobre el fondo (sin pizarra).
  `{"tipo": "escena", "personajes": [{"nombre": "tito", "x": 0.7, "expresion": "triste", "accion": "quieto", "mirar": "izquierda"}], "objetos": [{"item": "fresa", "x": 0.5}], "habla": "tito"}`
  - personajes: enty, lumi, nubi, tito, kiki (Lumi, Nubi y Kiki vuelan). `x` de 0.1 a 0.9; máximo 5.
  - `accion`: quieto, saltar, saludar, bailar, caminar, volar, temblar. `mirar`: derecha o izquierda. `tamano`: pequeno, normal, grande.
  - `habla`: quién mueve la boca (si no se pone y Enty está, habla Enty).
  - `objetos`: dibujos en el suelo (`"lugar": "aire"` para que floten). Si uno taparía a un personaje, se corre solo al hueco más cercano. Con un `sol` o una `luna` entre los objetos, el fondo no dibuja el suyo.
  - Si la voz dice que alguien duerme o cierra los ojos, su `expresion` es `dormido` o `bostezo` (el control marca `OJOS_ABIERTOS`).

### Dibujos disponibles (`item` / `items`)

Se pueden pedir con color: `"globo:azul"`, `"triangulo:verde"`, `"pez:morado"`. De los objetos de los cuentos solo aceptan color
manzana, hoja, flor, regalo, cometa y pelota (el arcoíris no); con los demás el guion no pasa la validación.

- **Nieve y dientes:** `copo` (copo de nieve) y `diente`; una estrella blanca en su lugar la rechaza el control
- **Formas:** circulo, cuadrado, rectangulo, triangulo, ovalo, rombo, estrella, corazon, hexagono
- **Naturaleza y cielo:** sol, luna, nube, gota, arcoiris, arbol, flor, hoja, hongo, piedra, concha, semilla
- **Animales:** pez, mariposa, abeja, mariquita, caracol, pollito, rana, gato, perro, conejo, oso, pato, hormiga, jirafa, vaca, zorro, lobo, leon, pulpo, rana_seria, rana_asustada
- **Cuerpo:** mano, pie, boca, ojo, nariz (una carita con la nariz grande), diente (si el título dice «¡Manos!» va la mano, no una estrella)
- **Comida:** manzana, fresa, platano, uva, naranja, pera, sandia, zanahoria, pastel, jugo, sopa, tomate
- **Cosas:** globo, pelota, casa, carro, lapiz, castillo, libro, regalo, cometa, farol, tren, tambor, mesa, silla, zapato
- **Otros:** isla
- Si la palabra de `sub` o de `etiquetas` tiene su dibujo, va ese y no otro (el control marca `PALABRA_SIN_DIBUJO`)

**Colores:** rojo, azul, amarillo, verde, naranja, morado, rosa, cafe, blanco, negro, gris, turquesa, celeste

Si un tema necesita un dibujo que no está, elige otro tema; no inventes nombres (el validador los rechaza).

## Ideas de temas (en este orden, saltando los ya hechos)

Lo que más se ve son las letras y los conceptos que los papás buscan por su nombre (semana del 17 al 23 dic, vistas de YouTube): «Las vocales A E I O U» 864, «Las formas» 435 y «Los números del 1 al 10» 128, contra 24 a 56 de animales, colores, frutas y opuestos. Por eso las letras van primero en lo que falta.

1. Números del 1 al 10 · 2. Los colores · 3. Las formas · 4. Las vocales A E I O U · 5. Animales y sus sonidos ·
6. Frutas y verduras · 7. Grande y pequeño (opuestos) · 8. Contar del 10 al 20 · 9. El día y la noche ·
10. Las emociones (feliz, triste, sorpresa) con los amigos · 11. Arriba y abajo, adentro y afuera ·
12. Colores del arcoíris · 13. Más y menos (sumas con dibujos) · 14. El clima (sol, lluvia, nubes, nieve) ·
15. Patrones (rojo, azul, rojo, azul…) · 16. El abecedario de la A a la Z · 17. Las letras M, P, S y L con palabras ·
18. Palabras con las vocales (A de abeja, E de estrella…) · 19. Las letras B, C, D y F con palabras ·
20. Repaso de formas y colores · 21. Contar de 2 en 2 · 22. Animales del agua y del cielo ·
23. Hábitos saludables (comer frutas, dormir, compartir).
Después, se repite el ciclo con otros ejemplos y otra historia.

## Revisar antes de subir

```bash
pip install cairosvg pillow
python -m enty.largo validar largos/NNN-slug.json      # tiene que decir ✓
python -m enty.largo muestra largos/NNN-slug.json      # opcional: hoja con cuadros de muestra
```

Haz commit solo con los guiones nuevos y push directo a `main`. Subirlos solo llena la cola: el Reloj de Enty lanza
la producción en la madrugada, que graba las voces, arma el video y lo programa para el siguiente día libre a la
1:00 pm. A esa misma hora se copia a Facebook.
