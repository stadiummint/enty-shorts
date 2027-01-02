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

## Laboratorio 3D (sin entrar a los videos)

Pedido de SM (21 dic): seguir mejorando el 3D sin ponerlo en los videos, para dar el salto cuando esté 100% listo. El salto es el
17 de enero de 2027 (SM, 25 dic; calendario abajo).
`sports/lab3d.py`, `sports/escena_lab3d.py`, `sports/sets_lab3d.py` y `sports/modelos_lab3d.py` (cuartos, modelos y la playa), `sports/ropa_lab3d.py` (uniformes, gorra, goggles y pelo),
`sports/futbol_lab3d.py` (portería, balón, tomas y el tiro), `sports/ciclismo_lab3d.py` (la moto, los cascos y las tomas de carretera),
`sports/tenis_lab3d.py` (la raqueta y la pelota a su tamaño, botarla y pegarle), `sports/actuacion_lab3d.py` (manos que agarran, gestos, caras y parpadeo) y `sports/reparto_lab3d.py` (quién actúa a quién) y
`sports/sedes_lab3d.py` (los estadios y lugares reales de `data/sports/sedes.json`; `python -m sports.sedes_lab3d hoja.jpg` los pinta todos), `sports/lanzar_lab3d.py` (el pitcher, el pase y la jabalina),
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
En el peloteo de tenis (`_revisar_peloteo`): `PELOTEO_EN_PENDULO`, `GOLPE_SIN_CONTACTO`, `GOLPE_TAPADO`, `NO_SIGUE_LA_PELOTA`, `PELOTA_CHICA` y
`PELOTA_EN_LA_ORILLA`. Al vestir al actor, `MANO_LEJOS_DE_LA_BARBILLA` (quien piensa lleva el puño a la barbilla). Detrás de la cabeza se mira
el dibujo que de verdad se ve desde la cámara (`_salto_detras`) y solo cuenta como línea lo que sigue derecho a los dos lados (`_es_linea`):
una nube, el público o los ladrillos no. La cámara de quien habla (`dirigir`) mide cada toma con estas mismas reglas antes de elegirla
(`_malas_en_la_toma`, en cinco momentos, y el corte del cuadro a lo largo de toda la toma) y se queda con la primera limpia.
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

La tarea diaria «Laboratorio 3D de Enty Sports» (5:43 PM) hace la hoja de muestra con los actores (una por guion, 4 cuadros por
escena para ver cómo se mueve), la critica con la skill `design-critique` (pedido de SM del 21 dic: «hasta llegar a un nivel
profesional»), corrige lo que salga y avanza la etapa del calendario en la que esté.

### Camino al 17 de enero: los Shorts de Sports pasan a 3D

SM (25 dic): «vamos a dejar que corra un mes de los videos 2D desde que empezó el canal, por mientras sigue puliendo los detalles
para llegando a esa fecha darle con todo a los 3D». El canal empezó el 17 de diciembre de 2026: hasta el 16 de enero todos los Shorts salen en
2D y ningún 3D del laboratorio entra a los videos.

| Fechas | Qué se hace | Está listo cuando |
|---|---|---|
| 25 dic al 2 ene | Lo que falta para que el 3D muestre lo mismo que el 2D, en el orden que da el medidor | `python -m sports.lab3d --cola` da 100% (26 dic: de 69.7% a 84.5%, 262 de 310 escenas; 27 dic: de 86.2% a 94.8%, 308 de 325; 28 dic: de 91.6% a 99.4%, 333 de 335; esa noche la revisión diaria sumó al dibujo `pintura_ojos` y `canasta_duraznos` y quedó en 98.8%, 331 de 335; 29 dic: de 98.6% a 100%, 345 de 345; 30 dic: de 98.6% a 100%, 355 de 355; 31 dic: de 98.9% a 100%, 365 de 365; 1 ene: de 97.3% a 100%, 375 de 375) y `--revisar --cola` da 0. Los guiones nuevos lo bajan: se vuelve a subir el mismo día |
| 3 al 9 ene | Que cada deporte se juegue como ya se juega el fútbol: tomas con corte, manos y objeto que se tocan, uniforme completo. Orden: básquet, béisbol, tenis, atletismo, natación y los demás según cuántos guiones tengan en la cola | cada deporte de la cola tiene su jugada, y un video de prueba completo de tres deportes que no sean fútbol pasa la crítica |
| 10 al 14 ene | Ensayo de un día entero: 7 Shorts en 3D con `sports-prueba-3d.yml`, que no publica, fuera de la madrugada. Se mide cuánto tardan y cuántos pedazos fallan, y se prepara el flujo diario para que un Short que falle en 3D salga en 2D a su hora | los 7 salen completos y caben entre la 1:00 y las 6:15 AM junto con los largos |
| 15 y 16 ene | SM ve los videos del ensayo. Con su visto bueno, el pull request que enciende el 3D se fusiona antes de las 12:30 AM del 17 de enero | SM lo aprueba |

