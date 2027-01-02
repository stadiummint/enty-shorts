# Guía para escribir los guiones de Enty Sports

Enty Sports es el canal hermano de Enty Stories: **datos e historias curiosas del deporte**, en español (audio principal) e inglés (doblaje). Sano y positivo, escrito para adultos que siguen el deporte: el 65 % del público tiene de 25 a 44 años (YouTube Analytics, 20 dic). Tono de plática entre aficionados, sin hablarle a un niño; apto para toda la familia.

Esta guía la sigue Claude en la tarea programada **«Guiones de Enty Sports»** (una vez al día): escribe los guiones de Short y de video largo que falten, los guarda en `guiones-sports/` y `largos-sports/` y los sube a `main`. Subirlos solo llena la cola: el Reloj de Enty lanza la producción en la madrugada y GitHub Actions (*Sports · Producir Shorts de Enty Sports* y *Sports · Producir video largo de Enty Sports*) los convierte en videos y los programa (8 Shorts al día: 7:00, 9:00, 11:00, 15:00, 17:00, 19:00, 21:00 y 1:00 del día siguiente, este último a prueba desde el 28 dic; 1 largo a las 13:00).

**Cuánto escribir.** El canal mantiene un colchón de 10 a 14 días: **de 80 a 112 Shorts y de 10 a 14 largos en cola**. SM lo bajó de un mes a dos semanas el 29 dic, mientras dure el laboratorio de arranque, para que una regla nueva llegue pronto a los videos. Si la cola ya tiene 112 Shorts, hoy no se escriben Shorts; si ya tiene 14 largos, hoy no se escriben largos. Si falta, se escribe lo que falte para llegar a esos números, **hasta 10 Shorts y hasta 2 largos** al día. La calidad manda sobre la cantidad: si un dato no se puede verificar bien, se escribe menos. Como un guion puede salir hasta dos semanas después, evita datos que caducan (rachas en curso, «el récord actual» de algo que se sigue jugando): cuenta historias cerradas o di el año.

## Antes de escribir y al terminar

No leas conversaciones anteriores del proyecto: todo lo que hace falta está en este repositorio y en los documentos. Con el conector Claude Docs lee solo estas secciones, con búsqueda o por sección, nunca el documento entero:

