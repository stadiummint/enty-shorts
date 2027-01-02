# Catálogo de errores de Enty Sports y Enty Stories

Cada error que SM (o la revisión diaria) ve en un video entra aquí con una regla que lo mide sola. La regla se
revisa en cada pull request (`.github/workflows/sports-calidad.yml`) sobre los 11 deportes × 7 tipos de escena y
los guiones en cola, así que un error corregido no puede regresar sin que la prueba salga en rojo.

El control **nunca detiene ni retrasa una publicación**: el video sale a su hora; lo que el control encuentre se
corrige en el código para los siguientes.

```bash
python -m sports.calidad --matriz          # todos los deportes × tipos de escena (unos minutos, sin renderizar)
python -m sports.calidad --cola            # los guiones que siguen
python -m sports.calidad guiones-sports/007-*.json
```

## Cómo se agrega un error nuevo

1. Ver el error en el video (cuadro y segundo) y describirlo como SM lo diría.
2. Si se puede medir, agregar la regla en `sports/calidad3d.py` y comprobar que la prueba lo encuentra.
3. Corregir el código hasta que `--matriz` y `--cola` salgan en 0.
4. Anotar aquí la fila y en *Parámetros de edición* el cambio.

## Reglas que se miden solas

| Regla | Qué mide | Visto en | Corrección |
|---|---|---|---|
| `CUERPOS_SE_ATRAVIESAN` | dos personajes se meten uno en el otro más de 4% de su altura | cierre: manos de vecinos encimadas | festejo en V más cerrado y personajes a 2.5 de distancia |
| `OBJETO_ATRAVIESA` | un personaje atraviesa un sólido (columna, texto, poste, copa, podio) más de 5% | copa que crecía dentro del campeón | la copa ya está en alto desde el primer cuadro, la mano agarra el tallo |
| `BALON_ATRAVIESA` | el balón entra en el cuerpo más de un tercio de su radio (45% en manos y pies) | dominadas de fútbol (balón dentro de la pierna); básquet (balón en la cabeza al tirar); americano (regresaba rodando por los pies) | pie más al frente y balón delante del empeine; balón entre las dos manos y por delante de la cara; el ovoide se frena tras los postes |
| `BRAZO_ATRAVIESA_CUERPO` | mano o antebrazo dentro del propio tronco o cadera | al correr y al festejar | `Personaje._abre_sin_choque`: toda pose abre el brazo lo justo para no entrar al cuerpo |
| `CODO_AL_REVES` | el codo apunta hacia el otro lado del cuerpo (brazo «chueco») | pregunta de fútbol (SM: «el brazo al principio chueco»); bateo | pose de pensador con cinemática inversa; codo del brazo de adelante por delante del pecho |
| `RODILLA_AL_REVES` | la rodilla dobla hacia adelante | — | — |
| `PIERNAS_SE_CRUZAN` | una pierna atraviesa la otra | dominadas, patada de crol | piernas un poco abiertas |
| `PIE_BAJO_EL_PISO` | un pie se hunde más de 5% de la altura | festejo, tiro de básquet, remate de voleibol, carrera | piernas plantadas con cinemática inversa al agacharse y caer; la carrera sube el cuerpo si un pie se hunde |
| `SALTO_MECANICO` | 3 o más brincos con el mismo ritmo exacto | festejos (SM: «saltan muy robóticamente») | `festejar`: anticipación, vuelo con gravedad, caída que amortigua, brazos que llegan tarde, y luego festejo en su lugar; cada personaje con su estilo y ritmo |

## Reglas del 2D ilustrado (Shorts desde el 19 dic)

Los Shorts de Sports salen en 2D (`sports/ilustrado.py`). `sports/calidad2d.py` dibuja cada escena de la matriz
(11 deportes × 10 tipos) y de la cola, en español e inglés, en 5 momentos y con subtítulos, y mide:

```bash
python -m sports.calidad2d --matriz --cola    # unos 2 minutos; el PR lo corre solo (trabajo revisar2d)
```

| Regla | Qué mide | Visto en | Corrección |
|---|---|---|---|
| `TEXTO_CORTADO` | un número, etiqueta, título, marcador o subtítulo se sale del cuadro (24 px de orilla) | prueba de la regla: título largo | `texto_con_borde` achica la letra hasta que cabe |
| `TEXTO_EN_ZONA_UI` | número, etiqueta, título o marcador abajo del 80% de la altura, donde YouTube pone título y botones | comparación con `cifra` (se dibujaba en y = 1920) | en la comparación no se dibuja la cifra: los números ya van en las barras |
| `SUBTITULO_TAPA_TEXTO` | el subtítulo se encima más de 8% con un número, título o marcador | subtítulos sobre el número (18 dic) | subtítulos en y = 285 y números más abajo |
| `TEXTOS_ENCIMADOS` | dos textos fijos se enciman más de 15% | — | — |
| `SIGLA_SUELTA` | la cifra o un equipo del marcador es una sigla de 2 a 4 letras (MEX, NBA, RUT) en vez de bandera o palabra | regla de SM (no siglas sueltas); 21 dic: marcadores «JPN-URS» y «SCO-ENG» | código de país → escena `bandera`; `marcador()` dibuja la bandera si el código está en `BANDERAS`; clubes y universidades, nombre completo. 24 dic: `--cola` también lo mide en los marcadores de los largos; el 3D pone la bandera (`assets/sports/banderas`) o el nombre completo del club en un letrero |
| `ACCION_CONTRADICE` | la voz habla de un pitcher, un lanzamiento o un pase y el dibujo batea o patea | revisión del 25 dic: «El pase hacia adelante»; en la cola, 064 | `accion: lanzar` |
| `ESCENA_VACIA` | el cuadro es casi de un solo color | — | — |
| `ESCENA_FALLA` | la escena truena al dibujarse, también en su primer cuadro | revisión del 27 dic: 044 y 068 no se producían | los objetos de tamaño cero no se dibujan |
| `OTRO_DEPORTE` | un deporte que no es fútbol dibujado con el estadio o el balón de fútbol; balón o pelota en atletismo, natación o ciclismo | revisión del 18 dic: 49 escenas de la cola (voleibol, tenis, americano, básquet) salían con balón de fútbol y todos los cierres en el estadio de fútbol | `_plan` usa el lugar y el objeto de cada deporte, también en el cierre; balones nuevos de voleibol, básquet y americano; el estadio dibuja el objeto del plan |
| `TEXTO_TAPA_CARA` | número, etiqueta o título encima de la cara de un personaje (más de 5% de la cabeza) | revisión del 18 dic: «1966 AÑO», «3 KILOS» y «1986 WIMBLEDON» sobre la cabeza de quien señala | cuando alguien señala o sostiene algo a la izquierda, la cifra va a la derecha (x = 64% del ancho); en béisbol a 66% |

| `PROTAGONISTA_CAMBIA` | quien señala, presenta o piensa tiene otra piel o pelo en otra escena del mismo Short | revisión del 19 dic: en voleibol, Bolt, Pickles, hockey y tenis el protagonista cambiaba de cara en cada escena (regla de SM: «el mismo protagonista de principio a fin») | `ilustrado.semillas()`: el protagonista sale de la semilla del `slug`, no de la escena; los demás cambian y nunca se le parecen. El control usa las mismas semillas que el render |
| `COLOR_CONTRADICE` | la voz dice «pelotas blancas/negras/amarillas» y se dibuja una pelota de otro color | revisión del 19 dic: tenis decía «se jugó con pelotas blancas» y «Wimbledon siguió con pelotas blancas» con la pelota amarilla en pantalla | objetos `pelota_tenis_blanca` y `pelota_tenis_negra`; la guía de Sports pide el color que dice la voz |
| `BANDERA_EN_BLANCO` | una escena `bandera` (o un objeto `bandera_XXX`) de un país que el dibujo no conoce: saldría una tela blanca | revisión del 20 dic: en «El campeón que nadó en el mar» la bandera de Hungría (HUN) salió blanca | las banderas agregan HUN, GER, ENG, SCO, JAM, NED y CAN (todos los países de la cola) |
| `ESCENA_SIN_DIBUJO` | una escena de un guion sin el campo `dibujo` (obligatorio desde el 19 dic) | revisión del 20 dic: los 7 Shorts del día no traían `dibujo` y salieron genéricos: la natación «en el mar, sin alberca» con carriles de alberca, «el pasto de Wimbledon» en cancha azul, «el lodo del béisbol» sin lodo, «4 medallas» sin medalla | se escribió `dibujo` en los 15 guiones de la cola que no lo traían (021 a 035); lugar nuevo `lodo`, `superficie: pasto/arcilla` en tenis y objetos `antorcha`, `draisiana` y `saco_verde` |
| `TROFEO_CONTRADICE` | la voz habla de la Copa Stanley o del trofeo del Super Bowl y se dibuja la copa dorada genérica | revisión del 21 dic: «el trofeo de plata con un balón arriba» y la Copa Stanley salían como la misma copa dorada | objetos `trofeo_americano` y `copa_hockey`; `trofeo` ahora tiene asas |
| `OBJETO_SIN_DIBUJO` | un `objeto` que `ilustrado.objeto()` no conoce (no se dibujaría nada) | revisión del 21 dic, al agregar objetos | la guía de Sports trae la lista al día |
| `VOZ_SIN_DIBUJO` | la voz dice «descalzo» o «sin zapatos» y el corredor lleva tenis | revisión del 22 dic, en la cola: «Ganó el maratón olímpico ¡corriendo descalzo!» | `descalzo: true` en el `dibujo`; vale para todo el Short. 23 dic: también la garrocha (`objeto: garrocha`) y la arena del voleibol (`lugar: playa`). 24 dic: también moto y lunares en ciclismo (`moto: true`, `camiseta: lunares`) y raquetas en tenis (`objeto: raqueta`). 29 dic: también la media luna y el punto penal (`porteria: true`, `area`), el foso con agua (`foso: true`), el pelotón (`peloton: true`) y la maroma (`accion: maroma`) |
| `PROTAGONISTA_FUERA` | la cabeza del protagonista se sale del cuadro | revisión del 23 dic: en «El maratón que se ganó descalzo» y «El nadador que llevó el surf al mundo» salía por la orilla y solo se veía a los demás (en el maratón, con tenis) | corredores y nadadores siempre en cuadro: se mueven las marcas del carril; nadie más lleva la playera del protagonista |
| `MARCA_SOBRE_NUBE` | una nube blanca pasa detrás de la marca de agua | revisión del 24 dic: en béisbol, tenis, ciclismo y banderas «ENTY» quedaba blanco sobre blanco | en `fondo_cielo_campo()` una nube va y viene a la derecha y la otra cruza por debajo de la marca |
| `PERSONA_SIN_DIBUJO` | la voz nombra a una persona con ficha y en la escena se ve a otra | SM, 26 dic: «que los personajes se parezcan»; 22 guiones de la cola sacaban a un muñeco cualquiera | campo `persona` o `acompana`; fichas en `data/sports/reparto.json`, dibujo en `sports/reales.py` |
| `SEDE_SIN_DIBUJO` | la voz nombra un estadio o lugar con ficha y ninguna escena lo dibuja | SM, 26 dic: «incluyendo lugares, estadios» | campo `sede`; fichas en `data/sports/sedes.json`, dibujo en `sports/sedes.py` |
| `SEDE_CONTRADICE` | la `sede` no es del `lugar` de la escena (el Azteca en un campo de golf) y no se dibujaría | regla nueva, 26 dic | — |
| `FICHA_DESCONOCIDA` | `persona`, `acompana`, `equipo`, `rival`, `sede` o `playera_XXX` sin ficha | regla nueva, 26 dic | `python -m sports.reales --validar` y `python -m sports.sedes --validar` |
| `FICHA_MAL` | una ficha con un campo o valor que no se sabe dibujar | regla nueva, 26 dic | igual |
| `VARIANTE_MAL` | la variante del laboratorio de arranque de un guion (`variantes`) no se puede usar: cambia un campo que no debe, una escena que no existe, rompe una regla de escena o la de su prueba (en «afirma»: pregunta, deja igual un idioma o cambia más de 3 palabras) | regla nueva, 29 dic, al crear el laboratorio de arranque | `python -m sports.guion` dice qué corregir; mientras tanto ese Short sale como está escrito |
| `CIFRA_SIN_PALABRA` | un número en pantalla sin la palabra que dice qué cuenta | revisión del 27 dic: «6,373» de McCracken y «103,467» del Azteca | `etiqueta` siempre |
| `JUGADA_SIN_DIBUJO` | un Short de fútbol habla de una jugada con nombre (chilena, rabona, panenka, cuauhtemiña o maroma) y ninguna escena la enseña | revisión del 30 dic: «Por qué se llama rabona» enseñaba una patada cualquiera; en la cola, 118, 129 y 149 | `accion` con el nombre de la jugada en `estadio` |
| `TEMA_SIN_DIBUJO` | el Short habla de una cosa que tiene dibujo propio (las uñas pintadas, la manta plateada, la clavada, el líbero, la bolsa de brea, la lata de pelotas…) y ninguna escena la enseña | revisión del 1 ene: cuatro Shorts del día con ese error; en la cola, catorce | lista `TEMAS` de `sports/calidad2d.py`: dice qué `objeto`, `accion` o campo poner; un tema nuevo se agrega ahí con su dibujo en `sports/utiles.py` |

## Laboratorio 3D (el 3D de los Shorts de Sports desde el 2 de enero)

SM (1 ene): «vamos a aprobar que a partir de mañana se suban los videos en 3D». Desde el 2 de enero de 2027 todos los Shorts nuevos de
Sports salen con este 3D; lo que se fusiona antes de las 12:30 AM sale en los videos de ese día. Los largos siguen en su 3D de siempre.
`sports/lab3d.py`, `sports/escena_lab3d.py`, `sports/sets_lab3d.py` y `sports/modelos_lab3d.py` (cuartos, modelos y la playa), `sports/ropa_lab3d.py` (uniformes, gorra, goggles y pelo),
`sports/futbol_lab3d.py` (portería, balón, tomas y el tiro), `sports/ciclismo_lab3d.py` (la moto, los cascos y las tomas de carretera),
`sports/tenis_lab3d.py` (la raqueta y la pelota a su tamaño, botarla y pegarle), `sports/actuacion_lab3d.py` (manos que agarran, gestos, caras y parpadeo) y `sports/reparto_lab3d.py` (quién actúa a quién) y
`sports/sedes_lab3d.py` (los estadios y lugares reales de `data/sports/sedes.json`; `python -m sports.sedes_lab3d hoja.jpg` los pinta todos), `sports/lanzar_lab3d.py` (el pitcher, el pase y la jabalina),
`sports/manos_lab3d.py` (la forma de cada mano y lo que dan una muñeca, un antebrazo y un codo: sin Blender, lo leen las pruebas y el control),
`sports/pliegues_lab3d.py` (dónde se pliega la tela de cada prenda, cuánto según la pose y cómo cuelga: sin Blender, lo leen las pruebas y el vestuario),
`sports/piernas_lab3d.py` (las piernas de quien brinca, se agacha, corre o se lanza, con los pies en el piso) y `sports/bateo_lab3d.py` (el swing del bateador, pose por pose), los dos sin Blender,
`sports/lluvia_lab3d.py` (la cancha con lodo, la lluvia y el zapato de tacos), `sports/alberca_lab3d.py` (la alberca con fondo y los cuatro estilos de nado), `sports/trofeos_lab3d.py` (las copas
de verdad, la bandera de mesa y la imprenta con su periódico), `sports/hockey_lab3d.py` (quien patina con el disco, su uniforme y sus patines, el portero y quienes limpian el hielo), `sports/hielo_lab3d.py` (de qué está hecha la pista: el concreto sin pintar, la pintura, el disco negro sobre el blanco y la máquina que alisa), `sports/jugadas_lab3d.py` (la Cuauhtemiña, la Panenka, la chilena y la maroma, a su velocidad y en cámara lenta), `sports/velodromo_lab3d.py` (la pista de madera con su peralte y sus líneas, la bici fija y sus tomas de cerca), `sports/publico_lab3d.py` (el público de las tribunas: a quién sienta, cómo lo viste y
las reglas que lo miden), `sports/suelo_lab3d.py` (el grano de la arcilla y del pasto y las rayas gastadas) y
`sports/fichas_lab3d.py` (las personas y uniformes reales de `data/sports/reparto.json`: piel, cara, peinado, barba, lentes, gorro y ropa sobre el actor Snow) hacen que cada escena 3D actúe su `dibujo` (el mismo campo del 2D): la
pregunta con el objeto del guion en una columna, el objeto grande que gira, la bandera de tela que ondea con el
protagonista señalándola, señalar la cifra o el objeto, presentar el objeto con las dos manos y festejar en grupo o
con la copa o la antorcha en alto. Solo se enciende con `ENTY_3D_LAB=1`, que pone únicamente la prueba manual
`sports-prueba-3d.yml` (no publica); `tests/test_lab3d.py` falla si otro flujo lo enciende.

```bash
python -m sports.lab3d --cola                  # medidor: % de escenas de la cola que el 3D ya muestra igual que el 2D
python -m sports.lab3d --revisar --cola        # el control 3D (las reglas de arriba) sobre las escenas del laboratorio
python -m sports.lab3d --muestra guiones-sports/031-*.json --escala 40   # una hoja por guion con 4 cuadros de cada escena (--por-escena)
```

`--revisar` agrega reglas propias del laboratorio (`escena_lab3d.revisar_textos`): `PALABRA_PISA_NUMERO` (30 dic), `NUMERO_TAPA_CARA` y `PALABRA_TAPA_CARA`
(el número o su palabra encima de una cara) y `NUMERO_FUERA` y `PALABRA_FUERA` (se sale del cuadro o baja del 80% de la altura).
`escena_lab3d.revisar_escena` (24 dic, lo que vio SM en el primer video de prueba) mide además: `PORTERIA_CHICA` (menos de 1.25 veces
la altura del personaje; la reglamentaria mide 1.36), `BALON_GRANDE`, `PERSONAJES_IGUALES`, `MARCA_ENCIMADA` (una lámpara detrás de la
marca), `BRAZO_TAPA_CARA` (el brazo de uno sobre la cara de otro), `BALON_CRUZA_MANO` (en pantalla, el balón del gol pasa por el guante del portero) y `ESCENA_QUIETA` (dos segundos sin que alguien mueva las manos ni la
cabeza). `MANO_TRASPASA` se mide al renderizar, con la malla del actor: cada mano tiene que tocar el balón y no hundirse más de 6% de su
radio (hoy 2%); `--muestra` la imprime. `tests/test_lab3d.py` vigila el tamaño de la portería y del balón, el reparto y los sonidos del tiro.

Con la lista de SM del 28 dic (321 filas, 280 errores distintos del laboratorio, vistos en las hojas del 27 dic y en el video de prueba de
Roland Garros) entraron las reglas del encuadre (`escena_lab3d._revisar_encuadre`): `PIES_AL_BORDE`, `CORTE_EN_LA_PIERNA` (el cuadro corta
por el tobillo, la espinilla o la rodilla y no a medio muslo), `CABEZA_CORTADA`, `OBJETO_CORTADO` (la raqueta, la portería o lo que la
escena enseña se sale del cuadro), `ADORNO_CORTADO`, `PRIMER_CUADRO_VACIO` (el Short abre sin el objeto, el signo o el número),
`LINEA_EN_COYUNTURA` y `LINEA_EN_EL_EJE` (una línea del lugar pasa por la cabeza, la cintura o las rodillas de alguien, o se aleja por
detrás de su cuerpo), `LINEA_EN_LA_ORILLA` (una raya del piso pegada a la orilla de abajo del cuadro: basta un tramo de la octava parte del ancho, y en el
cuadro en que abre el Short cuenta aunque sea de paso), `LINEA_NUMERO_TAPA_OBJETO` (el número
tapa la portería), `HUECO_EN_EL_CIELO` (la toma ve dónde acaba el cielo pintado), `RAQUETA_DE_CANTO` (la raqueta se ve como una raya más de
media toma) y `PELOTA_TAPA_LA_CARA` (lo que alguien bota en la raqueta le pasa por delante de la cara). En los textos (`revisar_textos`):
`NUMERO_PEGADO_A_LA_CABEZA` y `PALABRA_PEGADO_A_LA_CABEZA`, `MANO_TOCA_NUMERO` y `MANO_TOCA_PALABRA`, y `PALABRA_EN_SINGULAR` («2 MILÍMETRO»).
La cuenta de si un texto estorba a una cabeza es una sola, para la cámara y para el control (`lab3d.texto_en_la_cabeza`, 30 dic): tapa la
cara, o queda pegado a la coronilla, que incluye pisarle el pelo (antes había una franja ciega entre media cara por debajo de la coronilla y
la cara: ahí el texto no contaba). Y el número grande sube solo con la cabeza de quien actúa (`lab3d.sube_el_numero`, en
`reservar_etiqueta`): cada escena lo pone a una altura fija medida con el muñeco, y Snow, que actúa a toda persona real del guion, lleva
la coronilla 0.43 más arriba; sube lo que haga falta para dejarle el aire que la escena le dejaba al muñeco, hasta 0.8, y nunca baja.
Con muñecos (el control del pull request) no cambia nada.
En el peloteo de tenis (`_revisar_peloteo`): `PELOTEO_EN_PENDULO`, `GOLPE_SIN_CONTACTO`, `GOLPE_TAPADO`, `NO_SIGUE_LA_PELOTA`, `PELOTA_CHICA` y
`PELOTA_EN_LA_ORILLA`. Al vestir al actor, `MANO_LEJOS_DE_LA_BARBILLA` (quien piensa lleva el puño a la barbilla). Detrás de la cabeza se mira
el dibujo que de verdad se ve desde la cámara (`_salto_detras`) y solo cuenta como línea lo que sigue derecho a los dos lados (`_es_linea`):
una nube, el público o los ladrillos no. La cámara de quien habla (`dirigir`) mide cada toma con estas mismas reglas antes de elegirla
(`_malas_en_la_toma`, en cinco momentos, y el corte del cuadro a lo largo de toda la toma) y se queda con la primera limpia.
Los textos los mide además en el primer cuadro en que los mide el control (`lab3d.entran_los_textos`, 30 dic: a la quinta parte de
la escena, que es cuando el número ya entró). La cámara los miraba a la cuarta parte de la toma, a la mitad, a tres cuartos y al
final, y en una toma que se aleja lo peor cae antes: en el green de 100, con la talla nueva de quien actúa, el «1935» quedaba a 3.8 %
del alto del cuadro de la cabeza en los cuadros 38 y 44 (lo menos son 4) y a 4.2 % ya en el 50; la cámara daba la toma por limpia y
el control la marcaba.
`python -m sports.lab3d --revisar --cola` tiene que dar 0 con el Blender del pull request (4.2): con el 5.2 algunas tomas cambian.
En el pull request ese control tardó 37 minutos con las 335 escenas de la cola del 28 dic (antes de las reglas del encuadre, de 26 a
29): el límite del trabajo `lab3d` pasó de 40 a 60 minutos. Si la cola crece, hay que partirlo en varios trabajos.

Segunda tanda de la lista (28 dic, noche): el público, el piso, el cielo y la portería. La gente de las tribunas la sienta y la pinta
`publico_lab3d.py`, igual en las sedes (`sedes_lab3d.Telon.gente`) que en la tribuna sin sede (`escena_lab3d.fondo_lab`), y lo que se
pintó para la escena lo mide `revisar_escena`: `PUBLICO_CLONADO` (menos de 24 siluetas distintas, o más de la quinta parte de la gente
con la misma), `PUBLICO_COLOR_REPETIDO` (menos de 10 tonos de ropa en cada tramo de 40 personas), `PUBLICO_EN_CUADRICULA` (más de 6 de
cada 10 a un paso exacto de su vecino, o cabezas que no suben ni bajan), `PUBLICO_SIN_DISTANCIA` (la fila del fondo mide más del 90% de
la de adelante), `GRADAS_SIN_FONDO` (el cuerpo no se oscurece hacia la fila de adelante), `PUBLICO_CHILLON` (ropa más viva que la de
quien habla: croma media arriba de 0.16) y `PUBLICO_SIN_FESTEJO` / `PUBLICO_ALBOROTADO` (con `accion: festejar`, casi la mitad se pone
de pie o alza los brazos; sin festejo, menos de la quinta parte). `PISO_LISO`: el material de un piso de arcilla o de pasto sin su grano
y su relieve (`suelo_lab3d.vestir`; el grano fino se apaga de 14 a 40 unidades de la cámara, para que de lejos no titile, y la raya
gastada deja ver el suelo que tiene junto). En la portería de futbol: `RED_DE_CUADRICULA` (el techo de la red cuelga menos de 4 cm),
`RED_SIN_BASE` (sin el marco que la sujeta al piso) y `PORTERIA_SIN_SOMBRA`. `tests/test_lab3d.py` pinta el público de las 20 sedes que lo
tienen (de 24) y de la tribuna sin sede y le pasa las mismas reglas, y repite sobre una grada llena la medida de la línea detrás de la cabeza.

Tercera tanda de la lista (29 dic): las manos y las muñecas. `manos_lab3d.py` dice cada gesto dedo por dedo (cuánto dobla el
nudillo, la falange media y la punta, cuánto se abre cada dedo y cuánto se opone el pulgar) y lo mide: `MANO_TIESA` (las tres falanges
de un dedo doblado con el mismo ángulo), `DEDOS_PARALELOS`, `DEDOS_A_LA_MISMA_DISTANCIA`, `PUNO_DE_BLOQUE`, `PULGAR_SIN_OPOSICION` y
`MANO_SIN_FORMA` (un gesto que solo existe en producción). La muñeca se mide contra el brazo que la lleva, en grados: `MUNECA_DOBLADA`
y `MUNECA_DESVIADA` (más de 55 hacia la palma o hacia el dorso, 20 hacia el pulgar o 32 hacia el meñique; doblarse y desviarse cuenta
junto), `ANTEBRAZO_TORCIDO` (gira más de 80 con la palma hacia abajo u 85 hacia arriba) y `MUNECA_A_SALTOS` (de un cuadro al siguiente
cambia más de 28 grados la muñeca o 55 el giro). Se mide dos veces: en el control, y al vestir al actor con su propia malla
(`actuacion_lab3d.medir_munecas`: lo imprime la muestra y lo deja en `munecas.json`). El muñeco no tiene muñeca y su brazo mide
distinto que el de quien lo actúa (`escena_lab3d.CUERPO`: el hombro, el brazo y la mano del muñeco, de Rain y de Snow), así que hay
dos casos. Lo que la mano **lleva** (la raqueta, la pelota de quien lanza): el actor copia los rumbos del brazo con que se diseñó la
jugada y la mano sale de su antebrazo con el giro y el doblez que se le dan, dentro de lo que caben; lo que lleva se pone desde el
principio donde va a caer su puño (`PUNO_FUERA_DE_SU_LUGAR` si al vestirlo queda a más de 0.035 tamaños). El control mide esa
muñeca contra el brazo con que se puso lo que lleva (`manos_lab3d.rumbos_del_brazo`, 30 dic), no contra el del muñeco: con las
medidas de quien actúa, cuando la mano va baja el brazo entero se abre desde sus hombros y ya no va por donde el del muñeco. Medida
contra el antebrazo del muñeco, la raqueta de quien gana el punto en 119 (escena 3) leía 33.1 y 29.6 grados donde la mano va con
24.6 y 21.7, y el control marcó `MUNECA_DESVIADA` por 4.1 grados: aviso falso de la regla (armada como al renderizar, la regla que
mide los huesos de quien actúa decía que sus muñecas cabían). Con las medidas del muñeco los números no cambian. Lo que la mano
**va a buscar** (el balón a dos manos, el manubrio): el agarre se escoge con las medidas de quien actúa y el control mide lo que ese agarre le
pide a él (`manos_lab3d.al_sostener`). `sostener_balon` escoge dónde va cada palma, cuánto suben los dedos, hacia dónde va el codo y
cuánto se aleja el balón del pecho para que la muñeca quepa en `SOSTIENE` (20 de flexión, 45 de extensión, 15 y 25 de desvío) mientras
lo mece y lo ofrece, con el codo abajo del hombro y sin que el antebrazo entre al tronco. Ese balón va despegado del pecho de
principio a fin (lista del 28 dic, 148: junto a la camiseta, de frente se veía recargado en ella y ni la tocaba):
`manos_lab3d.claro_al_pecho` no baja de `DESPEGADO`, 8 cm de una persona; `balon_al_pecho` lo lleva a 0.22 del eje del cuerpo (antes
0.14) y lo adelanta 0.07 al ofrecerlo (antes 0.15), así que el brazo llega a donde llegaba y el codo no se estira más. Y la mirada va
con lo que hace (150): `manos_lab3d.ve_el_balon` lo mira mientras lo tiene junto al pecho y lo gira, y ve a la cámara cuando lo ofrece
y para despedirse; con la mirada en la cámara el balón queda casi quieto, y si antes de despedirse apenas alcanzaría a bajar la
mirada, no la baja (`se_despide`: sería un cabeceo). Reglas: `BALON_PEGADO_AL_PECHO` (control: a menos de `DESPEGADO` del tronco del
muñeco) y, al vestir, `BALON_PEGADO_A_LA_ROPA` (a menos de 5 cm de la playera o del pantalón de quien actúa, con sus prendas ya
dobladas: `actuacion_lab3d.claro_a_la_ropa`). El balón que se lleva bajo el brazo sí va pegado a la cadera y esa distancia no se
mide; su mano sí (30 dic; lista del 28 dic, 59 y 4). Quien señala lo lleva bajo el otro brazo con la mano por fuera, y ese agarre era
uno fijo, el mismo para todos, hecho a la medida del muñeco: a Rain, de brazo más corto y hombros angostos, le pedía doblar la muñeca
41 grados con el balón de básquetbol (`MUNECA_DOBLADA` en 139, escenas 0 y 2, en el control con la talla nueva de los actores) y de
34 a 36 con los de fútbol y voleibol, sin que nada avisara; de cerca se veía la mano quebrada hacia adentro.
`manos_lab3d.sostener_al_costado` lo escoge ahora con las medidas de quien actúa: el de siempre si le queda cómodo
(`comodo_al_costado`: así lo conservan el muñeco y el actor alto, que se ven como se veían) y, si no, la mano rodea el balón hacia
atrás lo menos que haga falta (`RODEA`: a Rain, 30 grados con los balones de fútbol y voleibol y 45 con el de básquetbol), con el codo
cada vez más atrás y el antebrazo por detrás del balón, sin meterse en él (`claro_del_antebrazo`). Su muñeca queda pidiendo de 13.5
a 15.6 grados. Se probó también con la mano encima del balón: la muñeca quedaba igual de derecha, pero se leía como una mano apoyada
en un balón que flota. Comprobado el 30 dic con Rain ya vestida (139, escena 0): sus huesos miden 16.0 grados de muñeca, donde antes
pasaba del tope por 1.7, y la mano toca el balón sin entrar; visto de cerca un cuadro de básquetbol (139) y uno de voleibol (104,
escena 3), antes y después: cuadros fijos, no un video. `en_la_barra`
hace lo mismo que `sostener_balon` con el manubrio
(la palma encima y el codo donde ni la muñeca pasa de `EMPUNA` ni el antebrazo de su giro). Quien lanza: `CODO_CERRADO` (el camino de
la mano no puede cerrar el codo a menos de 35 grados ni pasar por donde el codo da la vuelta) y la mano con la curva de
`mano_al_lanzar`. En tenis, `MANO_LEJOS_DE_LA_RAQUETA` (en la espera la mano libre sostiene el cuello de la raqueta) y la raqueta de
quien bota la pelota inclinada 14 grados hacia la cámara (`CUERDAS_A_CAMARA`). Y del encuadre: `PERSONA_LEJOS` (quien más se ve mide
menos del 12% del alto del cuadro en la mitad de la toma; medido en las 335 escenas de la cola, el pitcher perdido medía del 4 al 5% y
la escena buena más abierta, el 21%). Lo que ya se lanzó deja de contar para la cámara (`en_mano_hasta`).