- **Laboratorio de arranque (29 dic):** en 2D, el signo «?» de la escena `pregunta` solo sale cuando la voz pregunta (`ilustrado.planes`, campo `signo`). El 3D lo dibuja siempre (`escena3d.py`, tipo `pregunta`): si el 17 de enero sigue una prueba con apertura que afirma, hay que quitarlo igual antes de encender el 3D.
- **Personas y lugares reales (SM, 26 dic):** desde hoy el 2D dibuja a los deportistas, uniformes, trofeos y estadios de la vida real.
  El 3D tiene que mostrar lo mismo antes del 17 de enero y con las mismas fichas (`reparto.json` y `sedes.json`), no con otras. El medidor
  ya viste a las personas y los equipos (`fichas_lab3d`, 26 dic) y pone el estadio de la `sede` (`sedes_lab3d`, 27 dic: las 24 fichas; una sede
  nueva sin dibujo la detecta `tests/test_lab3d.py`). La máscara de portero y el rival que tira ya se ven (`hockey_lab3d`, 28 dic). Cuenta como faltante lo que todavía no sabe: el casco de americano y el rival en una jugada que no sea `juntos`, la `cuauhtemina` ni las del hockey. La estatura de la ficha no se aplica.
- **Tiempo de máquina:** el Short de prueba del 24 dic (27.8 s) usó 6.7 horas de máquina repartidas en 20. Siete Shorts son unas 47
  horas: cerca de 2 horas y media con las 20 máquinas libres, y a las 3:30 AM empieza el largo. Si el ensayo no cabe, se baja el tiempo por pedazo
  o se produce un día antes; no se quita calidad ni se atrasa un video.
- **Lo que falta en tenis (25 dic, 059):** las manecillas del cronómetro no se mueven en 5 segundos (tampoco en el 111). Ya hay peloteo entre dos
  (27 dic, `tenis_lab3d.peloteo`), raqueta y pelota a escala, alguien que la bota en las cuerdas y el raquetazo de cerca. Lo mismo se busca en los demás deportes.
- **Al encender el 3D** se cambian el mismo día la prueba que prohíbe el laboratorio en los flujos que publican (`tests/test_lab3d.py`), `SPORTS_ESTILO`
  en `sports-diario.yml`, «Volumen y estilo actuales» de `CLAUDE.md`, `GUIONISTA-SPORTS.md`, la tarea diaria del laboratorio y los documentos.
