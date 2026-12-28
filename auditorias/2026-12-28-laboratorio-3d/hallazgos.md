# Enty Sports: listado completo de errores del 3D (28 dic 2026)

Revisión de las 10 escenas de muestra del laboratorio 3D (guiones 119 de tenis y 111 de fútbol). Pedido de SM: enlistar cada error, sin corregir, y que el laboratorio corrija todo.

- **321 renglones, 280 errores distintos.** 26 nuevos (233 a 258), 232 de las dos auditorías anteriores y 63 de la lista del 27 dic; 41 de esos 63 repiten uno de las auditorías.
- **Qué se revisó de verdad:** las dos hojas del laboratorio del 27 dic (80 cuadros fijos de 233 × 415 px) y el video de prueba 3D de tenis `3d-de-que-estan-hechas-las-canchas-de-roland-garros.mp4` (1080 × 1920, 912 cuadros): hojas de contacto de los 5 planos, 84 cuadros a resolución completa, diferencia entre cuadros de los 912 y posición de la pelota en 121.
- **Qué no se revisó:** el audio, el Short de fútbol en movimiento (no hay video), las otras 298 escenas 3D y el código.
- Escenas: T1 a T5 = tenis, F1 a F5 = fútbol, en orden. C1 a C4 = los cuatro cuadros de la hoja. Los tiempos «de video» son segundos del Short de tenis completo.

## Hallazgos nuevos (233 a 258)

| № | Escena | Cuadros | Gravedad | Tipo | Hallazgo |
|---|---|---|---|---|---|
| 233 | T1 | C1 a C4 | Baja | Visible | **La cinta de la red corta a la jugadora por la cintura.** La banda blanca de la red coincide con el borde inferior de la blusa en los cuatro cuadros, y la franja clara de la tribuna pasa a la altura del codo. Dos líneas horizontales parten la figura justo en sus articulaciones. |
| 234 | T1 | 0.0 a 0.5 s (video) | Baja | Según el contexto | **El primer cuadro no tiene pelota ni signo de interrogación.** El Short abre con el pedestal vacío y la jugadora en pose neutra, con la mano en la cintura. La pelota aparece a los 0.2 s y el signo a los 0.3 s, los dos creciendo desde un punto. El cuadro 0 es el que se ve detenido antes de que el video empiece a correr. |
| 235 | T2 | C1 a C4 | Baja | Visible | **La raqueta no proyecta sombra.** La cabeza de la raqueta queda a unos centímetros de la arcilla y junto a ella el piso está limpio, mientras piernas y cuerpo sí proyectan su sombra hacia la derecha. En el video a 1080 px tampoco aparece (6.7 y 10.0 s, con el contraste forzado). |
| 236 | T2 | C4 | Baja | Visible | **La línea blanca nace detrás de la pantorrilla.** Al final del plano la línea perpendicular sale justo de detrás de la pierna derecha y sube hasta el muro. Se lee como una prolongación de la pierna. |
| 237 | T3 | C1 y C3 | Baja | Visible | **El brazo tapa la cota del pizarrón.** El antebrazo extendido cruza por encima de la flecha de medida dibujada con gis. La única cota del diagrama queda cortada por el brazo. |
| 238 | T3 | C1 a C4 | Baja | Visible | **El foco es un disco blanco plano.** Dentro de la pantalla roja el foco se ve como un óvalo blanco quemado: sin volumen, sin halo y sin mancha de luz en la pared que tiene detrás. |
| 239 | T3 | C3 y C4 | Baja | Visible | **El frasco azul queda cortado por el borde.** El último frasco de la repisa se sale por el borde derecho durante la segunda mitad del plano. De los cuatro frascos solo se ven tres y medio. |
| 240 | T4 | C1 y C2 | Media | Visible | **Las pestañas sobresalen del contorno de la cara.** Vista de espaldas, la pieza negra de pestañas y ceja asoma fuera del perfil de la cara. A este tamaño se lee como un broche o como la pata de unos lentes. Se confirma en el video entre 18.9 y 19.4 s. |
| 241 | T4 | C2 | Baja | Visible | **La mano del rival descansa abierta sobre el abdomen.** Mientras espera la pelota, el rival tiene la mano izquierda abierta sobre el estómago, con los dedos separados, y la raqueta baja a un costado. No es una posición de espera de tenis. |
| 242 | T4 | C1 a C4 | Baja | Visible | **La cinta de la red tapa la cadera y las manos del rival.** La banda blanca cruza al rival justo por la cadera en los cuatro cuadros. Cuando sostiene la raqueta al frente le oculta las manos y el mango. |
| 243 | T4 | 19.2 a 19.6 s y 20.7 a 21.1 s (video) | Alta | Medido | **La raqueta pasa antes de que llegue la pelota.** En los dos golpes de la protagonista la raqueta cruza la zona de golpe unos 8 a 10 cuadros (0.3 s) antes de que llegue la pelota. La pelota cambia de dirección sola, en el aire, a más de 100 px del aro, cuando la raqueta ya va de salida (cuadros 585 a 587 y 634). No hay un solo cuadro con contacto. |
| 244 | T4 | 18.9 a 21.3 s (video) | Media | Medido | **La pelota va y viene por la misma curva.** Los tres arcos del peloteo llegan a la misma altura (y ≈ 1005 px de 1920) y la vuelta repite la curva de ida: en los cuadros 579 y 593 la pelota está a la misma altura, con 11 px de diferencia. La trayectoria se lee como un péndulo y no como un intercambio. |
| 245 | T5 | C1 a C4 | Media | Según el guion | **La voz habla de regar la cancha y la imagen muestra un festejo.** El guion dice: «Las riegan después de cada partido para que no se vuele. ¿Pasto, dura o ladrillo? Comenta». En los 7.4 s del plano no aparece agua, manguera ni arcilla mojada, y la pregunta de las tres superficies tampoco tiene imagen. |
| 246 | T5 | 22.7 a 23.5 s (video) | Media | Visible en video | **El cierre vuelve a la pose neutra antes de festejar.** T4 termina con el puño arriba, de frente a la cámara. T5 abre con la mano en la cintura y la raqueta abajo, y en 0.2 s salta al festejo con los dos brazos arriba. El festejo se interrumpe y vuelve a empezar. Es la misma pose neutra con la que abre el Short. |
| 247 | T5 | 23.00 a 23.07 s (video) | Media | Visible en video | **El desenfoque de movimiento sale como doble imagen.** En el salto del arranque la cara aparece duplicada, con dos pares de ojos (cuadro 690), y el contorno del cuerpo se repite en el 692. El desenfoque no es continuo: se alcanzan a ver las copias. |
| 248 | Tenis, los 5 planos | 8.4 y 10.8 s en T2; 15.2 s en T3 (video) | Media | Visible en video | **El gesto de señalar se suelta y se repite igual.** En T2 el brazo baja y vuelve a subir dos veces dentro del mismo plano. En T3 baja hasta quedar en pose A y vuelve a señalar exactamente igual. El gesto se lee como un ciclo que se reinicia, no como una acción. |
| 249 | Tenis, los 5 planos | final de T1, T2, T3 y T4 (video) | Baja | Medido | **Todo se detiene unos cuadros antes de cada corte.** En los últimos 3 a 8 cuadros de cada plano la diferencia entre un cuadro y el siguiente cae casi a cero (T1: 149 a 154; T2: 355 a 362; T3: 551 a 558; T4: 680 a 682). Cámara y personaje frenan por completo justo antes de la transición. |
| 250 | F1 | F1 C1 a C4, F2 C3 y C4, F3 C1 a C4 | Baja | Visible | **Los jugadores están parados justo sobre la raya.** En la pregunta, en «1982» y en el marcador, los zapatos caen exactamente encima de la línea blanca. La raya pasa por debajo de las suelas y compite con el poco calzado que se alcanza a ver. |
| 251 | F2 | C1 a C4 | Baja | Según el contexto | **La sede del plano no es la del partido que nombra la voz.** La voz dice que Argelia terminó un día antes que sus rivales. Ese partido fue Argelia contra Chile, el 24 de junio de 1982 en el Carlos Tartiere de Oviedo. El plano pone a un alemán y a un argelino juntos en El Molinón de Gijón. |
| 252 | F2 | F2, F3 y F4, C1 a C4 | Baja | Visible | **La valla perimetral se ve rosa.** La barrera entre el campo y la tribuna sale rosa pálido en los tres planos de El Molinón. No pertenece a la paleta roja y blanca de la ficha de la sede. |
| 253 | F3 | C1 a C4 | Media | Medido | **Los colores de las banderas y del uniforme salen lavados.** En el marcador el rojo alemán mide ≈ #DA6458 y el oro ≈ #D8BD82, con 60 % y 40 % de saturación; el negro sale gris (#4C4742). La camiseta de Austria mide ≈ #D24C3F en la zona iluminada y la ficha del proyecto pide #CF2032: se lee coral, no rojo. |
| 254 | F3 | F2 y F3, C2 a C4 | Baja | Visible | **El techo blanco queda detrás de las caras.** La cubierta y el concreto claros de la tribuna pasan a la altura de la barbilla y los hombros. El alemán, de piel clara y camiseta blanca, pierde contorno contra ese fondo. |
| 255 | F4 | C1 a C4 | Baja | Visible | **La portería nunca se ve completa.** El poste izquierdo queda fuera de cuadro en los cuatro cuadros. Del arco solo se ven el travesaño y, a ratos, el poste derecho. El plano que habla del gol no enseña la portería entera. |
| 256 | F4 | C1 a C4 | Baja | Según el guion | **«Argelia quedó fuera» no tiene imagen.** El guion dice: «El gol cayó al minuto diez, y Argelia quedó fuera». En el plano solo está el alemán señalando la cifra con el balón bajo el brazo. La consecuencia para Argelia no se ve. |
| 257 | F5 | C1 a C4 | Media | Según el guion | **El cambio al Estadio Azteca no se anuncia.** El guion pasa la escena final al Azteca («Desde México ochenta y seis van al mismo tiempo»), pero no hay rótulo, año ni bandera. El espectador solo ve que el estadio cambió, y el jugador sigue con el uniforme de Alemania de 1982. Las revisiones anteriores lo leyeron como un error de continuidad (L1, 152 y 176). |
| 258 | F4 | F4 C1, T4 C1 a C4, F2 C2 y C3 | Baja | Visible | **Los dígitos 3D se enciman.** En «10» el cero tapa el pie del uno; en «40» el brazo del cuatro toca el cero; en «1982» el uno y el nueve se montan. Las cifras pierden el aire entre un dígito y otro. |