La tela de los actores (lista de SM, 97, 130, 160 y 161). Su ropa era la malla de reposo doblada con el esqueleto: lisa aunque la
pierna subiera o el codo se doblara, e igual en todos. Cada prenda suelta lleva ahora pliegues donde el cuerpo se dobla
(`pliegues_lab3d.ZONAS`: la corva, la ingle, el codo, la axila, el hombro y la cintura), con una fuerza que sale de la pose de cada
cuadro (`ropa_lab3d.plegar`), y la caída de la tela en reposo (`pliegues_lab3d.caida`: pliegues largos que cuelgan, enteros en la
orilla y casi nada en el pecho; el short cuelga más que el pantalón largo), corrida distinto en cada personaje para que dos
camisetas no salgan iguales. Los pliegues levantan la malla y van pegados a la tela en reposo, para que no resbalen al moverse el
cuerpo; solo la malla, sin relieve pintado encima: los dos a la vez dejaban manchas oscuras en la tela clara con la luz de lado.
Al vestir se mide `TELA_SIN_PLIEGUES`: una coyuntura que en la toma se dobla más de la mitad de lo que da y su prenda sin pliegues
ahí (otro paso le cambió el material o la fuerza no llegó). El short (97) tenía dos causas para la franja negra junto al muslo. Una:
la pierna del short se abre y entre su orilla y el muslo se veía lo de adentro, sin luz; de la orilla sale ahora una vuelta de tela
que sube y cierra contra la piel (`ropa_lab3d._fondo`): de 8 a 32 mm, más donde la orilla queda más abierta, y la orilla lleva filo
(`FILO`). Bajita y pareja se veía como un tapón, y con la orilla redonda, como un rollo acolchonado; así, por abajo se ve hacia
adentro de la pierna del short, en sombra. Otra: la máscara del actor esconde la piel de debajo de la ropa por vértices y una cara
solo se dibuja con todos los suyos a la vista, así que en el actor alto (un anillo de malla cada 4 o 5 cm en el muslo) la piel
dejaba de dibujarse 8 mm antes de la orilla del short de época y justo en la orilla del de voleibol; la piel de la pierna se
dibuja ahora entera hasta 8 mm arriba de donde esa vuelta la toca (`ropa_lab3d._a_la_vista`). `HUECO_BAJO_EL_SHORT` mide, al
vestir, lo que queda abierto entre la orilla libre del short y la piel que sí se dibuja (más de 5 mm). Medido el 29 dic en los dos
actores y los 9 tipos de short: de 1 a 22 mm antes (22 con el short de época, 13 con el de voleibol y 9 con el de básquet en el
actor alto) y 1 mm después. La regla medía al principio contra toda la piel, también la escondida, y daba 1 mm con el hueco a la
vista: una regla se compara siempre con la imagen antes de darla por buena.

La piel de los actores (lista de SM, 159; 30 dic). Se veía de plástico por dos cosas, las dos medidas. Una: los actores salen de
2.57 a 2.68 veces más grandes que como se hicieron y la luz que pasa bajo la piel se mide en unidades de la escena, no del actor
(comprobado con dos esferas del mismo material, una de radio 1 y otra de radio 0.4 puesta a escala 2.5: salen idénticas; con esa
medida multiplicada por 2.5, distintas), así que su piel dejaba pasar de 0.37 a 0.39 de la luz que el actor trae a su tamaño: dura,
sin el tono cálido de las orejas y los dedos. Otra: el brillo, largo y parejo, en los brazos, las piernas y la frente. Al vestir,
`piel_lab3d.acabar` le pone a cada material de piel del actor (`act.datos["piel"]`) esa luz a su tamaño (la medida por la escala de
su esqueleto), la mitad del brillo (`BRILLO`), su aspereza repartida de 0.5 a 1 (`ASPERA`) y un poco de vello fino en la orilla
(`VELLO`); la cabeza del actor alto comparte la piel con los labios y se lleva su propia copia, para que los labios no cambien.
`PIEL_DE_PLASTICO` lo mide al vestir (`piel_lab3d.de_plastico`): el brillo entero, la aspereza sin piso, la luz bajo la piel fuera
de su tamaño o sin vello. Se probaron y no entraron: el relieve de poros (con las 8 muestras de los videos parpadearía), las manchas
de tono (se veían como parches) y enrojecer lo que sobresale (casi no se nota). Comprobado el 30 dic en dos escenas armadas como al
renderizar (la pregunta de 119 con Rain y la de 147 con Snow caracterizado): la regla marca las cuatro pieles de las escenas de
antes y ninguna de las de después; en el cuadro 90 de cada una, de cerca, con la misma cámara y la misma máscara de piel, lo más
claro de la piel (percentil 99) pasó de 1.88 a 1.68 veces su mediana con Rain y de 1.45 a 1.40 con Snow. Es un cambio de acabado,
no de modelado: la piel sigue lisa, sin poros ni arrugas. Se vieron cuadros fijos, no un video. Producción no cambia: `actor3d.py`
no sabe de esto y el acabado solo se pone en `vestir_actores`, que es del laboratorio.

El pelo de las fichas (lista de SM, 15; 30 dic). Los futbolistas de la lista llevan el peinado de su ficha
(`fichas_lab3d.peinado`): una cáscara esculpida en mechones alrededor del cráneo, que salía de un solo color liso y con el brillo
parejo. Abiertos de cerca los 12 peinados, de frente y de atrás, los 12 se veían como una pieza moldeada. Ahora cada peinado se
pinta según su familia (`pelo_lab3d.PINTA`): los que se peinan con rumbo (corto, raya, peinado hacia atrás, entradas, melena, calvo
y cresta) llevan hebras claras y oscuras del color de la ficha que corren por donde van sus mechones esculpidos (`pelo_lab3d.rumbo`
es la misma cuenta para esculpir y para pintar; cada punto de la malla guarda su hebra y su mechón), el surco entre dos mechones
más oscuro y la aspereza por hebra, para que el brillo no vaya parejo; los rizados y los que van al ras no tienen rumbo y van
mates, con el hueco entre rizos oscuro y grano fino. `PELO_DE_UNA_PIEZA` lo mide al vestir (`fichas_lab3d.pelo_de_una_pieza`): un
peinado sin hebras, con hebras que no se distinguen o con brillo parejo de plástico. Se probaron y no entraron: las hebras en los
rizados y en el pelo al ras (salían como manchas), una orilla deshilachada en la frente (se probó cuando debajo no había cabeza y se
veían huecos) y un brillo suave de pelusa en el rizado negro (casi no cambia). Comprobado el 30 dic: pintar no movió la malla de
ninguno de los 12 (0 mm); los 12 llevan sus hebras y la regla no marca ninguno; estropeando el pelo a propósito de tres maneras
(el color desligado, el material liso de antes, la malla sin su atributo), sí lo marca. Se abrieron los 12 de frente y de atrás, y
siete más en rubio y en canoso, de cerca y con la luz del marcador de 111. Medido dentro del pelo, visto de atrás: la variación
fina de la luz pasó de 6 a 11 % en los lacios (corto 6.4 a 10.9, raya 6.2 a 11.0, peinado hacia atrás 5.9 a 11.3) y los rizados
salen la mitad de claros, porque cada rizo ya no refleja el cielo. Parpadeo: tres cuadros seguidos, enteros y con las 8 muestras de
los videos, del marcador de 111 (escena 2) y de la pregunta de 147 (escena 0), antes y después: las hebras quedan en su lugar y el
cambio de un cuadro al siguiente dentro de la cabeza no sube (2.6 y 2.3 % antes y después con el corto; 6.6 y 7.6 contra 6.7 y 7.8
con la raya; con el rizado de 147 baja de 10.6 a 6.9, porque lo que bailaba era su brillo de plástico). A la distancia de esas
tomas las hebras del pelo corto oscuro apenas se notan, y el rizado negro ya no brilla pero se lee como una masa oscura. Sigue
siendo una cáscara esculpida: no lleva pelos sueltos. No se tocaron el pelo propio de Rain y de Snow, las cejas ni las barbas. Se
vieron cuadros fijos, no un video.

La cabeza bajo el peinado (30 dic; error que ya estaba y salió al ver el pelo de atrás). Todo peinado corto de ficha dejaba una
franja negra en la nuca y una orilla dentada detrás de la oreja; al calvo se le veía la coronilla hundida y de color de pelo, y a
las entradas, sus esquinas. La causa, medida: el actor esconde con su máscara el cuero cabelludo (194 vértices, de 1.57 m para
arriba) porque su propio pelo lo tapa, y el peinado de la ficha no lo tapaba entero: su cáscara bajaba 125 grados desde la
coronilla y, sobre el molde de la cabeza, la línea del pelo de la nuca (1.545 m) se pasa a los 158.5; se cortaba 4.5 cm antes, con
todo su grueso y a 1 cm de la cabeza, y por debajo se veía el hueco. Ahora quien lleva peinado de ficha tiene la cabeza entera
debajo (`peinado` destapa el cuero: `pelo_lab3d.CUERO`) y la cáscara de los peinados cortos baja hasta pasar su línea
(`pelo_lab3d.NUCA`, con el mismo paso entre anillos, para que lo esculpido no se mueva); la orilla del rasurado, que salía en
escalones, baja de corrido (`pelo_lab3d.al_ras`). `CABEZA_ABIERTA` lo mide al vestir (`fichas_lab3d.cabeza_abierta`): la orilla de
un peinado corto a más de 1 mm por fuera de la cabeza, o cuero cabelludo que sigue escondido. Comprobado el 30 dic: en los 12
peinados los anillos de antes no se movieron (0 mm; solo el rasurado, hasta 6.9 mm junto a su línea, que es el arreglo); la regla
marca las 10 cáscaras cortas de antes (de 2.4 a 52.6 mm al aire) y ninguna de las de ahora, y marca el cuero si se vuelve a
esconder. Se abrieron los 12 de atrás y cuatro (corto, calvo, entradas y rasurado) de frente, de lado y de atrás: ya no hay franja
negra ni orilla dentada, y el calvo es calvo. Lo que queda: en el calvo, las entradas y el rasurado, de muy cerca (la cabeza a 440
px) se nota una raya fina en la piel donde se juntan la malla de la cara y la del cuero cabelludo, porque la luz que pasa bajo la
piel se corta en la orilla de cada malla; copiarle al cuero las normales de la cara no la quita. En el cuadro entero del marcador
de 111, con las 8 muestras de los videos (la cabeza mide 170 px), no se distingue. Se vieron cuadros fijos, no un video.

La mano que cuelga y el pantalón (lista de SM, 114 y L21). Producción pone la muñeca del actor donde la tiene el muñeco, que es más
angosto, de torso más corto y sin short con vuelo. En la escena de Alemania y Austria (111) las manos que colgaban entraban de 37 a
72 mm en el short y un dedo salía por debajo de la orilla; el actor alto, con el torso 8 cm más largo que el muñeco, llevaba además
el brazo estirado del todo, con el codo trabado, hacia una muñeca que no alcanzaba, y la actriz, de hombros angostos, lo llevaba
abierto, separado del cuerpo. Ahora el brazo que va suelto (cuelga, se mece, corre, festeja: no va a ningún punto) sale del hombro
de quien lo actúa con los rumbos del muñeco (`A.con_sus_rumbos`, en `actuacion_lab3d.py`); cuando la mano va abajo, el brazo se
abre hacia afuera lo que piden sus hombros y su cadera y cuelga a plomo respecto a la cadera (`manos_lab3d.con_sus_hombros`), y la
mano lleva los dedos por donde va el antebrazo y la palma hacia su pierna (`manos_lab3d.palma_a_la_pierna`: de canto contra el
muslo, el meñique se le metía hasta 8 cm). La mano que no lleva nada es la misma para los dos actores
(`manos_lab3d.mano_del_muneco`): producción le sumaba el giro de reposo de cada esqueleto y a la actriz la izquierda le quedaba
girada 34 grados, con la palma al frente, como quien pide algo. Cuáles cuadros van sueltos lo dice la jugada, y de ir a un punto a
ir suelto se pasa en medio segundo (`manos_lab3d.suelto`): en un solo cuadro era un brinco de hasta 15 cm. Después,
`actuacion_lab3d.despegar` saca del pantalón y de la pierna, cuadro por cuadro, la mano que quedó metida: el empuje va a lo llano
(`manos_lab3d.llano`: delante de un muslo inclinado, subir la muñeca le doblaba el codo de 17 a 42 grados) y el brazo gira entero
desde el hombro, con el codo como iba (`manos_lab3d.sin_doblar`). La mano que baja a colgar solo tocaba el muslo al llegar y lo que
había que apartarla aparecía de golpe (0, 1, 50, 78 y 84 mm en cinco cuadros: se frenaba en seco y resbalaba 10 cm sobre el muslo,
en la pregunta que abre cada Short); la jugada deja dicho a dónde va esa mano y el giro se reparte en toda la bajada
(`manos_lab3d.de_paso_a_colgar`, `actuacion_lab3d.al_ir_a_colgar`). La mano que lleva algo en el puño (la raqueta de la tenista que
espera, que entraba 37 mm en el short) se despega igual, y lo que lleva gira con el brazo desde el hombro: sigue en el puño como
iba. La mano suelta tampoco queda delante de la cara de su dueño: el puño de quien festeja se abre hacia su lado desde antes y pasa
por un lado (`manos_lab3d.libra_la_cara`, sin ir y venir con cada golpe: `manos_lab3d.sin_prisa`). Empujada derecho hacia afuera
del muslo, la mano salía del short pero quedaba flotando 8 cm enfrente de él: de frente no se notaba y de lado sí, así que esta
corrección se mira siempre de frente y de lado. Cada cuadro se resuelve solo, con lo que hay en él y con lo que la jugada dejó
dicho de toda la escena: el video se arma en pedazos de 45 cuadros (`graficos.TROZO_3D`) que no se ven entre sí, y una corrección
suavizada con los cuadros de junto habría brincado donde se unen dos pedazos. Para que tampoco brinque dentro de un pedazo, al
medir la tela no se acaba de golpe en su orilla: sigue 5 cm más allá, cerrándose (`manos_lab3d.faldon`), y la mano no se para en
seco al llegar a 5 mm de la tela: empieza a apartarse 2 cm antes (`ROPA_FRENA`) y frena poco a poco (`manos_lab3d.frenada`;
la que ya va metida se corre lo de siempre y queda a 5 mm; la que va a apoyarse en la cadera no frena). Parada en seco, la mano del
rival en el peloteo de tenis (119, escena 3), que se acerca al short a 13 mm por cuadro, quebraba su camino 12 mm en un cuadro
(`MANO_A_BRINCOS`, medido cuadro por cuadro el 30 dic). En la carrera del tiro libre frenar no bastaba: la mano viene de frente,
derecho hacia la cadera, topaba con ella y luego la rodeaba, con un quiebre de 15 a 22 mm en un cuadro (082, escena 2). Ahí el
brazo suelto se abre desde antes y poco a poco lo que va a hacer falta para pasar por fuera (`manos_lab3d.libra_la_cadera`, que
sale de los giros del muñeco en toda la escena: es igual en cada pedazo). Medido con el actor: `despegar` corría esa mano hasta 73 mm
y ahora 0.5. La mano que cuelga quieta no cambia, ni la de quien corre con el codo doblado, que pasa arriba de la cadera. Al vestir se miden, solo
en los cuadros en que el personaje sale a cuadro (`manos_lab3d.a_la_vista`, con las tomas de `futbol_lab3d.tomas_de`: quien espera
su toma escondido no cuenta): `MANO_EN_LA_ROPA` (una mano metida más de 4 mm en el pantalón o en la pierna); `MANO_A_BRINCOS` (el
vestir le suma al camino de la mano un quiebre de más de 1 cm de un cuadro al siguiente, que además pasa de la mitad de lo que la
mano viaja en esos cuadros, `manos_lab3d.QUIEBRE_DE_PASO`, y de 1.25 veces lo que ahí quiebra el camino de la mano del muñeco,
`manos_lab3d.QUIEBRE_DE_LA_JUGADA`: la mano que va aprisa dobla más sin que se note); `PALMA_LEJOS_DE_LA_PIERNA` (la palma de la
mano que cuelga, a más de 60 grados del rumbo de su pierna) y `MANO_TAPA_SU_CARA` (al puño que va suelto le faltan más de 15 mm
para dejar libre su cara). Como las demás reglas del vestir, solo salen al renderizar: se buscan (`✗`) en lo que imprime cada parte
de un video de prueba; el control del pull request, que no viste a nadie, no las corre.

El brazo del muñeco se abre sin escalones (29 dic). Para no meter el brazo en su tronco o en su cadera, el muñeco de producción lo
abre de 3 en 3 grados (`Personaje._abre_sin_choque`). Un brazo que cuelga y se mece al respirar cruzaba la orilla de ese choque y
saltaba de un escalón a otro: 3 grados de golpe, 2.5 cm en la muñeca, en el muñeco y en quien lo actúa. En el laboratorio el brazo
queda justo donde deja de chocar (`manos_lab3d.sin_escalon`, que `escena_lab3d` pone en lugar de la búsqueda de producción solo
cuando corre el laboratorio; `personaje3d.py` no cambia, y cuando el laboratorio entre a los videos la corrección se pasa ahí). La
regla `BRAZO_A_BRINCOS` lo mide en el control: el rumbo de un brazo que cambia más de 1.5 grados en un cuadro, y más de cuatro
veces lo de los cuadros de junto, sin que sea un corte de cámara. En la escena del marcador (111) marcaba 2.9 grados y da 0.

Lo que el muñeco lleva en la mano, con quien lo actúa (29 dic). En el laboratorio el bateador salía SIN BATE (visto en 12 cuadros
de 128 y medido en la escena): producción le cuelga el bate a la mano del muñeco y, cuando entra quien lo actúa, el muñeco se
esconde con todo lo que cuelga de él. Igual el palo de golf, el de hockey y la raqueta de la jugada de siempre. Lo que producción
cuelga de una mano (`bate`, `bate_beisbol`, `palo_golf`, `raqueta`) queda marcado al hacerlo (`escena_lab3d._utileria_a_la_vista`),
se vuelve a enseñar al vestir a quien actúa, se esconde con él en las tomas en que no sale, y su mano va a donde va la del muñeco,
que es donde está el mango. Lo miden `UTILERIA_SIN_MARCA` en el control (algo cuelga de la mano de un muñeco sin esa marca: se
escondería con él) y `UTILERIA_OCULTA` al vestir (lo que lleva en la mano no se ve con quien lo actúa). `COSA_FUERA_DE_LA_MANO`
mide, al vestir, que lo que una mano lleva no quede más de 30 mm más lejos de la mano de quien actúa que de la del muñeco: el palo
del portero de hockey quedaba a 36 mm, porque la jugada mandaba esa mano a un punto fijo junto a la rodilla que el actor alto, con
los hombros 8 cm más arriba, no alcanza (le faltaban de 71 a 77 mm). Sus dos manos van ahora a donde alcanza quien lo actúa
(`manos_lab3d.al_alcance`) y el palo y el guante se van con ellas. Desde el 30 dic la distancia de quien actúa se mide del centro de la palma,
que es donde va lo que lleva (`manos_lab3d.llevado`), a la superficie de la cosa (`actuacion_lab3d._a_la_superficie`: su malla,
no su caja), y no desde la pura muñeca: su mano es más larga que la del muñeco (102 mm contra 61) y la pelota que el pitcher lleva
en los dedos se leía a 57 mm de su mano (aviso falso en 072, escena 1, visto de cerca). De la mano del muñeco se mide todo su tramo
(`manos_lab3d.tramo_de_agarre`), que solo dice en qué mano va cada cosa. La regla no ve lo que se encaja dentro de la mano: eso lo
mide `MANO_TRASPASA`. Los dedos sobre algo delgado (la raqueta, el manubrio, la
jabalina) llevaban su forma solo en el primer cuadro y en el último de cada pedazo del video y cambiaban un cuadro cada segundo y
medio, donde se unen dos pedazos (el meñique, de 38 a 72 grados): la forma va ahora en cada cuadro y `DEDOS_A_BRINCOS` lo mide al
vestir (una falange que gira más de 30 grados de un cuadro al siguiente).

Los goggles de quien nada (30 dic). Producción le pone goggles al muñeco que nada (`personaje3d.gafas_de_nado`: dos lentes y su
banda, que cuelgan de su cabeza) y, al entrar quien lo actúa, se escondían con el muñeco: quien actúa solo los llevaba en el
Short que habla de ellos (`objeto: goggles`). En la cola del 29 dic eran 46 nadadores sin goggles. Ahora los lleva quien dobla a
un muñeco que los trae (`escena_lab3d._con_goggles`) y `NADADOR_SIN_GOGGLES` lo mide al vestir (el muñeco nada con goggles y
quien lo actúa no los lleva). Comprobado el 30 dic con la escena de los tres estilos de 154, armada como al renderizar: las tres
los llevan y la regla no marca; se abrieron el cuadro 60 entero y un acercamiento a cada cabeza (a la que nada de espalda se le
ven sobre los ojos; a las dos que van boca abajo, la banda sobre la gorra). Son cuadros fijos.

Saltos entre una jugada y la siguiente (29 dic). El control mide, cuadro por cuadro y con la misma cuenta de `BRAZO_A_BRINCOS`
(`manos_lab3d.escalones`), el rumbo de cada pierna (`PIERNA_A_BRINCOS`) y el cuerpo entero (`CUERPO_A_BRINCOS`: el torso que
voltea, se inclina o se ladea, el giro de la cabeza sobre el torso y lo que viaja la cadera en cada cuadro, en centésimas del alto
del muñeco). El giro se mide por el camino corto (`manos_lab3d.vuelta_corta`). No se reportan los cambios que no salen en el video
(del cuadro 0 al 1, un corte de cámara y quien no se ve: los `callados`), pero se miden igual y sirven de vecinos: lo que ya venía
moviéndose al abrir la escena o al cortar la cámara no es un brinco. El último cambio de la escena solo tiene un cuadro de junto:
del lado que falta va lo que el movimiento traía, que es el cambio que seguía con la aceleración de los dos cuadros de antes
(`manos_lab3d.traia`, 30 dic). Sin eso, el control de la cola marcó en el último cuadro (157) a un ciclista de 148 que pedalea
parejo: la pierna pasaba justo ahí por el punto muerto, donde su rumbo va y regresa y, medido sin signo, se ve casi quieta (aviso
falso de la regla, de 2.25 grados; medido cuadro por cuadro, el pedaleo no brinca). Un brinco de verdad en el último cuadro se
sigue marcando: se comprobó metiéndole uno de 25 grados al brazo de ese ciclista en la escena ya armada. Con esas reglas salieron
errores de las jugadas de producción,
que se pegan una tras otra sin paso entre ellas y arrancan cada una en su propia pose. Se corrigen solo en el laboratorio:
`escena_lab3d.py` envuelve o reemplaza esas jugadas al cargarse (solo se carga con `ENTY_3D_LAB=1`) y `personaje3d.py` no cambia;
cuando el laboratorio entre a los videos, las correcciones se pasan ahí. Lo que se encontró y cómo quedó: (1) la jugada que se pega
detrás de otra (`parado`, `festejar`) arranca desde donde quedó el muñeco y suelta poco a poco, en 0.4 segundos, la pose anterior
(`escena_lab3d._desde_donde_quedo`, `lab3d.empalme`); los brazos se mezclan por hacia dónde apunta cada parte
(`manos_lab3d.brazo_empalmado`) y se abren lo menos que libra el cuerpo (`manos_lab3d.hasta_librar`), y quien quedó de pie con los
dos pies en el piso los deja donde los plantó (`piernas_lab3d.de_pie`). Antes, al acabar el tiro de básquetbol los brazos bajaban
154 grados en un cuadro (120); al acabar la patada las piernas se juntaban en un cuadro (088 y otras cinco escenas), y después del
tiro libre quien cobró se deslizaba 80 cm de regreso a donde empezó su carrera (082). (2) Quien dispara en hockey esperaba 12
cuadros de pie y en el 13 aparecía agachado 40 grados, con las manos 46 cm más allá (114 y otras cuatro escenas): la espera corta
se hace ya en la postura del disparo (`escena_lab3d._en_guardia`, `lab3d.espera_antes`). (3) El tiro de básquetbol se hacía en tres
tramos que no casan: al despegar la cadera subía 22 cm reales en un cuadro y las rodillas pasaban de 73 grados a 15; al caer, los
brazos bajaban 20 grados y la cabeza 15, y los brazos arrancaban girando 4.7 grados por cuadro desde quietos. Lo reemplaza
`escena_lab3d._tiro_en_suspension`, con `piernas_lab3d.suspension` y `lab3d.desde_quieto`. (4) El portero que se lanza (082) subía
26 cm del mundo en el cuadro en que despegaba y bajaba 37 en el que caía: `piernas_lab3d.brinco` (empuja, vuela con la gravedad del
mundo y frena, sin cortar ni la altura ni la velocidad) y `piernas_lab3d.atajada`. (5) Quien se agacha con los pies en el piso
flotaba de 4 a 5 cm reales (el portero de 082 y todo el festejo del voleibol de playa, 113): el tobillo queda a su altura de pie
plano (`escena_lab3d._plantadas_a_ras`, `piernas_lab3d.plantada`). (6) Quien festejaba caía 4.3 cm de golpe al terminar su brinco,
con las rodillas de 20 a 43 grados (113): dos claves en el mismo instante (`lab3d.sin_claves_dobles`). (7) En cada paso de quien
corre la cadera subía 6.5 cm reales en un cuadro, después de hundirse 8.4 en los cinco de antes, y los pies giraban 24 y 56 grados
(093): `escena_lab3d._a_zancada_pareja`, con la altura y los pies de `piernas_lab3d.zancada`. (8) Quien avienta la pelota y la
atrapa (136) frenaba la mano en seco, abría la escena a media atrapada de un lanzamiento que nadie vio y arrancaba la cabeza a 6.5
grados por cuadro: `escena_lab3d._lanza_y_atrapa_sin_cortes`, con `manos_lab3d.avienta` y `manos_lab3d.suavizada`. (9) Quien espera
para cobrar levantaba el brazo 162 grados en 4 cuadros cuando la espera era corta, y al arrancar la carrera las piernas se abrían
18 grados en un cuadro (082): `lab3d.sena` y `lab3d.arranque`. (10) Al patear, el brazo de atrás saltaba detrás de la espalda 22
grados en un cuadro (43 cm en la mano) y siete cuadros después regresaba igual (082): `manos_lab3d.cruza_al_patear`.

Las manos en la cintura y quien piensa (29 dic). Las manos se le piden al muñeco respecto al torso, y lo que se apoya en la cadera
se iba con los hombros: con las manos en la cintura, al voltear a ver al de junto (el torso gira de 4 a 17 grados) las muñecas
resbalaban por la cadera de 7 a 8 cm reales (guion 105). El apoyo es ahora un punto fijo de la cadera, visto desde el torso que
gira encima (`manos_lab3d.visto_del_torso`). Y como el puño cambia de inclinación con el brazo, ningún punto fijo para la muñeca lo
dejaba tocando: quedaba en el aire, de 21 a 49 mm. Al vestir, la mano que va a apoyarse se arrima a la tela lo que le sobra
(`manos_lab3d.arrimo`) sin pasarse (`manos_lab3d.hasta_tocar`: avanzar de un paso lo que le sobraba la metía 5 mm en el pantalón),
y `MANO_LEJOS_DE_LA_CADERA` mide el puño que va en la cintura y queda a más de 12 mm del pantalón. En la pregunta que abre cada
Short, mientras el personaje piensa las manos iban con un giro fijo, el mismo para todos, que el antebrazo no alcanza: al actor
alto el izquierdo, con la palma hacia arriba debajo del otro codo, le giraba 105 grados de los 85 que puede, y la muñeca derecha se
iba 23 grados hacia el pulgar, de 20. Y al ocurrírsele la idea los brazos pasaban en un cuadro de la pose pensativa a la siguiente:
las muñecas saltaban de 3 a 5 cm y giraban hasta 116 grados. La mano que toca algo pide lo que su brazo puede (`manos_lab3d.tocar`)
y la pose se suelta poco a poco (`manos_lab3d.soltando`, que depende solo del cuadro).

El bateador (29 y 30 dic). Visto de cerca con quien lo actúa, el bateador de béisbol tenía, además de salir sin bate, tres errores:
con el bate ya a la vista, las manos iban abiertas y el mango les pasaba por la muñeca; del golpe en adelante sus muñecas no podían
seguir el swing de producción (`personaje3d.swing_bate`: les faltaban hasta 54 grados, y el bate acababa envuelto detrás de la
espalda, a 135 grados del antebrazo), y al festejar el bate se quedaba a 12 cm de la mano y esa mano entraba 49 mm en el muslo
(128). El laboratorio batea ahora con su propio swing, `sports/bateo_lab3d.py`, que `escena_lab3d._swing_del_laboratorio` pone en
lugar del de producción con sus mismos cuadros (`tiempos.f_swing`) y regresando lo mismo; `personaje3d.py` no cambia.
`bateo_lab3d.pose` dice, para cada instante, dónde van las manos, el bate, el torso, la cabeza y los pies, y `bateo_lab3d.brazos`,
cómo quedan los dos brazos con las medidas de quien batea: cada puño se cierra sobre el mango con el rumbo que le queda más cerca a
su antebrazo (`manos_lab3d.puno_en_mango`, la cuenta al revés de `manos_lab3d.mango_de`). Para que las muñecas puedan, los codos
salen hacia donde el antebrazo no tiene que torcerse, el torso se inclina sobre el plato al pegar y, después del golpe, el bateador
suelta la mano de arriba (`bateo_lab3d.SUELTA`, a 0.085 segundos del golpe) y la de adelante lleva el bate al frente y arriba, lo
baja y se queda con él a su lado. Con las dos manos hasta el final, la cámara de la escena, que ve al bateador de perfil, veía los
puños o el bate junto a su cara: tres finales a dos manos fallaron por eso mismo. Lo miden `bateo_lab3d.punos_ante_la_cara`,
`bateo_lab3d.junto_a_la_cara` (lo menos que una cámara ve entre el perfil de la cara y los puños o el bate) y, en el control,
`BATE_JUNTO_A_LA_CARA`, con la cámara de verdad de cada cuadro; `bateo_lab3d.libra_la_cabeza` mide que el bate no pase por la
cabeza. La mano que soltó no se va derecho a colgar: así cruzaba por delante de la cadera con los dedos hacia ella, a la actriz le
pasaba hasta 6 cm por dentro del pantalón y, al sacarla, el vestir le sumaba un brinco de 7 cm (`MANO_A_BRINCOS`, 128). Se queda
recogida delante del cuerpo mientras termina el swing (`bateo_lab3d.RECOGIDA`: el codo doblado unos 65 grados y el antebrazo al
frente) y baja a colgar cuando el bateador se endereza. `bateo_lab3d.rodillas` y `bateo_lab3d.libra_la_cadera` dicen, sin Blender,
dónde van la cadera y los muslos en cada pose (tres cápsulas de 0.15 tamaños, comparadas con lo que el vestir midió en la malla de
los actores), y la prueba pide que en todo el camino la mano quede por lo menos tan lejos de ellos como cuando ya cuelga. Con la
prueba de las rodillas salió otro error, que también tiene el swing de producción: la pierna de adelante no alcanzaba su pie (le
faltaban hasta 1.3 cm al dar el paso y hasta 2.5 al enderezarse; el muñeco no estira la pierna más del 99.5% y ese pie flotaba 11
cuadros). En `bateo_lab3d.piernas` la cadera baja 3 cm con el paso y sube solo en la segunda parte del asentado. Ya asentado no se
queda de estatua (`bateo_lab3d.asentado`: respira, pasa el peso de una pierna a la otra, voltea a la cámara y asiente), y como al
acabar el swing producción lo ponía a festejar con brincos y el bate colgado de una mano, `escena_lab3d._con_el_bate_en_la_mano`
deja el `parado` de producción para todos menos para quien batea con este swing, que ya quedó posado hasta el último cuadro. Límite
conocido: una cámara más a la derecha del bateador y alta todavía vería el bate junto a la cara (queda limpio desde 6 grados a su
izquierda con cualquier altura); la regla juzga cada escena con su cámara de verdad. El swing de golf de producción se
reemplazó el 30 dic, con el primer guion que lo pide (160): `golf_lab3d`.