- **Los largos** siguen en su 3D de siempre; pasarles la portería y el balón nuevos espera la decisión de SM.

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
| Dos segundos o más de una persona sin moverse (la escena del año, y quien piensa la pregunta) | 056 escena 1; 051, 052, 053 y 054 escena 0 | `senalar` lleva el balón bajo el brazo y cambia de gesto; `pensar` se acerca y se aleja; igual en `_presenta` (`mecer`) y `_croquet`. Regla `ESCENA_QUIETA` |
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
| El control marcaba `MARCA_ENCIMADA` por un reflector que no existe: en el golf de día no hay lámparas pintadas | 160 escena 3, 30 dic | `LAMPARAS` toma la misma hora del día que el fondo (`AL_AIRE`) |
| La copa de hockey salía como la copa dorada de siempre | 163 escena 3, 30 dic | `trofeos_lab3d.copa_hockey`: de plata, con su barril de anillos grabados |
| El área de 1891 salía con las rayas de hoy, y el penal se tiraba sin punto pintado | 140 escenas 1 a 4 (`area`), 30 dic | `futbol_lab3d.rayas_del_area` (`sin_punto`: la línea de doce yardas de lado a lado; `media_luna`) y `punto_penal` |
| La voz contaba la Cuauhtemiña, la Panenka o la chilena y se veía una patada cualquiera, sin los rivales | 149 escena 2, 118 escena 2 y 129 escena 1, 31 dic | `sports/jugadas_lab3d.py`: el balón va entre los dos pies y salta entre los dos que lo encierran; el portero se avienta antes y el balón entra despacio por el centro; tijera en el aire, cae de espaldas y festeja sentado. `lab3d.reloj_jugada` da el mismo tiempo a la imagen y al sonido (jugada entera y repetición lenta) |
| «Sin pintura se vería el concreto» y quien habla señalaba el aire, sobre hielo blanco | 166 escena 1, 31 dic | `lab3d.hielo` lee la voz (`aparato: concreto`); `hielo_lab3d.sin_pintar`: concreto bajo el hielo, y la pista ya blanca atrás |
| «Le rocían pintura blanca» y se veía a tres personas empujando nieve con pala | 166 escena 2, 31 dic | `hielo_lab3d.pintar`: barra con boquillas, rocío y la franja blanca que va quedando |
| «Un disco negro sobre hielo blanco» y el disco salía contra la tribuna oscura, redondeado como bala de cañón | 166 escena 3, 31 dic | `hielo_lab3d.disco_en_el_hielo`: caras planas y canto grabado, el mismo disco sobre el concreto y sobre el blanco |
| La máquina del hielo no existía en 3D: salía el festejo viejo con «ENTY SPORTS» | 166 escena 4, 31 dic | `accion: maquina` (`hielo_lab3d.alisar`), sin marca, con quien la maneja, el agua que deja y su vapor |
| Pies enterrados en el pasto al quedar sentado o tirado, y la mano de un rival dentro del cuerpo | 129 escena 1, 118 escena 2 y 149 escena 2, en la primera vuelta, 31 dic | los vieron `PIE_BAJO_EL_PISO` y `CUERPOS_SE_ATRAVIESAN`; `jugadas_lab3d._hundidos` apoya los talones |
| Las franjas claras y negras de los balcones del Azteca rayaban la cabeza de quien cobraba el tiro, desde cualquier cámara | 165 escena 1, control del 31 dic (`LINEA_EN_COYUNTURA`) | `sedes_lab3d._estadio`: de día el canto del balcón va a media luz y su hueco no es negro |
| El Short de las bicis de velódromo salía en una carretera de campo, y las bicis «sin frenos» traían sus palancas de freno | 148, las cinco escenas, y 116 (`velodromo`, `solo`), 1 ene | `sports/velodromo_lab3d.py`: madera que sube en el peralte, líneas negra, roja y azul a su medida, barda y público, bajo techo o con cielo; manubrio de pista sin palancas, rueda lenticular y cadena. `solo` quita a los demás. Prueba en `tests/test_lab3d.py` |
| La voz explica «si la rueda gira, los pedales también» y «aguantan con las piernas», y se veía la misma carrera | 148 escenas 0, 2 y 3, 1 ene | `lab3d.velodromo` lee la voz (`aparato`: `sin_frenos`, `pedales`, `piernas`): toma de cerca del manubrio, de la cadena y de las piernas. Los pedales van amarrados a la rueda (`RELACION`) y al frenar bajan de velocidad juntos |
| En el pelotón, a quien va adelante lo cortaba la orilla del cuadro | 148 escena 1, 1 ene | en el velódromo la toma abierta se aleja y caben los cinco (en la carretera sigue igual) |
| «Festejaba con una maroma» y nadie daba la maroma: pensaba junto a un «?» o hacía dominadas | 176 escenas 0 y 3, 1 ene | `jugadas_lab3d.maroma`: se agacha, gira hacia atrás encogido, cae con las rodillas dobladas y levanta el puño, con el balón en la red; luego se repite en cámara lenta y de perfil |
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

Visto el 29 dic y todavía sin corregir: en los largos de Sports las mujeres salen con el muñeco de pelo corto, el Everest con
corredores de pista, números sin palabra y barras con «1/2» («11 mujeres que cambiaron el deporte»); en los largos de Stories, Kiki y
Nubi se enciman en las escenas de cuento («El clima», `largo.colocar_gente` no separa a quienes vuelan); en Shorts de Stories, lo que
se muerde o se carga no va en la mano («La fresa de un bocado»); «38 camisetas» sin camisetas («La camiseta azul…»).

## Corregidos el 30 dic