## Primera auditoría (1 a 192)


### Anatomía y modelado de personajes

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 1 | Crítico | Los pies de la tenista parecen parcialmente enterrados en el suelo en varias escenas. | Video 1080 px: no se confirma en tenis; zapatos completos y apoyados. |
| 2 | Crítico | Los zapatos de los futbolistas prácticamente desaparecen debajo de las medias. |  |
| 3 | Importante | Los antebrazos presentan cambios de grosor poco naturales al flexionarse. |  |
| 4 | Importante | Algunas muñecas forman ángulos excesivamente pronunciados. |  |
| 5 | Importante | Los codos tienen una deformación angular poco orgánica. |  |
| 6 | Importante | Los hombros de los futbolistas presentan una forma demasiado redondeada y elevada. |  |
| 7 | Importante | Las manos parecen rígidas incluso cuando sujetan objetos. |  |
| 8 | Importante | Los dedos permanecen demasiado juntos y paralelos. |  |
| 9 | Importante | Los puños cerrados tienen una apariencia de bloque. |  |
| 10 | Importante | Las pantorrillas de los futbolistas presentan una curvatura excesivamente uniforme. |  |
| 11 | Detalle menor | Las rodillas carecen de definición anatómica. |  |
| 12 | Detalle menor | Las transiciones entre cuello y hombros son demasiado suaves. |  |
| 13 | Detalle menor | Los personajes masculinos comparten prácticamente la misma estructura corporal. |  |
| 14 | Detalle menor | Existe poca diferenciación facial entre los futbolistas. |  |
| 15 | Detalle menor | El cabello tiene una apariencia de pieza sólida. |  |

### Poses y lenguaje corporal

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 16 | Crítico | La postura de los tenistas durante el intercambio carece de una posición atlética convincente. | Confirmado en video (20.1 a 20.3 s). |
| 17 | Crítico | Los jugadores mantienen las piernas demasiado rectas durante situaciones de juego. |  |
| 18 | Importante | La distribución del peso corporal resulta poco evidente. |  |
| 19 | Importante | La posición de la cadera cambia muy poco respecto a los movimientos de los brazos. |  |
| 20 | Importante | Los hombros y el torso muestran poca rotación en las poses de golpeo. |  |
| 21 | Importante | Los dos futbolistas adoptan posturas prácticamente idénticas. |  |
| 22 | Importante | Las poses de reflexión del tenista y del futbolista siguen el mismo patrón. |  |
| 23 | Importante | Los personajes mantienen los brazos pegados al cuerpo de manera artificial. |  |
| 24 | Importante | La celebración de la tenista transmite poca tensión muscular. |  |
| 25 | Importante | Los personajes presentan escasa asimetría corporal. |  |
| 26 | Detalle menor | La separación entre los pies resulta demasiado uniforme entre distintas escenas. |  |
| 27 | Detalle menor | Las manos libres permanecen en posiciones poco expresivas. |  |

### Expresiones faciales y mirada

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 28 | Importante | La sonrisa permanece presente en situaciones de concentración, incertidumbre y explicación. |  |
| 29 | Importante | La expresión de sorpresa y la de celebración son demasiado similares. |  |
| 30 | Importante | Las cejas presentan poca variedad expresiva. |  |
| 31 | Importante | Los ojos permanecen excesivamente abiertos. |  |
| 32 | Importante | La dirección de la mirada no siempre coincide con el objeto señalado. |  |
| 33 | Importante | En el intercambio de tenis resulta difícil identificar si los jugadores están siguiendo la pelota. |  |
| 34 | Importante | El futbolista sostiene el balón mientras su mirada parece desconectada de este. |  |
| 35 | Detalle menor | Las mejillas mantienen prácticamente el mismo volumen en todas las expresiones. |  |
| 36 | Detalle menor | Las sonrisas presentan una simetría excesiva. |  |
| 37 | Detalle menor | La expresión facial del jugador del fondo resulta difícil de interpretar. |  |