Los pies de quien actúa (30 dic, fila 105 de la lista: «Los zapatos del futbolista parecen penetrar el terreno»). Medido con las
mallas de los dos actores, cada 6 cuadros, en 15 escenas de 7 deportes: la suela bajaba del piso de 56 a 196 mm de la persona en
todas (Pelé 84, la tenista de Roland Garros 71, el pitcher 160) y quien va en bici llevaba el zapato hundido en el pedal. Tres
causas, las tres en el doblaje de producción (`actor3d.Actor`): `_contactos` pone el tobillo de quien actúa donde el del muñeco, a
0.03 de su alto sobre el piso, y su zapato mide 84 mm del tobillo a la suela (76 el de Rain); el pie del actor alto no gira (`doblar`
gira `FK-Foot`, que en su esqueleto es un hueso de ayuda; al zapato lo mueve `FK-W-Foot`), así que se le quedaba pegado a la
espinilla; y en la «pose de reposo del muñeco» (`_reposo_muneco`) los dos quedan con la punta arriba. En el laboratorio,
`pies_lab3d.plantar` envuelve esas tres funciones sin tocar su archivo (lo carga `escena_lab3d._plantar_a_quien_actua`):

- **Su talla** (`talla_lab3d.talla`). Quien actúa mide 7 % menos (el actor alto) o 6 % menos (Rain) que en producción: lo justo para
  que de la cadera a la suela mida lo que el muñeco de la cadera al piso. De pie la pierna le queda derecha y el tobillo sube lo
  que mide su zapato. Todo lo que se midió sobre su cuerpo el 28 y el 29 dic (hombros, barbilla, cintura, coronilla) sigue a la
  talla: `talla_lab3d.MEDIDO` guarda esas medidas a la talla de producción, y `CUERPO` y `ALTO_CABEZA` salen de ahí.
- **El piso** (`pies_lab3d.piso_bajo`). Lo que hay bajo cada pie en cada cuadro, de lo grande que sale en el render y ve hacia
  arriba: la cancha, la pista, el piso del taller, la nieve sobre el hielo. El agua no es piso, ni una franja pintada encima, ni
  lo que se carga.
- **Cómo pisa.** `talla_lab3d.asienta` le quita el ladeo al pie que el muñeco trae ladeado como su pierna (13 grados en el golf, 5
  en el béisbol, 28.2 el bateador y hasta 39.2 grados en el peloteo de tenis): una persona asienta el pie plano. El pie apoyado
  se asienta entero hasta 45 grados de ladeo (`LADEA`; censo del 30 dic con muñecos: 3,470 lecturas de pies apoyados en 88
  escenas de 18 guiones, ninguna de más de 39.2) y cada vez menos hasta 65; en el aire, o de canto de verdad (más de 65 grados:
  quien está tirado en el pasto), queda como viene; quien va en patines no se asienta, porque su zapato se ladea con la cuchilla. `talla_lab3d.pisa` sube el tobillo para que ni el talón (el
  del actor alto es 3 mm más hondo que la punta: `tacon`) ni la articulación de los dedos bajen del piso; dobla los dedos del pie
  que se para de puntas, para que la punta no se clave (34 mm en el primer ensayo), y posa en el piso el pie que flota a menos de
  6 mm (`POSA`: el muñeco abre las piernas sin bajar la cadera y sus pies se despegan de 3 a 5 mm). Quien nada pisa descalza, con
  las medidas de su pie.
- **La raqueta sube por fuera del hombro (30 dic).** En la volea alta (119, escena 3) la muñeca pasaba a 11 cm del hombro: el codo
  se cerraba a 22 grados y el brazo giraba 53 grados sobre sí mismo en un cuadro (HOMBRO_A_GIROS). `manos_lab3d.rodea_el_hombro` la
  lleva por fuera, a 24 cm o más. La mano libre iba a la muñeca del muñeco, a donde el brazo de quien juega no llega, y se
  estiraba del todo: cuando no sostiene la raqueta va suelta, desde su propio hombro.
- **El cuerpo, esculpido (30 dic; lista de SM, 10, 11, 12, 13, 14 y 49).** `complexion_lab3d.mueve` mueve la malla en reposo, igual la
  piel que la ropa: los dos gemelos a distinta altura y el tendón delgado, la rótula con sus huecos, las clavículas y el índice
  más grueso. Cada persona lleva su complexión: la `ancho` de su ficha (que el 2D ya usaba y el 3D no), y los que juegan sin
  nombre, una de siete combinaciones de cuerpo y cara (`lab3d.SIN_NOMBRE`), sin repetirse entre los dos equipos. Las marcas
  mueven la piel 1 cm a lo más y las articulaciones no cambian: los agarres y las medidas siguen valiendo. La estatura no varía todavía.
- **El palo de hockey, con las dos manos (30 dic).** Visto en cinco cuadros de la 144 (escena 2) y medido: el palo de quien
  dispara iba suelto en el aire, de 4 a 13 cm de la mano de quien lo actúa (COSA_FUERA_DE_LA_MANO en la 114 y la 144), y la otra
  mano no lo tocaba. El golpe bajo de producción cuelga el palo de la muñeca del muñeco, a donde el brazo de la actriz no llega.
  En el laboratorio el disparo es otro (`tiro_lab3d`, sin Blender; `hockey_lab3d.disparar` lo posa): espera con la hoja en el
  hielo, la lleva atrás, le pega y sigue hacia la portería, con las dos manos en el palo del primer cuadro al último, y al final
  voltea a la cámara en vez de brincar. El palo mide lo que le llega a la barbilla a cada quien y la hoja se arma al ángulo con
  que pega plana. Quien dispara lleva patines y mangas: iba en tenis y de tirantes sobre el hielo. El disco se leía
  como una bola: ahora sus caras van planas y descansa acostado (`hockey_lab3d.disco_de_verdad`). La prueba recorre las
  posturas cuadro por cuadro con los tres cuerpos.
- **Quien dispara agachado.** El golpe bajo de producción (`batear`: quien dispara en hockey) baja la cadera 0.05 de su alto con
  las piernas a 10 y 20 grados, abiertas 12, y no dobla el tobillo: el tobillo del muñeco queda a 0.012 de su alto del piso y no a
  0.03, y la punta de sus pies, 6.5 cm bajo el hielo. Con quien lo actúa no se veía, porque su zapato se planta aparte; lo encontró
  `PIE_BAJO_EL_PISO` al correr toda la cola (4 escenas: 114 escenas 1 y 2, 144 escenas 2 y 3). `escena_lab3d._con_los_pies_a_ras`
  envuelve esa jugada solo en el laboratorio: mientras posa, las piernas se resuelven contra el piso con su misma apertura y su
  misma cadera (`piernas_lab3d.plantada`). Medido después: el tobillo a 0.03 y la planta 5.9 mm sobre el hielo; los dos guiones de
  hockey de la cola, 10 escenas y 0 errores en el control.
- **La media.** La de quien actúa iba toda a 1 cm de la piel desde 3.5 cm del piso: por fuera del zapato, que quedaba tapado (el
  tenis rojo de la tenista se veía como una bota blanca). `talla_lab3d.media` dice dónde va su cara de afuera: a la vista adelgaza
  hacia la boca del zapato (de 10 a 2 mm en 3 cm); bajo el cuero va 1.5 mm por debajo de él, hasta abajo, y donde el cuero se mete
  en la piel (la lengüeta del actor alto entra de 6.6 a 8.9 mm en su espinilla) va dentro del grueso del cuero. Lo que el zapato
  tapa se mueve con el zapato y no con la piel (`talla_lab3d.prende` y `pesos_de_media`: cada punto toma los huesos del cuero que
  lo tapa, poco a poco desde la boca), porque la piel de quien actúa se dobla con la espinilla y su zapato con el pie: con el pie
  de puntas la lengüeta se separa de la espinilla, y bajo ella asomaban la orilla de la media y una mancha de piel. La piel de
  junto al zapato no se dibuja (`ropa_lab3d._piel_bajo_la_media`). Dos mallas de un mismo actor se comparan en las medidas de su
  esqueleto (`_en_su_esqueleto`): el lugar en el mundo de la que va oculta en pantalla se queda viejo. Lo que se ve de la media
  sigue con la piel, como la dobla quien actúa, y el zapato sigue al pie: con el tobillo muy doblado el cuello del zapato se mete
  en la pierna y la media le montaba la orilla. Lo midió la regla al correrla en más escenas que las tres poses de abajo: al
  actor alto, hasta 16.6 mm en 18 puntos por atrás del talón en la patada de 088 (escena 1), 8.1 mm en 20 sobre la lengüeta en la
  estirada de tenis de 119 (escena 3) y 6.7 mm en 6 en el tiro de básquet de 120 (escena 1); a la actriz chica, 14.4 mm en 21 en
  la patada de 132 (escena 3). Ahora el cuero empuja la media en cada cuadro (`ropa_lab3d._el_zapato_empuja`: un modificador
  lleva cada punto de la media que tiene cuero debajo, por su normal y solo hacia adentro, a 1.5 mm por debajo de él) y la malla
  de la media es su cara de afuera, la que se ve (`_capa` con `hacia_adentro`: la tela engruesa hacia la piel). No se empuja lo
  que va del todo con el zapato (`talla_lab3d.adentro`, grupo `adentro` de la media). El zapato de Rain trae una calceta cosida
  en la misma malla: a su media la empuja una copia del zapato sin esa calceta (`_solo_el_cuero`), que no se dibuja y se dobla
  igual que el zapato (0.000 mm de diferencia en tres cuadros de la patada). Con eso la regla da 0 en esas cuatro jugadas (en la
  de tenis, una lectura de 0.2 mm). Visto el 30 dic en hojas de antes y después, con cuadros fijos de cerca de 720 px: las cuatro
  jugadas (10 cuadros; la patada del actor alto, aclarando la imagen, porque su media y su botín son oscuros) y las tres poses
  de siempre (quien corre de puntas, la tenista con las rodillas dobladas y Pelé de puntas; 8 cuadros, los dos actores). La
  orilla del zapato queda por delante de la media, y las poses de siempre se ven igual que antes del empujón: la media entra al
  zapato y la lengüeta, las agujetas y el cuello quedan encima.
- **Reglas.** `PIE_BAJO_EL_PISO` (control, con muñecos; también corre en el pull request): ningún pie del muñeco baja del piso que
  se ve más de 2 centésimas de su alto, así que no entra a la cola una jugada que entierre un pie ni un piso falso que se lo
  levantaría a quien lo actúa. Al vestir, con la malla del calzado de quien actúa: `ZAPATO_BAJO_EL_PISO` (la suela baja más de
  6 mm suyos), `ZAPATO_EN_EL_AIRE` (el pie que el muñeco tiene en el piso le queda a más de 8 mm), `TALLA_FUERA_DE_MEDIDA` y
  `MEDIA_SOBRE_EL_ZAPATO` (`ropa_lab3d.media_sobre_el_zapato` y `talla_lab3d.revisar_media`): con las mallas ya dobladas y la
  media ya empujada por el zapato, en 16 de los cuadros que se visten, ningún punto de la cara de afuera de la media que se ve
  (sin cuero por fuera) tiene cuero debajo a más de 2 mm, que es su propio grueso al entrar al zapato. La calceta que el zapato
  de Rain trae cosida va teñida como la media: es media, no cuero. No lee los puntos que van del todo con el zapato (grupo
  `adentro`: se mueven pegados al cuero que los tapa; si al vestir no se halló el zapato, ninguno va marcado y se leen todos) ni
  los cuadros en que quien actúa no se dibuja, que se miran uno por uno (en el tiro libre hay tomas en que no sale). Probada el
  30 dic contra la media vieja y la corregida en tres poses (quien corre de puntas, 123; la tenista agachada, 119; Pelé de
  puntas, 152): con la vieja marca de 38 a 59 puntos, hasta 8.4 mm; con la corregida, 0. Y contra el empujón, en las cuatro
  jugadas de arriba: sin él marca de 12.2 a 14.4 mm en la patada de los dos actores y en la estirada de tenis; con él, 0.
- **Lo que queda, medido.** De puntas, la punta del zapato del actor alto baja hasta 3.9 mm del piso (la regla admite 6). El pie
  apoyado con más de 45 grados de ladeo ya no se asienta del todo (en la cola no hay ninguno de más de 39.2). Con el pie de
  puntas, la lengüeta de jalar del talón del zapato del actor alto se mete 8 mm bajo el cuello del zapato: va tapada y es del
  actor (esa pieza se dobla solo con el pie y el cuello, en parte con la espinilla). Con pantalón largo, al actor alto las puntas
  de la lengüeta y de las agujetas le asoman por la tela del tobillo: falta corregirlo.

**La sombra de contacto** (30 dic; lista de SM del 28 dic, filas 157, 158 y 149: «las sombras de contacto de los zapatos son
insuficientes», «las de los objetos pequeños pierden definición» y «falta profundidad en las sombras de contacto entre los dedos y
el balón»). Las luces del laboratorio son anchas: su sombra es suave y no llega hasta la suela, así que el zapato, el pedestal, las
patas de la mesa y la pelota se veían recortados sobre el piso aunque lo tocaran. Ahora lo que sostiene algo y lo que se carga se
oscurecen junto a lo que los toca (`suelo_lab3d.contacto`): su material mide en cada punto cuánto cielo le tapa lo que tiene cerca
(el nodo de oclusión de Cycles, 4 rayos por muestra) y con eso baja su color; la cuenta es `suelo_lab3d.tono_de_contacto`, sin
Blender, y la leen las pruebas.

- **A quién se le pone** (`escena_lab3d._reciben_contacto`). Al piso y a lo que hace de piso (`suelo_lab3d.sostiene`: lo que
  `talla_lab3d.es_piso` cuenta como piso y es tendido; un telón con el público pintado no) y a lo que sostiene cosas sin ser piso
  (`APOYOS`: el pedestal, la mesa y la madera del taller): lo que tape hasta 0.4 unidades, 17 cm de la persona, les quita hasta 9
  décimas de su color, y solo en las caras que ven hacia arriba (sin esa condición, el pedestal blanco salía gris y con grano de la
  mitad para abajo). Y a las pelotas (`PELOTAS`), en todas sus caras y con alcance corto, 0.08 unidades (3 cm): los dedos, la palma
  y la camiseta les dejan su raya oscura, y la pelota se oscurece donde se apoya.
- **Lo pintado sobre el piso no le hace sombra** (`suelo_lab3d.oscurece_de_mas`). Una raya de cal, la raya del putt, el aro del
  hoyo, las rayas de los carriles y un charco son piezas delgadas puestas a ras del piso; para la oclusión tapan como cualquier
  objeto y dejaban el piso de abajo y de junto oscurecido. Esas piezas dejan de dar sombra (a la vista no la daban: van a ras) y,
  si son macizas, reciben la sombra de contacto como piso: un zapato sobre la raya la oscurece igual que al pasto. Lo translúcido a
  ras del piso (las ondas y las coronas de la lluvia) también deja de darla.
- **Solo para lo que ve la cámara** (`suelo_lab3d._solo_a_la_camara`). El material queda con dos sombreados mezclados por
  «Is Camera Ray»: el que ve la cámara, con la sombra, y el de los rebotes, liso y con todo lo demás igual. Cycles se salta la rama que
  pesa cero junto con lo que solo ella usa (`SVMCompiler::generate_multi_closure`, leído en el código de Blender 4.2 y 5.2), así
  que la oclusión no se mide en cada rebote de la luz que cae en el piso, donde no se ve. La primera versión la medía en todos los
  rayos, con 8 por muestra: a 60 % del tamaño de los videos alargaba el cuadro de 9 a 12 % y la di por buena; al tamaño de verdad
  (1080 × 1920) eran de 25 a 49 % (dos escenas, con la máquina ocupada). Como queda, medido cuadro por cuadro a ese tamaño y con la
  máquina libre: 2 % más en futbol de noche y cerca de 12 % en la pregunta de tenis, donde la cancha y el pedestal llenan casi
  media imagen (cinco lecturas alternadas, 24.3 contra 21.6 segundos; entre una lectura y otra hay hasta 3 segundos de ruido).
- **Cuándo se pone**: al final de `escena_lab3d.camaras`, que es lo último que corre igual al revisar que al renderizar: la
  lluvia, la niebla, el marcador, la red, la bandera del hoyo, la costura de los balones y el fieltro llegan después de las luces.
- **Reglas** (control, `revisar_escena`; corren en el pull request): `SIN_SOMBRA_DE_CONTACTO` (un material de piso, de apoyo o de
  pelota que no la lleva, o que no la lleva solo para la cámara: `suelo_lab3d.lleva_contacto`) y `PIEZA_QUE_OSCURECE_EL_PISO` (una
  pieza pintada o translúcida a ras del piso que todavía da sombra).
- **Medido y visto el 30 dic.** Con la primera versión (8 rayos, en todos los rayos): control de toda la cola con el Blender
  del pull request (4.2), 345 escenas y 0 errores; con el 5.2 y las medidas de los actores, armadas sin renderizar, 21 escenas de
  10 deportes y de los guiones generales, 0 avisos de las dos reglas; y vistos, con y sin la sombra y con quien actúa, cuadros
  fijos de 11 escenas a 648 × 1152: futbol de noche con el balón en la mano (152), tiro de esquina (132), la pregunta de tenis con
  su pedestal, el taller y el riego (119), el green (100), quienes limpian el hielo (114), el tiro de básquetbol (120), el lodo
  con lluvia (143), la pista (123) y la alberca (097). Zapatos, patas de la mesa, pedestal, pelotas, nieve, manguera y dedos
  sobre el balón llevan su sombra pegada; las rayas, el hoyo y los charcos no oscurecen el piso; en la alberca solo cambia la raya
  donde el piso topa con el muro. En el golfista, la orilla del zapato le quita al pasto de la cuarta a la tercera parte de su luz
  y a poco más de medio ancho de zapato ya solo 2 %.
  Con la versión final (4 rayos, solo para la cámara): armadas sin renderizar con el 5.2 y las medidas de los actores, cinco
  escenas (la pregunta y el taller de 119, 152, 097 y 143), 0 errores y sus 15 materiales con la sombra solo para la cámara;
  vistas otra vez seis de las once a 648 × 1152 (el green, el hielo, el tiro de esquina, el taller, el básquetbol y el lodo) y
  tres al tamaño de los videos, 1080 × 1920 (la pregunta de tenis, el futbol de noche y el green). Se ve lo mismo que con la
  primera; medido, oscurece menos: de 11 a 17 % menos en el taller y en la duela y 31 % menos en el hielo, donde el piso blanco
  oscurecido también le quitaba luz de rebote a lo de junto. Ningún cuadro se aclara: lo más, 14 pixeles de los 2 millones del
  cuadro quedan más claros por más de 6 de 255. El grano, al tamaño de los videos y medido en el green: lo que cada pixel de la
  sombra se aparta de sus vecinos es 6.80 con 4 rayos, 6.79 con 8 y 6.77 con 16 (6.17 sin la sombra: lo que sube es su orilla, no
  ruido); a 648 × 1152 y ampliada al doble se le ve un punteado que al tamaño de los videos no está. No titila: en tres cuadros
  seguidos al tamaño de los videos y con sus 8 muestras, lo que cambia cada pixel de la sombra respecto de sus dos cuadros vecinos
  es lo mismo con ella que sin ella (tenis: 1.02 de 255 con 8 rayos, 1.03 con 4 y 1.02 sin ella; futbol: 0.68, 0.69 y 0.70). Con
  4 rayos en vez de 8 oscurece 8 % menos. La versión solo para la cámara salió idéntica, pixel por pixel, al prototipo con que la
  medí. No se vio un video completo.
- **Lo que queda.** Al medirse solo para la cámara, el piso oscurecido ya no le quita luz de rebote a lo que tiene junto: la orilla
  de abajo del pedestal blanco queda un poco más clara que en la primera versión (se nota en la imagen de diferencias, no a simple
  vista), y en un reflejo el piso sale sin su sombra de contacto. Junto a donde caen las gotas del riego queda una mancha muy
  tenue. La ropa no la lleva: probada en la camiseta (el balón presentado de 111 y el balón en la cadera de 143), la dejaba
  moteada y con grano, y la sombra que el balón le hace con las luces ya se ve sin ella.

**Los codos, los antebrazos y los hombros de quien actúa** (30 dic; lista de SM del 28 dic, filas 3, 5, 6 y 153: «los antebrazos
presentan cambios de grosor poco naturales al flexionarse», «los codos tienen una deformación angular poco orgánica», «los hombros de
los futbolistas presentan una forma demasiado redondeada y elevada» y «los codos presentan una forma demasiado redondeada al
flexionarse»). Dos causas, las dos medidas (`sports/brazos_lab3d.py` tiene las cuentas, sin Blender):

- **El codo llegaba torcido.** Producción (`actor3d.Actor.doblar`) le copia a cada hueso de quien actúa el giro de la pieza del
  muñeco. El brazo y el antebrazo del muñeco son cápsulas: que una gire sobre su propio eje no se ve y nadie cuida ese giro, así que
  al actor el antebrazo le llegaba torcido sobre su eje respecto al brazo. El codo es una bisagra: torcido, la piel del codo y del
  antebrazo se retuerce. Censo del 30 dic en 12 escenas de 9 deportes con los dos actores: de 348 lecturas con el codo doblado 30
  grados o más, 306 iban torcidas más de 8 grados, y hasta 179. Ahora, al vestir (`actuacion_lab3d.codos_de_bisagra`, cuadro por
  cuadro), el hombro, el codo y la muñeca se quedan donde estaban y la mano como iba; solo giran sobre sí mismos los huesos del
  brazo y del antebrazo: el eje del codo es la normal del plano que hacen el brazo y el antebrazo (`brazos_lab3d.eje_del_codo`), el
  antebrazo lo sigue sin torsión (`brazos_lab3d.sigue`) y el giro de la mano se queda en la mano, de donde la cadena de huesos del
  antebrazo del actor lo reparte hacia el codo, como gira un antebrazo de verdad. Con el brazo casi derecho (menos de 10 grados) ese
  plano no existe y el eje es el del hombro sin girar (`brazos_lab3d.sin_girar`, abajo); de 10 a 18 grados se pasa de uno a
  otro sin escalón. Al principio el plano mandaba desde 30 grados: con el codo a 18, que es como van los brazos en alto del
  festejo, el eje quedaba a medio camino y la mano del actor alto, girada 117 grados respecto al hueso del antebrazo (de 62 a 67
  ya con el punto de partida de abajo; 139, escena 4), más de lo que da un antebrazo. Con el plano desde 18 queda en 7, lo
  mismo que con el codo bien doblado. Los brazos que el laboratorio pone por su cuenta (`_brazo`: la mano que va a un punto) pasan por la misma
  cuenta (`_poner_brazo`); antes le daban al hueso del antebrazo el 60 % del giro de la mano, que también torcía el codo (error mío
  del 29 dic).
- **Las correcciones del actor alto entraban al revés.** El modelo de Snow trae formas que corrigen la malla según gira un hueso:
  `ShouldersDownExt` (el hombro cuando el brazo baja), `ClaviclesUp`, `ElbowsBend` y `ElbowsBendExt` (el codo al doblarse). Como
  carga en el Blender de los videos de prueba (5.2), sus fórmulas leen el giro con el signo cambiado: valían 0 con los brazos abajo
  y con el codo doblado, y entraban al subir el brazo o al estirar el codo de más. Medido en su esqueleto solo: con los brazos abajo
  la del hombro valía 0 (ya corregida, 0.78) y con el codo a 90 grados `ElbowsBend` valía 0 (ya corregida, 1.0). Por eso los
  futbolistas, que los actúa Snow, salían con los hombros como dos bolas alzadas y el codo doblado como un tubo. Las de Rain están
  bien. Al vestir, `actuacion_lab3d.despertar` lee cada corrección, saca del reposo del hueso hacia qué lado es «el brazo baja»,
  «la clavícula sube» o «el codo se dobla» (`brazos_lab3d.sentido`, `al_doblar`), evalúa la fórmula de los dos lados
  (`brazos_lab3d.al_reves`) y, solo si entra nada más del lado contrario, le voltea el signo (`brazos_lab3d.voltear`). A Snow le
  voltea 10 (el hombro y el codo en el cuerpo; el hombro y la clavícula en la playera) y a Rain ninguna; una segunda pasada no
  voltea nada. El archivo del actor no se toca: el cambio es en memoria, al vestir.
- **El hombro «sin girar» era el de los brazos en cruz** (error mío del 30 dic, visto el mismo día en el censo). El punto desde
  el que se cuenta lo que gira el hombro, que también es el eje del codo de un brazo casi derecho, era el de reposo (los brazos en
  cruz, el codo doblando al frente) llevado al brazo por el giro más corto (`brazos_lab3d.desde_la_cruz`). Con el brazo en alto no
  sirve: un hombro gira hacia afuera al subir el brazo. En el festejo del voleibol de playa (113, escena 1) la regla del hombro
  marcó 148, 149 y 159 grados en una pose natural, y al actor alto el brazo en alto, casi derecho, le giraba 96 grados sobre sí
  mismo en 6 cuadros y doblaba el codo de lado y hacia atrás. Medido con los muñecos en 62 escenas de once deportes (11 739
  lecturas con el codo doblado 30 grados o más, 1 292 de ellas con el brazo arriba): abajo de la horizontal los codos doblan
  repartidos alrededor de ese punto (de −105 a 95 grados); arriba, más hacia afuera: de 55 a 66 grados de mediana a cualquier
  altura y hasta 160 con el brazo al frente y arriba. 106 lecturas de poses naturales (el tiro de básquetbol, el disparo de hockey,
  el festejo) pasaban de los 120 de la regla. Ahora `brazos_lab3d.sin_girar` gira ese eje hacia afuera lo que dice
  `brazos_lab3d.al_subir`: nada con el brazo en la horizontal o más abajo (los brazos que cuelgan y el reposo quedan como estaban)
  y `SUBE_GIRANDO` (80 grados) cuando el brazo ya apunta hacia arriba `YA_ARRIBA` (0.4) o más, medido contra el arriba del pecho.
  Con eso las 11 739 lecturas quedan a 105 grados o menos de su punto de partida y ninguna pasa de 120. Probé otras curvas (70, 90
  y 100 grados; hasta 0.6, 0.8 y 1.0; en recta): ninguna baja ese extremo, que es de un brazo abajo de la horizontal, y entre
  ellas cambian pocos grados.
- **Reglas, al vestir** (salen al renderizar, como las demás del vestir; el control del pull request no viste a nadie):
  `CODO_TORCIDO` (el antebrazo gira más de 8 grados sobre su eje respecto al brazo), `HOMBRO_TORCIDO` (con el codo doblado 30
  grados o más, el brazo tendría que girar en el hombro más de 120 desde el hombro sin girar, que ya cuenta lo que gira al subir:
  el codo apunta hacia donde un hombro no da), `HOMBRO_A_GIROS` (el brazo, doblado o derecho, gira sobre sí mismo más de 45 grados
  de un cuadro al siguiente; se mide entre los dos cuadros, `brazos_lab3d.giro_entre`: contado desde los brazos en cruz, un brazo que
  solo cambiaba de rumbo aprisa parecía girar) y `CORRECCION_DORMIDA` (con el codo doblado
  80 grados o más su corrección vale menos de 0.5, o con el brazo colgando a lo largo del cuerpo, a 15 grados o menos
  del abajo de su pecho, la del hombro vale menos de 0.5: algo volvió a apagarlas. Al principio medía «colgando» contra el piso y a
  quien nada, que va acostada, le avisaba en falso con el brazo que apunta al fondo de la alberca: 110, escena 1). El renglón de los codos imprime además lo más que el brazo gira sobre sí mismo de un cuadro al siguiente, vaya
  doblado o derecho (`brazos_lab3d.mayor_giro`).
- **El brazo que se estira conserva el giro de su hombro** (30 dic). Doblado, el plano del codo dice cuánto va girado el hombro; al
  estirarse, ese plano se pierde y el brazo volvía de golpe al hombro sin girar: de 66 a 79 grados en un cuadro en el tiro de
  básquetbol (120, escena 1). Ahora `actuacion_lab3d.recordar_codos` lee de toda la escena cuánto va girado el hombro cada vez que el
  codo se ve doblado (`brazos_lab3d.desvio`, con los rumbos de `manos_lab3d.rumbos_de_quien_actua`) y entre una lectura y otra pasa
  poco a poco (`brazos_lab3d.recuerdo`): ese tiro queda en 8 grados. Lo que falta: el recuerdo sale de la pose del muñeco, así que
  solo es exacto en los brazos que van con sus rumbos; en los que van a un punto puede diferir.
- **Quien nada bracea desde su propio hombro** (30 dic). Producción manda la muñeca de quien actúa a donde va la del muñeco. A la
  nadadora, de brazo más corto y hombros más angostos, le quedaba fuera de su alcance casi toda la brazada: nadaba con el codo trabado
  (5 grados donde el del muñeco dobla de 53 a 97), el brazo como un palo, y el codo se le doblaba 50 grados en un cuadro cuando por
  fin la alcanzaba. Los cuatro estilos posan ya con los brazos sueltos (`alberca_lab3d._nadar`, `alberca_lab3d._otro_estilo`): en el
  crol de 110 (escena 1) el codo dobla hasta 98 grados. En pecho, con las dos manos juntas al frente, la mano se paraba en seco al
  llegar a lo que mide su brazo (12 y 21 mm); ahora van con sus rumbos y cada una de su lado del centro (`manos_lab3d.sin_cruzar`).
  En mariposa el codo mira más hacia la espalda: al sacar la mano, el brazo giraba 49 grados en un cuadro y en papel quedan 19.
- **El grosor** (fila 3), medido en el cierre de 111 antes y después: el antebrazo cambia de −3 a +5 % en los dos casos; cerca del
  hombro el brazo queda de 15 a 20 % más delgado, porque ya entra la forma que el modelo trae para el brazo abajo.

Lo que `escena_lab3d.py` cambia de producción al cargarse, sin editar sus archivos (solo con el laboratorio encendido): la búsqueda
con que el muñeco abre el brazo (`Personaje._abre_sin_choque`) y `Personaje.pose`, que además anota lo que hizo cada cuadro; `paso`
(la zancada); `parado`, `correr`, `paso`, `festejar`, `patear` y `dominadas` (los brazos sueltos); `_piernas_plantadas` y `_entre`;
`parado` y `festejar` (arrancan desde donde quedó el muñeco); `batear` (la espera en guardia y los pies a ras del piso); `tirar_canasta`, `lanzar_y_atrapar`
y `swing_bate` (reemplazadas); `bate`, `bate_beisbol`, `palo_golf` y `raqueta` (marcan lo que cuelgan); en hockey, `batear` y `bate` (reemplazadas: el
disparo con las dos manos y su palo); en golf, `palo_golf` y `swing_golf` (reemplazadas: `golf_lab3d`) y el disco de `balon` y `tiro` de `escena3d`; `_pegar_a_mano` y
`_entre_manos` de `escena3d` (anotan lo que cada mano lleva), y `doblar`, `_reposo_muneco` y `_contactos` de `actor3d.Actor` (los
pies de quien actúa, arriba). Y al terminar de armar cada escena, la sombra de contacto les agrega nodos a los materiales que
producción hizo para el piso, los apoyos y las pelotas (`cancha` y los demás: el sombreado liso queda como estaba para los
rebotes), y a las piezas pintadas a ras del piso les quita el dar sombra. Y al vestir a quien actúa cambia dos cosas suyas, en
memoria y sin tocar su archivo: les voltea el signo a las fórmulas de las correcciones del hombro, la clavícula y el codo que entran
al revés (`actuacion_lab3d.despertar`: las 10 del actor alto) y, en cada cuadro, gira sobre sí mismos los huesos del brazo y del
antebrazo para que el codo solo se doble (`codos_de_bisagra`). Los errores que esas jugadas tienen en producción siguen en
`personaje3d.py`, que es con lo que se hacen los largos de Sports que ya se publican en 3D: agachado, el muñeco flota de 4 a 5 cm;
el festejo cae 4.3 cm en un cuadro; el tiro de básquetbol, el paso de quien corre, quien avienta la pelota y el empalme entre dos
jugadas dan los brincos de arriba, y el swing del bateador arranca a toda velocidad, corre las manos de 2.5 en 2.5 cm, se frena en
seco, baja el bate dando media vuelta en un cuadro y deja corta la pierna de adelante; y el golpe bajo (`batear`: quien dispara en
hockey) deja las puntas de los pies 6.5 cm bajo el piso. No se tocaron: un cambio en la jugada de un
video que ya se publica lo decide SM. El doblaje con actores de producción (`actor3d.py`) conserva los tres errores de los pies de
arriba, el codo torcido (copia del muñeco el giro del brazo y del antebrazo sobre su eje) y, con el actor alto, las correcciones
del hombro, la clavícula y el codo al revés. Hoy no salen en ningún video publicado, porque producción no dobla jugadas con actores (`ENTY_ACTOR_JUGADAS` va vacío en
`sports-diario.yml`): saldrían el día que se encienda un deporte, y salen en los videos de prueba con actores y sin laboratorio.
Tampoco se tocó.