| Error | Visto en | Corrección |
|---|---|---|
| El Short explica la rabona y la patada era una cualquiera, sin cruzar la pierna | «Por qué se llama rabona»; en la cola, la Panenka (118), la chilena (129) y la Cuauhtemiña (149) | `accion: rabona`, `chilena`, `panenka` y `cuauhtemina` en `estadio`; regla `JUGADA_SIN_DIBUJO`. En el laboratorio 3D la rabona sale todavía como `patear`; las otras tres ya se ven (31 dic, `jugadas_lab3d`) |
| «Vestía igual que su equipo» y uno de los tres iba de naranja | «Por qué el portero viste de otro color» | al festejar en un lugar de equipo, todos llevan la camiseta del protagonista (`DE_EQUIPO`); prueba en `tests/test_ilustrado.py` |
| «Los más rápidos van en el centro» y el protagonista nadaba en el carril de la orilla | «Por qué los más rápidos nadan en el centro» | el protagonista va en el carril de en medio; prueba en `tests/test_ilustrado.py` |
| Stories: la voz dice que la hojita se cayó y seguía arriba | «La hojita caída de Enty»: el control solo buscaba «caída» | la regla `VOZ_SIN_DIBUJO` busca también «se cayó»; prueba en `tests/test_stories.py` |
| Stories: la hoja que hace de gorrito flotaba sobre la cabeza | «El gorrito de Kiki» | `estudio.HOJA_PUESTA` la baja hasta la cabeza |
| Stories: la piedra era media luna gris y plana | «El hongo rojo» y «La banda de la cueva» | `scene.piedra` con contorno irregular, luz, sombra y grieta |
| Compilación: pico de audio de -0.9 dBTP, arriba del límite de -1 | la compilación de 18 cuentos | `compilacion.armar` pasa el video unido por `cuida_pico` |

## Corregidos el 31 dic

| Error | Visto en | Corrección |
|---|---|---|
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
  actor (3, 4, 7 a 15, 49 y 153; 26 y 37); costura y acabado de los demás balones; el tercio de arriba vacío cuando la cámara de tenis
  va baja (46, L8 y 190); el gesto de «así de poquito» con los dedos para el «2» (56 y 199); muñecas (59, 93 y 147); detalles del
  taller (68 y 69); uniformes de época (112, 122, 123 y 218); 117; arquitectura de los estadios (118, 174, 175, 177 y 178); el
  marcador flota sin poste (125); los otros futbolistas (127); 130; manos sobre el balón (133, 145, 146, 148 y 149); los números
  mandan sobre la acción (142 y 184); piel, ropa y pelo del actor (159 a 161); 191; 205; contexto de la escena (223 a 226: la red de
  1982 comparada con las fotos del partido sigue sin fuente). Corregidos a
  medias: 2, L7, 18, 22, 24, 89, 95, 105, 109, 110, 119, 128, 132, 143, 155, 156, 182, 192, 230 y L37. La propia lista dice que no
  pudo confirmar a 1080 px: 1, 38, 57, 91, 92, L40 y 208. Se revisaron cuadros fijos y la geometría, no un video completo ni el audio.
  De la segunda tanda (público, piso, cielo y portería) queda: la pista de atletismo y la carretera todavía no llevan grano (su piso
  se mueve bajo los corredores y el grano tiene que ir pegado a él); en la toma a ras del piso la sombra de la portería cae hacia
  atrás y casi no se ve (desde arriba sí); el público es un dibujo en el telón: no se mueve durante la toma. De esa tanda se vieron
  cuadros fijos con los actores (119 y 111, y un cuadro de béisbol, atletismo, golf y americano) y se midió que el grano no titila
  en dos cuadros seguidos de la cancha de arcilla (cambia 1 nivel de 255); no se vio un video completo.
  El control de toda la cola corre con muñecos, como en el pull request; con los actores solo se midieron las escenas corregidas y la
  misma escena puede elegir otra toma (la Bota de Oro: desde arriba con muñecos, a ras del piso con actores): falta pasar la cola
  completa con actores antes del 17 de enero.
- Laboratorio 3D, lo que dejó pendiente la crítica de diseño del 28 dic sobre las hojas corregidas (119 y 111, con actores): en el
  peloteo el «40» va chico y al fondo a propósito (lista, 184: manda el juego), pero sobre el público claro contrasta poco (cerca de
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
  parpadeo y cambios de cara durante la escena. Falta que la mirada siga al balón.
- Texto grande que no se entiende: en la prueba de béisbol (guion 007) la escena de Costa Rica muestra «CRI». Un niño no
  lee siglas; el número grande debe ser una cifra o una palabra completa corta (o una bandera). Falta la regla que lo
  detecte en el guion antes de producirlo.