### Tenis — Escena de introducción

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 38 | Crítico | El calzado de la protagonista pierde parte de su geometría visible en el suelo. | Video 1080 px: no se confirma; zapato completo y apoyado. |
| 39 | Importante | La pelota tiene un tamaño exagerado respecto a la cabeza de la protagonista, sin una referencia visual que explique la escala. |  |
| 40 | Importante | La costura blanca de la pelota apenas se distingue. |  |
| 41 | Importante | La mano de la pose pensativa parece apoyarse en el cuello en lugar de la barbilla. |  |
| 42 | Importante | El brazo inferior queda suspendido sin un apoyo corporal convincente. |  |
| 43 | Importante | El signo de interrogación compite visualmente con la protagonista. |  |
| 44 | Detalle menor | El pedestal presenta una superficie excesivamente uniforme. |  |
| 45 | Detalle menor | La pelota tiene un acabado similar al plástico. |  |
| 46 | Detalle menor | La parte superior del encuadre contiene demasiado espacio vacío. |  |

### Tenis — Escena de los 3 milímetros

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 47 | Crítico | En las dos últimas capturas, la raqueta queda prácticamente reducida a una línea roja por su orientación respecto a la cámara. |  |
| 48 | Importante | La protagonista mantiene una postura excesivamente rígida mientras señala. |  |
| 49 | Importante | El dedo índice presenta una silueta demasiado delgada. |  |
| 50 | Importante | La mano elevada pierde definición contra el público. |  |
| 51 | Importante | Los pies quedan cortados por el encuadre en las primeras capturas. |  |
| 52 | Importante | Las líneas de la cancha presentan una intersección en cruz cuya geometría no corresponde claramente al trazado reglamentario de los cuadros de servicio. ([m.itftennis.com](https://m.itftennis.com/media/7223/2025-rules-of-tennis-spanish.pdf#page=39)) |  |
| 53 | Importante | Aparecen sombras aisladas en el extremo derecho de la cancha cuyo origen no se identifica visualmente. | Sigue en el video (10.0 s). |
| 54 | Detalle menor | La raqueta queda demasiado próxima al límite izquierdo del encuadre. |  |
| 55 | Detalle menor | El número 3 presenta reflejos blancos demasiado intensos en sus bordes. |  |
| 56 | Detalle menor | La cifra ocupa una proporción visual considerablemente mayor que la explicación física del dato. |  |

### Tenis — Escena del taller

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 57 | Crítico | Los zapatos vuelven a presentar una aparente penetración con el suelo de madera. | Video 1080 px: no se confirma; el zapato descansa sobre la duela. |
| 58 | Importante | La pelota cambia considerablemente de escala respecto a la escena inicial. |  |
| 59 | Importante | La muñeca de la protagonista adquiere una flexión poco natural al señalar. |  |
| 60 | Importante | La dirección del dedo resulta imprecisa respecto a la capa de la maqueta que aparentemente explica. |  |
| 61 | Importante | La representación de las capas del terreno no conserva sus proporciones físicas. La diferencia real entre la superficie de ladrillo triturado y las capas inferiores es mucho mayor. ([The official site](https://www.rolandgarros.com/en-us/article/roland-garros-2018-diary-day-1)) |  |
| 62 | Importante | Los distintos materiales de la maqueta presentan poca diferenciación de textura. |  |
| 63 | Importante | Las piedras inferiores parecen esferas colocadas en una fila regular. |  |
| 64 | Importante | El contenido escrito en el pizarrón resulta ilegible en las capturas. |  |
| 65 | Importante | El dibujo del pizarrón no comunica claramente la estructura del terreno. |  |
| 66 | Importante | La iluminación de la lámpara tiene poca influencia perceptible sobre los objetos cercanos. |  |
| 67 | Detalle menor | El tablero de herramientas se superpone visualmente con el marco del pizarrón. |  |
| 68 | Detalle menor | Las herramientas presentan un aspecto demasiado simplificado. |  |
| 69 | Detalle menor | Las tablas del piso tienen una textura demasiado uniforme. |  |
| 70 | Detalle menor | La maqueta queda parcialmente recortada en algunos encuadres. | Confirmado en video (12.3 a 13.5 s). |

### Tenis — Intercambio de pelota y 40 toneladas

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 71 | Crítico | La pelota pierde considerablemente su visibilidad respecto a la versión anterior. | Video: la pelota mide ≈ 28 px de 1080 (2.6 % del ancho). |
| 72 | Crítico | En la tercera captura resulta prácticamente imposible localizar la pelota. |  |
| 73 | Crítico | En la segunda captura la pelota se confunde con los colores del público y el hombro del rival. |  |
| 74 | Crítico | Ninguna de las cuatro capturas permite identificar claramente el contacto entre pelota y raqueta. | Confirmado en video: no hay contacto; ver 243. |
| 75 | Crítico | En la segunda captura, la raqueta de la protagonista queda completamente oculta. |  |
| 76 | Crítico | Las posiciones corporales no permiten identificar con claridad el tipo de golpe ejecutado. |  |
| 77 | Crítico | No se distingue una transferencia convincente del peso hacia las piernas de apoyo. |  |
| 78 | Importante | El rival mantiene una posición excesivamente vertical y frontal. |  |
| 79 | Importante | La posición del rival varía muy poco durante el intercambio. | Confirmado en video: inmóvil 1.5 s (21.2 a 22.7 s). |
| 80 | Importante | Las raquetas del jugador del fondo se confunden con su camiseta y sus brazos. |  |
| 81 | Importante | La protagonista termina mirando hacia la cámara mientras la pelota sigue siendo visible dentro del encuadre. | Confirmado en video (21.7 a 22.2 s). |
| 82 | Importante | La última posición de la raqueta presenta una aparente superposición con el pantalón. |  |
| 83 | Importante | La separación visual entre la mano, la empuñadura y el marco de la raqueta es insuficiente. |  |
| 84 | Importante | La red presenta una tensión excesivamente uniforme, sin una caída central claramente perceptible. |  |
| 85 | Importante | La sombra de la red apenas se distingue sobre la cancha. |  |
| 86 | Importante | La superficie no presenta huellas, desplazamientos de tierra ni marcas de juego. |  |
| 87 | Importante | La composición da más protagonismo al número 40 que al intercambio deportivo. |  |
| 88 | Detalle menor | La pelota de la última captura queda demasiado cerca del borde izquierdo. |  |
| 89 | Detalle menor | La malla de la red pierde contraste contra el muro verde. |  |
| 90 | Detalle menor | El color de la camiseta del rival se mezcla parcialmente con el entorno. |  |

### Tenis — Celebración

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 91 | Crítico | El encordado de la raqueta pierde casi toda su visibilidad con la nueva iluminación diurna. | A 1080 px el encordado sí muestra malla. |
| 92 | Importante | La raqueta parece tener el interior vacío en varias capturas. | A 1080 px el encordado sí muestra malla. |
| 93 | Importante | La muñeca que sostiene la raqueta presenta una desviación pronunciada. |  |
| 94 | Importante | La mano libre se confunde con el público. |  |
| 95 | Importante | La celebración presenta poca participación del torso y la cadera. |  |
| 96 | Importante | Los pies quedan parcialmente recortados durante las primeras posiciones. |  |
| 97 | Importante | El borde inferior del pantalón presenta pequeños huecos negros junto a los muslos. |  |
| 98 | Importante | La red y la línea blanca central generan una superposición visual entre las piernas. |  |
| 99 | Detalle menor | La expresión facial de celebración transmite poca intensidad. |  |
| 100 | Detalle menor | La posición del público resulta demasiado homogénea para una celebración deportiva. |  |

### Fútbol — Escena del reloj

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 101 | Crítico | Las dos manecillas del reloj están separadas y no comparten un eje central. | Confirmado con ampliación: ≈ 12 px de separación del centro. |
| 102 | Crítico | Una de las manecillas aparece desplazada hacia la parte superior derecha de la esfera. | Confirmado con ampliación. |
| 103 | Importante | El reloj carece de un mecanismo central visible. |  |
| 104 | Importante | El reloj presenta un apoyo sobre el pedestal poco convincente. |  |
| 105 | Importante | Los zapatos del futbolista parecen penetrar el terreno. |  |
| 106 | Importante | La mano inferior del personaje sobresale lateralmente sin sostener el codo contrario. |  |
| 107 | Importante | La expresión facial no transmite suficiente incertidumbre. |  |
| 108 | Importante | El estadio de esta escena tiene una arquitectura considerablemente diferente a la de las siguientes. | La escena 0 del guion no trae sede. |
| 109 | Detalle menor | El reflejo del reloj presenta una tonalidad verdosa excesiva. |  |
| 110 | Detalle menor | La esfera blanca tiene poco contraste con sus indicadores. |  |

### Fútbol — Mundial de 1982

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 111 | Crítico | El balón presenta un diseño gráfico diferente al Tango España utilizado en el Mundial de 1982. ([Every World Cup ball](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/ball-balls-history\)) |  |
| 112 | Importante | Los uniformes carecen de elementos históricos que permitan reconocerlos con precisión. |  |
| 113 | Importante | Los dos futbolistas presentan una postura corporal prácticamente duplicada. |  |
| 114 | Importante | Las manos parecen incrustarse parcialmente en la zona superior del pantalón. |  |
| 115 | Importante | El balón se superpone visualmente con el pie del jugador alemán. |  |
| 116 | Importante | Los jugadores parecen posar para una fotografía durante toda la secuencia mostrada. |  |
| 117 | Importante | La camiseta y el pantalón verde se fusionan visualmente. |  |
| 118 | Importante | El estadio carece de suficientes elementos arquitectónicos identificables del Mundial de España. |  |
| 119 | Detalle menor | La cifra 1982 presenta una profundidad excesiva respecto a los demás elementos. |  |
| 120 | Detalle menor | La parte inferior del número queda demasiado próxima a la palabra «MUNDIAL». |  |

### Fútbol — Alemania contra Austria

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 121 | Crítico | Las posiciones de ambos personajes repiten prácticamente la escena anterior pese al cambio de rival. |  |
| 122 | Importante | La camiseta austriaca carece de los detalles blancos característicos de los hombros de aquella equipación. ([picture-alliance.com](https://www.picture-alliance.com/en/webseries/non-aggression-pact-of-gijn-w307907)) |  |
| 123 | Importante | El uniforme alemán carece de las franjas y elementos identificativos visibles en el partido histórico. ([picture-alliance.com](https://www.picture-alliance.com/en/webseries/non-aggression-pact-of-gijn-w307907)) |  |
| 124 | Importante | La bandera alemana pierde parte de su franja negra contra el fondo oscuro del marcador. |  |
| 125 | Importante | El marcador aparece suspendido sin una integración física clara con el estadio. |  |
| 126 | Importante | El marcador queda demasiado próximo a las cabezas de los jugadores. |  |
| 127 | Importante | La representación del partido carece de otros futbolistas visibles. |  |
| 128 | Importante | La dirección de las miradas no siempre establece una interacción convincente entre los rivales. |  |
| 129 | Detalle menor | El espacio entre los números del resultado y las banderas es irregular. |  |
| 130 | Detalle menor | Las arrugas inferiores de las camisetas presentan un patrón prácticamente idéntico. |  |

### Fútbol — Minuto 10 y portería

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 131 | Crítico | Existe una línea curva inmediatamente delante de la portería que no corresponde a la geometría reglamentaria de un campo de fútbol. ([IFAB](https://www.theifab.com/es/laws/latest/the-field-of-play/)) |  |
| 132 | Crítico | El balón parece quedar suspendido lateralmente junto a la cadera del futbolista en algunas posiciones. |  |
| 133 | Importante | La mano que sostiene el balón presenta poco envolvimiento y presión aparente. |  |
| 134 | Importante | La red de la portería desaparece parcialmente contra el cielo. |  |
| 135 | Importante | La estructura de la portería presenta poca sombra de contacto con el terreno. |  |
| 136 | Importante | El brazo elevado forma un ángulo demasiado rígido. |  |
| 137 | Importante | El dedo índice se superpone visualmente con el texto. |  |
| 138 | Importante | El travesaño coincide con la cabeza y la mano del personaje en varios encuadres. |  |
| 139 | Importante | La composición «10 MINUTO» presenta una lectura poco natural en español. |  |
| 140 | Importante | El personaje queda recortado a la altura de las pantorrillas. |  |
| 141 | Detalle menor | Las mallas de la portería presentan un patrón excesivamente regular. |  |
| 142 | Detalle menor | El número 10 domina visualmente la escena. |  |

### Fútbol — Balón sostenido con ambas manos

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 143 | Crítico | Las manos presentan una adaptación insuficiente a la superficie esférica del balón. |  |
| 144 | Importante | Algunos dedos parecen penetrar parcialmente la superficie, aunque la resolución impide confirmarlo geométricamente. |  |
| 145 | Importante | Los pulgares no muestran una oposición claramente definida. |  |
| 146 | Importante | La separación entre los dedos permanece demasiado uniforme. |  |
| 147 | Importante | Las muñecas presentan cambios angulares poco naturales entre las posiciones. |  |
| 148 | Importante | El balón parece apoyarse contra el abdomen sin una deformación perceptible de la camiseta. |  |
| 149 | Importante | Falta profundidad en las sombras de contacto entre los dedos y el balón. |  |
| 150 | Importante | La mirada del personaje se aleja del objeto que está manipulando. |  |
| 151 | Importante | El grafismo del balón tiene una apariencia excesivamente geométrica y repetitiva. |  |
| 152 | Importante | El estadio vuelve a cambiar considerablemente de arquitectura. | Viene del guion (sede: azteca); ver 257. |
| 153 | Detalle menor | Los codos presentan una forma demasiado redondeada al flexionarse. |  |
| 154 | Detalle menor | La expresión facial permanece prácticamente idéntica en las cuatro capturas. |  |

### Iluminación, sombras y materiales

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 155 | Importante | La iluminación diurna reduce el contraste de los elementos blancos. |  |
| 156 | Importante | Los personajes presentan una iluminación facial demasiado uniforme respecto a las sombras proyectadas en el suelo. |  |
| 157 | Importante | Las sombras de contacto de los zapatos son insuficientes. |  |
| 158 | Importante | Las sombras de contacto de los objetos pequeños pierden definición. |  |
| 159 | Importante | La piel presenta un acabado plástico. |  |
| 160 | Importante | La ropa tiene una apariencia excesivamente rígida. |  |
| 161 | Importante | Los pantalones carecen de pliegues asociados a la flexión de las piernas. |  |
| 162 | Importante | La tierra batida parece una superficie lisa pintada. |  |
| 163 | Importante | El césped posee poca textura y variación cromática. |  |
| 164 | Importante | Las líneas deportivas tienen una limpieza y uniformidad excesivas. |  |
| 165 | Detalle menor | Los números dorados presentan reflejos similares independientemente del entorno. |  |
| 166 | Detalle menor | Las nubes tienen formas demasiado difusas y repetitivas. |  |
| 167 | Detalle menor | El cielo presenta poca profundidad atmosférica. |  |

### Estadios y público

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 168 | Importante | El público presenta una apariencia de textura plana. |  |
| 169 | Importante | Los espectadores tienen poca diferenciación individual. |  |
| 170 | Importante | Se perciben patrones repetitivos de colores en las gradas. |  |
| 171 | Importante | La distribución de los espectadores es excesivamente regular. |  |
| 172 | Importante | El público mantiene un nivel de detalle demasiado homogéneo entre distintas distancias. |  |
| 173 | Importante | Las gradas presentan escasa profundidad entre filas. |  |
| 174 | Importante | La arquitectura de los estadios resulta demasiado limpia y simplificada. |  |
| 175 | Importante | Los estadios carecen de suficientes elementos distintivos para reconocer inmediatamente sus ubicaciones reales. |  |
| 176 | Importante | La continuidad arquitectónica del estadio de fútbol cambia durante la misma historia. | Dos causas en el guion: escena 0 sin sede y escena 4 en el Azteca; ver 257. |
| 177 | Detalle menor | Los muros perimetrales carecen de variaciones superficiales. |  |
| 178 | Detalle menor | Las estructuras superiores presentan bordes excesivamente uniformes. |  |
| 179 | Detalle menor | La intensidad cromática del público compite con la acción principal. |  |

### Cámara, composición y formato Shorts

| № | Gravedad | Hallazgo | Nota del 28 dic |
|---|---|---|---|
| 180 | Importante | Existe una dependencia excesiva de los planos frontales. |  |
| 181 | Importante | La altura de cámara resulta muy similar entre escenas. |  |
| 182 | Importante | Los personajes permanecen frecuentemente centrados y en posiciones simétricas. |  |
| 183 | Importante | La composición de las escenas sigue una plantilla demasiado repetitiva. |  |
| 184 | Importante | Los elementos informativos tridimensionales ocupan demasiado espacio durante las acciones deportivas. |  |
| 185 | Importante | La pelota de tenis tiene una escala visual insuficiente para su seguimiento en pantalla vertical. |  |
| 186 | Importante | Los personajes pierden parte de las extremidades inferiores en varios encuadres. |  |
| 187 | Importante | Los elementos situados cerca del borde derecho presentan riesgo de quedar cubiertos por la interfaz de Shorts. |  |
| 188 | Importante | Los objetos cercanos al borde inferior presentan riesgo de superposición con subtítulos y descripción. |  |
| 189 | Detalle menor | La separación visual entre personajes y público resulta insuficiente en las escenas diurnas. |  |
| 190 | Detalle menor | La cantidad de espacio negativo superior varía considerablemente entre escenas. |  |
| 191 | Detalle menor | El lenguaje visual del tenis y del fútbol resulta demasiado parecido. |  |
| 192 | Detalle menor | Los cambios de perspectiva de los números tridimensionales generan diferencias de alineación con los textos inferiores. |  |

## Segunda auditoría (193 a 232)

| № | Escena | Tipo | Hallazgo | Nota del 28 dic |
|---|---|---|---|---|
| 193 | T1 | Visible | La pelota parece colgar de la cinta superior de la red por la coincidencia de sus contornos. |  |
| 194 | T1 | Visible | Un elemento negro de la tribuna genera visualmente un segundo punto debajo del signo de interrogación. |  |
| 195 | T1 | Indicio de escala | La línea central parece excesivamente ancha respecto a la altura de la red. |  |
| 196 | T1 | Indicio | No se distingue la terminación en T de la línea de servicio del campo contrario. ([m.itftennis.com](https://m.itftennis.com/media/7221/2025-rules-of-tennis-english.pdf#page=5)) |  |
| 197 | T2 | Según el contexto | Existe una discrepancia documental en el espesor anunciado. Roland-Garros indica 2 mm y otras publicaciones mencionan 3 mm. ([The official site](https://www.rolandgarros.com/en-us/article/behold-the-clay-canvas-at-roland-garros-rg2022)) | Oficial y ceramics.org: 1 a 2 mm; Fox Sports: 3 a 5 mm. |
| 198 | T2 | Visible | El extremo inferior de la raqueta parece descansar sobre la línea blanca de la cancha. |  |
| 199 | T2 | Visible | La medida anunciada carece de una referencia física visible que permita identificar qué se está midiendo. |  |
| 200 | T3 | Según el contexto | Posible inversión del orden de las capas de grava y residuos de carbón en la maqueta. ([The official site](https://www.rolandgarros.com/en-us/article/roland-garros-2018-diary-day-1)) |  |
| 201 | T3 | Visible | La línea de medición del pizarrón parece indicar el diámetro de una pelota. |  |
| 202 | T3 | Visible | El dedo índice se fusiona visualmente con el marco inferior del pizarrón. |  |
| 203 | T3 | Visible | El tablero de herramientas parece descansar sobre la cabeza de la protagonista. |  |
| 204 | T3 | Visible | Las herramientas parecen adheridas directamente a la madera, sin mecanismos de sujeción visibles. |  |
| 205 | T4 | Según el contexto | El rótulo de 40 toneladas resulta ambiguo respecto al material y número de canchas. Roland-Garros indica 1.1 toneladas de arcilla roja por cancha y 1.5 en la central. ([The official site](https://www.rolandgarros.com/en-us/article/roland-garros-2018-diary-day-1)) | El guion verificó 40 t para 20 canchas (Sports Illustrated y We Are Tennis). |
| 206 | T4 | Visible | La pelota coincide exactamente con la cornisa superior del estadio en la primera captura. |  |
| 207 | T4 | Visible | La cinta superior de la red oculta parcialmente el aro de la raqueta del rival. |  |
| 208 | T4 | Visible | El aro de la raqueta de la protagonista parece desprendido del mango en la tercera captura. | Video: la raqueta es sólida; la mano queda tapada por el hombro. |
| 209 | T4 | Indicio de escala | La banda superior de la red ocupa aproximadamente entre el 9 y el 11 % de su altura visible, frente a una proporción reglamentaria máxima cercana al 7 %. Es una estimación sobre la imagen. ([m.itftennis.com](https://m.itftennis.com/media/7221/2025-rules-of-tennis-english.pdf#page=5)) |  |
| 210 | T5 | Según el contexto | El rival deja de aparecer al comenzar la celebración, generando una posible discontinuidad espacial. | Confirmado en video: el rival no aparece en T5. |
| 211 | T5 | Según el contexto | Los pies cambian de posición respecto a la línea central entre el intercambio y la celebración, sin que las capturas permitan identificar la transición. |  |
| 212 | T5 | Visible | Ambas rodillas se desplazan visualmente hacia el mismo lado respecto a los tobillos. |  |
| 213 | T5 | Visible | El borde superior de la tribuna atraviesa visualmente el punto de agarre de la raqueta. |  |
| 214 | F1 | Visible | Los nudillos del futbolista se fusionan visualmente con la mandíbula y el cuello. |  |
| 215 | F1 | Visible | La línea curva del césped genera un segundo apoyo aparente debajo del reloj. |  |
| 216 | F1 | Visible | El aro metálico superior del reloj pierde parte de su contorno contra los espectadores. |  |
| 217 | F2 | Visible | El equipo de uniforme verde queda sin identificación visual explícita. | Ficha ALG-1982 del proyecto: verde, cuello y mangas blancos, pantalón verde, calceta roja. |
| 218 | F2 | Según el contexto | Si representa a Argelia, faltan los paneles blancos laterales presentes en las fotografías del partido. ([The Independent](https://www.independent.co.uk/sport/football/international/on-this-day-in-world-cup-history-algeria-shock-the-world-16-june-1982-2001385.html)) | No comparé con fotos del partido. |
| 219 | F2 | Visible | Aparece una pequeña muesca clara en el cabello del jugador de verde en la segunda captura. |  |
| 220 | F2 | Visible | Las mangas blancas se fusionan con la cubierta del estadio, perdiendo parte de la silueta de los hombros. |  |
| 221 | F3 | Visible | El espacio interior del cero del marcador se reduce aproximadamente a un píxel, haciendo que parezca una pieza maciza. |  |
| 222 | F3 | Visible | Aparece una sombra rectangular sobre el césped detrás del jugador austriaco, aparentemente procedente del marcador flotante. |  |
| 223 | F3 | Según el contexto | Si se representa un saque de centro, ambos rivales están demasiado cerca del balón para una reanudación reglamentaria. ([downloads.theifab.com](https://downloads.theifab.com/downloads/reglas-de-juego-202627-paginas-individuales?l=de\#page=106)) |  |
| 224 | F3 | Según el contexto | La inclinación de la línea del campo se invierte entre las primeras capturas de las dos escenas consecutivas, generando una posible discontinuidad de cámara. |  |
| 225 | F4 | Según el contexto | Si se pretende recrear el gol histórico, ninguna captura representa el centro ni el remate de Hrubesch. ([dfb.de](https://www.dfb.de/news/detail/sieg-gegen-oesterreich-kein-grund-zur-freude-185426/)) |  |
| 226 | F4 | Según el contexto | La geometría rectangular de la red y sus soportes difiere de la portería documentada en las fotografías del encuentro. ([sport1.de](https://www.sport1.de/news/fussball/wm/2025/06/die-schande-von-gijon-dieser-skandal-verfolgt-deutschland)) |  |
| 227 | F4 | Visible | La mano libre pierde su silueta al coincidir con la cuadrícula de la portería en la tercera captura. |  |
| 228 | F4 | Visible | El extremo inferior de la red se fusiona visualmente con la valla perimetral del estadio. |  |
| 229 | F5 | Visible | Una de las palmas queda completamente oculta detrás del balón, provocando una apariencia de sujeción unilateral. |  |
| 230 | F5 | Visible | El contorno superior del balón desaparece parcialmente contra la camiseta blanca. |  |
| 231 | F5 | Visible | El escorzo del brazo en la segunda captura produce un acortamiento anatómico aparente. |  |
| 232 | F5 | Visible | Las divisiones de la cubierta del estadio parecen salir lateralmente de la cabeza del futbolista a la altura de las orejas. |  |

## Lista del 27 dic (L1 a L63)

«=» es el mismo error que ese número de las auditorías; «~» es parecido.

| № | Escena | Gravedad | Hallazgo | Equivale a | Nota del 28 dic |
|---|---|---|---|---|---|
| L1 | Sistema | Alta | El estadio cambia dentro del mismo Short de futbol. La #0 sigue en el estadio anterior (muro azul, público oscuro), las #1 a #3 usan el de gradas rojiblancas y la #4 parece otro (techo gris a rayas, gradas naranjas de tres niveles). | = 108, 152, 176 | Dos causas en el guion: escena 0 sin sede y escena 4 en el Azteca; ver 257. |
| L2 | Sistema | Media | Las 10 escenas usan el mismo movimiento de cámara, una órbita lenta con ligero alejamiento. | ~ 180, 181, 183 | Confirmado en video en los 5 planos de tenis. |
| L3 | Sistema | Media | El cuerpo no cambia de pose en los 4 cuadros (4 a 5 s) en tenis #0 y #1 y en futbol #0, #1 y #2. En tenis #4 y futbol #4 queda fijo desde el segundo cuadro. | ~ 79, 116, 154 | Confirmado en video: T1 fija 4.2 s; T5 sostiene el festejo 6.7 s. |
| L4 | Sistema | Media | Hay objetos clave bajo la interfaz de Shorts o pegados al borde. El pedestal con pelota llega al 92 % del ancho (tenis #0), el cronómetro al 98 % (futbol #0), y balón y pies caen entre 87 % y 97 % del alto (futbol #1 y #2). | = 187, 188 |  |
| L5 | Sistema | Media | Los rótulos 3D flotantes parecen proyectar sombra en el piso. Hay una mancha ovalada suelta junto al muro en tenis #1 a 3.5 y 4.8 s, y posiblemente otra al fondo en futbol #1. | = 53; ~ 222 |  |
| L6 | Sistema | Baja | Posturas simétricas y rígidas, con piernas abiertas iguales, rodillas bloqueadas y brazo totalmente recto al señalar (tenis #1 y #2, futbol #3). | = 17, 25, 48 |  |
| L7 | Sistema | Baja | Pies y calzado muy pequeños respecto a la pierna en todos los personajes. | ~ 2 |  |
| L8 | Sistema | Baja | Tercio superior vacío en tenis #0 y #4; en la #4 antes lo ocupaba la torre de luces. | = 46; ~ 190 |  |
| L9 | T1 | Media | El "?" naranja pierde contraste porque su mitad inferior cae sobre público naranja. | ~ 43 |  |
| L10 | T1 | Media | En la pose de pensar la mano no llega a la barbilla, queda en clavícula y pecho. Al futbolista sí le llega. | = 41 |  |
| L11 | T1 | Baja | La mano izquierda no sostiene el codo, queda extendida al costado. | = 42 |  |
| L12 | T1 | Baja | La pelota del pedestal es del tamaño de la cabeza y la pelota en juego de la #3 es diminuta. | = 39, 58, 185 |  |
| L13 | T1 | Baja | La red lleva banda blanca también abajo y la correa central se ve tan gruesa como un poste. | ~ 209 | Confirmado a 1080 px. |
| L14 | T1 | Baja | No se ven postes de red, silla de juez ni pasillos de dobles. El lugar se reconoce solo por la arcilla y el muro verde. | ~ 175 |  |
| L15 | T2 | Alta | Las líneas forman una cruz completa y una llega hasta el muro. En una cancha de tenis las líneas solo se unen en T o en esquina. | = 52 |  |
| L16 | T2 | Media | Pies cortados por el borde inferior a 0.7 y 2.1 s. | = 51 |  |
| L17 | T2 | Baja | Raqueta cortada por el borde izquierdo a 0.7 s. | = 54 |  |
| L18 | T2 | Baja | Vista de canto, el encordado se lee como placa blanca opaca (0.7 y 2.1 s). | ~ 47, 92 | A 1080 px el encordado sí muestra malla. |
| L19 | T2 | Baja | La línea del techo de la tribuna pasa justo detrás de la cabeza. |  |  |
| L20 | T3 | Alta | Lleva mallas grises largas; en las otras cuatro escenas trae short. |  |  |
| L21 | T3 | Alta | A 5.9 s queda en pose A, con los brazos separados del cuerpo y las muñecas colgando. |  | Video: aparece a los 15.2 s, entre dos ciclos de señalar; ver 248. |
| L22 | T3 | Alta | El bloque de capas, que es el objeto del plano, sale cortado por el borde derecho hasta 4.2 s y arrinconado abajo a la derecha. | = 70 | Confirmado en video (12.3 a 13.5 s). |
| L23 | T3 | Media | El pizarrón conserva el diagrama de la pelota (círculo con flecha de diámetro) y ya no corresponde al bloque. | = 65, 201 |  |
| L24 | T3 | Media | Señala hacia el bloque pero la mano queda sobre el marco del pizarrón; no se sabe a qué apunta (0.8 y 4.2 s). | = 60, 202 |  |
| L25 | T3 | Baja | Vista desde arriba, la tapa roja se lee casi tan gruesa como la caliza blanca; el bloque no comunica que la capa mida milímetros. | = 61 |  |
| L26 | T3 | Baja | El tablero de herramientas se encima sobre la esquina del pizarrón. | = 67 |  |
| L27 | T3 | Baja | La jugadora casi no proyecta sombra en el piso y el banco sí. La lámpara encendida no ilumina ni genera sombras. | = 66; ~ 157 |  |
| L28 | T3 | Baja | Mano derecha con la palma al frente y los dedos abiertos, sin posar (0.8 y 2.5 s). | ~ 27 |  |
| L29 | T3 | Baja | El borde del pizarrón queda tangente a la cabeza a 2.5 s. | = 203 |  |
| L30 | T3 | Baja | Pelota, bloque y herramientas sin sombra de contacto. | = 158 |  |
| L31 | T4 | Alta | La pelota en juego ocupa cerca del 2 % del ancho y se pierde contra el público; antes ocupaba el 3 %. A 2.8 s no aparece en cuadro. | = 71, 72, 185 | Video: ≈ 28 px de 1080 (2.6 % del ancho). |
| L32 | T4 | Media | Al rival no se le ve sombra y sus pies van en punta; se lee flotando. |  | Confirmado a 1080 px (20.0 s). |
| L33 | T4 | Media | El rival repite la misma pose a 2.8 y 3.9 s y no reacciona al punto. | = 79 | Confirmado en video: 1.5 s inmóvil. |
| L34 | T4 | Media | A 3.9 s ella festeja con el puño y la cara queda neutra. | ~ 99 |  |
| L35 | T4 | Baja | A 0.6 s la raqueta del rival queda cortada por el borde derecho. |  |  |
| L36 | T4 | Baja | Los dos están a pocos metros, pegados a la red, haciendo golpes completos de fondo. |  |  |
| L37 | T4 | Baja | De espaldas, los tenis rojos se ven como bloques sin suela ni detalle. |  |  |
| L38 | T5 | Media | Pies cortados por el borde inferior a 0.8 y 2.5 s. | = 96 |  |
| L39 | T5 | Baja | A 4.2 s la correa de la red y la línea central coinciden con el eje del cuerpo; una raya blanca le pasa entre las piernas. | = 98 |  |
| L40 | T5 | Baja | El encordado blanco sobre cielo claro se lee como placa; con fondo oscuro se veía la malla. | = 91, 92 | A 1080 px el encordado sí muestra malla. |
| L41 | F1 | Media | Hay una viga gris flotando en el cielo sobre la tribuna, sin techo ni soportes. De noche no se veía. |  |  |
| L42 | F1 | Media | La tribuna conserva la paleta nocturna (fondo azul marino) bajo cielo de día. |  |  |
| L43 | F1 | Baja | La mano izquierda queda extendida en el aire en vez de sostener el codo. | = 106 |  |
| L44 | F2 | Media | Los dos jugadores comparten exactamente la misma pose (manos a la cadera). A 0.7 s giran solo la cabeza, con el cuerpo de frente. | = 21, 113 |  |
| L45 | F2 | Baja | "MUNDIAL" queda a unos 11 px (3 % del alto) de las cabezas a 0.7 s. |  |  |
| L46 | F2 | Baja | El rótulo se lee "1982 Mundial", al revés del orden natural. |  |  |
| L47 | F2 | Baja | Sin bandera ni rótulo, el jugador de verde con medias rojas puede leerse como México, aunque el cuerpo verde con mangas claras sí corresponde a un uniforme de Argelia de 1982. | = 217; ~ 218 |  |
| L48 | F2 | Baja | Shorts a la rodilla en todos los futbolistas; los de 1982 eran cortos. |  |  |
| L49 | F3 | Media | Es un plano clonado de la #1, con la misma posición, poses, cámara y balón. Solo cambian el uniforme y el rótulo. | = 121 |  |
| L50 | F3 | Baja | La franja negra de la bandera alemana se pierde contra el tablero oscuro. | = 124 |  |
| L51 | F3 | Baja | El marcador queda muy cerca de la cabeza del alemán a 0.7 s. | = 126 |  |
| L52 | F4 | Alta | El rótulo se lee "10 minuto". | = 139 |  |
| L53 | F4 | Alta | La portería está parada sobre una raya recta con un arco grande justo delante. No hay área chica, área grande ni punto penal. | = 131 |  |
| L54 | F4 | Media | El encuadre corta las piernas a media espinilla todo el plano; nunca se ven los pies. | = 140 |  |
| L55 | F4 | Media | El travesaño cruza por detrás de la cabeza en los 4 cuadros. | = 138 |  |
| L56 | F4 | Baja | La yema del dedo toca el borde inferior de "MINUTO". | = 137 |  |
| L57 | F4 | Baja | A la portería no se le ve sombra y al jugador sí. | = 135 |  |
| L58 | F5 | Media | El encuadre corta justo en las rodillas de 0.7 a 3.5 s. | = 186 |  |
| L59 | F5 | Media | El borde del techo pasa a la altura de ojos y frente, y las rayas blancas quedan detrás de la cara. | = 232 |  |
| L60 | F5 | Baja | De cerca, el dibujo del balón son cuadros concéntricos y triángulos rayados; se lee como textura pixelada y no como balón de la época. | = 151; ~ 111 |  |
| L61 | F5 | Baja | Brazos sin codo marcado; a 2.1 s el derecho se ve como un tubo recto del hombro a la mano. | = 231; ~ 5 |  |
| L62 | T2 | Dato | "3 MILÍMETROS": la página oficial de Roland Garros da 1 a 2 mm al polvo de ladrillo y pone un 2 en su lista de cifras, mientras que Fox Sports recoge de 3 a 5 mm en boca del jefe de canchas. El rótulo contradice a la fuente oficial. | = 197 | Oficial y ceramics.org: 1 a 2 mm; Fox Sports: 3 a 5 mm. |
| L63 | F4 | Dato | "MINUTO 10": la federación alemana anota el gol de Hrubesch en el 10 y el archivo de FIFA lo fecha en el 11. |  | Vuelto a comprobar: DFB 10; FIFA+ y ESPN 11. |

## Pendientes de ver en movimiento

| Origen | Pendiente | Estado después del video de tenis |
|---|---|---|
| Lista del 27 dic | Tenis #3, contacto | Confirmado como error: no hay contacto y el golpe va adelantado 0.3 s (243). |
| Lista del 27 dic | Tenis #3, giro | No es salto de pose: giro de 180° en 13 cuadros (0.43 s), con cuadros intermedios. |
| Lista del 27 dic | Tenis #3, raqueta | La raqueta es sólida; lo translúcido es desenfoque y la mano queda tapada por el hombro. |
| Lista del 27 dic | Futbol #3 | Sin video de futbol. El mismo ciclo de señalar, bajar y volver a señalar sí aparece en tenis (248). |
| Lista del 27 dic | Futbol #0 | Sin video de futbol. CALIDAD.md ya registra que las manecillas no avanzan en 5 s. |
| Lista del 27 dic | General | Pies: no medible con la cámara en órbita. Las poses fijas sí respiran un poco (cabeza en T1, rodillas en T5). Público: no lo medí. Entrada de rótulos: crecen desde un punto, con rebote de tamaño. |
| Auditoría 1, sección 17 | Deslizamiento involuntario de los pies | No medido: cámara en órbita y piso sin textura de referencia. |
| Auditoría 1, sección 17 | Saltos bruscos entre fotogramas | Uno: el arranque de T5 (246). Dentro de los demás planos no hay picos. |
| Auditoría 1, sección 17 | Vibraciones de manos y articulaciones | No las vi en las hojas del video; no las medí. |
| Auditoría 1, sección 17 | Interpolaciones mecánicas | Sí: la pelota (244) y el gesto de señalar (248). |
| Auditoría 1, sección 17 | Aceleraciones y desaceleraciones incorrectas | Sí: frenado total antes de cada corte (249). |
| Auditoría 1, sección 17 | Pérdida de equilibrio durante los movimientos | No la vi. |
| Auditoría 1, sección 17 | Trayectorias físicamente incorrectas de las pelotas | Sí: 243 y 244. |
| Auditoría 1, sección 17 | Rebotes y rotaciones incorrectas | El rebote ocurre en el aire (243). La rotación de la pelota no se distingue. |
| Auditoría 1, sección 17 | Desfase entre el golpe y el contacto con la raqueta | Sí: unos 8 a 10 cuadros (243). |
| Auditoría 1, sección 17 | Objetos que atraviesan personajes durante el movimiento | No lo vi en el video de tenis. |
| Auditoría 1, sección 17 | Cambios repentinos de posición de las manos | Sí, en el arranque de T5 (246). |
| Auditoría 1, sección 17 | Parpadeos artificiales | Hay parpadeo (27.7 s). No evalué su ritmo. |
| Auditoría 1, sección 17 | Sincronización labial | No aplica: la voz es de narrador. No la evalué. |
| Auditoría 1, sección 17 | Movimiento secundario del cabello y la ropa | La coleta sí se mueve en el giro (21.7 a 22.0 s). La ropa no. |
| Auditoría 1, sección 17 | Parpadeo de sombras y texturas | No lo vi; no lo medí. |
| Auditoría 1, sección 17 | Vibraciones de cámara | No: la órbita es suave. |
| Auditoría 1, sección 17 | Continuidad temporal entre escenas | Se rompe entre T4 y T5 (246). |
| Auditoría 1, sección 17 | Sincronización de los efectos de sonido | No revisé el audio. |
| Auditoría 1, sección 17 | Mecánica de los lanzamientos de béisbol, fútbol americano y jabalina | Sin material: no vienen en las hojas ni hay video. |

## Precisiones sobre lo ya visto

- **T1 · 1, 38.** En el video a 1080 px los zapatos se ven completos y apoyados en la arcilla. Lo que parecía hundimiento es el tamaño del zapato sumado a la resolución de la hoja. Sigue en pie que el calzado es muy chico (L7).
- **T1 · L3.** Confirmado en movimiento: el cuerpo queda fijo 4.2 s (0.9 a 5.1 s) y solo la cabeza alterna entre el signo y la cámara.
- **T2 · 197, L62.** La página oficial de Roland-Garros da de 1 a 2 mm («about two millimetres»). ceramics.org, que es una de las tres fuentes del propio guion, también da de 1 a 2 mm. Fox Sports cita de 3 a 5 mm en voz del responsable de canchas. El «3» solo lo sostiene esa cita.
- **T2 · 53, L5.** En el video la mancha ovalada sigue ahí (10.0 s), separada de la sombra del cuerpo.
- **T3 · 57.** No se confirma: a 1080 px el zapato descansa sobre la duela y se ve su reflejo (14.3 a 15.0 s).
- **T3 · L21.** La pose A aparece a los 15.2 s, como el paso entre dos ciclos de señalar (ver 248).
- **T3 · 70, L22.** Confirmado en movimiento: el bloque sigue cortado por el borde derecho de 12.3 a 13.5 s.
- **T4 · 208.** En el video la raqueta es sólida (cuadro 644). Termina sobre el hombro izquierdo, como remate del golpe, y la mano queda tapada por el propio hombro: por eso se lee suelta. Lo translúcido es desenfoque (cuadros 640 y 648).
- **T4 · 79, L33.** Confirmado en movimiento: el rival queda inmóvil 1.5 s (21.2 a 22.7 s) mientras la última pelota se va por la izquierda.
- **T4 · 91, L18.** A 1080 px el encordado sí muestra su malla (cuadro 622). La placa blanca aparece al reducir el cuadro.
- **T4 · 71, L31.** En el video la pelota mide unos 28 px de 1080: 2.6 % del ancho.
- **T4 · L32.** Confirmado a 1080 px (20.0 s): el rival sin sombra y de puntas.
- **T4, video · 74 y pendiente «contacto».** Confirmado como error; es el hallazgo 243.
- **T4, video · Pendiente «giro».** No es un salto de pose: son 13 cuadros de giro (0.43 s) con cuadros intermedios, del 648 al 661. Sí queda de espaldas a la red con la pelota todavía en el aire (81).
- **Tenis, los cinco planos · L2.** Confirmado en movimiento: los cinco planos de tenis usan la misma órbita lenta con un ligero alejamiento.
- **Tenis, los cinco planos · Pendiente «pies».** No lo pude medir: la cámara orbita en todos los planos y la arcilla no tiene textura de referencia.
- **Tenis, los cinco planos · Transiciones.** Los cuatro cortes son un empuje vertical de 5 a 6 cuadros (0.2 s). No vi saltos ni cuadros negros.
- **T5 · 210.** Confirmado en movimiento: el rival no aparece en ningún momento del plano.
- **T5 · L3.** El festejo se sostiene 6.7 s (23.7 a 30.4 s) con un rebote leve de rodillas. Hay un parpadeo a los 27.7 s.
- **F1 · 101, 102.** Confirmado con ampliación: el extremo de la manecilla larga queda unos 12 px arriba del centro de la carátula, en un cuadro de 233 px de ancho.
- **F1 · 108, L1.** La escena 0 del guion no trae `sede`; por eso conserva el estadio genérico de muro azul y paleta nocturna.
- **F2 · 217, 218, L47.** La ficha ALG-1982 del proyecto pide camiseta verde con cuello y mangas blancos, pantalón verde y calceta roja, y el cuadro la respeta. No la comparé con fotos del partido.
- **F4 · L63.** Vuelto a comprobar: la DFB anota «Hrubesch (10.)»; FIFA+ y ESPN rotulan el gol en el 11.
- **F4 · 131, L53.** El trazo es una recta con un círculo grande casi tangente por delante. No vi área chica, área grande ni punto penal.
- **F5 · 152, 176, L1.** El cambio de estadio viene del guion (`sede: azteca`). El error es que no se anuncia: hallazgo 257.