Cada escena empieza con su carpeta de texturas vacía (`escena3d.main`, 29 dic). La carpeta lleva el número del proceso
(`/tmp/enty3d_tex_<número>`) y nadie la borraba al terminar; en una máquina que hace miles de escenas seguidas los números se
repiten, y la escena nueva heredaba las texturas que se reutilizan si su archivo ya existe (el telón ampliado, el atardecer, los
mosaicos): salía con el telón de otro estadio y, como la cámara lee esa imagen para no cortar una raya detrás de la cabeza, elegía
otra toma. Se vio en 3 de unas 29 pasadas de la misma escena en la máquina de trabajo (3,637 carpetas viejas); en las máquinas de
GitHub cada trabajo empieza limpio y no pasaba. Es el único cambio de esta tanda en un módulo que también usa producción.

El control mide con las medidas de quien actúa. `ENTY_ACTOR_JUGADAS` dice quién: sin ella (así corre el control del pull request,
con Blender 4.2) las personas son muñecos; con `ENTY_ACTOR_JUGADAS=todos` y Blender 5.2 o más nuevo son Rain y Snow, como en los
videos de prueba, y la cámara puede elegir otra toma (la Bota de Oro y los partidos a la misma hora: desde arriba con muñecos, a
ras del piso con actores). `ENTY_BLENDER_PYTHON` solo cambia de Blender, no de medidas: el 29 dic se vio que las pasadas «con el
5.2» seguían midiendo muñecos. El control tiene que dar 0 de las dos formas.

La tarea diaria «Laboratorio 3D de Enty Sports» (5:43 PM) hace la hoja de muestra con los actores (una por guion, 4 cuadros por
escena para ver cómo se mueve), la critica con la skill `design-critique` (pedido de SM del 21 dic: «hasta llegar a un nivel
profesional»), corrige lo que salga y avanza la etapa del calendario en la que esté.

### Cómo salen los Shorts de Sports en 3D (desde el 2 de enero)

- **Producción:** `sports-diario.yml` graba las voces, reparte el 3D de los 4 Shorts de la tanda en 40 pedazos de trabajo (17 máquinas a la
  vez) y los arma. Los 10 videos de prueba del 30 y 31 dic ocuparon de 7 a 19 horas de máquina cada uno: una tanda tarda unas 3 horas y media. La primera
  arranca a la 1:10 AM y la segunda espera a que acabe; el largo, que sale al día siguiente, se produce a las 10:50 AM.
- **Respaldo:** un Short va entero en 3D o entero en 2D ilustrado, nunca mezclado. Va en 2D si falta un pedazo (`graficos.completo_en_3d`), si no
  bajaron los personajes o si trae algo que el 3D no sabe mostrar (`lab3d.le_falta`). El historial guarda `estilo` (`3d` o `2d`) para compararlos.
- **Regresar al 2D:** en `sports-diario.yml`, `SPORTS_ESTILO: "ilustrado"` y quitar `ENTY_3D_LAB`.
- **Guiones nuevos:** el medidor (`python -m sports.lab3d --cola`) tiene que volver a 100 % el mismo día en que se escriben, o ese Short sale en 2D.
- **Lo que el 2D aprendió el 1 de enero y al 3D le falta** (pull request 105). Ya están en 3D los gorros de natación, las señas del voleibol, la
  bolsa de brea, las uñas del cátcher y el balón tricolor (`sports/utiles_lab3d.py`). Faltan, en el orden en que salen: la línea azul del maratón
  (`linea`, guion 127) y el árbitro que señala (`arbitro`, 132), los dos el 4 de enero; luego `bate` y `bates_madera_aluminio` (136), `zapato_tacos`
  (143), `lata_pelotas` (150), `mascara_catcher` (157), `guantes_portero` (161), `tarjeta_amarilla` (171) y `palo_hockey` (180). El que llegue sin su modelo sale en 2D.
- **Laboratorio de arranque:** las dos mitades salen en 3D, así que se siguen comparando entre sí. El «?» gigante solo sale si la voz pregunta, igual
  que en el 2D (`plan_3d`, campo `signo`).
- **Miniatura:** es un cuadro de la primera escena del propio video (`portada.arte_del_video`), que queda junto al video en el release; si no está, va la 2D.
- **No hubo ensayo de un día completo** antes de encenderlo: estaba en el plan del 10 al 14 de enero y SM adelantó el cambio. La madrugada del 2 de
  enero es la primera vez que corre completo; hay que medir cuánto tarda cada tanda y cuántos Shorts cayeron al 2D.
- **Personas y lugares reales (SM, 26 dic):** el 3D usa las mismas fichas que el 2D (`reparto.json` y `sedes.json`). Falta: el casco de
  americano y el rival en una jugada que no sea `juntos`, la `cuauhtemina` ni las del hockey. La estatura de la ficha no se aplica.
- **Los largos** siguen en su 3D de siempre; pasarles este 3D espera la decisión de SM.

| Error | Visto en | Corrección |
|---|---|---|
| Objetos planos (cronómetro, medalla, silbato) de canto: no se reconocían al girar | hoja del laboratorio, 21 dic | `PLANOS`: se mecen ±20° de frente en vez de dar la vuelta |
| Al unir piezas, el giro de la primera se perdía (el silbato salía acostado y flotando) | hoja del laboratorio, 21 dic | `_unir` aplica rotación y escala antes de girar el objeto |
| Balones blancos sin textura en el laboratorio | hoja del laboratorio, 21 dic | escena3d corre como `__main__`: el laboratorio recibe ese módulo y usa sus texturas y medidas |
| La cifra salía sola («29», «6») y no se sabía de qué | hoja del 21 dic (tarde), guion 059 | la palabra (MINUTOS / MINUTES) va debajo del número y lo sigue cuadro por cuadro: Blender guarda dónde va (`etiqueta.json`) y el montaje la escribe en cada idioma (`lab3d.poner_etiqueta`) |
| Personajes chicos: ocupaban un tercio del cuadro y los grupos se veían del tamaño de un dedo | misma hoja, 056 escenas 2 y 5, 059 escenas 1 a 3 | `PLANO_MEDIO`: la cámara se acerca hasta donde quepan los puntos de la escena; la cifra va arriba de la persona y no a un lado; en grupo el protagonista va adelante y los demás un paso atrás |
| La playera no era la del dibujo (el guion pide azul y salía verde) | 056 | `lab3d.PLAYERAS`; nadie más lleva el color del protagonista; también `numero` (pecho y espalda) y `superficie` de tenis |
| Tribuna de puntos de colores, como papel tapiz, y cielo rosa que cambiaba de una escena a otra | 056 y 059 | `fondo_lab`: público con cabeza y brazos, apagado y desenfocado, reflectores y barda; lomas con árboles en golf y ciclismo; el mismo fondo en todo el video, también en las carreras |
| La hoja de muestra salía sin las líneas de la cancha | 056 y 059 | `--muestra` pasa la misma imagen de cancha que usa el video |
| Mano abierta de maniquí al señalar y boca sin sonrisa | 056 y 059 | `Actor.dedos` (señala con el índice, puño, relajada, agarra) y las caras `amable` y `risa` |
| Medalla con dos tiras cortadas en el aire; balón de americano liso, parecía un huevo | 056 escena 4, 040 | listón completo y estrella en relieve; cintas y agujetas, acostado |
| Nadadores con pantalón, tenis y cola de caballo parada | 028 | `Actor.de_nadador`: descalzos y traje de un solo color |
| Una escena «en la alberca» de un Short de deporte general salía en el estadio de fútbol | `021` escena 4 | `lab3d.deporte_de`: el lugar del dibujo decide la cancha |
| Taller, fábrica y golpe de croquet salían como jugada genérica: alguien con un balón liso en la cancha, un festejo, «ENTY SPORTS» | hoja del 22 dic, 073 y 069 | `sports/sets_lab3d.py`: cuartos con pared, piso y luz propia; `_fabrica` (dos personas cosiendo en su mesa), `_croquet` (putter entre las piernas, la pelota cae en el hoyo) |
| Dientes por fuera de los labios al sonreír | 073 escena 3, de cerca | la comisura se metía en la cara: `Actor.cara` la saca al ensancharla; `amable` va con la boca cerrada |
| Un pie torcido, con la suela a la vista, en todas las escenas de pie | 073 y 069 | el archivo del actor trae el pie izquierdo a medio paso: `_reposo_muneco` lo endereza |
| Al pensar, la mano tapaba la boca y el otro brazo quedaba en el aire | 073 escena 0, 069 escena 0 | `escena_lab3d.pensar`, medida en el actor: puño bajo la barbilla y mano bajo el codo |
| Cuña de luz con orilla dura sobre el fondo, y caras y ropa planas | todas | `iluminar()`: ninguna luz toca el telón, que solo brilla por sí mismo, y la luz de frente baja un tercio |
| Caras verdosas en el golf: el pasto les rebotaba su color | 069, segunda vuelta | `iluminar()`: el piso se ve igual, pero su rebote es casi gris |
| El cierre en carretera o en el diamante salía con el festejo viejo y «ENTY SPORTS», y el medidor lo contaba como listo | 081 escena 4 | `lab3d.visual_de_jugada`: sin acción, la escena es la jugada del lugar, también en cierres y preguntas |
| Balón de americano de punta (parecía un barril) y pelota de golf lisa (parecía un huevo) | 073 escenas 0 y 4, 069 escena 3 | se mece acostado y apoyado (`PLANOS`, `sobre`); `hoyuelos` hunde la malla de la pelota |
| Cola de caballo parada como antena al agachar la cabeza | 069 y 073 en la segunda vuelta | `Actor.colgar_cola`: cae con su peso; en las carreras sigue estirada |
| El control marcaba `BRAZO_ATRAVIESA_CUERPO` en un solo cuadro sin que nada se tocara | 069 escenas 0 y 2 | el rayo rozaba una arista (1 de 133 puntos, a 0.2 del cuerpo): `calidad3d._Malla.dentro` confirma con otro rayo |
| Un Short de goggles sin goggles: podio, festejo y «ENTY SPORTS» mientras la voz decía que un nadador los usó | hoja del 23 dic, 047 escenas 1, 3 y 4 | `ropa_lab3d.goggles` (sueltos) y `ponerse_goggles` (puestos, con la correa por encima de la gorra) |
| Todos de pantalón largo: nadaban, corrían y jugaban fútbol en leggings | 047 y 093 | `ropa_lab3d.de_corto`: el pantalón se corta y se ve la pierna; `SHORTS` dice el largo por deporte. Golf, béisbol, hockey, americano, taller y fábrica siguen de pantalón |
| Nadadores sin gorra | 047 | `ropa_lab3d.gorra`: roja la protagonista, blanca los demás |
| El guion pide pelo corto y salía cola de caballo | 093 | `pelo: corto` (`ropa_lab3d.pelo_corto`) |
| Corredores chicos y pegados a la orilla, con medio cuadro de tribuna, y la cifra chueca | 093 escenas 2 y 3 | `_seguir_carrera`: toma cerrada que sigue a la protagonista; el número voltea hacia la cámara (`GIRO_CARRERA`) |
| Las manos tapaban el cronómetro que se estaba enseñando | 093 escena 4 | `ANCHO`: las manos van en las orillas del objeto, que ahora es más grande |
| El año de una barra no se leía: el bisel cerraba los huecos de los números | primera vuelta de la comparación, 070 y 074 | `_letrero`: texto plano para lo chico |
| SM: «la portería es más chica que el personaje» | video de prueba del 24 dic, 056 | `futbol_lab3d.porteria`: 7.32 × 2.44 m a la escala del personaje, con fondo, techo y red a los lados; sin red cuando el guion dice `sin_red`. Regla `PORTERIA_CHICA` |
| SM: «el balón en unas partes es blanco por completo, sin los hexágonos» | 056 escena 0 | solo se pintaban 5 pentágonos en una franja: `texturas_balon` pinta los 12 pentágonos y 20 hexágonos con sus costuras en relieve |
| SM: «las manos no tienen físicas con el balón y lo traspasa» | 056 escena 0 | `actuacion_lab3d.sostener`: la palma va tangente al balón y cada dedo se cierra hasta tocarlo, medido con la malla. Regla `MANO_TRASPASA` |
| SM: «tres personajes iguales en la misma escena, eso no es coherente» | 056 escena 4 | `reparto_lab3d`: cuatro personas (dos actores, Rain y Snow, y cuatro caras, peinados y tonos de piel); en equipo, la misma playera. Regla `PERSONAJES_IGUALES` |
| La voz contaba un gol de tiro de esquina y se veía un tiro cualquiera, sin portero y sin que la red se moviera | 056 escenas 0 y 2 | `futbol_lab3d.tiro`: varias tomas con corte limpio (balón en las manos, cobro en la esquina, portero que no llega, red que se estira, festejo); los sonidos salen de `lab3d.momentos` |
| Balón del tamaño del pecho | 056 | radio de 0.3 (el reglamentario a escala es 0.26). Regla `BALON_GRANDE` |
| Playera de tirantes y tenis para jugar fútbol | 056 | `ropa_lab3d.uniforme_futbol`: mangas, short, medias, botines y guantes del portero |
| La marca Enty Sports encima de un reflector: no se leía | 056 escenas 1 y 3 | `despejar_marca` corre el telón en cada toma. Regla `MARCA_ENCIMADA` |
| La estrella de la medalla se perdía, dorado sobre dorado | 056 escena 3 | centro de esmalte azul y estrella más grande |
| Los puños de los de atrás tapaban la cara de adelante | 056 escena 4 | cada quien festeja distinto y con su espacio. Regla `BRAZO_TAPA_CARA` |
| Manos abiertas de maniquí y ojos que nunca parpadean | todas | `gestos`, `caras` y `parpadear` |
| Dos segundos o más de una persona sin moverse (la escena del año, y quien piensa la pregunta) | 056 escena 1; 051, 052, 053 y 054 escena 0 | `senalar` lleva el balón bajo el brazo y cambia de gesto; `pensar` se acerca y se aleja; igual en `_presenta` (`pelota_lab3d`) y `_croquet`. Regla `ESCENA_QUIETA` |
| En los dos goles el balón pasaba en pantalla justo por el guante del portero: parecía que lo traspasaba, aunque iba por detrás | segundo video de prueba del 24 dic, 056 escenas 0 y 2 | el portero arranca más lejos y el balón entra junto al poste. Regla `BALON_CRUZA_MANO`, que mide en el cuadro y no solo en el mundo |
| El cierre salía sin la marca Enty Sports: se quitaba porque el cierre viejo la traía en letras grandes | mismo video, escena 4 | en el laboratorio la marca se queda todo el video |
| El portero cambiaba al muñeco viejo a media escena, y otras tres escenas salían con muñecos | tercer video de prueba del 24 dic, 056 escenas 0, 1, 2 y 4 | 17 máquinas bajaban a los personajes a la vez, varias descargas fallaban y ese pedazo seguía con el muñeco sin avisar. Ahora se bajan una sola vez (`sports/actores.py`, trabajo `actores` de la prueba). Regla `ACTOR_FALTA`: en el laboratorio, sin su personaje el pedazo falla y el video no se arma |
| Un objeto o un lugar sin modelo sacaba la jugada vieja de fútbol (una patada en una historia de maratón) | 055 escena 3, 101 escena 2, 052 escena 3 | se actúa el resto del dibujo en la cancha del deporte; el medidor lo sigue contando como faltante |
| El Short de la mascota olímpica sin su perro y el de las garrochas sin garrocha: podio, «ENTY SPORTS» o alguien señalando el aire | hoja del 24 dic, 055 escenas 0, 2, 3 y 4; 050 escenas 0, 1 y 3 | `modelos_lab3d.perro_salchicha` (azul claro y con rayas de colores, como dice la voz; mueve la cola) y `garrocha` (bambú con nudos); en la pista, `foso_garrocha` pone postes, varilla y colchón al fondo |
| El voleibol de playa se jugaba en el gimnasio; cinturón y guantes de béisbol sin modelo | cola del 24 dic, 052, 044, 072 y 053 | lugar `playa` (arena, mar, palmeras, red y sombrilla, con luz de día), `cinturon`, `guante_beisbol` y `guante_ambidiestro` |
| El pizarrón del taller dibujaba una pelota aunque se hablara de otra cosa | 050 escena 1, 072 escena 3 | `sets_lab3d._pizarron`: plano propio de la garrocha, el cinturón y los guantes |
| Un Short sobre la moto del keirin sin moto; tres ciclistas de lado en las cinco escenas, uno tapando al otro | hoja del 25 dic, 099 | `ciclismo_lab3d.carrera`: la moto con su guía va adelante y, cuando la voz dice «se aparta», sale de la fila (`lab3d.plan_3d`); toma de tres cuartos y corte a mitad de la escena |
| Manos abiertas encima del manubrio y ciclistas sin casco | 099 | manubrio de ruta, manos cerradas sobre él (`agarres`, gesto `manubrio`) y `ciclismo_lab3d.casco`; si una mano no alcanza, el render avisa `MANO_NO_LLEGA` |
| Pelota de tenis del tamaño de la cabeza, sostenida con dos manos como balón de básquet | 080 escenas 0 y 2 | `tenis_lab3d.botar`: pelota a escala que bota en la raqueta; en la columna, las pelotas de una mano (`PELOTAS`) van chicas y a la altura de la vista |
| Nadie le pega a la pelota y las raquetas no se ven | 080 escenas 1, 3 y 4 | `tenis_lab3d.raquetazo` (de cerca, suelta pelusa en cada golpe); quien señala o festeja en el tenis lleva su raqueta |
| Un reflector detrás del número: brillaba más que el dato | 080 escenas 2 y 3 | el telón va sin reflectores cuando la escena lleva número, título, marcador o signo de pregunta (`LAMPARAS`) |
| `titulo` y `marcador` del dibujo no salían en 3D | cola del 25 dic, 096, 101, 084, 108 y 111 | el título va como la cifra, en letras grandes; el marcador es un tablero con la bandera (o el nombre completo del club) y el resultado al centro (`_tablero`) |
| Un velocista de Barbados salía como una muchacha de cola de caballo, y Argentina «de amarillo», de turquesa | hoja del 26 dic, 123 y 115 | `fichas_lab3d`: la persona y el uniforme del guion, con las mismas fichas del 2D; siguen de principio a fin del Short (`lab3d.elenco`) |
| `juntos` enseñaba a una sola persona y el rival no salía nunca | 115 escenas 1, 2 y 4 | `escena_lab3d._juntos`: los dos de cuerpo entero, se ven y miran a la cámara, con el balón en medio y la cifra o el marcador arriba |
| Señalaba hacia el fondo y el brazo se veía de punta; la voz hablaba del aparato que mide el viento y no salía | 123 escenas 2 y 4 | señala de lado; `lab3d.plan_3d` lee la voz (`aparato`) y `modelos_lab3d.anemometro` lo pone junto a la pista |
| El balón antiguo era una bola café lisa, y en las demás escenas del mismo Short salía uno moderno | 115 | `modelos_lab3d.cuero` (tiras, costura hundida y agujetas) y el mismo balón en todo el Short; también los de 1978, 1982 y 1986 (`futbol_lab3d.texturas_triadas`) |
| Corrían con las manos abiertas | 123 escenas 1 y 3 | puños cerrados en la carrera |
| El puño de quien piensa quedaba en el pecho | 115 y 123 escena 0, con Snow | `escena_lab3d.pensar` mide el cuello de cada actor |
| Todos los estadios eran el mismo, de noche: Roland Garros, El Molinón y el Azteca con la misma tribuna; la pregunta de Roland Garros, en una cancha azul | hoja del 27 dic, 119 y 111 | `sedes_lab3d.telon`: el lugar de la ficha, de día o de noche como es; la pregunta toma la sede y la superficie del Short si solo hay una (`lab3d.elenco`). Lo mide `faltantes` (`sede …`) |
| Escenas de día con luz de noche: piel gris y nadie con sombra en el piso | 111 y 119 | `escena_lab3d._sol`: sol con sombra, cielo azul que rellena y las lámparas del estudio bajan |
| El peloteo se jugaba con las manos vacías y el festejo caía a mitad de la escena | 119 escena 3 | `tenis_lab3d.peloteo`: los dos con raqueta, la pelota sale de unas cuerdas y llega a las otras, y el punto se festeja al final |
| Sandalias en la cancha (tenis, básquet, voleibol, atletismo, béisbol, americano, golf) y en el taller | 119 | `ropa_lab3d.tenis`: calceta y zapato cerrado del color de la playera |
| Las manos no llegaban al balón y al mecerlo se hundían en él (hasta 15% del radio) | 111 escena 4, con Snow | `actuacion_lab3d.sostener`: el balón va más cerca del pecho y gira menos |
| La voz contaba las capas de la cancha y en la mesa había solo una pelota del tamaño de la cabeza | 119 escena 2 | `lab3d.plan_3d` lee la voz (`aparato: capas`) y `sets_lab3d.capas` pone el corte de piedra, grava, caliza y ladrillo; la pelota va chica |
| Quien lanza salía con la jugada de siempre (bateo o patada) | 072, 073, 102, 117 y 128 | `lanzar_lab3d`: carga, paso, salida y remate; el pitcher con guante y la jabalina a escala |
| El título sin palabra debajo tapaba la frente de quien habla | 096 escena 2 | `_marco_presenta`: sube cuando no hay palabra |
| Calceta a manchas sobre el pantalón largo | 078 escena 3, primera vuelta del 27 dic | con Snow de pantalón largo no lleva calceta |
| La voz habla de estilo de pecho o de «los otros tres estilos» y todos nadan de crol | 154 escenas 2 y 3 (`estilo`), 29 dic | `alberca_lab3d._otro_estilo`: pecho con patada de rana, mariposa y espalda; en «tres estilos», uno por carril (`aparato: estilos`) |
| La canasta de duraznos de 1891 salía como un aro moderno con tablero | 092 escena 1, 29 dic | `modelos_lab3d.canasta_duraznos`: cesta de tiras tejidas con duraznos |
| La palabra debajo del número tapaba la frente de quien sostiene el balón («METROS»); el control la medía con el muñeco, más bajo que Snow | 092 escena 3, 29 dic | `_marco_presenta` usa `CIFRA_SOBRE_OBJETO`, a 0.8 de la coronilla de Snow; prueba en `tests/test_lab3d.py` |
| El gimnasio de 1891 con la cancha de hoy pintada, y el oro de «1891» perdido sobre ventanas casi blancas | 092, 29 dic | `sedes_lab3d.duela`: tablas sin rayas; ladrillo más oscuro y ventanas en penumbra |
| Tres escenas del mismo Short con la misma toma de lado: la nadadora chica, la tribuna arriba y un tercio de azulejo vacío | 154 escenas 0, 2 y 4, 29 dic | `alberca_lab3d.TOMAS_DE_FRENTE`: de frente el cuerpo llena el cuadro vertical, y cada escena lleva otra |
| La espuma de la patada eran tres bolas lisas: desde arriba parecían huevos | 154 escena 1, 29 dic | `alberca_lab3d._deshacer`: gotas y grumos de tamaños distintos |
| Quien limpiaba el hielo salía jugando y el parque salía sin su perro | 114 escena 3 y 112 escena 4, 29 dic | `hockey_lab3d.limpiar` (tres personas con pala, la nieve y la franja limpia) y `escena_lab3d._parque` (el perro olfatea, su dueño y el picnic) |
| En el hockey nadie llevaba palo, guantes ni patines: bateaban al aire con las manos vacías, con los pies hundidos en el hielo y el uniforme pegado como pijama | 163 escenas 0, 1 y 4, 30 dic | `hockey_lab3d.patinar` (zancada resuelta para que las cuchillas vayan en el hielo, disco en el palo, rival detrás y corte a la cara), `vestir` (playera holgada, hombreras, manga larga, caña del patín, guantes) y `con_patines` para quien habla o festeja en el hielo |
| La palabra («AÑO», «NÚMERO») pisaba los números de abajo y, si la cifra se movía con quien juega, se quedaba atrás | 162 escenas 0 y 3, 163 escena 1, 30 dic | `AIRE_ARRIBA` y `_sitio_palabra`: la palabra viaja con su número. Regla `PALABRA_PISA_NUMERO` |
| El Short del 13 de cabeza no enseñaba ningún dorsal: la voz hablaba de algo que no se veía | 162, las cinco escenas, 30 dic | `lab3d.dorsal_de_cabeza` lee la voz; `ropa_lab3d.dorsal_de_papel` lo prende en la espalda, una toma desde atrás lo enseña y el 13 grande da media vuelta cuando la voz lo dice (`ciclismo_lab3d._voltear_cifra`) |
| «Todo el pelotón» eran tres ciclistas separados | 162 escena 1 y 148 escena 1 (`peloton`), 30 dic | `ciclismo_lab3d.PELOTON`: cinco personas distintas, pegadas |
| En la bandera el ciclista se cambiaba a tirantes, y pedaleaban en sandalias | 162 escena 2, 30 dic | mangas también de pie, y calceta y zapato cerrado (`DE_TENIS`) |
| La copa de hockey salía como la copa dorada de siempre | 163 escena 3, 30 dic | `trofeos_lab3d.copa_hockey`: de plata, con su barril de anillos grabados |
| El área de 1891 salía con las rayas de hoy, y el penal se tiraba sin punto pintado | 140 escenas 1 a 4 (`area`), 30 dic | `futbol_lab3d.rayas_del_area` (`sin_punto`: la línea de doce yardas de lado a lado; `media_luna`) y `punto_penal` |
| La voz contaba la Cuauhtemiña, la Panenka o la chilena y se veía una patada cualquiera, sin los rivales | 149 escena 2, 118 escena 2 y 129 escena 1, 31 dic | `sports/jugadas_lab3d.py`: el balón va entre los dos pies y salta entre los dos que lo encierran; el portero se avienta antes y el balón entra despacio por el centro; tijera en el aire, cae de espaldas y festeja sentado. `lab3d.reloj_jugada` da el mismo tiempo a la imagen y al sonido (jugada entera y repetición lenta) |
| «Sin pintura se vería el concreto» y quien habla señalaba el aire, sobre hielo blanco | 166 escena 1, 31 dic | `lab3d.hielo` lee la voz (`aparato: concreto`); `hielo_lab3d.sin_pintar`: concreto bajo el hielo, y la pista ya blanca atrás |
| «Le rocían pintura blanca» y se veía a tres personas empujando nieve con pala | 166 escena 2, 31 dic | `hielo_lab3d.pintar`: barra con boquillas, rocío y la franja blanca que va quedando |
| «Un disco negro sobre hielo blanco» y el disco salía contra la tribuna oscura, redondeado como bala de cañón | 166 escena 3, 31 dic | `hielo_lab3d.disco_en_el_hielo`: caras planas y canto grabado, el mismo disco sobre el concreto y sobre el blanco |
| La máquina del hielo no existía en 3D: salía el festejo viejo con «ENTY SPORTS» | 166 escena 4, 31 dic | `accion: maquina` (`hielo_lab3d.alisar`), sin marca, con quien la maneja, el agua que deja y su vapor |
| Pies enterrados en el pasto al quedar sentado o tirado, y la mano de un rival dentro del cuerpo | 129 escena 1, 118 escena 2 y 149 escena 2, en la primera vuelta, 31 dic | los vieron `PIE_BAJO_EL_PISO` y `CUERPOS_SE_ATRAVIESAN`; `jugadas_lab3d._hundidos` apoya los talones |
| Las franjas claras y negras de los balcones del Azteca rayaban la cabeza de quien cobraba el tiro, desde cualquier cámara | 165 escena 1, control del 31 dic (`LINEA_EN_COYUNTURA`) | `sedes_lab3d._estadio`: de día el canto del balcón va a media luz y su hueco no es negro (del 31 dic por la noche, más apagado: 0.66, porque con actores todavía la rayaba) |
| El canto casi blanco del techo de Wimbledon cruzaba la cabeza de quien sostiene la raqueta, desde cualquier cámara | 170 escena 3, control del 31 dic (`LINEA_EN_COYUNTURA`) | `sedes_lab3d._wimbledon`: el canto va verde gris (`CANTO_WIMBLEDON`) y la sombra de abajo llega poco a poco; la cámara mide las líneas en los mismos cuadros que el control (`lab3d.cuadros_de_las_lineas`), no solo en cinco momentos |
| El control avisaba que sobraba cielo arriba de «2004» y ahí va escrito «AÑO» | 171 escena 1, control del 31 dic (`ARRIBA_VACIO`, aviso falso) | `_revisar_encuadre` cuenta también la palabra que va arriba del número |
| El Short de las bicis de velódromo salía en una carretera de campo, y las bicis «sin frenos» traían sus palancas de freno | 148, las cinco escenas, y 116 (`velodromo`, `solo`), 1 ene | `sports/velodromo_lab3d.py`: madera que sube en el peralte, líneas negra, roja y azul a su medida, barda y público, bajo techo o con cielo; manubrio de pista sin palancas, rueda lenticular y cadena. `solo` quita a los demás. Prueba en `tests/test_lab3d.py` |
| La voz explica «si la rueda gira, los pedales también» y «aguantan con las piernas», y se veía la misma carrera | 148 escenas 0, 2 y 3, 1 ene | `lab3d.velodromo` lee la voz (`aparato`: `sin_frenos`, `pedales`, `piernas`): toma de cerca del manubrio, de la cadena y de las piernas. Los pedales van amarrados a la rueda (`RELACION`) y al frenar bajan de velocidad juntos |
| En el pelotón, a quien va adelante lo cortaba la orilla del cuadro | 148 escena 1, 1 ene | en el velódromo la toma abierta se aleja y caben los cinco (en la carretera sigue igual) |
| «Festejaba con una maroma» y nadie daba la maroma: pensaba junto a un «?» o hacía dominadas | 176 escenas 0 y 3, 1 ene | `jugadas_lab3d.maroma`: se agacha, gira hacia atrás encogido, cae con las rodillas dobladas y levanta el puño, con el balón en la red; luego se repite en cámara lenta y de perfil |
| En la maroma, las piernas daban un brinco de 11 grados al tocar el pasto, y en cámara lenta la cadera brincaba al despegar | 176 escenas 0 y 3, control con actores del 1 ene (`PIERNA_A_BRINCOS`, `CUERPO_A_BRINCOS`) | `jugadas_lab3d.maroma`: las piernas buscan desde el aire la pose con que pisan, y la cadera sube justo lo que les falta a los pies (`_planta`), sin escalones |
| La mano que presenta el dato tocaba el número, junto a la bandera y junto a la barra | 171 escena 3 y 168 escena 3, control del 31 dic (`MANO_TOCA_NUMERO`) | el número se corre un poco en `_bandera`; en `_comparacion` quien señala va más lejos y dobla el brazo (`senalar(estira=)`) |

