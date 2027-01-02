# Enty: lee esto antes de trabajar

Este repositorio produce y publica solo los videos de dos canales de YouTube, **Enty Stories** (cuentos para niños de 3 a 7 años) y **Enty Sports** (datos curiosos del deporte), con copia a Facebook e Instagram. El dueño es SM, que manda ideas y correcciones y no hace tareas manuales.

Claude no guarda memoria entre conversaciones en este proyecto. La fuente de verdad son estos documentos; léelos antes de cambiar algo y actualízalos el mismo día que cambies algo.

| Documento | Qué contiene | Cuándo se actualiza |
|---|---|---|
| [Documento maestro](https://claude.ai/artifact/E8VJxt4EbLr3y3aGbiZvBW) | Qué es el proyecto, cuentas, horarios, flujos, reglas de seguridad y pendientes | Cuando cambia algo esencial |
| [Parámetros de edición](https://claude.ai/artifact/SsZcspwGPw7AzLEu8W2Tyf) | Valores con los que se edita hoy cada tipo de video, reglas de dirección de SM y registro de cambios | En cada cambio de edición y en la revisión diaria de las 9:37 PM |
| [Guiones por canal](https://claude.ai/artifact/KPowv2oVb2F8aS9ANcqmTJ) | Reglas de guion, lista de todos los guiones con su estado y sus textos | Cuando se escriben o programan guiones |
| [Análisis y plan hacia la meta](https://claude.ai/artifact/BEe1DW9kKyaZETmZK5x4c1) | Números por canal, red y video, y el plan de crecimiento | Cada día, con la lectura de `analisis.yml` |
| [Programación](https://claude.ai/artifact/H1sSmiA8KjpidByTQW7hG5) | Qué corre y a qué hora en GitHub y en Claude (tareas programadas), y el porqué de cada cosa | Cuando cambia un horario, un flujo o una tarea programada |

Los documentos se leen y editan con el conector Claude Docs, no con un navegador.

## Reglas que no cambian

- Nunca escribas, pidas ni muestres contraseñas, llaves o tokens. SM los pega directo en los secrets de GitHub.
- No publiques ni programes videos a mano y no toques credenciales ni cuentas. La cuenta personal de SM no se usa.
- Los cambios de código van por rama y pull request, probados antes de fusionar, y se fusionan antes de las 12:30 AM de Ciudad de México: la producción arranca a la 1:00 AM. Las tareas diarias de guiones suben solo guiones, directo a `main`.
- Un cambio reemplaza a lo anterior. Cuando SM pide un cambio, en el mismo trabajo se quita o se actualiza la instrucción vieja donde esté (código, flujo, tarea programada, guía y documento), para que no se haga trabajo de más, duplicado o con reglas viejas. No se agregan órdenes ni tareas de más: antes de crear una tarea programada o un horario se mira la Programación y, si ya hay quien hace ese trabajo, se actualiza esa.
- Las horas se dicen siempre en hora de Ciudad de México.
- Las reglas de dirección de SM (documento de parámetros de edición) mandan sobre cualquier valor del código. Un cambio que las contradiga se le pregunta primero.
- Di siempre qué comprobaste de verdad: si revisaste cuadros fijos y mediste el audio, no digas que viste o escuchaste el video.

## Cómo trabaja cada conversación

Ninguna conversación depende del historial de otra. Se empieza por este archivo, se lee de los documentos solo lo que pide el trabajo (con búsqueda o por sección, no el documento entero) y lo que se decide o se cambia se escribe el mismo día en el documento que toca. La actualización diaria de las 11:23 PM repasa los chats del día y pasa a los documentos lo esencial que falte.

| Trabajo | Qué leer antes | Dónde registrar al terminar |
|---|---|---|
| Guiones diarios (Shorts y largos de los dos canales) | La guía de guion del repo; «Reglas de dirección que pidió SM» en Parámetros de edición; «Lo que dicen los números» y «Plan para seguir mejorando» en Análisis y plan | Guiones por canal: fila y texto de cada guion nuevo |
| Edición, render, sonido o revisión diaria de videos | Parámetros de edición: valores del canal, reglas de dirección y últimas filas del registro; `CALIDAD.md` (catálogo de errores) | Parámetros de edición: fila en «Registro de cambios» y valor corregido en su tabla; cada error nuevo, en `CALIDAD.md` y en «Catálogo de errores» de Parámetros de edición |
| Laboratorio de arranque de Sports (qué apertura retiene más: la prueba de la semana, los cortes del 10 y 21 de enero) | «Laboratorio de arranque» de `GUIONISTA-SPORTS.md` y de Análisis y plan; `python -m sports.laboratorio` | Análisis y plan: «Laboratorio de arranque»; la regla que gane, en `GUIONISTA-SPORTS.md` y en «Reglas de dirección que pidió SM» de Parámetros de edición |
| 3D de los Shorts de Sports (mejora diaria; desde el 2 de enero lo que se fusiona sale en los videos del día siguiente) | «Laboratorio 3D» de `CALIDAD.md`; «Reglas de dirección que pidió SM» y últimas filas del registro en Parámetros de edición | `CALIDAD.md` (errores del laboratorio y «Lo que sigue») y una fila en «Registro de cambios» de Parámetros de edición con el porcentaje del medidor |
| Números, crecimiento y monetización | Análisis y plan hacia la meta | Análisis y plan: «Registro diario», tablas y plan |
| Cuentas, perfiles o un canal nuevo | Documento maestro | Documento maestro: la sección que cambie y «Pendientes» |
| Horarios, flujos de GitHub o tareas programadas de Claude | Programación (el documento) y `salud/programa.py` | Programación: la tabla que cambie y «Registro de cambios»; lo que ya no aplica se borra, no se deja junto a lo nuevo |
| Cualquier otro | Documento maestro, sección «Empieza aquí» | El documento que toque |

Las contraseñas, llaves y tokens nunca se copian a un documento, aunque aparezcan en un chat.

## Volumen y estilo actuales (19 dic)

Cada canal publica al día **7 Shorts** (7, 9 y 11 AM; 3, 5, 7 y 9 PM) y **1 video largo** (1 PM). Sports suma un octavo Short a la **1 AM** (SM, 28 dic: prueba de una semana; se mide el 4 ene y se decide si se queda). A Facebook van solo 4 al día por canal, los nuevos de las 9 AM, 1, 5 y 9 PM (SM, 29 dic): con más, Facebook frena la página; lo demás no se copia después. Cada canal mantiene un colchón de 10 a 14 días de guiones (Stories de 70 a 98 Shorts, Sports de 80 a 112, y de 10 a 14 largos en cola; SM lo bajó de un mes el 29 dic, mientras dure el laboratorio de arranque de Sports); cuánto se escribe al día está en las guías de guion. Desde el 31 dic corre el **laboratorio de arranque** de Sports (SM, 29 dic): cada día la mitad de los Shorts sale como dice la guía y la otra mitad con el cambio de la semana, escrito en `variantes` de cada guion (del 31 dic al 6 ene, una apertura que afirma en vez de preguntar). El calendario está en `data/sports/laboratorio.json`, el código en `sports/laboratorio.py` y la tabla de resultados sale cada noche en `data/sports/analisis/<fecha>.json` (campo `laboratorio`); no tiene flujo ni horario propios. La revisión diaria de las 9:37 PM revisa todos los videos que de verdad se subieron hoy, no solo 3. Los Shorts de Enty Sports salen en **3D desde el 2 de enero de 2027** (SM, 1 ene: «a partir de mañana se suban los videos en 3D»; `sports/escena_lab3d.py` con los personajes Rain y Snow, encendido con `ENTY_3D_LAB` solo en `sports-diario.yml`). Cada escena actúa el mismo campo `dibujo` de `GUIONISTA-SPORTS.md`. Si a un Short le falta una escena en 3D, o trae algo que el 3D no sabe mostrar (`python -m sports.lab3d --cola`), sale entero en 2D ilustrado (`sports/ilustrado.py`) a su hora; el historial dice cuál fue (`estilo`). Los largos de Sports siguen en su 3D de siempre. SM pidió el 26 dic que lo que el guion nombra (deportistas, uniformes, banderas, trofeos, balones y estadios) se vea como en la vida real, en muñeco y sin escudos ni marcas: fichas en `data/sports/reparto.json` y `data/sports/sedes.json`. Los Shorts de Enty Stories salen con la imagen «estudio» (`enty/estudio.py`, aprobada por SM el 24 dic): mismo elenco, colores y trazo, con personajes que actúan, fondos en capas y cámara más cerca; si falla, ese video sale con la imagen anterior. Su versión en **3D** (`enty/tresd/`, SM, 1 ene: «empecemos el 3D en stories también», «no quiero ni un solo fallo»; muestra aprobada el 1 ene) se renderiza la tarde anterior en `stories-3d.yml` y se enciende con `ENTY_3D` en `short-diario.yml` cuando pase el ensayo de un día completo; el cuento que no esté completo en 3D sale en 2D a su hora y el historial dice cuál fue (`estilo`). Un cuento de los de mañana que se corrija después de las 5:30 PM se repite en el repaso de las 11:20 PM. Los largos de Stories siguen igual. Para los Shorts de Sports, la revisión corre además `python -m sports.lab3d --cola` y `--revisar` con los guiones del día, y `python -m sports.calidad2d` (el respaldo y las reglas de guion), y se fija en que la escena muestre lo que dice la voz.

## Programación: un solo arrancador y un solo lugar para las horas

El Reloj de Enty (`reloj.yml`) es el único que arranca flujos en GitHub, y las horas están solo en `salud/programa.py` (`python -m salud.programa --tabla` las imprime). Ningún flujo de producción lleva horario propio (`schedule`) ni arranca al subir guiones (`push`): subir guiones solo llena la cola. Para cambiar un horario se cambia ese archivo, por pull request; `python -m salud.programa --comprobar` y `python -m unittest discover -s tests` tienen que salir bien antes de fusionar (el pull request los corre solos) y la revisión de las 9:37 PM corre `--comprobar` sobre `main`. Las tareas programadas de Claude (cuáles son, a qué hora y por qué) están en el documento Programación; sus órdenes son cortas porque las reglas viven en este archivo y en las guías, no copiadas en cada tarea.

## Errores: verlos una vez y que no regresen

Cada error que se ve en un video (lo diga SM o lo encuentre la revisión de las 9:37 PM) se anota en `CALIDAD.md` con una regla que lo mida sola en `sports/calidad2d.py` (Shorts) o `sports/calidad3d.py` (largos), se corrige en el código y se resume en la sección «Catálogo de errores» de Parámetros de edición. Los Shorts de Sports salen en 3D (`sports/escena_lab3d.py`); sus errores de imagen llevan regla en su control (`python -m sports.lab3d --revisar`), y los del guion y del respaldo en 2D, en `sports/calidad2d.py`, que revisa también cómo queda cada Short con su variante del laboratorio de arranque. Antes de fusionar un cambio de Sports, `python -m sports.lab3d --revisar --cola` (3D de los Shorts), `python -m sports.calidad2d --matriz --cola` (2D) y `python -m sports.calidad --matriz --cola` (3D, largos) tienen que salir en 0 (el pull request los corre solos). En Stories, los errores de composición de los Shorts (sol, marca de agua o personajes encimados) llevan regla en `enty/calidad.py`; `python -m enty.calidad --todos` y, para el 3D, `python -m enty.tresd.calidad --cola` (reglas en `CALIDAD.md`) tienen que salir en 0 antes de fusionar un cambio de `enty/` y la revisión de las 9:37 PM corre `--cola`. Los errores de programación (un flujo con dos arrancadores, horas distintas entre archivos, producir después del límite de subidas de YouTube) llevan regla en `salud/programa.py` y prueba en `tests/`, y se anotan en «Programación» de `CALIDAD.md`. Este control nunca detiene ni retrasa una publicación: el video sale a su hora y la corrección es para los siguientes.

## Dónde está cada cosa

| | Enty Stories | Enty Sports |
|---|---|---|
| Código | `enty/` | `sports/` |
| Guiones de Shorts | `cuentos/` (guía `GUIONISTA.md`) | `guiones-sports/` (guía `GUIONISTA-SPORTS.md`) |
| Guiones de largos | `largos/` (guía `LARGOS.md`) | `largos-sports/` |
| Cómo dice la voz las siglas y el inglés | no lleva | `data/sports/pronunciacion.json` (`sports/pronunciacion.py`) |
| Historial de lo publicado | `data/historial.json`, `data/historial_largos.json` | `data/sports/historial.json`, `data/sports/historial_largos.json` |
| Números de redes | `data/analisis/` | `data/sports/analisis/` |

El `README.md` explica cómo funciona cada flujo de GitHub Actions y cómo probar en local.