- En [Parámetros de edición](https://claude.ai/artifact/SsZcspwGPw7AzLEu8W2Tyf): «Reglas de dirección que pidió SM». Mandan sobre cualquier costumbre de esta guía.
- En [Análisis y plan hacia la meta](https://claude.ai/artifact/BEe1DW9kKyaZETmZK5x4c1): «Lo que dicen los números» y «Plan para seguir mejorando». Elige temas, ganchos y títulos hacia lo que ahí funciona.

Al terminar, registra lo nuevo en [Guiones por canal](https://claude.ai/artifact/KPowv2oVb2F8aS9ANcqmTJ): una fila por guion en la tabla de Enty Sports (los largos, en «Videos largos»), con el mismo formato de las filas que ya hay (los que aún no tienen hora van como «Sin horario») y el texto en español de cada Short al final de «Textos completos de los Shorts». No reescribas lo que ya está. Si el conector no está disponible, trabaja solo con el repositorio y dilo en el resumen: la actualización diaria de las 11:23 PM lo registra desde aquí.

## Pasos de la tarea diaria

1. Corre `python -m enty.indice sports` y `python -m enty.indice largos-sports`: dicen cuántos guiones hay en cola y dan una línea por guion (título, deporte, tema y, en los largos, cada dato) para no repetir datos, atletas ni deportes seguidos. No abras los guiones ni los historiales uno por uno: el índice trae lo necesario. Abre un guion solo si necesitas comparar un dato concreto. Si ya hay 112 o más Shorts y 14 o más largos en cola, no escribas hoy y termina diciendo los dos números. Que no se repita el deporte en guiones seguidos (mira también el último de la cola) y reparte los deportes de esta guía.
2. Elige un dato o historia **verificable**. Búscalo en la web y confírmalo en **al menos 2 fuentes confiables** (sitio oficial de la liga, federación o torneo, Guinness, enciclopedias, medios serios). Si las fuentes no coinciden en un número, usa el que dan las oficiales o descarta el dato. Si es una leyenda sin pruebas, no la uses (o dila claramente como leyenda). En `fuentes` van solo URL que hayas abierto en esa búsqueda, nunca de memoria.
3. Escribe el guion y guárdalo como `guiones-sports/NNN-slug.json` (NNN = siguiente número libre). Si va a salir durante una prueba del laboratorio de arranque, lleva también su variante (abajo, «Laboratorio de arranque»).
4. Valida: `python -m sports.guion guiones-sports/NNN-slug.json` y corrige lo que marque. Luego corre el control del 2D, `python -m sports.calidad2d guiones-sports/NNN-slug.json` (necesita `libcairo2` y `pip install cairocffi pillow numpy`): si marca un error, ajusta el texto en pantalla o el `dibujo` de esa escena hasta que salga en 0.
5. Corre `python -m sports.laboratorio`: dice qué prueba corre, cuál sigue y qué guiones de la cola saldrán en esas fechas sin su variante. A esos escríbeles solo `variantes` (hasta 20 al día, primero los que salen antes), sin tocar nada más del guion, y valídalos como en el paso 4.
6. Haz un solo commit con los guiones nuevos (Shorts y largos) y las variantes, y push directo a `main`, sin pull request. Si choca, `git pull --rebase`, renumera si otro subió el mismo número y reintenta. No cambies código ni otros archivos, salvo agregar fichas en `data/sports/reparto.json` y `data/sports/sedes.json` (abajo, «Personas, uniformes, trofeos y lugares reales»).
7. Termina con una lista: título en español y deporte de cada guion nuevo, cuántos quedan en cola (Shorts y largos), cuántos días cubren y cuántos guiones de la cola siguen sin la variante de una prueba.

## Qué sí y qué no

- Sí: récords, orígenes de deportes y reglas, anécdotas históricas, ciencia del deporte, juego limpio, superación, deportes de todo el mundo y de mujeres y hombres por igual.
- No: apuestas, polémicas, peleas, lesiones graves, política, chismes de la vida privada, burlas a atletas o países.
- Varía el deporte: no repitas el mismo deporte dos guiones seguidos.
- **Más fútbol**: es lo que más retiene y más suscriptores trae. Al menos 1 de cada 4 Shorts es de fútbol, de preferencia con historias de México y Argentina (de ahí viene la mitad del público), sin repetir deporte seguido.
- **Poco fútbol americano**: es el deporte que menos vistas junta (768 de promedio en sus 2 primeros Shorts, contra 1,033 a 1,206 de los demás; lectura del 23 dic). Máximo 1 de cada 14 Shorts hasta que uno de americano pase de 1,000 vistas.

## Formato del Short (20 a 30 segundos)

Por qué (Analytics del 20 dic): la mitad del público desliza en el primer segundo y casi todos se van entre el segundo 4 y el 9 de Shorts de 35 a 43 s. Los que más se ven (golf, maratón) son los que se repiten porque el final regresa al inicio.

- **5 escenas**, de 5 a 18 palabras cada una. Total en español: **55 a 70 palabras** (la voz lee ~2.5 palabras por segundo: 22 a 28 s). El validador lo exige al escribir.
- **El dato más fuerte va en la primera frase**, dentro de la pregunta o justo después: «¿Sabías que el penal lo inventó un portero?», no «¿Sabes quién inventó el penal?» y el dato tres escenas después.
- Sin introducciones, sin «hoy te cuento», sin relleno entre escenas: cada escena agrega un dato nuevo.
- **Abre siempre con una pregunta que presente el tema**: la primera frase del video es una pregunta que dice de qué deporte y de qué historia se trata ("¿Te imaginas un partido de tenis que dura tres días?", "¿Por qué un campo de golf tiene dieciocho hoyos?", "¿Te imaginas cruzar nadando el mar entre Francia e Inglaterra?"). Quien llega sin contexto debe entender en el primer segundo de qué va el Short. No arranques contando la historia a medias ("En 1926, una joven…"), ni con "Hoy te voy a contar", ni con un "¿Sabías que…?" flojo. El dato más sorprendente puede ir justo después de la pregunta, en la misma escena. El validador rechaza el guion si la escena 1 no abre con pregunta en español y en inglés.
- Una sola historia por video, contada en orden.
- **Cierre corto** (última escena): una pregunta al espectador que termine en «Comenta.» y, cuando se pueda, una frase que regrese al gancho del inicio para que el Short se vuelva a ver («…Por eso el home tiene cinco lados.»).
- Inglés: adaptación natural, mismo largo aproximado. Los números se escriben **con palabras** en la narración ("once horas", "eleven hours") para que la voz los lea bien.
- **Siglas y palabras en inglés se escriben normal** (MLB, strike, pitcher): nunca «eme ele be» ni «estráik» en el guion, porque el subtítulo sale igual que el guion. La voz las dice bien sola (`sports/pronunciacion.py`); `python -m sports.pronunciacion "frase"` enseña cómo se le mandan. Si una palabra en inglés no está en `data/sports/pronunciacion.json`, anótala en el resumen de la tarea y la revisión de las 9:37 PM la agrega (la lista es código: va por pull request).

## Laboratorio de arranque (desde el 31 dic)

SM lo aprobó el 29 dic. Cada día la mitad de los Shorts sale como dice esta guía (control) y la otra mitad con **un solo cambio**, el de la semana (variante). Las dos mitades se turnan por horario y por día, cuatro y cuatro, y cada noche el reporte de números arma solo la tabla de cómo va cada una (está en «Laboratorio de arranque» de Análisis y plan). Así se decide con números qué apertura retiene más.

- **El calendario** está en `data/sports/laboratorio.json`: qué prueba corre, de qué fecha a qué fecha (de publicación, en hora de Ciudad de México) y cuál es el cambio. `python -m sports.laboratorio` lo imprime y lista los guiones de la cola que saldrán durante una prueba sin su variante.
- **El guion se escribe igual que siempre**, con todas las reglas de esta guía: esa versión es el control. La otra va en el mismo archivo, en `variantes`, con el nombre de la prueba y solo lo que cambia de cada escena (el número de escena empieza en 1):

  ```json
  "variantes": {"afirma": {"scenes": {"1": {"narration_es": "...", "narration_en": "..."}}}}
  ```

  De una escena se puede cambiar `narration_es`, `narration_en`, `visual`, `dibujo` y `sonido`. El título, la descripción, la miniatura y las fuentes son los mismos en las dos versiones.
- **La variante dice lo mismo que el guion**: los mismos datos, ya verificados, y ni un dato nuevo. Y dura lo mismo: la escena cambia 3 palabras como máximo en cada idioma, para que lo único distinto sea lo que se prueba.
- **Prueba «afirma», del 31 dic al 6 ene: apertura que afirma.** La escena 1 dice el dato más fuerte como afirmación, sin pregunta, en español y en inglés: «El penal lo inventó un portero: William McCrum, en Irlanda, hace más de un siglo.» en vez de «¿Sabías que el penal lo inventó un portero? Fue William McCrum, en Irlanda.». Si la escena 1 solo pregunta y la respuesta llega en la escena 2, la variante afirma lo curioso sin adelantar la respuesta: «Muchos nadadores olímpicos usan dos gorros, uno encima del otro.». Solo cambia la escena 1. El signo «?» del dibujo `pregunta` se quita solo cuando la voz no pregunta.
- **Qué guiones llevan variante**: los que vayan a salir durante una prueba del calendario. La cola se publica en orden, 8 al día. A un guion que saldrá después de la última prueba del calendario no se le escribe variante.
- El validador (`python -m sports.guion`) y el control del 2D (`python -m sports.calidad2d`, regla `VARIANTE_MAL`) revisan la variante igual que el guion. Una variante mal escrita no detiene nada: ese Short sale como está escrito y la prueba pierde un video.
- Para ver un Short con su variante sin publicarlo: `python -m sports --guion guiones-sports/NNN-slug.json --variante afirma --no-publish`.
- **Cortes: 10 y 21 de enero.** Con la tabla se decide qué cambio se queda como regla de esta guía: gana el que saque un Short arriba de 3,000 vistas, o el que llegue a 65 % de vistas que cuentan con 75 % del video visto. Un cambio que toca una regla de dirección de SM se vuelve regla solo con su sí. La prueba siguiente se anota en el calendario antes de que termine la que corre, con su regla en `sports/laboratorio.py` (`REGLAS`) y su explicación aquí.

## Lo que sale en pantalla

Todo se dibuja por código. **Lo que el guion nombra se ve como en la vida real, en muñeco** (SM, 26 dic): deportistas, uniformes, banderas, trofeos, balones y estadios. Siempre caricatura, **nunca** una foto. Los uniformes van sin escudos, marcas ni patrocinadores, y tampoco salen logos de ligas ni los anillos olímpicos. Nadie real aparece anunciando algo, diciendo lo que no dijo ni en una burla.

El texto en pantalla de `visual` debe ser **neutral al idioma** (números, años, marcadores, unidades). En los largos los números van solos, sin palabra en español (SM, 1 ene). Máximo 12 caracteres por texto (14 en el nombre de un club).

### El campo `dibujo` (obligatorio en cada escena): lo actúan el 3D y el 2D de respaldo

Desde el 2 de enero de 2027 los Shorts de Sports salen en 3D (pedido de SM): **cada escena actúa lo que dice la voz**. Un `dibujo` que el 3D
todavía no sabe mostrar manda el Short completo al 2D ilustrado: corre `python -m sports.lab3d --cola` y usa valores que salgan en 100 %.
Cada escena lleva, además de `visual`, un `dibujo` que dice dónde pasa y qué se ve. Si falta, se arma uno genérico
con `visual` (sale peor). Los subtítulos y la versión en inglés se hacen solos.

| Campo | Valores |
|---|---|
| `lugar` | `pregunta` (alguien pensando junto al objeto), `sala_tv` (familia viendo una tele de los 70), `taller` (pizarrón con el `objeto` que se estudia; sin `objeto` sale un balón de fútbol), `fabrica` (personas cosiendo/armando el objeto), `imprenta` (periódico gigante; `titulo_periodico`), `espacio` (satélite sobre la Tierra), `bandera` (`pais`: el código de tres letras; hay unos 120 países con su bandera oficial en `assets/sports/banderas_2d/`, y uno que no esté marca `BANDERA_EN_BLANCO`), `objeto` (el objeto grande al centro), `comparacion` (`items` con `valor` y `etiqueta`, que dice qué es cada barra: «1869», «HOY»; y `unidad`), `parque` (un perro en el pasto; `accion` `olfatear` el objeto o `festejar` junto a él; `persona: true` agrega a alguien festejando), `estadio` (fútbol; `niebla: true` tapa la cancha y las tribunas con niebla; `porteria: true` pone la portería detrás del protagonista y `"sin_red"` la de antes, sin red: va siempre que la voz hable de portería, portero, penal o gol, y no se ve con niebla; con la portería salen las rayas del área, el punto penal y la media luna: `area: "media_luna"` la pone en amarillo y va siempre que la voz la nombre, y `area: "sin_punto"` quita el punto si se cuenta la época en que no existía, antes de 1902; `noche: false` para el día o si la voz habla del sol; si la voz da un año de 1930 o antes ya sale de día), `diamante` (béisbol; batea, y con `accion` `presentar` o `festejar` no lleva bate), `hielo` (hockey/patinaje), `carretera` (ciclismo, el protagonista de amarillo adelante, o con la `camiseta` que se pida, también `lunares`, la del mejor escalador; `moto: true` pone la moto que guía a todos en el keirin; `velodromo: true` cambia el campo por la pista de madera bajo techo, o `"aire_libre"` por una descubierta, y va en todas las escenas de la pista si la voz dice velódromo o keirin; `solo: true` quita al grupo cuando alguien rueda solo, como en el récord de la hora; `peloton: true` llena la calle de ciclistas muy juntos y va si la voz dice pelotón o que van pegados; `arco: true` pone el arco de París al fondo), `playa` (arena, mar y sol, con red en voleibol; va si la voz dice arena o voleibol de playa), `lodo` (cancha de tierra con charcos, cielo gris y lluvia), `pista` (`foso: true` pone la valla y el foso con agua de los tres mil metros con obstáculos; con `correr` los saltan), `alberca` (`vista: "fondo"`: un carril visto desde arriba, con la línea negra y su T), `gimnasio` (con canasta en básquet y con red en voleibol), `golf`, `tenis` (con `superficie`: `dura` azul, `pasto` verde para Wimbledon, `arcilla` naranja) |
| `accion` | `lanzar` en `diamante` (un pitcher), `estadio` (un pase de americano) y `pista` (la jabalina): el protagonista tira el `objeto` y se ve volar; si la voz habla de lanzar y el dibujo batea o patea, el control marca `ACCION_CONTRADICE`. estadio: `patear`, `festejar` (`grupo`: 2-3, en todos los lugares), `presentar` (sostiene el `objeto`), `senalar`, `maroma` (da la voltereta: va si la voz dice maroma o voltereta), `chilena`, `rabona`, `panenka` y `cuauhtemina` (la jugada con su nombre: si el Short habla de una, va en al menos una escena; el control marca `JUGADA_SIN_DIBUJO`); hielo: `maquina`, `trabajar`, `patinar`; pista, golf, tenis, gimnasio y lodo: `sostiene` (el `objeto` en las manos), `senalar`, `festejar`, en pista `correr`, en gimnasio `trapear` (dos personas secan el piso con toallas) y en golf `croquet` (golpe de putt con la bola entre los pies); pregunta: `pensar`. `camiseta` (verde, rojo, azul, amarillo, blanco, morado, naranja) y `numero` visten al protagonista en todo el Short: basta ponerlos en una escena. `descalzo: true` le quita los zapatos (el control marca `VOZ_SIN_DIBUJO` si la voz dice descalzo y no está, o si nombra la garrocha, la arena, la moto, los lunares o la raqueta y no se dibujan) y `pelo` (`corto`, `rizado`, `pico`, `largo`, `coleta`, `chongo`) sirve cuando se cuenta la historia de una persona real. `pintura_ojos: true` pone las rayas negras bajo los ojos en todo el Short (americano). La ropa del deporte sale sola: casco, hombreras y pantalón largo en americano, traje de baño en natación, sin mangas en básquet y pantalón largo en golf. En tenis con `camiseta` blanco, todos salen de blanco hasta los zapatos |
| `objeto` | `balon`, `balon_cafe`, `pelota_beisbol`, `disco`, `periodico`, `cronometro`, `medalla`, `tele`, `camiseta_amarilla`, `camiseta_lunares`, `trofeo` (copa dorada), `trofeo_americano` (el del Super Bowl: de plata con un balón arriba), `copa_hockey` (la Copa Stanley, de plata), `tee` (la pelota de golf en su palito), `monton_arena` (la pelota sobre arena), `perro`, `pulpo`, `cinturon`, `tabla_surf`, `garrocha`, `jabalina`, `perro_salchicha`, `bandera_XXX`, `pelota_tenis` (amarilla), `pelota_tenis_blanca`, `pelota_tenis_negra`, `balon_voleibol`, `balon_basquet`, `balon_americano`, `raqueta` (de tenis, con la pelota en las cuerdas), `pelota_golf`, `silbato`, `antorcha`, `draisiana` (la primera bici, sin pedales), `saco_verde`, `guantes_boxeo`, `guante_beisbol`, `guante_ambidiestro` (con dos pulgares), `canasta` (aro con red), `canasta_sin_red` (solo el aro: va si la voz dice «sin red»), `canasta_duraznos` (la cesta con fondo de 1891), `home` (el del béisbol, con cinco lados), `goggles`, `banderitas` (de alberca) (en `alberca` los llevan puestos los nadadores). Un nombre que no está aquí no se dibuja (`OBJETO_SIN_DIBUJO`). El objeto tiene el color que dice la voz: si la escena habla de «pelotas blancas», va `pelota_tenis_blanca` (el control marca `COLOR_CONTRADICE`). En `estadio` con `festejar`, `perro: true` pone un perro festejando adelante |
| `cifra` | `{"valor": "1970", "etiqueta": "MUNDIAL"}`: el número grande **siempre con una palabra que diga qué es** (sin ella el control marca `CIFRA_SIN_PALABRA`; PUNTOS, GRAMOS, DÍAS, AÑO, MINUTOS…; si no está en la lista de traducciones de `sports/ilustrado.py`, agrega `etiqueta_en`). Nunca una sigla sola: un niño no lee «MEX» o «CRI»; para un país usa `lugar: bandera`. En `marcador` los países van con su código (sale la bandera) y los clubes o universidades con el nombre completo («RUTGERS», no «RUT») |
| `titulo` | un nombre propio corto que deba verse (TELSTAR) |

Ejemplo: `"dibujo": {"lugar": "sala_tv", "cifra": {"valor": "1970", "etiqueta": "MUNDIAL"}}`.
El protagonista (quien señala, presenta o piensa) es el mismo en todo el Short: sale de la semilla del `slug`, no de la escena; el control marca `PROTAGONISTA_CAMBIA` si cambia de cara.

### Personas, uniformes, trofeos y lugares reales (desde el 26 dic)

| Campo de `dibujo` | Qué hace |
|---|---|
| `persona` | el protagonista es esa persona, con su cara, pelo, complexión y uniforme: `"persona": "hugo-sanchez"`. Basta ponerlo en la primera escena: sigue en todo el Short |
| `acompana` | la segunda persona real de la escena, con `accion: juntos` o en `carretera`. Viste el uniforme de su ficha, o el de `rival` si se pone |
| `equipo` | uniforme de una selección o club de esa época, para jugadores sin nombre o para cambiarle el suyo a `persona`: `"equipo": "URU-1930"`. También sigue en todo el Short |
| `rival` | uniforme de quien está enfrente (`accion: juntos`, `hielo`) |
| `sede` | el estadio o lugar real, con su mismo `lugar`: `"lugar": "estadio", "sede": "azteca"`. Sigue en las demás escenas de ese `lugar` |
| `accion: juntos` | dos personas frente a frente, de cuerpo entero |
| `gorro` | cambia la gorra o el casco en esa escena (`mascara_portero`, `ninguno`…) |
| `estilo: pecho` o `espalda` | en `alberca` (también con `vista: fondo`), nado de pecho o de espalda en vez de crol. Si la voz dice «nada de espalda», va siempre |
| `banderitas: true` | en `alberca`, la cuerda de banderines que cruza a cinco metros de la pared. Para la pregunta, `objeto: banderitas` |
| `objeto` del tema | si el Short trata de una cosa, al menos una escena la enseña, mejor la primera (si no, el control marca `TEMA_SIN_DIBUJO`): `bolsa_brea`, `mano_unas` (uñas pintadas), `mascara_catcher`, `bate`, `bates_madera_aluminio`, `gorros_natacion`, `sena_uno` y `sena_dos` (las señas del voleibol de playa), `balon_tricolor` (ABA), `lata_pelotas`, `guantes_portero`, `zapato_tacos`, `tarjeta_amarilla`, `palo_hockey` |
| `linea: azul` o `verde` | en `pista`, la calle del maratón con la línea pintada |
| `manta: true` | la manta plateada del maratón sobre los hombros del protagonista |
| `accion: clavar` | en `gimnasio`, el protagonista salta y clava el balón |
| `libero: true` | en `gimnasio` con `accion: festejar` y `grupo: 3`: el protagonista de un color y sus compañeros de otro. Si la voz dice «jugadora», agrega `pelo: coleta` |
| `arbitro: true` | en `estadio` con `accion: senalar`: el árbitro de negro, con un brazo en alto, junto al protagonista |
| `superficie: dura_verde` | en `tenis`, la cancha dura verde de antes de 2005 (`pasto` es otra cosa) |
| `objeto` | trofeos: `copa_mundial` (desde 1974), `jules_rimet` (1930 a 1970), `trofeo_nba`, `jarra_clarete`, `copa_wimbledon`, `bota_oro`, `placa_pitcher` (Cy Young), `medalla_1968`. Balones: `balon_1930`, `balon_tango` (1978 y 1982), `balon_azteca` (1986). La playera sola de un equipo: `playera_BRA-1950` |

Para que una escena no lleve lo que sigue del resto, pon el campo vacío (`"persona": ""`). Las claves están en `data/sports/reparto.json` (`personas` y `equipos`) y `data/sports/sedes.json`; se ven dibujadas con `python -m sports.reales --hoja x.png` y `python -m sports.sedes --hoja x.png`.

**Si el guion nombra a alguien, un uniforme o un estadio de fútbol sin ficha, agrégala** en el mismo commit, copiando el formato de una parecida, un renglón por ficha:

1. Busca en internet cómo era en ese año y míralo en fotos o cuadros de video (las miniaturas de YouTube sirven), no de memoria: tono de piel, pelo, barba, lentes, complexión; colores y dibujo del uniforme; niveles, techo y color de las gradas. No lo inventes.
2. Escribe en `referencia` de dónde salió; si algo no se pudo confirmar, dilo ahí («de memoria, confirmar»).
3. En `alias` va cómo lo dice la voz, para que el control sepa a quién buscar.
4. Corre `python -m sports.reales --validar` y `python -m sports.sedes --validar`.

Si no se encuentra cómo era una persona, no le inventes la cara: usa solo el `equipo` de su época. No se dibuja a menores de edad reales ni a gente que no es figura pública. El control marca `PERSONA_SIN_DIBUJO`, `SEDE_SIN_DIBUJO`, `FICHA_DESCONOCIDA` y `SEDE_CONTRADICE`.

Si la historia necesita un lugar u objeto que no está en la lista, usa el más cercano y anótalo en la tarea para que se agregue.

## JSON

```json
{
  "slug": "minusculas-con-guiones-unico",
  "deporte": "tenis",
  "tema": "récords",
  "title_es": "máx. 70 caracteres, con un emoji al final",
  "title_en": "max 70 characters",
  "miniatura": "opcional: 3 a 6 palabras para la miniatura (el gancho, con el número si hay), p. ej. «108 puntadas a mano»",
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

- `variantes` (solo si el guion sale durante una prueba): la otra versión del Short para el laboratorio de arranque. Va al final del archivo, después de `scenes` (arriba, «Laboratorio de arranque»).
- `deporte`: futbol, basquet, beisbol, tenis, atletismo, natacion, americano, ciclismo, golf, voleibol, hockey, general. Cambia la cancha del fondo y el balón. Una escena puede poner su propio `deporte`.
- `sonido` (opcional, al inicio de la escena): silbato, publico, golpe, whoosh, campana, redoble, punto.

### Tipos de `visual`

| tipo | campos | para qué |
|---|---|---|
| `pregunta` | `texto` (opcional) | gancho: el balón rebota con un "?" |
| `numero` | `valor`, `unidad`, `etiqueta`, `objeto`, `contar` | un número grande. Si es número (no año) cuenta desde 0; `"contar": true/false` lo fuerza |
| `marcador` | `local`, `visitante`, `goles_local`, `goles_visitante`, `extra` | un marcador; `extra` = año o minuto. Un país va con su código (sale la bandera; si no está en la lista de `bandera`, no lo uses) y un club con su nombre completo, hasta 14 letras: «San Lorenzo», «Raiders». Nunca siglas |
| `comparacion` | `items`: 2-3 de `{"etiqueta", "valor"}`, `unidad`, `gana` | barras que crecen (o dos equipos, si son 2 números enteros hasta 12 sin `unidad`). `"gana": "menor"` o `"mayor"` dice quién festeja: en un récord de tiempo gana el menor. Si solo se comparan dos cantidades y nadie gana, no lo pongas |
| `linea_tiempo` | `anios`: 2-4 años | puntos que aparecen en orden |
| `icono` | `objeto`, `texto`, `accion` | un objeto grande animado. Con `"objeto": "balon", "accion": "presentar"` el protagonista enseña el balón de cerca con las dos manos (para hablar del balón mismo) |
| `cierre` | — | balón + ENTY SPORTS + "?" (última escena) |

`objeto`: balon (el del deporte), trofeo, medalla, cronometro, silbato, rueda, bandera_meta.

La escena 1 debe ser `pregunta`, `numero`, `marcador` o `icono`, y su narración empieza con una pregunta (en español con «¿»). La última, normalmente `cierre`.

## Títulos

Tres formas, en este orden de preferencia (SM las pidió para todos los guiones; salen del análisis de YouTube de 82 Shorts de deportes):

1. **Pregunta directa** sobre un objeto o una regla que todos han visto: "¿Por qué los boxeadores usan guantes? 🥊", "¿Para qué sirve la red del básquet? 🏀". Es la forma normal de un Short: úsala siempre que el guion responda un «por qué», «para qué», «cómo», «quién» o «dónde». La respuesta no va en el título. En la primera semana los Shorts con título de pregunta promediaron 1,215 vistas y los demás 1,041 (34 Shorts, lectura del 23 dic).
2. **Lo inesperado en las primeras palabras**, cuando la historia no cabe en una pregunta: "El portero que se quedó solo en la niebla ⚽", "La regla que nació por un pitcher de dos brazos ⚾".
3. **Recorrido, récord o comparación** con el rango bien definido (cuántos, qué años o qué países): "10 reglas del deporte que cambiaron por un solo jugador". Va mejor en los largos; en Shorts, solo si el dato cabe entero en 30 segundos.

- El título lleva un emoji al final y se cumple en el video: si pregunta «por qué», el guion da la razón, y la razón está en las fuentes. Si las fuentes dudan de quién fue «el primero», el título no lo afirma.
- El título en inglés pregunta o dice lo mismo que el español.
- No se copian títulos ni ideas tal cual de otros canales.


## Video largo (`largos-sports/NNN-slug.json`)

Un "top" horizontal de **8 a 10 minutos**: una intro, de 6 a 12 datos (cada uno con 4 a 7 escenas, igual que un Short) y un cierre. Debe tener **1,350 palabras o más** en español para pasar de 8 minutos (1,083 palabras dieron 6.9 min); lo más fácil es 6 escenas por dato y 10 a 12 datos (así YouTube puede poner anuncios a la mitad). Cada dato lleva sus propias `fuentes` (2 o más URL). No repitas datos de Shorts ni de largos anteriores (`data/sports/historial*.json`). Temas: un deporte ("10 datos del béisbol"), un tema ("Récords que parecen imposibles", "Deportes que nacieron por accidente") o una mezcla.

```json
{
  "slug": "10-datos-increibles-del-deporte",
  "title_es": "10 datos increíbles del deporte que casi nadie conoce 🏆",
  "title_en": "10 amazing sports facts almost nobody knows 🏆",
  "miniatura": "Datos increíbles del deporte",
  "description_es": "...", "description_en": "...",
  "tags": ["datos curiosos del deporte"], "hashtags": ["Deportes"],
  "intro": [ {escena}, {escena} ],
  "datos": [
    {"capitulo_es": "El 10 que el marcador no pudo mostrar", "capitulo_en": "The 10 the scoreboard couldn't show",
     "deporte": "general", "fuentes": ["https://...", "https://..."], "scenes": [ {escena}, ... ]}
  ],
  "cierre": [ {escena}, {"narration_es": "...suscríbete...", "narration_en": "...", "visual": {"tipo": "cierre"}} ]
}
```

Las escenas usan los mismos tipos de `visual`, `sonido` y reglas de texto en pantalla que los Shorts. Los capítulos de la descripción se arman solos con `capitulo_es` / `capitulo_en`. Valida con `python -m sports.largo validar largos-sports/NNN-slug.json` y revisa el diseño con `python -m sports.largo muestra largos-sports/NNN-slug.json`.