## Reglas de Enty Stories (Shorts de cuentos)

`enty/calidad.py` calcula, sin renderizar, dónde queda cada personaje, el sol y la marca de agua en cada escena de los
cuentos (con lo que salta, camina o vuela, y con la cámara de `enty/estudio.py`, que dibuja los Shorts) y mide:

```bash
python -m enty.calidad --todos    # segundos; el PR lo corre solo (.github/workflows/stories-calidad.yml)
python -m enty.calidad --cola
```

| Regla | Qué mide | Visto en | Corrección |
|---|---|---|---|
| `SOL_TAPA_PERSONAJE` | el sol o la luna toca a un personaje en el cuadro, con la cámara al empezar y al terminar la escena | revisión del 18 dic: al atardecer el sol quedaba en la cabeza de Enty; 24 dic, antes de publicar la imagen nueva: 41 casos con la cámara más cerca | `scene.sol()`: siempre arriba a la derecha; `estudio._plan()` deja libres los primeros 352 px (`TECHO`) y, si alguien vuela muy alto, aleja la cámara (hasta 0.92) |
| `MARCA_TAPA_PERSONAJE` | la marca de agua toca a un personaje, medido igual | revisión del 18 dic: abajo a la derecha tapaba a Tito casi en cada cuento; 24 dic: 32 casos con la cámara más cerca | marca de agua arriba a la izquierda (40 px, 170 px), en el cielo, y el mismo `TECHO` de la cámara |
| `PERSONAJES_ENCIMADOS` | Enty y Tito (los del suelo) se enciman, contando lo que caminan y saltan | revisión del 18 dic: Tito delante de Enty en el regalo y en la concha | `animate.colocar()`: si el guion los pone muy cerca se reparten a 28% y 72%; quien camina se detiene antes de chocar |
| `OBJETO_SIN_LUGAR` | un objeto con un `lugar` que el dibujo no conoce (se dibujaría en el suelo) | revisión del 19 dic: «La manzana más alta» decía que estaba altísima y la manzana salía en el suelo (25 objetos en 12 cuentos usaban `lugar: cielo`, que no existía) | `animate.LUGARES_OBJETO`: `cielo`, `arriba` y `arbol` flotan arriba como `aire`; la guía documenta `suelo` y `aire` |
| `PERSONAJE_CORTADO` | un personaje queda a menos de 20 px de la orilla del cuadro, con la cámara puesta | Enty cortado en la orilla con x = 0.2 | `colocar()` mete a cada personaje al fondo y `estudio._plan()` encuadra a todos con 46 px de aire |
| `OBJETO_TAPADO` | dos objetos del suelo se esconden entre sí | revisión del 21 dic: el farol quedaba detrás de Enty justo cuando lo abraza; calabazas de adorno tapaban la piedra de Kiki | `colocar_objetos()` corre los objetos al hueco libre y los dibuja delante de los personajes; los adornos del fondo (`ocupado_suelo()`) respetan personajes, objetos y el estanque |
| `OBJETO_TAPA_CARA` | un objeto del suelo tapa más de 5% de los ojos o la boca de Enty o Tito | revisión del 27 dic: la flor abierta sobre la mejilla de Tito («La flor de la luna») | `colocar_objetos()` lo corre o lo acerca hasta que la cara queda libre |
| `OBJETO_EN_AGUA` | un objeto del suelo se dibuja dentro del estanque | revisión del 27 dic: la manzana parecía flotar antes de probarla y regalaba la respuesta («¿Flota o se hunde?») | en `estanque` se queda en la orilla |
| `VOZ_SIN_DIBUJO` | la voz enseña un arcoíris, un castillo, una catarina, ranas, el cangrejo, una flor marchita, media fresa, una cometa sin cola, una manzana mordida, una flor todavía cerrada o una sombra en la pared de la cueva y la escena no los pide | revisión del 22 dic: el arcoíris de «El regalo de Nubi» y el castillo de «Lumi y los celos» nunca salieron; en la cola, la catarina de «Un bichito en la hoja» | `escenario.cielo: arcoiris`; objetos `castillo`, `catarina` y `rana`; `lugar: cabeza` y `lugar: agua`. 29 dic: también Tito metido en su casita (`escondido: true`) y, en los largos, la nieve (`copo`) y los dientes (`diente`), que salían como estrellas blancas. 30 dic: la hojita de Enty también cuando «se cayó» (`hojita: caida`) |
| `OBJETO_AIRE_TAPADO` | un personaje esconde más de 35% de lo que flota | revisión del 29 dic: el corazón del final quedaba detrás de Lumi («Lumi se perdió en la nieve»); en la cola, siete más | `estudio.objetos_libres()` lo corre a un lado o lo sube hasta que se ve |
| `OJOS_ABIERTOS` | la voz dice que alguien duerme, bosteza o cierra los ojos y nadie los cierra | revisión del 22 dic: «Nubi cierra los ojitos» con los ojos abiertos («¿Dónde se va el sol?») | expresiones `dormido` y `bostezo` |
| `NO_SE_HUNDE` | la voz dice que algo se hunde en el estanque y está en el pasto o flotando | revisión del 26 dic, en la cola: «¿Flota o se hunde?» | lugar de objeto `fondo`: bajo el agua, azulado y con burbujas |
| `LUNA_VISIBLE` | la voz dice que la luna no está y se ve en el cielo | revisión del 22 dic, en la cola: «¡Se perdió la luna!» | `escenario.cielo: sin_luna` la tapa con una nube |
| `LIBRO_ABIERTO` | la voz dice que el libro o el cuento se cierra y se dibuja abierto | revisión del 23 dic, en la cola: «Un cuento más, Tito» | objeto `libro_cerrado` |
| `SE_QUEDA_QUIETO` | la voz dice que un objeto sube, salta, se va, cruza el cielo o respira y está quieto | revisión del 1 ene: la hoja que «subió, subió y subió» y «La estrella que respira»; en la cola, 119, 125, 129, 133 y 141 | campo `mueve` del objeto: `sube`, `respira`, `salta`, `se_va` o `cruza` |
| `OBJETO_ENCIMADO` | en los cuentos de los largos, un dibujo tapa a un personaje o a otro dibujo (más de 35%) | revisión del 24 dic, «El día y la noche»: el sol en la cabeza de Lumi y una estrella detrás de Nubi | `largo.acomodar()` lo corre al hueco más cercano; en los largos en cola también se mide `OJOS_ABIERTOS` |
| `PALABRA_SIN_DIBUJO` | en los largos, la palabra escrita tiene su dibujo y sale sin él o con otro que la voz no nombra | revisión del 31 dic, «El abecedario completo» | poner en `item` el dibujo de la palabra |
| `CARA_DE_RANA` | la voz dice que la ranita suspira, está seria, triste o asustada y se dibuja sonriendo | revisión del 31 dic, «La ranita espera a su mamá» | `rana_seria` o `rana_asustada` |
| `tests/test_estudio.py` | dos que vuelan se enciman; un lugar sin fondo en capas; un trazo del elenco distinto al de `cast.py`; que si la imagen nueva falla el video salga con la anterior | revisión del 24 dic, antes de publicar: Nubi tapaba media cara de Kiki (23 pares en los cuentos escritos) | `estudio._aire_libre()` los separa a los lados |
| `tests/test_stories.py` | lluvia con sol brillante; colores que un objeto no pinta | revisión del 21 dic: en «Nubi dice lo que siente» llovía con sol y cielo azul; en el largo de frutas las manzanas «roja, verde, amarilla» salían las tres rojas | `sin_sol()`: con lluvia, cielo gris (`"sol": true` lo deja); manzana, hoja, flor, regalo y cometa aceptan color y `dibujos.valido()` rechaza los demás. 22 dic: «la roja es la grande» y las dos pelotas azules; la pelota ya acepta color y la prueba revisa que todo dibujo que lo acepta cambie de verdad |

## Reglas del 3D de Stories

SM, 1 ene: «empecemos el 3D en stories también», «igual de exigente que en el de sports no quiero ni un solo fallo». El 3D de los Shorts de
Stories vive en `enty/tresd/` y sale de la misma puesta en escena del 2D (`enty/estudio.py`): mismos lugares, tamaños, movimientos y cámara.
SM aprobó la muestra el 1 ene. Se renderiza la tarde anterior (`stories-3d.yml`) y se enciende con `ENTY_3D` en `short-diario.yml`. Si a un
cuento le falta un solo pedazo, el control le encuentra una falla o el guion cambió después, ese video sale con la imagen 2D y a su hora.

```bash
python -m enty.tresd.calidad --cola       # con Python 3.13 y bpy==5.2.6; unos 2 a 3 minutos, el PR lo corre solo
```

Arma cada escena en Blender sin renderizarla y, en cuatro momentos, lanza rayos desde la cámara para saber qué se ve de verdad.

| Regla | Qué mide | Visto en | Corrección |
|---|---|---|---|
| `PERSONAJE_CORTADO` | una parte del cuerpo, las alas o los brazos a menos de 8 px de la orilla | 1 ene, en la cola: 26 casos; en 3D los brazos y las alas ocupan más que en el dibujo | `plano._acomoda()` los mete al cuadro con las medidas de cada modelo (`BULTO`) |
| `CARA_TAPADA`, `PERSONAJE_TAPADO` | se ve menos de 96% de ojos y boca, o de 72% del cuerpo | 186: Lumi se metía dentro de Enty | quien vuela junto a otro pasa por delante; quien camina hacia otro se detiene antes de taparle la cara |
| `PERSONAJES_ENCIMADOS` | dos cuerpos se cruzan a la misma profundidad | 186 | lo mismo |
| `SOL_TAPA_PERSONAJE`, `SOL_TAPA_OBJETO`, `MARCA_TAPA_PERSONAJE` | igual que en 2D, con el modelo | 187: las antenas de Lumi en el sol | baja a quien vuela demasiado alto |
| `PERSONAJE_HUNDIDO`, `PERSONAJE_FLOTA`, `OBJETO_FLOTA` | los pies y los objetos del suelo tocan el piso | Tito estaba 30 cm bajo el pasto en todas sus escenas | todos pisan el mismo piso |
| `OBJETO_TAPADO`, `OBJETO_CORTADO`, `OBJETO_CHICO`, `OBJETO_VACIO` | lo que nombra la voz se ve: 62% a la vista (40% en el agua), dentro del cuadro y de 46 px o más | la concha del fondo del estanque quedaba detrás de la orilla; flores y calabazas de adorno tapaban pies y fresas | la concha va más atrás; `lugares._tapa()` no pone adornos delante de nadie ni del estanque |
| `SIN_CARA`, `NO_SE_ARMA` | falta la cara, un modelo o la escena no se puede armar | | |
| `trozos._apagado()`, `trozos.listo()` | un cuadro negro o liso, un pedazo con cuadros de menos o voces distintas a las medidas | | el pedazo se repite una vez; si no sale, el video va en 2D |
| `trozos.huella()` | el cuento se corrigió después de renderizarlo | posible desde que se renderiza la tarde anterior | no se usa lo viejo: el repaso de las 11:20 PM lo repite; si no alcanza, sale en 2D |
| `tests/test_stories_3d.py` | la cámara 3D encuadra lo mismo que la 2D; todo objeto de los cuentos tiene modelo; los pedazos cubren cada cuadro; sin pedazos sale en 2D; la prueba no publica | | |

Corregido al construirlo, mirando cuadros fijos: ojos cerrados que dejaban ver la pupila; quien habla triste parecía sonreír; estrellas dentro del
hueco de la luna; el resplandor de Lumi cortado por el piso; las sombras de la cueva no se veían (les faltaba su círculo de luz).

Muestra completa (cuento 150, 1 ene, sin publicar): 1,252 cuadros, 0 errores en el control, audio a -16.2 LUFS. En GitHub cada cuadro tarda 14 s
en promedio (de 10 a 18 según la máquina): los 7 Shorts de un día son unas 37 horas de máquina, cerca de 2 horas y media con 14 a la vez.

## Programación (qué corre y a qué hora)

Los horarios de GitHub están en un solo archivo, `salud/programa.py`, y el Reloj de Enty (`reloj.yml`) es el único
que arranca flujos. Las tareas programadas de Claude y el porqué de cada horario están en el documento
[Programación](https://claude.ai/artifact/H1sSmiA8KjpidByTQW7hG5). Un error de programación se trata igual que uno
de video: se anota aquí con una regla que lo mide sola.

```bash
python -m salud.programa --comprobar     # las reglas; el PR lo corre solo (.github/workflows/programacion-calidad.yml)
python -m unittest discover -s tests     # el Reloj, los límites de YouTube y Facebook y la copia a redes, sin tocar la red
python -m salud.programa --tabla         # la programación del día
```

| Qué mide | Visto en | Corrección |
|---|---|---|
| Un flujo que no es el Reloj ni el chequeo de salud tiene horario propio (`schedule`) | 19 dic: el horario de GitHub llegó de 4 a 6.5 horas tarde y repitió lo que el Reloj ya había lanzado; el largo de Sports arrancó 4 veces en un día | Solo `reloj.yml` y `salud.yml` llevan `schedule`; todo lo demás lo lanza el Reloj con las horas de `salud/programa.py` |
| Un `run:` de un renglón lleva «: » y GitHub no puede leer el flujo (no se lanza) | 24 dic: `stories-miniaturas.yml` recién fusionado | Se usa `run: >-` con la orden abajo; regla en `salud/programa.py` |
| Las miniaturas atrasadas gastan el límite diario de YouTube y dejan sin miniatura a los videos que están por salir | 25 dic, Stories: 10 seguidas en la noche y luego 429 hasta la mañana; los Shorts de las 7 y 9 AM salieron sin la suya | `enty/portada.py`: primero lo que está por salir; `cupo_atrasadas()` pone una atrasada al día y ninguna en las 24 h tras un 429 (pruebas `Portada`) |
| Miniaturas que fallan con «Broken pipe» o «UNEXPECTED_EOF» | 24 dic, Stories: 10 intentos perdidos por reusar una conexión con 12 min sin uso | Cliente nuevo en cada subida y un reintento si se corta la conexión |
| Un flujo de producción arranca con un `push` | 19 dic: cada guion subido lanzaba otra producción; con el colchón de un mes eso son varias al día | Subir guiones solo llena la cola; la producción la arranca el Reloj una vez al día |
| Las horas de publicación no coinciden entre `salud/programa.py`, `enty/config.py`, `sports/config.py`, los largos, `sports-diario.yml` y `salud/chequeo.py` | Cambio a 7 Shorts (18 dic): las horas estaban copiadas en 6 archivos y en el comentario del Reloj | La regla compara todos contra `salud/programa.py` |
| Dos horarios del Reloj a menos de 5 minutos | Riesgo: el Reloj tarda en relanzarse y se saltaría el segundo | Regla de 5 minutos y marca del último horario lanzado (`--desde`): si la corrida nueva tarda hasta 20 minutos, lanza lo que pasó |
| El chequeo de salud exige los videos de hoy antes de que termine la producción, o no hay chequeo antes del primer Short | 19 dic: Shorts de Sports producidos a las 4:20 y 7:30 AM; el de las 7:00 AM no tenía margen | Shorts primero (1:00, 1:10 y 3:00 AM), largos después; chequeo a las 4:50 AM con 2 horas de margen |
| Los Shorts en 3D y el largo de Sports piden juntos más de las 20 máquinas de GitHub | 1 ene, al pasar los Shorts a 3D: cada uno ocupa de 7 a 19 horas de máquina (unas 43 por tanda) y el largo arrancaba a las 3:30 AM | El largo, que sale al día siguiente, se produce a las 10:50 AM; los Shorts usan 17 máquinas a lo más (`MAX_MAQUINAS_SHORTS`) |
| La segunda tanda de Shorts de Sports prepara otra vez los de la primera | 1 ene, revisado antes de que pasara: con el 3D la primera tanda acaba después de las 3 AM, y la segunda, que espera en la cola, elegía con el historial de cuando la lanzaron; habría renderizado los 4 Shorts equivocados y los suyos habrían salido en 2D | `sports/preparar.py` trae el historial de `main` antes de elegir (prueba `SegundaTanda`) |
| El largo de Sports usa más de 14 máquinas a la vez | 19 dic: sus 40 partes en 3D dejaron a un largo de Stories una hora esperando máquina (GitHub da 20 a la vez) | `max-parallel: 14` en `sports-largo.yml` |
| Se sigue produciendo después de que YouTube rechazó una subida por el límite diario | 19 dic, Sports, dos veces en la madrugada: cada intento producía un video entero y fallaba al subirlo | `salud/limites.py`: al primer rechazo se anota, la corrida se detiene y hay 3 horas de pausa; el chequeo no relanza durante la pausa (pruebas `Limites`, `Pendientes`) |
| La copia a redes falla video por video cuando la llave de Meta no puede publicar | 17 a 19 dic: 64 corridas en rojo al día y un aviso por cada video | `redes.bloqueo()`: una línea y termina bien; el chequeo avisa una vez por canal y no relanza (pruebas `Redes`, `Chequeo`) |
| Un flujo de producción que la pausa por el límite de YouTube deja sin hacer no tiene quien lo vuelva a lanzar | 20 dic, primera madrugada del plan nuevo: Stories estaba en pausa a las 3:40 AM y la compilación terminó sin hacer nada; el chequeo solo retomaba Shorts y largos (ese día no se perdió nada: la compilación aún no empieza, hay 4 cuentos en Facebook de los 10 que pide) | `revisar_compilacion()` en `salud/chequeo.py` la vuelve a lanzar cuando pasa la pausa, hasta 90 minutos antes de las 6 PM; la regla de cuántos cuentos hacen falta vive una sola vez en `salud/programa.py` (prueba `test_cada_flujo_de_produccion_tiene_quien_lo_retome` y las de la compilación) |
| El chequeo dice «el Reloj se había detenido» cuando solo se estaba relevando | 20 dic, chequeo de las 6:15 AM: el Reloj lanza el chequeo y segundos después se relanza; entre una corrida y otra GitHub no muestra ninguna. No lanzó nada de más, pero el reporte decía algo falso | `reloj_activo()` vuelve a mirar durante 40 segundos antes de darlo por detenido (pruebas `test_el_relevo_del_reloj_no_es_un_reloj_detenido` y `test_si_el_reloj_no_aparece_tras_la_espera_se_lanza`) |
| La copia a redes se corta a los 30 minutos y olvida lo que acaba de subir | 24 dic, al volver la llave de Meta: 11 Shorts de Stories juntos y varios reintentos de Instagram pasaron del límite; un Reel subido a Facebook quedó sin anotar y se habría repetido | `enty/redes.py` anota tras cada red y a los 20 minutos deja de empezar subidas; lo que falta sale en la siguiente corrida (pruebas `test_si_se_corta_en_instagram_lo_de_facebook_queda_anotado` y `test_se_detiene_antes_del_limite_de_github`) |
| La copia a redes suelta de golpe lo que se juntó, Facebook frena la página (código 368) y se sigue insistiendo | 24 dic, al volver la llave de Meta: 14 videos por página en una tarde, casi todos en media hora; desde las 7:01 PM rechazó todo y cada corrida (también las que relanzaba el chequeo) volvía a intentar con cada video, primero los largos atrasados | A Facebook van 4 videos al día por canal, solo los nuevos de las 9 AM, 1, 5 y 9 PM (SM, 29 dic; `HORAS_FACEBOOK` en `salud/programa.py`): lo atrasado se queda en YouTube y una corrida de más no sube otro. Antes frenó con 2 por corrida (26 dic: 5 y 6 en dos horas) y con uno cada 2 horas (28 dic: Stories, tras el quinto del día). Al primer rechazo se anota en `salud/limites.py` y ese canal espera 6, 12 o 24 h sin tocar Instagram ni YouTube; el chequeo no relanza por Facebook (pruebas `CopiaARedes`, `Chequeo`) |
| La pausa de Facebook se come un horario de más | 25 dic: la pausa de 6 h acababa a las 9:01:19 PM, la copia de las 9 arrancó unos segundos antes y no se probó hasta las 11:30 PM | La pausa termina 10 minutos antes de las 6, 12 o 24 h justas (prueba `test_la_pausa_termina_antes_del_horario_en_que_empezo`) |
| El análisis pierde las vistas de Facebook de los videos que alguien comentó | 27 a 29 dic: dos Reels de Sports con 6,400 y 7,400 vistas salían sin dato («(#200) Missing Permissions»: la llave no puede leer comentarios de otros y Meta niega toda la consulta) | `facebook()` en `enty/analisis.py` vuelve a pedir el dato sin comentarios (prueba `test_un_video_con_comentarios_no_pierde_sus_vistas`) |
| Instagram rechaza el archivo de Shorts que están bien («ProcessingFailedError») y salen horas tarde | Del 25 al 30 dic entraron cerca de 3 de cada 10 intentos; el 31 dic, 2 de 36: «Nubi le da las buenas noches a todos» falló en 5 corridas y «¡Kiki no deja hablar a Lumi!» en 3 | Instagram baja el video del release con su enlace en vez de recibir el archivo, que queda de respaldo. Probado el 31 dic con esos dos Shorts, sin publicar: por enlace 4 de 4, por archivo 0 de 2 (pruebas `InstagramRecibe`) |
| La copia insiste con cada Short aunque Meta no deje usar la cuenta de Instagram | 25 dic desde las 9:06 AM: «Object with ID … does not exist» (código 100, subcódigo 33) al crear cada Reel | Al primer error de cuenta, Instagram se deja para la siguiente corrida: un intento en vez de uno por Short (prueba `test_si_la_cuenta_de_instagram_no_responde_se_intenta_una_vez_por_corrida`) |

## Errores que se corrigieron y todavía no tienen regla automática

| Error | Visto en | Corrección |
|---|---|---|
| Voz: «Mundial de México, 1970. Millones de personas» sonaba «1970 millones de personas» | fútbol, 18 dic | `enty/tts_chatterbox.py` graba cada oración aparte y deja 0.38 s después del punto y 0.45 s después de una pregunta |
| La portería no reaccionaba al gol (el balón rebotaba en una pared invisible) | fútbol, 18 dic | `porteria()` tiene red de hilos (fondo, techo y lados) y `gol_en_red()` la estira donde pega el balón, la regresa con vaivén y deja caer el balón dentro |
| Letras de «ENTY SPORTS» y de los números encimadas | cierre, 18 dic | espacio entre letras 1.1 y entre palabras 1.7 |
| El festejo salía distinto en cada corrida (el control pasaba en local y fallaba en GitHub: mano dentro de la cadera en americano/cierre6) | control de calidad, 18 dic | `festejar()` usa una semilla estable (crc32 del nombre y el cuadro); se probó con 5 semillas distintas, 0 errores |
| Miniaturas de Sports en dibujo plano 2D, no se parecían a los videos 3D | miniaturas, 18 dic | `escena3d.portada()` renderiza al protagonista de cerca con cara de asombro, contraluz y estadio desenfocado; `portada.componer()` pone el título encima. La pose entra en el control (`<deporte>/miniatura` en la matriz) |
| Título de la miniatura cortado a media frase («…Y VENCIÓ A») | miniatura de natación, 18 dic | `_lineas_que_caben()` baja el tamaño de letra hasta que cabe el título entero; nunca se cortan palabras. El guion puede traer `miniatura` (3 a 6 palabras) |
| Manos del festejo encima del título de la miniatura | miniatura de natación, 18 dic | en la miniatura los brazos suben en V a la altura de la cabeza, no hasta arriba |
| «TOP 10» encimado con la marca en la miniatura del largo | miniatura del largo, 18 dic | el bloque de letras se acomoda arriba de la marca y nunca baja de ella |
| Personajes de muñeco (cápsulas) que no se ven profesionales (SM: «muy lejos de ser algo profesional») | videos y miniaturas, 18 dic | `sports/actor3d.py`: personaje profesional Rain (Blender Studio, CC-BY) con Blender 5.2. En la miniatura posa con el balón o la medalla; en las jugadas dobla al muñeco hueso por hueso (`Actor.doblar`), así que todo lo que el control revisa en el muñeco vale para el actor. Si falta Blender 5.2 o no se baja el actor, sale el muñeco |
| Bufanda del actor visible aunque se escondía | miniatura, 18 dic | la esconde un driver del rig: se apaga la propiedad `Scarf` y se quitan los drivers (`quitar_bufanda`) |
| Ojos en blanco (pupilas volteadas) cuando el actor se mueve | jugada de fútbol, 18 dic | el rig apunta los ojos a un blanco fijo en el mundo; `doblar` lo lleva frente a la cara en cada cuadro |
| Todos los personajes iguales (mismo pelo, misma playera blanca) | cierre con tres personajes, 18 dic | Blender agrega «.001» al nombre del material en cada copia del actor: `_base()` lo quita antes de teñir; `variar()` cambia pelo y piel de rivales y compañeros |
| Periódico amarillo con «L'AUTO» (el diario del Tour) en historias que no son del Tour | guion del perro Pickles, 18 dic | `objeto("periodico")` es un periódico blanco sin título; el amarillo de L'AUTO queda solo en la imprenta |
| El actor no se bajaba en GitHub (HTTP 403) | prueba de miniaturas, 18 dic | Blender Studio rechaza al cliente de Python: se baja con curl y queda en caché (`enty-actores-rain-v1`). El trabajo `portadas` del control sale en rojo si el actor no cargó |

## Corregidos el 21 dic, sin regla automática

| Error | Visto en | Corrección |
|---|---|---|
| Tito caminaba de espaldas y le daba la espalda a quien le hablaba | «Nubi dice lo que siente», «Kiki saludó a una piedra» | `cast.MIRAN_IZQUIERDA`: su dibujo original mira a la izquierda y se voltea |
| Brillo de Lumi cortado en línea recta abajo | «La promesa de Enty» | elipse que cabe en su dibujo |
| El saco verde era una playera, del mismo verde que la del protagonista | «El saco verde del campeón» | `saco()` con mangas, solapas y botones; el protagonista va de blanco |
| Hockey sin patines ni palo | «Un día con la Copa Stanley» | cuchillas, palo y disco en `hielo` |
| Quien gana la carrera no era el protagonista y había dos ciclistas de amarillo | «La primera bici» | el líder es el protagonista y es el único de amarillo |
| Antorcha diminuta sobre el pecho | «La antorcha que se enciende con el sol» | se lleva en alto y más grande |
| Básquet y voleibol sin canasta ni red de lado a lado | cola, 037, 043, 048 | `tablero()` y `red_voleibol()` |
| Canadá sin hoja de arce y México sin escudo (parecían Perú e Italia) | cola, 032 y 065 | `bandera()` los dibuja en sencillo |
| La T de la alberca, el tee y el arco de París nunca se dibujaban | cola, 028, 034 y 035 | `vista: "fondo"`, objetos `tee` y `monton_arena`, `arco: true` |
| Una medida salía como gente (6 y 12 pies eran 6 y 12 personas, encimadas al llegar) | cola, Short 074 y largo 012 (22 dic, antes de producirse) | en 3D, una `comparacion` con `unidad` siempre lleva columnas; lo detectó `CUERPOS_SE_ATRAVIESAN` |
| Los equipos de una `comparacion` esperaban encimados fuera de cuadro antes de entrar | largo 012 (22 dic, antes de producirse) | cada fila sale formada, a 1.2 de distancia; `CUERPOS_SE_ATRAVIESAN` |

## Corregidos el 22 dic

| Error | Visto en | Corrección |
|---|---|---|
| Semillas casi invisibles | «Las semillas regadas de Kiki» | `ESCALA_SEMILLA`: 1.6 veces más grandes |
| El bate cruzaba el pecho y tapaba el 42; dos pelotas encimadas | «El día que todos usan el 42» | el bate va al hombro, el número sube sobre las manos y con `objeto` no vuela otra pelota |
| Protagonista de verde y compañera de naranja mientras la voz decía «todo es blanco» | «¿Por qué en Wimbledon…?» | `ilustrado.planes()`: la misma ropa en todo el Short; en tenis de blanco, todos con zapatos blancos |
| Corredores con los brazos colgando | «El maratón más antiguo» | brazos `corre`, con los codos doblados |
| Lluvia casi invisible con cielo azul; la cinta de la medalla tapaba la boca | «La final de básquet en el lodo» | cielo gris, gotas más gruesas y cinta corta cuando la medalla va en las manos |
| Las barras no decían qué era cada una; brazos cortados en grupos de 3 | «El primer partido de americano» | se dibuja la `etiqueta` de cada barra; el grupo de 3 va más junto |
| El palo de la bandera atravesaba el tee | «El dentista que inventó el tee» | sin hoyo cuando se señala un objeto |
| Tres escenas del largo salieron en 2D plano | «9 datos de los Juegos Olímpicos» (datos 6, 7 y 8) | Blender se cayó sin mensaje en 3 de 390 pedazos: `render_unidad` lo intenta dos veces y escribe el código de salida |
| Pico de audio en +0.1 dBTP (Wimbledon) y −0.4 (largo) | los dos canales | `loudnorm` con `TP=-2.5`: medido al volver a comprimir, queda en −2.0 y −1.8 |

## Corregidos el 23 dic

| Error | Visto en | Corrección |
|---|---|---|
| El titular «SUPER BOWL» se salía del periódico | «El Super Bowl se llama así por un juguete» | `alto_titular()` lo achica hasta que cabe; prueba en `tests/test_ilustrado.py` |
| La voz hablaba del portero y del penal sin portería | «El portero que inventó el penal» | `porteria: true` o `"sin_red"` en `estadio`; puesta en 9 guiones de la cola |
| El pelo largo caía por delante y parecía capucha | «El pulpo de la buena suerte» | se dibuja detrás del cuerpo |
| Las lámparas del estadio tocaban la marca de agua | todos los Shorts con estadio | van más arriba |
| Voleibol de playa en gimnasio, garrocha y perro salchicha sin dibujo | cola: 050, 052 y 055 | `lugar: playa`, objetos `garrocha` y `perro_salchicha` |
| Se veía el disco que tapa la luna | «La canción del estanque» | la media luna es una sola figura |
| La concha «chiquita y gris» salía rosa y las conchas de adorno confundían la cuenta («dos conchas» parecían seis) | «La concha más bonita» | la concha acepta color y el adorno de la playa son estrellas de mar |
| «Doce» enseñaba un pez y «quince mariposas» una | largo «Contamos del 10 al 20» | la tarjeta `grande` dibuja tantos como dice el número y `contar` llega a 20; prueba en `tests/test_stories.py` |
| En los paneos laterales se veía la orilla del fondo y el vacío | largo «10 datos de los deportes de invierno» | `TELON_LADOS = 1.5`: el telón 3D llega a x = ±88 (hacen falta unos 80) |

## Corregidos el 24 dic

| Error | Visto en | Corrección |
|---|---|---|
| La marca de agua desaparecía en el cierre | 5 Shorts de Sports (home, lunares, tenis, goggles y básquet) | `fin_marca()`: en el 2D se queda todo el video; prueba en `tests/test_ilustrado.py` |
| «Viste de lunares» con el líder de amarillo | «La camiseta de lunares del Tour» | `camiseta` viste al líder de `carretera`, y `lunares` es la del mejor escalador |
| Dos soles o dos lunas en el cielo | largo «El día y la noche» | si la escena trae sol o luna, el fondo no dibuja el suyo |
| La pelota roja salía azul y las estrellas amarillas salían rojas al dar la respuesta | mismo largo | `heredar_color()`; la estrella sin color es amarilla |
| La pizarra se quedaba vacía al cambiar de parte y el «10» se salía por la izquierda | mismo largo | lo primero aparece en el primer cuadro; el número se achica hasta que cabe |
| El farol casi no se veía sobre la pizarra crema | mismo largo | luz y vidrio de un amarillo más fuerte |
| El largo de los Mundiales abría con corredores de atletismo | «11 historias de los Mundiales» | si todos los datos son de un deporte, la introducción y el cierre también |

## Corregidos el 25 dic

| Error | Visto en | Corrección |
|---|---|---|
| La concha que camina no caminaba y el cangrejo nunca salía | «La concha que camina» | objeto `cangrejo` (concha con patitas, ojos y pinza, que se mueve); regla `VOZ_SIN_DIBUJO` |
| La flor «agachadita y sin color» salía rosa y derecha | «Nubi se queda cerquita» | objeto `flor_marchita`; misma regla |
| Las sombras de la pared no se dibujaban; la fresa «a la mitad», entera; la cometa «sin cola», con cola | en la cola, 069, 067 y 068 | objetos `sombra_*` (silueta sobre un círculo de luz), `media_fresa` y `cometa_sin_cola`; misma regla |
| Enty cortado en la orilla y encima de Tito en las despedidas | largo «Las emociones», y los nueve de la cola | `largo.colocar_gente()` los mete al cuadro y los separa; reglas `PERSONAJE_CORTADO` y `PERSONAJES_ENCIMADOS` también en los largos |
| Un pase se veía como patada y un pitcher salía bateando | «El pase hacia adelante»; en la cola, 064, 072 y 073 | `accion: lanzar` en `diamante`, `estadio` y `pista`; regla `ACCION_CONTRADICE` |
| La garrocha parecía una ramita | «Las garrochas de bambú» | más del doble de larga en las manos y al señalarla |
| Festejaban dos aunque el guion pidiera tres | garrochas y «Cuando se atrapaba sin guante» | `_festejan()` respeta `grupo` fuera del estadio |
| Una escena de un largo salió en 2D plano entre las de 3D | «10 hazañas del deporte latinoamericano», escena 34 | se esperaba un cuadro más de los que Blender hace, por redondear distinto la duración: `graficos.cuadros_3d()` cuenta igual en los dos lados; prueba en `tests/test_ilustrado.py` |

## Corregidos el 26 dic

| Error | Visto en | Corrección |
|---|---|---|
| Deportistas y selecciones con cara y playera inventadas | todos los Shorts 2D (lo pidió SM) | 37 personas y 64 uniformes con ficha; reglas `PERSONA_SIN_DIBUJO` y `FICHA_DESCONOCIDA` |
| Banderas dibujadas a mano, sin escudo (España, México, Argentina) | todas las escenas `bandera` y los marcadores, 2D y largos | archivos oficiales con sus proporciones; México lleva su escudo |
| La misma copa, medalla y balón para todo | Bota de Oro, Cy Young, final de 1930, México 86 | `sports/trofeos.py` |
| El mismo estadio para todos los partidos | Azteca, Maracaná, Centenario… | 24 lugares en `sports/sedes.py`; regla `SEDE_SIN_DIBUJO` |
| El objeto no salía si el personaje señalaba en `estadio` | 082, la Bota de Oro | se dibuja a su lado |
| Fichas hechas de memoria que no eran como la realidad | 065 (Arizona iba de blanco y San Francisco de rojo), 066 (Broughton, rapado y de pantalón oscuro), 044, 074, 084, 096, 100, 103, 111; Cy Young, Bota de Oro, copa Jules Rimet, medalla de 1968 y balones de 1982 y 1986 | comparadas una por una con cuadros de video de YouTube y corregidas |
| McCracken e Infante salían como jugadores cualquiera | 070 y 088 | fichas `bill-mccracken` y `ricardo-infante` |
| Un compañero sin playera tenía el pecho de otro color que los brazos | boxeo y natación | la piel se elige antes de vestirlo; prueba en `tests/test_reales.py` |
| Laboratorio 3D: portería chica, o Blender se caía sin `numero` | escenas de la cola con balones o medallas de cada época o `playera_XXX` (campos nuevos del 2D) | `lab3d.parecido`: mientras no tengan modelo salen con lo más parecido (la playera, en el color de su ficha); el medidor los sigue contando como pendientes. Todo campo u objeto nuevo del 2D se agrega también ahí; prueba en `tests/test_lab3d.py` |
| Un dato de otro deporte (salto de esquí, rugby, ping-pong) con portería, balón y rayas de fútbol | revisión del 26 dic: dato 10 de «10 reglas»; en la cola, 5 datos de «10 porqués» | `general` ya no patea ni trae balón: el protagonista lo cuenta sobre pasto liso (`escena3d.jugada`); `sports.calidad --matriz` lo revisa y hay prueba en `tests/test_ilustrado.py` |
| La unidad («METROS», «RIVALES») se encimaba con la barra más alta | «El jugador más bajito de la NBA»; en la cola, 070 | el número y su unidad van por encima de la barra |
| Un partido de antes de 1930, de noche y con reflectores | «Un Mundial con dos balones»; en la cola, 070 | `ilustrado.planes()`: si la voz da un año de 1930 o antes, el `estadio` sale de día y sin torres (se cambia con `noche: true`) |
| En golf, la pelota que se señala tapaba la bandera | en la cola, 069 | al señalar no se dibuja el hoyo |
| Stories: de cerca, una nube blanca detrás de la marca de agua | «La pelota en la playa» y «Lumi prueba la manzana» | `estudio.nubes_libres()` no dibuja la nube que en esa toma tocaría la marca; prueba en `tests/test_estudio.py` |
| Stories: de noche, los objetos del cuento irreconocibles | la fresa morada de «El sueño feo» | `estudio._objeto()`: el tono de noche entra solo al 35% |
| Stories: un objeto que no cabe entre Enty y Tito tapaba a Tito | en la cola, 27 objetos en 14 cuentos (libro, flor, farol, manzana) | `animate.colocar_objetos()` lo pone en medio y más al frente |

## Corregidos el 27 dic

| Error | Visto en | Corrección |
|---|---|---|
| Stories: la flor abierta tapaba la cara de Tito | «La flor de la luna» | `animate.tapa_cara()` y regla `OBJETO_TAPA_CARA` |
| Stories: la manzana sobre el agua antes de probarla | «¿Flota o se hunde?», escenas 2 y 3 | regla `OBJETO_EN_AGUA` |
| Stories: «su hojita estaba caída» con la hojita parada | «El achís de Enty»; en la cola, 087 | campo `hojita: caida`; regla `VOZ_SIN_DIBUJO` |
| Largos de Stories: dibujos chiquitos en un cartel casi vacío | «Los colores del arcoíris», partes `titulo` | el título sube y los dibujos llenan el resto; prueba en `tests/test_stories.py` |
| Las costuras rojas se salían de la pelota de béisbol | «El novato mexicano» | se recortan al círculo de la pelota |
| Un número sin decir qué cuenta | «El defensa… fuera de lugar» y «La NFL en el Estadio Azteca» | regla `CIFRA_SIN_PALABRA` |
| Largos de Sports: la cortinilla de ping-pong, esquí y otros datos `general` traía un balón de fútbol | «10 porqués del deporte» | `largo._stinger()` usa una medalla; prueba en `tests/test_ilustrado.py` |
| Las banderitas de la alberca no salían y quien nada de espalda nadaba crol | en la cola, 076 | `estilo: espalda`, `banderitas: true` y objeto `banderitas`; regla `VOZ_SIN_DIBUJO` |
| El video no se producía y su guion se quedaba en la cola: al entrar con tamaño cero, la canasta y el cinturón fallaban | 044 y 068, varias noches; en la cola, 103 y 130 | `ilustrado.objeto()` no dibuja nada de tamaño cero; `ESCENA_FALLA` mide también el primer cuadro; prueba en `tests/test_ilustrado.py` |
| Un pitcher salía bateando | en la cola, 072, escena 2 | `accion: lanzar` |
| Laboratorio 3D: quien ya lanzó se quedaba quieto dos segundos (`ESCENA_QUIETA`) | en la cola, 072, escena 2 | `lanzar_lab3d.py`: respira con las manos más del doble de amplio |
| Laboratorio 3D: la alberca era un piso pintado, con quien nada acostado encima y las piernas al aire; cinco escenas con la misma toma y banderines de feria | 122, todas las escenas (28 dic) | `alberca_lab3d.py`: fondo a los metros que dice la voz, cámara dentro del agua, alguien parado en el fondo, línea en T desde arriba (`vista: fondo`) y corcheras de discos; `lab3d.alberca` lee la voz; prueba en `tests/test_lab3d.py` |
| Laboratorio 3D: la voz decía «llovía fuerte» y «tacos que se atornillan» y salía una cancha seca de noche con alguien señalando a la nada | 143, cinco escenas (28 dic) | `lluvia_lab3d.py`: lluvia, charcos, ropa enlodada, el zapato de cerca con los tacos que entran y los pies en el charco; `aparato` en `lab3d.plan_3d`; prueba en `tests/test_lab3d.py` |
| Laboratorio 3D: en hockey, al rival y al portero no se les veía el palo (lo que cuelga del muñeco se esconde cuando entra el actor) y jugaban con las rodillas al aire | 084 (28 dic) | `hockey_lab3d._seguir` lleva cada cosa con su articulación; la media sube hasta el pantalón |
| Laboratorio 3D: el medidor contaba como faltante el rival aunque ya se veía (no tomaba al protagonista de las otras escenas) | 084 (28 dic) | `lab3d.medir` usa `elenco`, como al hacer la escena; prueba en `tests/test_lab3d.py` |
| Laboratorio 3D: la cámara cortaba a quien habla por el tobillo o la rodilla, le dejaba los pies en la orilla, partía la raqueta, la portería, el bloque de capas o un adorno y ponía cosas debajo de los botones de Shorts | lista de SM del 28 dic (L4, L16, L17, L22, L35, L38, L54, L58, 186 a 188, 239 y 255): 119 y 111 | `escena_lab3d.dirigir` encuadra midiendo la escena y prueba cada toma hasta dar con una limpia; reglas `PIES_AL_BORDE`, `CORTE_EN_LA_PIERNA`, `CABEZA_CORTADA`, `OBJETO_CORTADO` y `ADORNO_CORTADO`; lo que adorna y puede faltar (la silla del juez) se quita de la toma que lo parte |
| Laboratorio 3D: el techo, el frente de un balcón o una raya de la cancha pasaban por la cabeza de quien habla; desde abajo se veía dónde acaba el cielo pintado; el techo blanco de la tribuna se comía la camiseta blanca | lista del 28 dic (220, 252, 254, L19 y L59): 111 | la cámara mira el dibujo que queda detrás de cada cabeza, con aire sobre la coronilla; el cielo sigue arriba del telón y el techo va a media luz de día; reglas `LINEA_EN_COYUNTURA`, `LINEA_EN_EL_EJE`, `LINEA_EN_LA_ORILLA` y `HUECO_EN_EL_CIELO` |
| Laboratorio 3D: el número o su palabra quedaban pegados al pelo, la mano de quien señala los tocaba, la palabra iba en singular y el número tapaba la portería | lista del 28 dic (233, 242, 245 a 249, L41, L42 y L55): 119 y 111 | `revisar_textos` mide la cabeza de quien actúa (la de Snow queda más arriba que la del muñeco): `NUMERO_PEGADO_A_LA_CABEZA`, `PALABRA_PEGADO_A_LA_CABEZA`, `MANO_TOCA_NUMERO`, `MANO_TOCA_PALABRA`, `PALABRA_EN_SINGULAR` y `LINEA_NUMERO_TAPA_OBJETO`. En el laboratorio la palabra va arriba del número cuando lo nombra («MUNDIAL 1982») y abajo cuando lo cuenta («2 MILÍMETROS») |
| Laboratorio 3D, tenis: cancha y red fuera de escala, peloteo en péndulo sin que la raqueta tocara la pelota, pelota del tamaño de la cabeza o perdida en el cuadro, raqueta de canto, pelota lisa como de plástico y silla del juez partida | lista del 28 dic (40, 45, 47, 193 a 196, 235, 239, 241, L12, 39, 58 y 185): 119 | `tenis_lab3d.py`: cancha a escala con su red, peloteo que va y viene y gana el protagonista, cámara más alta y del lado de la raya del centro, pelota de fieltro con costura, la misma medida de pelota en todo el Short; reglas `PELOTEO_EN_PENDULO`, `GOLPE_SIN_CONTACTO`, `GOLPE_TAPADO`, `NO_SIGUE_LA_PELOTA`, `PELOTA_CHICA`, `PELOTA_EN_LA_ORILLA` y `RAQUETA_DE_CANTO` |
| Laboratorio 3D, actuación: quien piensa llevaba el puño a la clavícula y se quedaba como foto; todos parados con las piernas abiertas iguales; la misma sonrisa para todo; los ojos no iban a lo que se señala; el actor salía doble | lista del 28 dic (L3, L6, L10, L11, L43, 17, 25, 28 a 31, 34 a 36, 48, 79, 107, 116, 150, 237 y 240): 119 y 111 | `escena_lab3d.pensar`, `senalar` y `_apoyo` con las medidas de quien actúa (`CUERPO`); `actuacion_lab3d.CARAS` (nueve caras por actor, una por acción) y `ojos_a` (la mirada va al balón o a lo que señala, hasta 8 grados); regla `MANO_LEJOS_DE_LA_BARBILLA` |
| Laboratorio 3D: la imagen no enseñaba lo que dice la voz: el taller sin las capas de la cancha ni la medida, nadie regaba la cancha, el marcador sin banderas, la bandera sin año, el cierre sin el «1986» y sin el que queda fuera | lista del 28 dic (L24, L25, L44, L49, 60 a 64, 113, 121, 202, 234, 251, 256 y 257): 119 y 111 | `sets_lab3d.capas` y `_pizarron` (bloque de capas a escala y «2 mm» en el pizarrón), `tenis_lab3d` (riego), `_tablero` (marcador con banderas), bandera al aire con su cifra, `se_va` (el eliminado se va caminando al fondo) y cierre con el balón; regla `PRIMER_CUADRO_VACIO` |
| Guion 119: «unos dos centímetros» de polvo de ladrillo; son de 1 a 2 milímetros | lista del 28 dic (L62); fuentes: página oficial de Roland Garros y ceramics.org | el guion dice «unos dos milímetros» y la cifra «2 MILÍMETROS» (cambia también el Short 2D, que no se había publicado) |
| Guion 111: «el gol cayó al minuto diez» (FIFA lo registra en el minuto 11), el año «1982» junto a «MEX» y el cierre sin su año | lista del 28 dic (L63, L52, L47, 217, 251 y 257) | el guion dice «a los diez minutos» («10 MINUTOS»), la bandera de Argelia lleva «1982 MUNDIAL» y el cierre «1986 MUNDIAL» (cambia también el Short 2D, que no se había publicado) |
| Sports 2D: a quien presenta el balón le caía en la cara la palabra de la cifra | cierre del 111 con «1986 MUNDIAL» (28 dic) | `ilustrado.py`: quien presenta se hace a un lado cuando la escena lleva cifra; prueba en `tests/test_ilustrado.py` |
| Laboratorio 3D: al pasar el control nuevo por toda la cola, 33 de 335 escenas con errores: quien habla frente a la portería se salía del cuadro o quedaba diminuto a media toma; quien señala, piensa o espera se quedaba quieto dos segundos en las escenas largas; las juntas del ladrillo, las nubes y el público contaban como línea detrás de la cabeza; quien bota la pelota llevaba la raqueta de canto y la pelota le tapaba la boca; la primera escena abría sin el objeto o sin el número; el tablero del marcador se pegaba al pelo; la mano que suelta el codo atravesaba la cadera | 28 dic, `python -m sports.lab3d --revisar --cola` con Blender 4.2 | `_se_pierde` y `TALLA` (la cámara descarta la toma donde algo se sale o quien habla mide menos de un quinto del alto), acentos hasta el final en `senalar`, `pensar` y `de_pie`, `sets_lab3d.JUNTA` (junta del ladrillo apenas más oscura), `_es_linea`, `tenis_lab3d.botar` a la cintura con regla `PELOTA_TAPA_LA_CARA`, `abrir_completo`, el tablero 0.35 más arriba y el corte medido a lo largo de toda la toma; pruebas en `tests/test_lab3d.py` |
| Laboratorio 3D: con el pull request de la tarea diaria ya fusionado, el mismo control dejó 3 escenas: la toma a lo largo de la alberca («discos») veía el vacío donde se acaba la tribuna, que corre de un solo lado, y arriba de ella; y a quien señala la Bota de Oro en el Bernabéu le pasaban por la cabeza los anillos de la tribuna (de frente) o el círculo central (desde arriba): el número le quedaba encima en las tomas bajas, las únicas con la cabeza limpia, y la cámara no podía usarlas | 28 dic, `--revisar --cola` con Blender 4.2 sobre el código fusionado: 133 escenas 0 y 2 (`HUECO_EN_EL_CIELO`) y 082 escena 3 (`LINEA_EN_COYUNTURA`) | `alberca_lab3d._cabeceras`: la tribuna da la vuelta por las dos cabeceras y las tres siguen hacia arriba con el color de su última fila; `CIFRA_SOBRE_OBJETO`: el número de quien señala un objeto en su pedestal va a la hondura de la persona y a 5.5 (iba 0.6 más atrás y en 4.75), con aire sobre la coronilla del actor, y la toma baja deja la cabeza contra el cielo; pruebas en `tests/test_lab3d.py` |
| Laboratorio 3D: en la pregunta del tenis la punta de la raya de fondo, con su marca del centro, asomaba por una esquina de abajo el primer segundo del Short (el control decía 0: tocaba dos columnas de siete y era de paso); en el marcador el «1 - 0» había quedado de la mitad del alto de las banderas al darle aire | crítica de diseño del 28 dic sobre las hojas ya corregidas, con los actores: 119, escena 1, y 111, escena 3 | `LINEA_EN_LA_ORILLA` mide tramos (`TRAMO_ORILLA`) y cuenta en el cuadro en que abre el Short; la cámara no acepta esa toma (`AL_ABRIR`) y en la pregunta la raya de fondo queda una unidad más atrás de quien habla (`tenis_lab3d.FONDO_PREGUNTA`): las seis preguntas de tenis de la cola salen en 0 con muñecos y con actores, con la toma baja; en el marcador el guion va cerca de sus números (`ESPACIO_RESULTADO`) y las banderas, un poco más chicas, le dejan el centro (`_tablero`): el resultado ya es tan alto como ellas; pruebas en `tests/test_lab3d.py` |

## Corregidos el 28 dic

| Error | Visto en | Corrección |
|---|---|---|
| Con ropa de fútbol en otro deporte: short y medias en americano y en la alberca | «Agujetas del balón americano» y «Banderitas de la alberca» | `ilustrado.ropa_del_deporte()`; prueba en `tests/test_ilustrado.py` |
| La voz decía «sin red» y se veía el aro con red | «Para qué sirve la red del básquet»; en la cola, 092 (canastas de duraznos) y 079 (lo negro bajo los ojos) | `canasta_sin_red`, `canasta_duraznos` y `pintura_ojos`; regla `VOZ_SIN_DIBUJO` |
| El número o su palabra encima del pelo | «El gigante que ensanchó la zona» («SEGUNDOS» y «2.08 METROS»); en la cola, 103 y otros dos | con cifra, el protagonista va más chico y a la izquierda; regla `TEXTO_TAPA_PELO` |
| El poste de luz pasaba detrás de la marca de agua | «Agujetas» y «Brasil de amarillo» | la torre va a un lado; regla `MARCA_SOBRE_TORRE` |
| La hebilla «de plata» con el centro dorado, la bandera del hoyo saliendo de la cabeza al festejar, las ventanas del gimnasio y las banderitas debajo del subtítulo, y la mano cortada junto a la bandera | «El cinturón», «Catorce palos», «La red del básquet», «Banderitas» y «Brasil» | `ilustrado.py`, vistos en cuadros nuevos |
| Un golpe de volumen de +3.2 dBTP al comprimir el audio (la mezcla iba limitada a -2.5) | «10 historias del futbol de México y Argentina», segundo 325.9 | `enty.render.cuida_pico()` mide el video terminado y, si pasa de -1, comprime otra vez solo el audio; en Shorts y largos de los dos canales; prueba en `tests/test_stories.py` |
| Stories: dormida, Kiki seguía aleteando a toda velocidad | «Kiki no puede dormir» | `estudio.py`: con `dormido` las alas solo respiran |
| Stories: el hongo con dos lunares cortados, la fresa con forma de escudo y el farol como un rectángulo | «El gigante de lunares», «¿Qué quieres soñar hoy?» y «El recado que cambió» | dibujos nuevos en `enty/scene.py` |
| Largos de Stories: el cero junto a un dibujo (se ve uno, no ninguno) | «Más y menos» | `largo.errores` pide el cero sin `item`; prueba en `tests/test_stories.py` |
| Laboratorio 3D, segunda tanda de la lista de SM: el público era el mismo muñeco en cuadrícula, con los cinco colores de la ficha, igual de grande en todas las filas, sin sombra entre fila y fila, tan vivo como quien habla y sentado igual en el festejo; la tierra batida y el pasto, lisos como pintados y con las rayas recién pintadas; el cielo, un degradado con una sola franja de nubes; la red de la portería, una cuadrícula tiesa que se perdía contra la barda, y la portería sin sombra | lista del 28 dic (100, 135, 141, 162 a 164, 167, 169 a 173, 179, 189, 228 y L57): 119 y 111, y las 20 sedes con público | `publico_lab3d.py` (complexión, peinado, prenda y postura de cada quien, tonos apagados, filas más chicas al fondo, asientos vacíos y pasillos; con `festejar`, de pie y con los brazos arriba) y sus siete reglas; `suelo_lab3d.py` (grano, manchas y relieve en el material de la arcilla y del pasto, y rayas gastadas) con `PISO_LISO`; `sedes_lab3d.cielo` (bruma al horizonte y nubes por capas); `futbol_lab3d.porteria` (la red cuelga, cuadro de 12 cm, marco al piso y sombra tendida) con `RED_DE_CUADRICULA`, `RED_SIN_BASE` y `PORTERIA_SIN_SOMBRA`; pruebas en `tests/test_lab3d.py` |

Antes de dar por buena una ficha se compara con fotos o cuadros de video de ese año (miniaturas de YouTube, si no hay otra cosa) y se anota en `referencia`. Lo que sigue diciendo «de memoria» o «sin foto» no se ha podido confirmar: se confirma cuando se use.

## Corregidos el 29 dic

| Error | Visto en | Corrección |
|---|---|---|
| La voz explica la media luna del área y nunca se ve: no había área, punto penal ni media luna | «Para qué sirve la media luna del área»; en la cola, 140 (en 1891 no había punto penal) | `ilustrado.area_penal()` sale con toda portería; `area: "media_luna"` la resalta y `"sin_punto"` quita el punto; regla `VOZ_SIN_DIBUJO` |
| Hablaba del foso con agua y las vallas sin enseñarlos | «Por qué hay agua en la pista» | `foso: true` en `pista`; con `correr` los saltan; regla `VOZ_SIN_DIBUJO` |
| «Van tan pegados» con tres ciclistas separados | «Por qué los ciclistas van tan pegados»; en la cola, 148 | `peloton: true` en `carretera`; regla `VOZ_SIN_DIBUJO` |
| «Los festejaba con una maroma» y solo levantaba los brazos | «Los 38 goles de primera de Hugo Sánchez» | `accion: maroma`; regla `VOZ_SIN_DIBUJO` |
| Al festejar, la mano de uno quedaba sobre el pelo del otro | «Los 38 goles…» y «Por qué se pintan negro bajo los ojos» | lugar y tamaño salen de lo que miden los brazos (`_lugar_festejo`, `_tam_festejo`); prueba en `tests/test_ilustrado.py` |
| El protagonista cambiaba de pantalón largo a short frente al pizarrón; en hockey, rodillas al aire | «Por qué se pintan negro…» y «Por qué los porteros de hockey usan máscara» | la ropa del deporte sale también en `taller` e `hielo`; medias altas en hockey; prueba en `tests/test_ilustrado.py` |
| Las ventanas de la fábrica quedaban debajo del subtítulo | «La camiseta azul…» | bajan 90 puntos |
| Stories: el corazón del final escondido detrás de Lumi | «Lumi se perdió en la nieve» | `estudio.objetos_libres()` y regla `OBJETO_AIRE_TAPADO` |
| Stories: Kiki «camina» en el aire y Tito «escondió la cabecita» con la cabeza de fuera | «Kiki camina como Tito»; en la cola, 126 | con `caminar`, Kiki y Lumi van por el suelo; `escondido: true` en Tito y regla `VOZ_SIN_DIBUJO`; pruebas en `tests/test_estudio.py` |
| Stories: nubes blancas detrás de Nubi, que se confunden con ella | «El saludo que dio la vuelta» y «La piedra que parecía tortuga» | `nubes_libres(nubi=…)` las quita (la que tapa la luna se queda); prueba en `tests/test_estudio.py` |
| Largos de Stories: la nieve era una estrella blanca | «El clima»; en la cola, los dientes de 023 | dibujos `copo` y `diente`; regla `VOZ_SIN_DIBUJO` |
| Laboratorio 3D, tercera tanda de la lista de SM (7, 8, 9, 133, 145 y 146): manos tiesas, con los dedos juntos, paralelos y a la misma distancia, el puño como un bloque y el pulgar sin oponerse | Hojas del 27 dic y video de Roland Garros | `manos_lab3d.FORMAS`: cada falange con su ángulo, los dedos en abanico y el pulgar opuesto; reglas `MANO_TIESA`, `DEDOS_PARALELOS`, `DEDOS_A_LA_MISMA_DISTANCIA`, `PUNO_DE_BLOQUE` y `PULGAR_SIN_OPOSICION`; pruebas en `tests/test_lab3d.py` |
| Laboratorio 3D (4 y 93): la muñeca que lleva la raqueta desviada, y la raqueta pegada a la mano con los dedos del lado contrario | Video de Roland Garros (119) | la raqueta va fija en el puño y se pone donde cae el puño de quien actúa (`tenis_lab3d._con_el_brazo`); reglas `MUNECA_DOBLADA`, `MUNECA_DESVIADA`, `ANTEBRAZO_TORCIDO`, `MUNECA_A_SALTOS`, `PUNO_FUERA_DE_SU_LUGAR` y `MANO_LEJOS_DE_LA_RAQUETA` |
| Laboratorio 3D (147): al sostener el balón con las dos manos la muñeca cambiaba de ángulo de forma poco natural | Video de los partidos a la misma hora (111); con la regla, 22 escenas de 19 guiones de la cola | el agarre era uno solo para todos, con las manos planas en los costados y los codos abiertos: con la actriz la muñeca quedaba de 42 a 85 grados hacia el dorso. `manos_lab3d.sostener_balon` lo escoge para quien actúa |
| Laboratorio 3D (4): las manos de los ciclistas y de quien guía la moto, con la muñeca de 41 a 67 grados hacia el dorso según quién actuara | Control del 29 dic (081, 090, 099, 116 y 125) | `manos_lab3d.en_la_barra`: la palma encima del manubrio y el codo donde la muñeca y el antebrazo caben |
| Laboratorio 3D (4 y 5): al llevar la pelota atrás, la mano del pitcher pasaba pegada al hombro, el codo se cerraba a 16 grados y el brazo daba la vuelta en un cuadro; en la espera el antebrazo iba 56 grados más girado de lo que da, y con la actriz la muñeca se iba 100 grados de más | Control del 29 dic (117, 128 y 136) | la mano sube por delante del hombro hasta junto a la cabeza (`lanzar_lab3d._QUE_LANZA`), la pelota va en la mano (`manos_lab3d.mano_al_lanzar`) y la regla `CODO_CERRADO` vigila el camino |
| Laboratorio 3D: la cámara de quien lanza se iba a 70 pasos para que cupiera el vuelo entero de la pelota, y la persona medía el 4% del alto del cuadro. Venía de la primera tanda (28 dic), que encuadra lo que alguien lleva en la mano; no llegó a ningún video | Hoja del pitcher (117), 29 dic | lo lanzado cuenta hasta que sale (`escena_lab3d._en_la_mano`); regla `PERSONA_LEJOS` |
| Laboratorio 3D (130, 160 y 161): la ropa de los actores era rígida, sin pliegues al doblar la pierna o el brazo, y las arrugas de abajo de las camisetas eran iguales en todos | Hojas del 27 dic y videos de Roland Garros (119) y de los partidos a la misma hora (111) | `pliegues_lab3d` y `ropa_lab3d.arrugar` y `plegar`: pliegues donde el cuerpo se dobla, con la fuerza de la pose de cada cuadro, y la caída de la tela distinta en cada personaje; regla `TELA_SIN_PLIEGUES` |
| Laboratorio 3D: con los pliegues pintados encima de la malla ya levantada, la luz de lado dejaba manchas oscuras en la camiseta blanca. Error de esta misma tanda; no llegó a ningún video | Vista de cerca de los partidos a la misma hora (111), 29 dic | los pliegues solo levantan la malla (`_relieve`, desplazamiento de verdad); prueba en `tests/test_lab3d.py` |
| Laboratorio 3D (97): franja negra entre la orilla del short y el muslo. Se había dado por corregida el 28 dic y volvió con el short de época | Vista de cerca de los partidos a la misma hora (111) y banco de pruebas, 29 dic | dos causas: la pierna del short abierta (ahora cierra con una vuelta de tela, `_fondo`) y la piel del actor alto, que dejaba de dibujarse antes de la orilla (`_a_la_vista`); regla `HUECO_BAJO_EL_SHORT`, que mide contra la piel que sí se dibuja |
| Laboratorio 3D (114 y L21): las manos que cuelgan, metidas de 37 a 72 mm en el short, con un dedo por debajo de la orilla; el actor alto, con el brazo estirado del todo hacia una muñeca que no alcanza, y la actriz, con el brazo separado del cuerpo | Vistas de cerca de los partidos a la misma hora (111), de frente y de lado, 29 dic | el brazo suelto sale del hombro de quien lo actúa y cuelga a plomo junto a su cadera (`A.con_sus_rumbos`, `manos_lab3d.con_sus_hombros`), con la palma hacia su pierna; `actuacion_lab3d.despegar` saca la mano que quede metida, cada cuadro por separado; reglas `MANO_EN_LA_ROPA`, `MANO_A_BRINCOS` y `PALMA_LEJOS_DE_LA_PIERNA` |
| Laboratorio 3D: la primera corrección de la fila 114 sacaba la mano del short y la dejaba flotando 8 cm enfrente del muslo; de frente no se notaba. Error de esta misma tanda; no llegó a ningún video | Vista de lado de esa escena, 29 dic | el brazo gira entero desde el hombro, a lo llano (`manos_lab3d.llano`, `manos_lab3d.sin_doblar`), en vez de empujar la mano derecho hacia afuera del muslo; se mira de frente y de lado |
| El brazo que cuelga brincaba 3 grados de un cuadro al siguiente (2.5 cm en la muñeca): el muñeco abre el brazo de 3 en 3 grados para no chocar con su cadera | Medición cuadro por cuadro de los partidos a la misma hora (111), 29 dic | en el laboratorio se abre justo hasta donde deja de chocar (`manos_lab3d.sin_escalon`); regla `BRAZO_A_BRINCOS` en el control |
| La misma escena del laboratorio elegía a veces otra cámara y salía con el telón de otro estadio: heredaba la carpeta de texturas de un proceso anterior con el mismo número | 3 de unas 29 pasadas de la escena del marcador (111), 29 dic, en la máquina de trabajo; en las de GitHub no pasaba | `escena3d.main` vacía su carpeta de texturas al empezar; prueba `test_cada_escena_empieza_con_su_carpeta_de_texturas_vacia` |
| El control «con el 5.2» seguía midiendo con las medidas del muñeco: las de los actores piden `ENTY_ACTOR_JUGADAS=todos`, y con ellas la cámara puede elegir otra toma que nadie había medido | Búsqueda del error de la carpeta de texturas, 29 dic | se pasa la cola completa con las medidas de los actores; queda escrito arriba cómo se corre cada forma |

Visto el 29 dic y todavía sin corregir: en los largos de Sports las mujeres salen con el muñeco de pelo corto, el Everest con
corredores de pista, números sin palabra y barras con «1/2» («11 mujeres que cambiaron el deporte»); en los largos de Stories, Kiki y
Nubi se enciman en las escenas de cuento («El clima», `largo.colocar_gente` no separa a quienes vuelan); en Shorts de Stories, lo que
se muerde o se carga no va en la mano («La fresa de un bocado»); «38 camisetas» sin camisetas («La camiseta azul…»).

## Corregidos el 30 dic

| Error | Visto en | Corrección |
|---|---|---|
| Laboratorio 3D: con quien lo actúa, el bateador salía sin bate; también se escondían el palo de golf, el de hockey y la raqueta de la jugada de siempre | 12 cuadros de cerca de 128 y medición de la escena, 29 dic | lo que producción cuelga de una mano queda marcado y se vuelve a enseñar con quien actúa; reglas `UTILERIA_SIN_MARCA` (control) y `UTILERIA_OCULTA` (al vestir) |
| Laboratorio 3D: las manos del bateador iban abiertas y el mango les pasaba por la muñeca; del golpe en adelante las muñecas no podían seguir el swing (les faltaban hasta 54 grados); el bate acababa detrás de la espalda y, al festejar, a 12 cm de la mano | 128 y 087, de cerca y medido cuadro por cuadro, 29 dic | swing propio del laboratorio (`sports/bateo_lab3d.py`, `_swing_del_laboratorio`): los puños se cierran sobre el mango, la mano de arriba lo suelta después del golpe y la de adelante se queda con el bate; regla `BATE_JUNTO_A_LA_CARA` |
| Laboratorio 3D: la mano que suelta el bate cruzaba por delante de la cadera; a la actriz le pasaba hasta 6 cm por dentro del pantalón y, al sacarla, daba un brinco de 7 cm. Error de esta misma tanda; no llegó a ningún video | 128 armada como al renderizar, con Rain, 29 dic (`MANO_A_BRINCOS`) | se queda recogida delante del cuerpo mientras termina el swing y baja a colgar cuando el bateador se endereza (`bateo_lab3d.RECOGIDA`, `bateo_lab3d.libra_la_cadera`) |
| Laboratorio 3D: la pierna de adelante del bateador no alcanzaba su pie: flotaba 11 cuadros (hasta 1.3 cm al dar el paso y hasta 2.5 al enderezarse). El swing de producción tiene la misma cuenta | Prueba nueva de las rodillas, 29 dic | `bateo_lab3d.piernas`: la cadera baja 3 cm con el paso y sube solo en la segunda parte del asentado |
| Laboratorio 3D: saltos entre una jugada y la siguiente (los brazos bajaban 154 grados en un cuadro al acabar el tiro de básquetbol; las piernas se juntaban en un cuadro al acabar la patada; quien dispara en hockey aparecía agachado; quien cobró el tiro libre se deslizaba 80 cm) | Control nuevo sobre la cola (120, 088, 114 y 082), 29 dic | la jugada que entra arranca desde donde quedó el muñeco (`_desde_donde_quedo`, `lab3d.empalme`, `_en_guardia`); reglas `PIERNA_A_BRINCOS` y `CUERPO_A_BRINCOS` |
| Laboratorio 3D: al despegar o caer de un brinco la cadera subía o bajaba de golpe (22 cm el tiro de básquetbol, 26 y 37 el portero, 4.3 el festejo); agachado, el muñeco flotaba de 4 a 5 cm; en cada paso de quien corre la cadera subía 6.5 cm en un cuadro | 120, 082, 113 y 093, medidos cuadro por cuadro, 29 dic | `piernas_lab3d.py` (`brinco`, `suspension`, `atajada`, `plantada`, `zancada`) y `lab3d.sin_claves_dobles`; las jugadas de producción se envuelven solo en el laboratorio |
| Laboratorio 3D: quien avienta la pelota frenaba la mano en seco y abría la escena a media atrapada; quien espera para cobrar levantaba el brazo 162 grados en 4 cuadros; al patear, el brazo de atrás saltaba detrás de la espalda | 136 y 082, 29 dic (`BRAZO_A_BRINCOS`) | `_lanza_y_atrapa_sin_cortes` (`manos_lab3d.avienta`), `lab3d.sena`, `lab3d.arranque` y `manos_lab3d.cruza_al_patear` |
| Laboratorio 3D: con las manos en la cintura, las muñecas resbalaban de 7 a 8 cm por la cadera al voltear el torso y el puño quedaba en el aire, de 21 a 49 mm | Guion 105, medido con quien lo actúa, 29 dic | el apoyo es un punto fijo de la cadera (`manos_lab3d.visto_del_torso`) y la mano se arrima a la tela sin pasarse (`manos_lab3d.arrimo`); regla `MANO_LEJOS_DE_LA_CADERA` |
| Laboratorio 3D: en la pregunta que abre cada Short, quien piensa giraba el antebrazo 105 grados de los 85 que puede y, al ocurrírsele la idea, las muñecas saltaban de 3 a 5 cm en un cuadro | La pregunta de 119 y 093, medida con quien la actúa, 29 dic | `manos_lab3d.tocar` (la mano pide lo que su brazo puede) y `manos_lab3d.soltando` (la pose se suelta poco a poco) |
| Laboratorio 3D: el palo del portero de hockey quedaba a 36 mm de la mano de quien lo actúa; los dedos sobre la raqueta o el manubrio cambiaban de forma donde se unen dos pedazos del video | Reglas nuevas del vestir, 29 dic | `manos_lab3d.al_alcance`; la forma de los dedos va en cada cuadro; reglas `COSA_FUERA_DE_LA_MANO` y `DEDOS_A_BRINCOS` |
| Laboratorio 3D: con quien lo actúa, quien nada iba sin goggles (los del muñeco se esconden con él): 46 nadadores de la cola | Censo de la cola, 29 dic; la escena de los tres estilos de 154 armada como al renderizar, 30 dic | quien dobla a un muñeco con goggles los lleva puestos (`escena_lab3d._con_goggles`, `ropa_lab3d.ponerse_goggles`); regla `NADADOR_SIN_GOGGLES` al vestir |
| Laboratorio 3D, control: aviso falso de `PIERNA_A_BRINCOS` en el último cuadro de una escena (un ciclista que pedalea parejo; el último cambio solo tenía un cuadro vecino y la pierna pasaba por el punto muerto) | Control de la cola, guion 148 escena 2, 30 dic; medido cuadro por cuadro | al último cambio le hace de vecino lo que el movimiento traía (`manos_lab3d.traia`); un brinco de verdad al final se sigue marcando (comprobado metiendo uno de 25 grados) |
| Laboratorio 3D: quien juega golf llevaba las manos abiertas a 41 mm del palo, el palo se le perdía detrás de la espalda en cuanto pegaba y un zapato se hundía 29 mm | Control de la cola con actores, guion 160 escena 3, 30 dic; visto en cuadros | el golpe es otro, de medio recorrido, con las dos manos cerradas en el palo y los pies plantados de principio a fin (`golf_lab3d.py`; lo posa `hockey_lab3d._con_el_palo`, el mismo del disparo de hockey). La prueba recorre cuadro por cuadro muñecas, codos y alcance de los tres cuerpos, y que el palo no entre al pasto |
| Laboratorio 3D, control: aviso falso de `MARCA_ENCIMADA` en un campo de golf (un reflector detrás de la marca, donde el fondo son lomas y no hay ninguno) | Control de la cola, guion 160 escena 3, 30 dic | `LAMPARAS` solo queda encendida si el telón de verdad los pinta |
| Laboratorio 3D, control: aviso falso de `PIERNA_A_BRINCOS` al abrir (quien abre la escena ya corriendo, con la pierna de atrás justo en su tope) | Control de la cola, guion 156 escena 4, 30 dic; medido cuadro por cuadro | al primer cambio que se ve le hace de vecino lo que el movimiento venía haciendo (`escena_lab3d._lo_que_venia`); un brinco de verdad al abrir se sigue marcando |
| Laboratorio 3D: la yema de quien señala la bandera acababa encima del «1998» (con muñecos) | Control de la cola del pull request, guion 158 escena 2, 30 dic | la cámara que escoge la toma mira también si una mano toca un texto, con la misma cuenta del control `MANO_TOCA_NUMERO` (`lab3d.toca_el_texto`): esa toma ya no pasa por limpia |
| Laboratorio 3D (159): la piel de quien actúa se veía de plástico: dejaba pasar de 0.37 a 0.39 de la luz que el actor trae bajo la piel (sale 2.6 veces más grande que como se hizo y esa luz se mide en unidades de la escena) y llevaba un brillo largo y parejo | Lista de SM del 28 dic; la pregunta de 119 (Rain) y la de 147 (Snow), cuadro 90 de cerca, 30 dic | `sports/piel_lab3d.py` (`acabar`): la luz bajo la piel a su tamaño, la mitad del brillo, más aspereza y vello fino; regla `PIEL_DE_PLASTICO` al vestir. Lo más claro de la piel pasó de 1.88 a 1.68 veces su mediana (Rain) y de 1.45 a 1.40 (Snow) |
| Laboratorio 3D, control: aviso falso de `MUNECA_DESVIADA` (4.1 grados) con las medidas de quien actúa: el control medía la muñeca que lleva la raqueta contra el antebrazo del muñeco, y quien actúa la lleva con su propio brazo, que cuelga más abierto | Control de la cola con las medidas de los actores, guion 119 escena 3, 30 dic; medido cuadro por cuadro | la muñeca de lo que se lleva se mide contra el brazo con que se puso (`manos_lab3d.rumbos_del_brazo`); la escena da 0 errores con las dos medidas y con las del muñeco los números son los de antes |
| Laboratorio 3D (15): el pelo de las fichas se veía de una pieza: una cáscara de un solo color liso y brillo parejo | Lista de SM del 28 dic; los 12 peinados de cerca, de frente y de atrás, 30 dic | `sports/pelo_lab3d.py` y `fichas_lab3d._material_de_hebras`: hebras que corren por donde van los mechones esculpidos, el surco entre mechones más oscuro y el brillo por hebra; rizados y al ras, mates y con grano; regla `PELO_DE_UNA_PIEZA` al vestir. En tres cuadros seguidos con las 8 muestras de los videos no parpadea |
| Laboratorio 3D: bajo el peinado de la ficha no había cabeza: franja negra en la nuca de todo peinado corto (la cáscara se cortaba 4.5 cm antes de su línea, a 1 cm de la cabeza), orilla dentada detrás de la oreja, y la coronilla del calvo hundida y de color de pelo | Los 12 peinados vistos de atrás, 30 dic; medido contra el molde de la cabeza | el cuero cabelludo de quien lleva peinado de ficha se dibuja (`pelo_lab3d.CUERO`), la cáscara corta baja hasta pasar su línea (`pelo_lab3d.NUCA`) y la orilla del rasurado baja de corrido (`pelo_lab3d.al_ras`); regla `CABEZA_ABIERTA` al vestir. Queda una raya fina donde se juntan la cara y el cuero, que solo se nota de muy cerca |
| Laboratorio 3D: con la persona real del guion (la actúa Snow, que lleva la coronilla 0.43 más arriba que el muñeco), el número grande le pisaba el pelo en todos los cuadros (el «1958» de Pelé, 2 % del alto del cuadro, con el dedo de quien señala tocando el «5»; el «1935» del green, 2.7 %). La cámara probaba 116 tomas y ninguna quedaba limpia; en la rabona probaba las 306 y se quedaba con una que dejaba una línea de la tribuna detrás de la cabeza | Control de toda la cola con las medidas de los actores (152, 100 y 088, escena 1), 30 dic; medido cuadro por cuadro y visto en cuadros fijos antes y después | el número sube solo lo que haga falta para dejarle a quien actúa el aire que la escena le dejaba al muñeco (`lab3d.sube_el_numero`, en `reservar_etiqueta`): 8 % de aire sobre la coronilla en la escena de Pelé, toma limpia al primer intento en las tres. Con muñecos no cambia nada |
| Laboratorio 3D, control: franja ciega en la regla del texto pegado a la cabeza. «Pegado» contaba hasta media cara por debajo de la coronilla y «cara» desde 0.85: un texto que pisaba el pelo entre una y otra no contaba, así que la cámara daba esas tomas por limpias y el control solo marcaba los cuadros de la orilla. Error de la regla del 28 dic | Las mismas escenas, 30 dic | una sola cuenta para la cámara y el control, sin franja (`lab3d.texto_en_la_cabeza`), con su prueba |
| Laboratorio 3D, control: aviso falso de `COSA_FUERA_DE_LA_MANO` con el pitcher de los dos brazos («lo que lleva queda a 57 mm de su mano», en todos los cuadros). Vista de cerca, la pelota va en sus dedos: la regla medía desde la muñeca y la mano de quien actúa es más larga que la del muñeco (102 mm contra 61). El primer arreglo (medir todo el tramo de la muñeca a los nudillos contra la caja de la cosa) no pasó la comprobación al revés: apartando la mano 60 mm de la pelota solo lo vio hacia 2 de 6 lados | 072 escena 1, 30 dic: medidas cuadro por cuadro y tres acercamientos | la mano de quien actúa se mide del centro de la palma, donde va lo que lleva, a la superficie de la cosa (`actuacion_lab3d._a_la_superficie`). Comprobado: la palma queda a 0 mm de la pelota, la escena se viste sin avisos y, apartando la pelota 60 y 100 mm en los rumbos de la mano, la regla la ve hacia cinco de seis lados (el sexto es la pelota metida en la mano, que mide `MANO_TRASPASA`); de lado, 60 mm quedan en el límite (30.5 mm) porque la pelota, de 37 de radio, sigue tocando la mano. En ese acercamiento el antebrazo cruza el guante al juntar las manos: a la distancia de la toma no se ve (cuadros 1, 20 y 45) |
| Laboratorio 3D (105): los zapatos de quien actúa se enterraban en el piso: la suela bajaba de 56 a 196 mm de la persona en las 15 escenas medidas (Pelé 84, la tenista 71, el pitcher 160), al actor alto el pie se le quedaba pegado a la espinilla y quien va en bici llevaba el zapato hundido en el pedal | Lista de SM del 28 dic; la malla del zapato medida cada 6 cuadros en 15 escenas de 7 deportes y 4 cuadros de cerca, 30 dic | `sports/pies_lab3d.py` (`plantar`) y `sports/talla_lab3d.py` (`talla`, `sube_el_tobillo`, `asienta`, `pisa`): quien actúa toma su talla, el tobillo sube lo que mide su zapato, el pie se asienta plano y se posa en el piso que se ve, y de puntas doblan los dedos; quien nada pisa descalza. Reglas `PIE_BAJO_EL_PISO` (control), `ZAPATO_BAJO_EL_PISO`, `ZAPATO_EN_EL_AIRE` y `TALLA_FUERA_DE_MEDIDA` (al vestir) |
| Laboratorio 3D: con el primer arreglo de los pies, el zapato de quien juega golf quedaba sobre una orilla y de 6 a 7 mm en el aire (el muñeco abre las piernas y su pie queda ladeado 13 grados), quien espera la pelota en el béisbol flotaba 5 mm y el talón del actor alto bajaba 3 mm del pasto. Errores de esta misma tanda; no llegaron a ningún video | La misma medición, 30 dic | `talla_lab3d.asienta` (el pie en el piso pierde el ladeo; en patines no), `POSA` (el pie que flota a menos de 6 mm se posa) y `tacon` (el talón de ese zapato es 3 mm más hondo) |
| Laboratorio 3D: con las piernas muy abiertas (el peloteo de tenis, hasta 39.2 grados de ladeo; el bateador, 28.2) el pie apoyado ya no se asentaba y el zapato quedaba sobre una orilla, de 10 a 14 mm en el aire. Error de esta misma tanda; no llegó a ningún video | `ZAPATO_EN_EL_AIRE` en el peloteo de 119 con el actor alto, 30 dic | `talla_lab3d.LADEA`: el pie apoyado se asienta entero hasta 45 grados de ladeo y cada vez menos hasta 65 (censo con muñecos: 3,470 lecturas de pies apoyados, ninguna de más de 39.2). Medido después en 6 escenas: la suela a 0.0 mm del piso en el peloteo (46 lecturas por actor) y con el bateador (56) |
| Laboratorio 3D: quien dispara en hockey llevaba las puntas de los pies 6.5 cm bajo el hielo (el golpe bajo de producción baja la cadera sin doblar el tobillo). Con quien lo actúa no se veía: su zapato se planta aparte | La regla nueva `PIE_BAJO_EL_PISO` al correr toda la cola con Blender 4.2, 30 dic: 4 escenas de 114 y 144; medido cuadro por cuadro | `escena_lab3d._con_los_pies_a_ras` (solo en el laboratorio): las piernas de esa jugada se resuelven contra el piso. La planta queda 5.9 mm sobre el hielo; los dos guiones de hockey, 10 escenas y 0 errores. La jugada de producción no se tocó |
| Laboratorio 3D: la media de quien actúa se dibujaba sobre el zapato: iba toda a 1 cm de la piel desde 3.5 cm del piso y tapaba el cuero (el tenis rojo de la tenista se veía como bota blanca) | Los acercamientos de la fila 105, 30 dic; la regla nueva marca con esa media de 38 a 59 puntos, hasta 8.4 mm, en tres poses | `talla_lab3d.media` (a la vista adelgaza hacia la boca; bajo el cuero va por debajo de él, hasta abajo), `talla_lab3d.prende` y `pesos_de_media` (lo tapado se mueve con el zapato) y `ropa_lab3d._piel_bajo_la_media`. Regla `MEDIA_SOBRE_EL_ZAPATO` (al vestir): 0 en las tres poses; visto en 10 cuadros fijos de cerca |
| Laboratorio 3D: con el primer arreglo de la media, la de Rain no encontraba su zapato y quedaba peor que antes (blanca sobre todo el empeine), y con el segundo, a quien corre de puntas le asomaban bajo la lengüeta la orilla de la media (se cortaba a 2 cm de la boca) y una mancha de piel. Errores de esta misma tanda; no llegaron a ningún video | Acercamientos de 119 y de 123, 30 dic; el primero, rastreado con el lugar de las dos mallas (el cuerpo, oculto en pantalla, seguía en el origen y el zapato a 1.1 m) | `ropa_lab3d._en_su_esqueleto` (dos mallas de un actor se comparan en las medidas de su esqueleto); la media ya no se corta dentro del zapato, lo tapado va con el zapato y la piel de junto al zapato no se dibuja |
| Laboratorio 3D, regla: aviso falso de `MEDIA_SOBRE_EL_ZAPATO` con Rain (de 5 a 11 puntos, hasta 5.2 mm, con las rodillas dobladas): contaba como cuero la calceta que su zapato trae cosida, que ya va teñida con el material de la media. Con ese aviso llegué a cambiar cómo se mueve la media junto a la orilla del zapato; al corregir la regla, el cambio no hacía falta y se quitó. Error de esta misma tanda | La regla nueva contra cinco versiones de la media en tres poses, 30 dic; rastreado punto por punto | lo que el zapato lleva del material de la media es media, no cuero (`ropa_lab3d.media_sobre_el_zapato`) |
| Laboratorio 3D: con el tobillo muy doblado, la media de quien actúa le montaba la orilla del zapato (al actor alto, hasta 16.6 mm por atrás del talón en la patada; a la actriz chica, 14.4). Yo había anotado que la media corregida daba 0: era cierto solo en las tres poses en que la probé | La regla `MEDIA_SOBRE_EL_ZAPATO` corrida en más escenas, 30 dic: 088 (escena 1), 119 (escena 3), 120 (escena 1) y 132 (escena 3); vistas de cerca, la media tapa el cuello del zapato por un lado o por atrás | `ropa_lab3d._el_zapato_empuja` (el cuero empuja la media en cada cuadro, solo hacia adentro, hasta 1.5 mm por debajo de él), `_solo_el_cuero` (para el zapato de Rain, una copia sin su calceta cosida), `talla_lab3d.adentro` (lo que va del todo con el zapato no se empuja) y la malla de la media como su cara de afuera. Regla en 0 en las cuatro jugadas; visto en 18 cuadros fijos de cerca, antes y después |
| Laboratorio 3D, regla: punto ciego de `MEDIA_SOBRE_EL_ZAPATO`. Miraba una sola vez, antes de recorrer los cuadros, si el zapato se dibuja; medida con la escena parada en una toma en que quien actúa no sale, no leía nada y lo daba por bueno. Al vestir no pasaba (las tomas se aplican después), pero la medida que corrí después de armar la escena decía 0 lecturas donde al vestir había marcado 14.4 mm. Error de esta misma tanda | La patada de 132 (escena 3), 30 dic: la protagonista sale del cuadro 1 al 44 y la toma siguiente es del arco; rastreado leyendo en cada cuadro si su media se dibuja | la regla mira en cada cuadro, ya evaluado, si la media y el zapato se dibujan, y solo se salta esos cuadros |
| Laboratorio 3D, cámara: con la talla nueva de quien actúa (fila 105), el «1935» del green quedaba a 3.8 % del alto del cuadro de la cabeza del golfista en los cuadros 38 y 44 (lo menos son 4). Con la talla nueva el número quedó 3 milésimas del alto del cuadro más cerca de la cabeza; antes pasaba por media milésima (4.05 %). La causa: la cámara miraba los textos desde la cuarta parte de la toma (el cuadro 48 de 191) y el control desde la quinta (el 38), y los cuadros peores caían en ese hueco | Control con las medidas de los actores, guion 100 (escena 1), 30 dic; el aire entre el número y la cabeza medido cuadro por cuadro antes y después del cambio de talla | `lab3d.entran_los_textos`: una sola cuenta de desde qué cuadro se miden los textos, para la cámara (`_malas_en_la_toma`) y para el control (`revisar_textos`). La escena da 0 errores y lo menos que queda son 4.2 % |
| Laboratorio 3D (157, 158 y 149): los zapatos, las patas de la mesa, el pedestal, las pelotas y lo que hay sobre el piso se veían recortados sobre él, sin sombra de contacto, y entre los dedos y el balón faltaba profundidad | Lista de SM del 28 dic; cuadros con y sin la sombra de 11 escenas de 9 guiones, 30 dic | `suelo_lab3d.contacto`: el piso, lo que hace de piso, los apoyos y las pelotas se oscurecen junto a lo que los toca, solo para lo que ve la cámara y con 4 rayos (de 2 a 12 % más de render por cuadro); lo pintado a ras del piso deja de dar sombra (`oscurece_de_mas`). Reglas `SIN_SOMBRA_DE_CONTACTO` y `PIEZA_QUE_OSCURECE_EL_PISO`. La ropa no la lleva: probada, moteaba la camiseta blanca |
| Laboratorio 3D, cuatro errores míos al poner la sombra de contacto; ninguno llegó a un video. La escena de la alberca tronaba al armarse (el piso se buscaba también entre lo escondido: «Object 'Plane' has no evaluated mesh data»); los pisos del taller, que van uno sobre otro al mismo nivel, se quitaban la sombra entre sí; las gotas del riego, encogidas a cero antes de salir, contaban como pintura del piso; y el costo del render lo medí a 60 % del tamaño de los videos (de 9 a 12 % más por cuadro) y lo di por bueno: al tamaño de verdad eran de 25 a 49 % | Control de la cola y cuadros de 097, 119 y 152, 30 dic | `pies_lab3d.piso_bajo` no mira lo que no se ve; una pieza «plana» tiene que sobresalir del piso y tener ancho (`suelo_lab3d.oscurece_de_mas`); la sombra se mide solo para lo que ve la cámara (`_solo_a_la_camara`) y con 4 rayos: 2 % más en futbol de noche y cerca de 12 % en la pregunta de tenis, medido al tamaño de los videos, con la máquina libre y cinco lecturas alternadas |
| Laboratorio 3D (148 y 150): quien enseña un balón con las dos manos lo llevaba junto al pecho, donde de frente parecía recargado en la camiseta (no la tocaba: quedaba de 36 a 46 mm de ella), y lo giraba viendo a la cámara: lo miraba al empezar y un momento a media escena | Lista de SM del 28 dic; el cierre de 111 medido con quien actúa y visto en 4 cuadros antes y 8 después, y el básquetbol de 103 y el voleibol de 104 en 3 cuadros cada uno, 30 dic | `manos_lab3d.balon_al_pecho` lo lleva despegado (`DESPEGADO`: 8 cm o más del pecho; con quien actúa queda de 82 a 93 mm de la camiseta del actor alto y de 106 a 118 del top de la actriz, y de 141 a 189 al ofrecerlo) y acorta lo que lo ofrece, para que el brazo llegue a donde llegaba; `ve_el_balon`: lo mira mientras lo gira y ve a la cámara al ofrecerlo y para despedirse, con el balón casi quieto. Reglas `BALON_PEGADO_AL_PECHO` (control; con el balón donde iba lo marca en el cuadro 85, a 3.7 cm del pecho) y `BALON_PEGADO_A_LA_ROPA` (al vestir). Probé antes ponerle sombra de contacto a la camiseta y la descarté: la moteaba. El balón bajo el brazo sigue pegado a la cadera (13 mm), sin cambio |
| Laboratorio 3D (59 y 4): quien señala con el balón bajo el otro brazo doblaba esa muñeca 41 grados con el balón de básquetbol y de 34 a 36 con los de fútbol y voleibol cuando la actúa Rain: el agarre era uno fijo, a la medida del muñeco, y a ella, de brazo más corto, no le alcanzaba. Con los dos balones chicos nada avisaba | Control de la cola con la talla nueva de los actores, 30 dic: `MUNECA_DOBLADA` en 139, escenas 0 y 2; medido en papel con las medidas de cada quien y visto de cerca | `manos_lab3d.sostener_al_costado`: el agarre de siempre si le queda cómodo a quien actúa y, si no, la mano rodea el balón hacia atrás lo menos que haga falta, con el antebrazo por detrás del balón (`RODEA`, `comodo_al_costado`, `claro_del_antebrazo`). El muñeco y el actor alto no cambian. Con Rain ya vestida, su muñeca mide 16.0 grados. Lo mide el control con las medidas de los actores (`MUNECA_DOBLADA`) |
| Laboratorio 3D (114): en la carrera del tiro libre la mano topaba con la cadera, se frenaba dos cuadros y luego la rodeaba (quiebre de 15 a 22 mm en un cuadro) | `MANO_A_BRINCOS` en 082, escena 2, medido paso por paso del vestir, 30 dic | `manos_lab3d.libra_la_cadera`: el brazo se abre desde antes y la mano pasa por fuera |
| Laboratorio 3D (5, 153 y L21): la nadadora llevaba los brazos estirados como palos, porque su muñeca iba a la del muñeco y no la alcanza; en pecho las manos se paraban en seco y en mariposa el brazo giraba 49 grados en un cuadro | `HOMBRO_A_GIROS` y `MANO_A_BRINCOS` en 110 (escena 1) y 154 (escenas 2 y 3), 30 dic; visto en 5 cuadros de crol antes y después | brazos sueltos en los cuatro estilos (`alberca_lab3d._nadar`, `_otro_estilo`) y `manos_lab3d.sin_cruzar` |
| Laboratorio 3D: al estirarse, un brazo giraba sobre sí mismo de 66 a 79 grados en un cuadro. Error de esta misma tanda; no llegó a ningún video | Censo con los actores, 30 dic (120, escena 1) | `brazos_lab3d.recuerdo`: conserva el giro que traía su hombro. La regla ahora mide entre cuadros (`brazos_lab3d.giro_entre`) |
| Laboratorio 3D: en hockey, el palo de quien dispara iba suelto de 4 a 13 cm de su mano, la otra mano no lo tocaba, iba en tenis y de tirantes sobre el hielo, la cola de caballo salía parada como antena y el disco parecía una bola | `COSA_FUERA_DE_LA_MANO` en 114 y 144, 30 dic; visto en cuadros de 114, 144 y 163 antes y después | `tiro_lab3d` y `hockey_lab3d.disparar`, `con_su_palo` y `disco_de_verdad` |
| Laboratorio 3D: en tenis, la raqueta subía a 11 cm del hombro y el brazo giraba de 53 a 55 grados en un cuadro | `HOMBRO_A_GIROS` en 119, escena 3, 30 dic; medido otra vez con la actriz, cuadros 24 a 60: ya no avisa | `manos_lab3d.rodea_el_hombro` y la mano libre suelta de su propio hombro |
| Laboratorio 3D (10, 11, 12, 13 y 49): pantorrilla de una sola curva, rodilla y cuello sin huesos, todos los hombres con el mismo cuerpo, índice delgado | Lista de SM del 28 dic; vistos los dos actores de cerca antes y después, 30 dic | `complexion_lab3d.mueve` y `reparto_lab3d.esculpir` |
| Laboratorio 3D (14): los futbolistas sin nombre compartían cara y peinado, y el rival repetía el de su contrario | Lista de SM del 28 dic; vistas seis caras juntas, 30 dic | `lab3d.SIN_NOMBRE`, `fichas_lab3d.rasgos` (más diferencia de cara, quijada y nariz, con tope) y otro peinado para el rival |
| Laboratorio 3D: al ensanchar la quijada asomaba en el cuello una raya negra (la parte escondida del peinado). Error de esta misma tanda; no llegó a ningún video | Las seis caras vistas de cerca, 30 dic | `pelo_lab3d.hondo`: lo que nunca se ve va 4 cm adentro |
| Laboratorio 3D (26): en todas las escenas los pies quedaban a la misma distancia | Lista de SM del 28 dic; vistas tres escenas, 30 dic | `piernas_lab3d.postura`: cinco maneras de pararse, distinta en cada escena y de quien está junto |
| Laboratorio 3D (37 y 154): la misma expresión en toda la escena, y la de quien sale chico no se entendía | Lista de SM del 28 dic, 30 dic | `lab3d.caras_vivas` (después de 2.8 s la cara pasa un momento a otra y regresa) y `lab3d.exagera` (cejas y boca hasta 1.7 veces más marcadas de lejos) |
| Laboratorio 3D (155 y 156): de día la cara salía pareja y lo blanco sin forma, porque la lámpara principal quedaba del lado contrario al sol | Lista de SM del 28 dic; medido en 111 y 119: el lado del sol era de 1.45 a 2.1 veces el otro y con una mezcla muy cercana a la que quedó, de 1.8 a 2.8 | `lab3d.MEZCLA_DE_DIA` |
| Laboratorio 3D (125, 127, 223 y 224): el marcador flotaba sin poste, en la cancha solo había dos personas, alguien iba parado en el punto de saque y cada escena quedaba en otro lado de la cancha | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | el tablero va en dos postes hasta el piso (regla `MARCADOR_EN_EL_AIRE`), un compañero y un rival llegan caminando (`lab3d.EN_LA_CANCHA`), quien presenta se para junto a la banda (`futbol_lab3d.banda`, `lejos_del_saque`) y el lado no cambia entre escenas seguidas |
| Laboratorio 3D (112, 117, 122, 123 y 218): los uniformes de Alemania, Austria y Argelia no eran los de 1982 | Lista de SM del 28 dic; cuadros de los partidos de Gijón en YouTube, 30 dic | fichas de uniforme por época. Sin escudos ni marcas |
| Laboratorio 3D (118, 174, 175, 177 y 178): estadios sin nombre, muros lisos y orillas vacías | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | `sports/detalle_lab3d.py`: letrero con el nombre, banderas de los países del partido, muros con uso, túneles y piezas en el techo |
| Laboratorio 3D (225 y 226): cuando la voz cuenta el gol de 1982 solo se veía una portería vacía, con red de hoy | Lista de SM del 28 dic; un cuadro de esa portería en junio de 1982 y la crónica de la DFB (centro de Littbarski desde la izquierda, remate de Hrubesch), 30 dic | `lab3d.REDES` y `futbol_lab3d.gol_al_fondo`: techo corto, red que cae hacia afuera y el gol al fondo. El portero no se dibuja |
| Laboratorio 3D (56, 68, 69, 199 y 205): los 2 milímetros no se entendían, las herramientas del taller no se reconocían y las 40 toneladas no decían de qué | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | ladrillo molido sobre su losa y la mano con «así de poquito» (`manos_lab3d.FORMAS`), herramientas con su perfil, piso de tablas distintas y un segundo renglón en la etiqueta («TONELADAS DE LADRILLO», «PARA 20 CANCHAS») |
| Laboratorio 3D (46, 190 y L8): la tercera parte de arriba del cuadro quedaba vacía | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | la persona se asienta más arriba (`lab3d.ASIENTO_ENTERO`); regla `ARRIBA_VACIO` en el control |
| Laboratorio 3D (119, 142, 184 y 191): los números mandaban sobre la acción, eran muy hondos y todos los deportes usaban la misma columna | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | `lab3d.talla_del_numero` y `GRUESO_NUMERO`; el del fondo conserva su talla (`ALTO_NUMERO_LEJOS`) porque a la de una jugada medía el 6 % del cuadro; `lab3d.columna`: una por deporte |
| Laboratorio 3D (2, L7 y L37): de espaldas los tenis eran un bloque de un color, sin suela | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | `ropa_lab3d.suela_aparte`: la suela y la tira del talón van de otro color |
| Laboratorio 3D (22): el tenista y el futbolista pensaban con la misma pose | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | `lab3d.como_piensa`: en la mitad de los deportes una mano sostiene el codo y en la otra mitad cuelga |
| Laboratorio 3D (24 y 95): el festejo era solo de los brazos | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | `piernas_lab3d.cuerpo_del_festejo`: el pecho se abre y se cierra con el puño, los hombros giran y la cadera va al lado contrario con los pies puestos |
| Laboratorio 3D (89): la malla de la red se perdía contra el muro verde | Lista de SM del 28 dic; visto en cuadros fijos con los actores, 30 dic | hilos la mitad más gruesos (`tenis_lab3d.poner_red`) |
| Laboratorio 3D (132, 143 y 230): entre el balón que se lleva bajo el brazo y la cadera quedaba un hueco: parecía colgado de la mano | Lista de SM del 28 dic; visto de cerca en el guion 111 (escena 3), 30 dic | `actuacion_lab3d.arrimar`: el balón se corre hasta descansar en la ropa de quien actúa. Regla `BALON_LEJOS_DE_LA_CADERA` (al vestir). Los dedos ya rodean el balón desde la tercera tanda (133, 145 y 146) |
| Laboratorio 3D (18, 109, 110, 128, 182 y 192): el peso del cuerpo, el reloj verdoso, las miradas entre rivales, las poses centradas y los números de lado | Lista de SM del 28 dic; revisadas otra vez en cuadros fijos de 111 y 119, 30 dic | ya las cubren cambios de las tandas anteriores: `piernas_lab3d.postura`, la carátula neutra con marcas negras, `de_pie` (voltea a ver al rival; `NO_SIGUE_LA_PELOTA` en la jugada), quien presenta va a un lado del cuadro y el número mira siempre a la cámara |
| Laboratorio 3D (lo que faltaba de 162 y 164): la pista de atletismo y la carretera, lisas y con las rayas recién pintadas | Lista de SM del 28 dic; visto en un cuadro de 123 y otro de 148 con los actores, 30 dic | `suelo_lab3d.del_que_se_mueve` y `vestir(con=…)`: el grano se mide desde el piso que corre y va pegado a él. Regla `PISO_LISO` también en `pista` |
| Laboratorio 3D: quien acababa de disparar en hockey se quedaba congelado viendo la portería | `ESCENA_QUIETA` en el guion 114 (escenas 1 y 2), control de la cola del 30 dic; no publicado | `tiro_lab3d.pose`: el peso pasa de una pierna a la otra después del tiro. Con los actores todavía avisaba en la escena 2 (su brazo es más corto): el vaivén va un poco más amplio y la prueba mide a los dos actores desde cualquier momento |
| Laboratorio 3D: quien patina con el disco en hockey quebraba la muñeca de lado, hasta 10.6 grados más de lo que da, y a quien es más bajo se le metía el codo al cuerpo | `MUNECA_DESVIADA` en 114, 144 y 163 con actores, al juntar la mejora diaria, 30 dic; no publicado | `patin_lab3d`: cada cuerpo lleva el palo donde sus manos lo empuñan (largo, lugar, giro del puño y codo de cada uno) y `manos_lab3d.empuna` da el brazo entero; `VAIVEN` limita cuánto sigue el palo al disco. Lo cuidan `MUNECA_DESVIADA`, `BRAZO_ATRAVIESA_CUERPO`, `CODO_AL_REVES` y la prueba `test_quien_patina_lleva_el_palo_sin_quebrar_la_muneca` |
| Laboratorio 3D: cierres con casi un tercio del cuadro vacío arriba | `ARRIBA_VACIO` en los guiones 095 y 096 (escena 4), control de la cola del 30 dic; no publicado | `lab3d.vacias`: la cámara mide el cielo de cada toma y descarta esas |
| Laboratorio 3D: un barrote del ventanal de la fábrica detrás de la cabeza de quien cose, desde cualquier toma | `LINEA_EN_COYUNTURA` en el guion 094 (escena 3), solo con los actores, 30 dic; no publicado | `sets_lab3d.fabrica`: el ventanal va arriba de las cabezas, con ladrillo liso detrás de ellas |
| Laboratorio 3D: el «11» del penal quedaba a 3.9 % del alto del cuadro de la cabeza (lo menos son 4) entre un momento revisado y el siguiente | `NUMERO_PEGADO_A_LA_CABEZA` en el guion 140 (escena 3), solo con los actores, control de la cola del 30 dic; no publicado | `lab3d.cuadros_del_texto`: la cámara mira la toma que escoge en los mismos cuadros que el control |
| Pruebas: una prueba del laboratorio importaba Blender y fallaba donde solo hay Python (el control rápido del pull request) | Pull request 96, 30 dic | las medidas de la cara (`rasgos`) pasan a `lab3d.py`, que no usa Blender |
| El Short explica la rabona y la patada era una cualquiera, sin cruzar la pierna | «Por qué se llama rabona»; en la cola, la Panenka (118), la chilena (129) y la Cuauhtemiña (149) | `accion: rabona`, `chilena`, `panenka` y `cuauhtemina` en `estadio`; regla `JUGADA_SIN_DIBUJO`. En el laboratorio 3D la rabona sale todavía como `patear`; las otras tres ya se ven (31 dic, `jugadas_lab3d`) |
| «Vestía igual que su equipo» y uno de los tres iba de naranja | «Por qué el portero viste de otro color» | al festejar en un lugar de equipo, todos llevan la camiseta del protagonista (`DE_EQUIPO`); prueba en `tests/test_ilustrado.py` |
| «Los más rápidos van en el centro» y el protagonista nadaba en el carril de la orilla | «Por qué los más rápidos nadan en el centro» | el protagonista va en el carril de en medio; prueba en `tests/test_ilustrado.py` |
| Stories: la voz dice que la hojita se cayó y seguía arriba | «La hojita caída de Enty»: el control solo buscaba «caída» | la regla `VOZ_SIN_DIBUJO` busca también «se cayó»; prueba en `tests/test_stories.py` |
| Stories: la hoja que hace de gorrito flotaba sobre la cabeza | «El gorrito de Kiki» | `estudio.HOJA_PUESTA` la baja hasta la cabeza |
| Stories: la piedra era media luna gris y plana | «El hongo rojo» y «La banda de la cueva» | `scene.piedra` con contorno irregular, luz, sombra y grieta |
| Compilación: pico de audio de -0.9 dBTP, arriba del límite de -1 | la compilación de 18 cuentos | `compilacion.armar` pasa el video unido por `cuida_pico` |

## Corregidos el 31 dic

SM, sobre el video de prueba de beisbol: «la mano está vertical y debería estar horizontal y hace que se vea mal. Pero esto hay que
corregirlo hacia todos los deportes». La causa era una sola: el muñeco no tiene muñeca, así que quien lo actúa copiaba su brazo y la mano
quedaba de canto. Todo es del laboratorio 3D (`sports/palmas_lab3d.py`, las cuentas, y `sports/pelota_lab3d.py`, los agarres).

| Error | Visto en | Corrección |
|---|---|---|
| Laboratorio 3D: quien aventaba la pelota de beisbol tenía la mano de canto y la pelota le caía en la muñeca (la palma quedaba a 119 grados de ella); la que bota el balón de básquet, a 70; las pelotas de beisbol y golf que se enseñan, de 47 a 61; la de quien cose balones en la fábrica, de 42 a 50 | 128, 120, 096, 100, 112, 117, 151, 160 y 094 (SM, 31 dic) | Regla nueva `PALMA_NO_VE_LA_PELOTA`, al vestir: mientras una mano toca una pelota, su palma la ve a 45 grados o menos (`palmas_lab3d.TOPE_PALMA`). Al aventarla la palma va hacia arriba y la recibe; al botarla, hacia abajo; la que se enseña descansa en una sola palma, a la altura del pecho |
| Laboratorio 3D: una jugada nueva con pelota podía volver a salir con la mano de canto, porque cada una ponía sus manos por su cuenta | Revisión de los diez deportes (31 dic) | Regla nueva `PELOTA_SIN_PALMA`, en el control: ninguna mano que toca una pelota se queda sin su palma puesta. `pelota_lab3d.a_las_manos` la pone sola en cualquier jugada: busca cuándo la mano toca la pelota y la gira hacia ella, sin pasar de lo que da una muñeca |
| Laboratorio 3D: la pelota de beisbol medía el doble de lo real junto a la mano, y los balones de básquet y voleibol iban crecidos | 128 y 120 (31 dic) | `pelota_lab3d.DE_SU_TAMANO`: con los actores cada una mide lo que mide de verdad junto a quien la lleva (beisbol 0.115, básquet 0.33, voleibol 0.29) |
| Laboratorio 3D: en el tiro de básquet, al subir el balón las manos se le abrían a los lados y lo soltaban 12 cuadros antes de tiempo; en el remate de voleibol, el balón pasaba a unos 15 cm de la mano | 120 y una prueba del remate con el guion 146, cuadro por cuadro (31 dic) | `palmas_lab3d.entre_las_dos`: si el balón va en medio de las dos manos, lo llevan las dos hasta soltarlo. El que se golpea una vez pasa al alcance de quien lo actúa y vuelve a su camino en dos cuadros, para librar la red (`pelota_lab3d._a_su_alcance`) |
| Laboratorio 3D: la medalla, el guante, las copas y la playera se enseñaban con los brazos estirados y las manos juntas debajo del cinturón, y las manos del periódico colgaban abiertas sobre la hoja | 096, 102, 109, 135, 137 y 138 (31 dic) | Lo plano se lleva con una mano en cada orilla, los dedos por delante y el pulgar por detrás (`pelota_lab3d.por_las_orillas`); lo demás, entre las dos palmas y cerradas a lo que mide ahí (`en_las_dos_manos`); el silbato y el disco de hockey, en una palma. Su punta queda abajo de la barba de quien lo lleva, también con Rain, que es más baja (`BAJO_LA_BARBA`, `cabe`) |
| Laboratorio 3D: quienes limpian el hielo tenían las manos cerradas junto al palo de la pala, de 9 a 14 cm, sin agarrarlo | 114, escena 3 (31 dic) | `palmas_lab3d.en_el_mango` busca, con las medidas de cada quien, dónde cierra cada mano sin quebrarse la muñeca, y `hockey_lab3d._empunar_la_pala` lo pone. La pala va más parada y la hoja más cerca de los pies |
| Laboratorio 3D: el guante de beisbol, más ancho del lado del pulgar, quedaba separado de una de las manos que lo enseñan | 151 y 157 (31 dic) | `pelota_lab3d._chueco`: se centra entre las dos manos |
| Laboratorio 3D: `BALON_PEGADO_A_LA_ROPA` avisaba sin razón con manga larga: contaba el puño, que va junto a la mano que lleva el balón | 138 y 155 (31 dic) | `actuacion_lab3d.claro_a_la_ropa` mide solo la playera y el pantalón |
| Voz: las siglas se leían como una palabra («NBA» sonaba «namba», «NFL» «laflus») | SM, 31 dic; en español y en el doblaje en inglés | `sports/pronunciacion.py` cambia el texto que se manda a la voz: letra por letra, salvo las que se leen como palabra (FIFA, NASA). Las siglas nuevas entran solas. Prueba en `tests/test_pronunciacion.py`, que revisa también los guiones en cola |
| Voz: palabras en inglés leídas como si fueran español (strike, foul, home, out) | SM, 31 dic | lista `palabras` de `data/sports/pronunciacion.json`: cómo se le escribe cada una a la voz. El guion y los subtítulos llevan la palabra bien escrita. Una palabra nueva que suene mal se agrega ahí |
| Stories, largos: la palabra escrita no tenía dibujo o salía con otro («Isla» sin nada, «Jugo» con una naranja) | revisión del 31 dic, «El abecedario completo»; en la cola, 19 partes de 018, 024, 026 y 028 | 15 dibujos nuevos en `enty/dibujos.py` (isla, jugo, nariz, tambor, tren, hormiga, jirafa, vaca, zapato, zorro, lobo, mesa, silla, pulpo, leon). Regla `PALABRA_SIN_DIBUJO` |
| Stories: la ranita «suspiró» con una sonrisa enorme | «La ranita espera a su mamá»; en la cola, 110, 133 y 176 | objetos `rana_seria` y `rana_asustada`. Regla `CARA_DE_RANA` |
| Stories: «una, dos, tres» hojitas se contaban como cinco, por las dos hojas de lirio del estanque | «La ranita espera a su mamá»; en la cola, 119 | con `hoja` entre los objetos el estanque sale sin hojas de lirio. Prueba en `tests/test_estudio.py` |
| Sports 2D: el keirin salía en una carretera de campo | «¿Por qué una moto guía a los ciclistas?»; en la cola, 116 y 148 | `velodromo: true` o `"aire_libre"` en `carretera`; `solo: true` quita al grupo cuando alguien rueda solo. La voz que dice velódromo o keirin lo pide (`VOZ_SIN_DIBUJO`) |
| Sports 2D: quien maneja la moto cambiaba de color de piel entre escenas | el mismo Short | usa la semilla del protagonista, igual en todo el Short |
| Sports 2D: la voz explica la pelusa y la pelota de tenis salía lisa | «¿Por qué las pelotas de tenis tienen pelusa?» | la pelota lleva orilla de fieltro y pelitos desde 40 px de radio |

## Corregidos el 1 ene

| Error | Visto en | Corrección |
|---|---|---|
| Sports 2D: el Short trata de algo que nunca sale en pantalla (las uñas pintadas del receptor, la manta plateada, la clavada, la cancha dura verde) | «Por qué los receptores se pintan las uñas», «La manta plateada», «Cuando estuvo prohibido clavar» y «Por qué las canchas del US Open son azules»; en la cola, 110, 113, 117, 120, 126, 127, 132, 136, 143, 145, 150, 157, 161, 171 y 180 | 14 objetos en `sports/utiles.py`, `accion: clavar`, `manta`, `linea: azul` o `verde` en `pista`, `arbitro` con el brazo en alto, `superficie: dura_verde` y `estrellas` en la ficha de un equipo. Regla `TEMA_SIN_DIBUJO` |
| Sports 2D: el líbero «viste de otro color» y vestía igual que los demás | «Por qué el líbero viste de otro color» | `libero: true` con `accion: festejar`; misma regla. Si la voz dice «jugadora», el guion pone `pelo: coleta` |
| Stories: la voz dice que algo sube, salta, se va o respira y el objeto está quieto | «Un abrazo en una hoja», «La estrella que respira» y «¿Cómo se llama la ranita?»; en la cola, 119, 125, 129, 133 y 141 | campo `mueve` (`estudio._mueve`). Regla `SE_QUEDA_QUIETO` |
| Stories: «mitad para ti, mitad para mí» con la manzana entera | «Tito esconde una manzana» | objeto `media_manzana`; regla `VOZ_SIN_DIBUJO` |
| Stories: «dijo desde su casita» con la cabeza de fuera | «Tito no quiere despertar» | la regla de `escondido` busca también «desde su casita» |
| Largos de Stories: «¡Manos!», «¡Pies y panza!» y «¡Sopa!» con una estrella o un corazón de relleno | «Las letras M, P, S y L»; en la cola, 9 partes de 018, 019, 025 y una de 031 | dibujos `mano`, `pie`, `boca`, `ojo`, `sopa` y `tomate`; `PALABRA_SIN_DIBUJO` revisa también los títulos |

## Lo que sigue (para llegar a calidad de película)

- No es un error: en los largos de Sports los números salen solos, sin palabra en español, porque el mismo video lleva el doblaje en inglés
  (SM, 1 ene). No se vuelve a marcar ni a proponer.
- Señas con la mano en el laboratorio 3D (`sena_uno`, `sena_dos`): no se cambian por un balón parecido; la escena va sin objeto hasta que
  existan en 3D. Con el balón, la cámara dejaba una línea del fondo cruzando la cabeza (guion 113, `LINEA_EN_COYUNTURA`).
- Revisión del 1 ene, visto y sin corregir. Stories: Enty «no quiere bañarse» y no se le ve lodo, y la lluvia cae en toda la escena en vez de
  salir de Nubi; Kiki se duerme en el aire; «se estiró largo, larguísimo» es un baile. Sports: la jabalina sale en dos escenas y no se ve caer de plano ni de punta;  Largo «12 apodos del fútbol»: el mismo jugador de verde agua enseña el balón en casi todas las escenas
  aunque la voz hable de un tren, un globo o un águila; hacen falta objetos 3D propios para los largos.
- Revisión del 31 dic, visto y sin corregir. Stories: la voz dice «hasta el camino» y el bosque no tiene camino («Alto, mira y escucha»; en la
  cola, 140 habla del «caminito» de fresas); Kiki empuja a Enty desde muy arriba y el «pedacito» que cae es una manzana entera («Kiki empujó a Enty»);
  en la última escena de «El abecedario completo» Nubi toca el sol y se encima con Lumi; Queso, Waffle, Yoyo y Montaña siguen siendo formas de color.
  Sports: la K del ponche nunca se ve al revés ni en las tribunas; en los trajes de natación no se ven el traje completo ni el que va de la cintura a
  la rodilla; al golf le faltan el búnker de arena y la rampa; las poses de los largos se repiten.
- Revisión del 30 dic, visto y sin corregir. Sports: el del ring nunca enseña el ring ni las cuerdas; en el de los ciclistas faltan la
  caída y el masaje; «por la oscuridad» sale a pleno sol (nueve entradas); el número tapa parte de la canasta de 1891
  (`sedes._springfield`) y Naismith sale con una segunda canasta flotando; en la alberca se ven 3 carriles aunque la voz diga 10. Largo
  de Sports («12 porqués del fútbol»): números sin palabra, barras con años y el mismo jugador para todos. Stories: «sacó una hojita»
  sale como hoja suelta (falta un objeto `brote`) y en el castillo de arena no se ven la gota ni el agujero que hace.

- Revisión del 28 dic: en Stories, lo que la voz dice que se pega o se agarra se queda en el piso («Las manos pegajosas de Enty»: falta
  `lugar: mano`); en Sports, falta una bolsa de palos de golf y la comparación arranca un segundo sin barras.
- Stories (revisión del 27 dic): el corazón no está hecho de piedras; Kiki
  abre los dos ojos cuando la voz dice «con un ojito abierto»; el pico de Kiki roza a Lumi y a la cometa; en los largos, los «puentes»
  del arcoíris salen como corazones. La compilación usa Shorts viejos con errores ya corregidos (sol detrás de la cabeza, marca abajo).
- Sports (revisión del 27 dic): en voleibol, la voz habla de cuatro personas con toallas y se ve un balón, y el piso nunca sale mojado;
  los guantes de boxeo se repiten en todas las escenas; en los largos, curling, esquí y patinaje siguen sin su equipo ni su pista.
- Laboratorio 3D, lista de SM del 28 dic: lo que **no** quedó corregido y sigue en el laboratorio (números de la lista). Modelado del
  actor: la estatura no varía todavía (13); costura y acabado de los demás balones; en el gol de 1982 no se dibuja al portero. De esa lista ya quedaron en la tercera tanda, del 29 y el 30 dic (arriba,
  cada una con su regla): las manos (7, 8, 9, 133, 145 y 146), las muñecas (4, 93 y 147), la ropa (130, 160 y 161), la piel (159),
  el pelo (15), los zapatos que se enterraban (105), las sombras de contacto (157, 158 y 149), el balón junto al pecho (148) y la
  mirada de quien lo enseña (150), los codos, los hombros y los brazos (3, 5, 6, 59, 153 y L21), el tiro libre (114), el cuerpo
  (10 a 14 y 49), los pies (26), las caras (37 y 154) y la luz de día (155 y 156). En la cuarta, del 30 dic, el resto (arriba). La propia lista dice que no
  pudo confirmar a 1080 px: 1, 38, 57, 91, 92, L40 y 208. Se revisaron cuadros fijos y la geometría, no un video completo ni el audio.
  De la segunda tanda (público, piso, cielo y portería) queda: en la toma a ras del piso la sombra de la portería cae hacia
  atrás y casi no se ve (desde arriba sí); el público es un dibujo en el telón: no se mueve durante la toma. De esa tanda se vieron
  cuadros fijos con los actores (119 y 111, y un cuadro de béisbol, atletismo, golf y americano) y se midió que el grano no titila
  en dos cuadros seguidos de la cancha de arcilla (cambia 1 nivel de 255); no se vio un video completo.
  El control de toda la cola corre con muñecos, como en el pull request; con los actores solo se midieron las escenas corregidas y la
  misma escena puede elegir otra toma (la Bota de Oro: desde arriba con muñecos, a ras del piso con actores): la cola
  completa se pasó con actores el 30 dic (355 escenas; 6 con avisos, corregidos y medidos otra vez uno por uno). El 1 ene se volvió a
  pasar (365 escenas) y quedó sin avisos.
- Laboratorio 3D, lo que dejó pendiente la crítica de diseño del 28 dic sobre las hojas corregidas (119 y 111, con actores): en el
  peloteo el «40» va al fondo a propósito (lista, 184: manda el juego), pero sobre el público claro contrasta poco (cerca de
  1.5 a 1): probarlo contra el muro verde; en la pregunta de la raqueta (142, escena 1) el signo «?» pisa la punta de la raqueta;
  `LINEA_EN_LA_ORILLA` solo mira la última franja del cuadro: una raya que cruza el primer plano un poco más arriba (así salía la
  142 antes de alejar la raya de fondo) no la mide todavía; en el cierre del Azteca la orilla del techo queda a la altura del
  cuello de quien presenta el balón (la cámara probó 170 tomas y es la única sin errores). Fuera de la cola (guiones ya
  publicados, que `--cola` no mira), el 033 da dos errores que ya estaban antes de este cambio: `ESCENA_QUIETA` al presentar el
  balón (escena 3) y `MANO_TOCA_NUMERO` en la comparación de 25 contra 11 (escena 5); el mismo caso puede volver con un guion nuevo.
- Laboratorio 3D (27 dic): faltan `estilo: espalda` y las `banderitas` de la alberca; mientras tanto salen los goggles.
- Largos (revisión del 26 dic): en Stories faltan dibujos del cuerpo (cabeza, pies, rodillas y manos salen como estrella, corazón o casa);
  en Sports los datos `general` ya no salen con fútbol, pero tampoco enseñan su deporte: faltan esquís, balón de rugby, raqueta y gallito.
- Stories (revisión del 26 dic): la cola de la cometa es muy corta; la cima de «Yo puedo solito» se ve plana; la pelota «de colores» solo
  lleva azul y amarillo.
- Sports (revisión del 25 dic): la mascota salchicha sale café aunque la voz diga cabeza y cola azul claro; el guante «color piel» sale café;
  el gol olímpico se tira de frente y no desde la esquina; nadie salta con la garrocha y la de metal o fibra se ve igual que la de bambú;
  en la playa juegan con zapatos. El laboratorio 3D ya actúa `accion: lanzar` (27 dic).
- Largos de Sports (revisión del 25 dic): un poste del arco de meta pasa por delante de los corredores.
- Stories (revisión del 25 dic): no hay cara de enojo y «Enojo» se enseña con la triste; el libro queda junto a Tito cuando Enty lo
  abraza; Nubi y Tito no se suben a la hoja-barco.
- Sports (revisión del 24 dic): la zona de strike no se dibuja; el voleibol sostiene un balón donde la voz habla de bolsas de hule;
  en tenis nadie le pega a la pelota con la mano ni con guante; el disco
  de hockey sale negro aunque la voz diga de madera; en los pases de básquet nadie pasa el balón.
- Largos de Sports (revisión del 24 dic): las jugadas del 3D se repiten (festejo y dominadas) y no actúan la voz (la caja de
  zapatos, los botines prestados); un número puede quedar tapado por los brazos de quien brinca.
- Stories (revisión del 24 dic): en los largos los dibujos de «pijama» y «dientes» son un corazón y una estrella; Kiki no llega a
  tocar el girasol cuando la voz dice que toma néctar.
- Stories (revisión del 23 dic): «detrás de la flor» y «bajo el hongo» salen al lado o encima («Lumi se anima a bailar», «¿Dónde
  está el libro de Tito?»); Tito no se mete en su concha ni da vueltas («Tito dice que no») y el trueno no trae relámpago.
- Sports 2D (revisión del 23 dic): el básquet de 1891 sale con tablero moderno y sin balcón («¿Por qué hay tablero en el básquet?»;
  en la cola, 092); el maratón «de noche» sale de día; falta la pelota que rebota del Super Bowl; los ciclistas repiten encuadre.
- Largos de Sports (revisión del 23 dic): curling, esquí y patinaje salen con jugadores de hockey («10 datos de los deportes de invierno»).

- Stories (revisión del 20 dic): en el estanque, los objetos que la voz pone «sobre el agua» salen en el pasto («El barquito
  de Tito»: la hoja y Tito nunca flotan; «La piedrita que saltó más lejos»: las piedras no saltan en el agua). Los objetos ya
  flotan con `lugar: agua` (22 dic); falta que un personaje pueda ir encima.
- Stories (revisión del 22 dic): los girasoles no se agachan ni se levantan («Nubi riega de más»), la lluvia no sale de Nubi y
  una fruta no se puede partir en pedazos («La palabra mágica», «¡Solo queda una fresa!»).
- Sports 2D (revisión del 22 dic): el maratón corre en pista de estadio, no en la calle; en `alberca` casi todas las escenas
  tienen el mismo encuadre.
- Largos de Sports (revisión del 22 dic, «9 datos de los Juegos Olímpicos»): los datos con `deporte: general` salen con balón y
  portería de fútbol.
- Sports 2D (revisión del 21 dic): el festejo sale aunque la voz diga que nadie anotó; faltan buzo, espejo de la antorcha
  y portería con cinta. Ningún control avisa si un Short pasa de 30 s («La primera bici»: 34.8 s).
- Laboratorio 3D: faltan los modelos de `tee`, `monton_arena`, `trofeo_americano`, `balon_1930` y
  `medalla_1968`, las playeras de cada equipo como objeto (`playera_XXX`; mientras tanto salen con lo más parecido,
  `lab3d.parecido`).
- Sports 3D (22 dic): en una `comparacion` de equipos con `gana`, los brazos del equipo que festeja todavía se rozan
  (medido con 9 contra 9 y 5 contra 3; ningún guion en cola se revisó con ese caso en los largos).
- Largos de Sports (3D; revisión del 21 dic, «10 palabras»): balón de fútbol y copa en deportes que no son fútbol.
- Sports 2D: falta el mar abierto (con olas, sin carriles) para historias de natación en el mar.
- Stories, «El hongo paraguas» (19 dic): la voz dice que Tito se mete bajo un hongo grande y el hongo «grande» mide menos
  que Tito; nadie queda debajo. Falta un hongo del tamaño de un paraguas cuando un personaje se refugia bajo él.
- La escena tiene que mostrar lo que dice la voz: el laboratorio 3D ya lo hace en toda la cola (1 ene, 100%, 375 de 375). Los guiones
  nuevos lo bajan: lo que falte cada día lo dice `python -m sports.lab3d --cola`. Todavía sin dibujo si un guion lo pide: el casco de
  americano, trapear y «trabajar» fuera del hielo.
- Laboratorio 3D, de la crítica del 1 ene, sin corregir: en la bandera de noche (176 escena 2) el cielo sale vacío, el «1976» queda a la altura de
  las piernas y quien la señala va pegado a la orilla y toca el asta; la voz habla de una gimnasta y solo se ve la medalla (176 escena 1); en el
  velódromo todos ruedan en la recta: no hay curva ni nadie que se caiga al frenar; quien va adelante en un `peloton` de carretera sigue cortado; quien
  habla de pie (`accion: senalar`) junto a la pista no tiene velódromo y cuenta como faltante.
- Laboratorio 3D, de la crítica del 31 dic, sin corregir: al presentar el balón muy cerca de la cara los ojos se cruzan y el balón tapa el
  dorsal (149 escenas 0 y 4); la `melena` vista desde atrás parece un gorro tejido (118 escena 2); la cola de caballo se levanta al manejar la
  máquina (166 escena 4); la `rabona` sigue sin jugada en 3D (ningún guion de la cola la pide).
- Laboratorio 3D, de la crítica del 30 dic: el hockey usa la portería de fútbol (la de verdad es más chica y de postes rojos), los jugadores van sin casco
  y el rival no lleva número; las cuchillas casi no se ven de frente; cuando la voz nombra a Boonen o a Borg (162 y 163 escena 2) sale el protagonista del Short junto a la bandera.
- Laboratorio 3D, de la crítica del 29 dic: el brazo que nada pasa por encima de la corchera (154); nadando se ve más la gorra que la cara, porque el agua tapa a quien no está respirando; quienes
  raspan el hielo (114) van de manga corta; en `parque` hay una bandera de golf aunque la voz no hable de golf; el control de los pull
  requests mide con los muñecos y no con los actores, así que lo que solo pasa con la cabeza de Snow se busca con
  `ENTY_ACTOR_JUGADAS=todos` y el Blender 5.2.
- Laboratorio 3D, lo que dejaron pendiente las críticas del 21 al 25 dic: los trajes de poliuretano de cuerpo completo no se ven cuando la voz habla de ellos (097); en la playa juegan con tenis (van descalzos); la calceta y la lengüeta del tenis se ven recortadas de cerca y el cuello de la playera suelta sale dentado (27 dic, 107 y 075); la jugada genérica de béisbol con cifra (029) deja
  al personaje chico; en la carrera los corredores no salen de los bloques
  cuando la voz habla de la salida; los estadios son un telón pintado: si la cámara gira mucho se nota que no tienen fondo (27 dic); sin `persona` ni `equipo`, el uniforme
  completo solo existe en fútbol; en las personas con ficha falta la estatura, y entre el cuello y el hombro queda una línea fina
  que se nota en un acercamiento sin playera (Broughton, 066); faltan los peinados `pico`, `largo` y `chongo`.
- Los largos (3D de producción, `escena3d.porteria` y su balón) siguen con la portería chica y el balón de 5 pentágonos: SM los
  vio en el laboratorio el 24 dic. Pasar `futbol_lab3d.porteria` y `texturas_balon` a los largos es un cambio de producción.
- Personaje con piel continua: hecho con Rain (`sports/actor3d.py`) y, en el laboratorio, con Snow. Falta: niños, y revisar en el control la malla del actor además del muñeco.
- Expresiones de cara: hay sonrisa, alegría y asombro fijas por escena y la mirada sigue la cabeza; en el laboratorio además `amable`, `risa`,
  parpadeo y cambios de cara durante la escena, y la mirada va al balón que se enseña mientras se gira (`manos_lab3d.ve_el_balon`)
  y a lo que se señala (`ojos_a`). Falta que la mirada siga al balón en las jugadas.
- Texto grande que no se entiende: en la prueba de béisbol (guion 007) la escena de Costa Rica muestra «CRI». Un niño no
  lee siglas; el número grande debe ser una cifra o una palabra completa corta (o una bandera). Falta la regla que lo
  detecte en el guion antes de producirlo.
