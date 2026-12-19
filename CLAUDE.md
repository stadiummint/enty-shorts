# Enty: lee esto antes de trabajar

Este repositorio produce y publica solo los videos de dos canales de YouTube, **Enty Stories** (cuentos para niños de 3 a 7 años) y **Enty Sports** (datos curiosos del deporte), con copia a Facebook e Instagram. El dueño es SM, que manda ideas y correcciones y no hace tareas manuales.

Claude no guarda memoria entre conversaciones en este proyecto. La fuente de verdad son estos documentos; léelos antes de cambiar algo y actualízalos el mismo día que cambies algo.

| Documento | Qué contiene | Cuándo se actualiza |
|---|---|---|
| [Documento maestro](https://claude.ai/artifact/E8VJxt4EbLr3y3aGbiZvBW) | Qué es el proyecto, cuentas, horarios, flujos, reglas de seguridad y pendientes | Cuando cambia algo esencial |
| [Parámetros de edición](https://claude.ai/artifact/SsZcspwGPw7AzLEu8W2Tyf) | Valores con los que se edita hoy cada tipo de video, reglas de dirección de SM y registro de cambios | En cada cambio de edición y en la revisión diaria de las 9:37 PM |
| [Guiones por canal](https://claude.ai/artifact/KPowv2oVb2F8aS9ANcqmTJ) | Reglas de guion, lista de todos los guiones con su estado y sus textos | Cuando se escriben o programan guiones |
| [Análisis y plan hacia la meta](https://claude.ai/artifact/BEe1DW9kKyaZETmZK5x4c1) | Números por canal, red y video, y el plan de crecimiento | Cada día, con la lectura de `analisis.yml` |

Los documentos se leen y editan con el conector Claude Docs, no con un navegador.

## Reglas que no cambian

- Nunca escribas, pidas ni muestres contraseñas, llaves o tokens. SM los pega directo en los secrets de GitHub.
- No publiques ni programes videos a mano y no toques credenciales ni cuentas. La cuenta personal de SM no se usa.
- Los cambios de código van por rama y pull request, probados antes de fusionar, y se fusionan antes de las 4:00 AM de Ciudad de México para no chocar con la producción. Las tareas diarias de guiones suben solo guiones, directo a `main`.
- Las horas se dicen siempre en hora de Ciudad de México.
- Las reglas de dirección de SM (documento de parámetros de edición) mandan sobre cualquier valor del código. Un cambio que las contradiga se le pregunta primero.
- Di siempre qué comprobaste de verdad: si revisaste cuadros fijos y mediste el audio, no digas que viste o escuchaste el video.

## Cómo trabaja cada conversación

Ninguna conversación depende del historial de otra. Se empieza por este archivo, se lee de los documentos solo lo que pide el trabajo (con búsqueda o por sección, no el documento entero) y lo que se decide o se cambia se escribe el mismo día en el documento que toca. La actualización diaria de las 11:23 PM repasa los chats del día y pasa a los documentos lo esencial que falte.

| Trabajo | Qué leer antes | Dónde registrar al terminar |
|---|---|---|
| Guiones diarios (Shorts y largos de los dos canales) | La guía de guion del repo; «Reglas de dirección que pidió SM» en Parámetros de edición; «Lo que dicen los números» y «Plan para seguir mejorando» en Análisis y plan | Guiones por canal: fila y texto de cada guion nuevo |
| Edición, render, sonido o revisión diaria de videos | Parámetros de edición: valores del canal, reglas de dirección y últimas filas del registro; `CALIDAD.md` (catálogo de errores) | Parámetros de edición: fila en «Registro de cambios» y valor corregido en su tabla; cada error nuevo, en `CALIDAD.md` y en «Catálogo de errores» de Parámetros de edición |
| Números, crecimiento y monetización | Análisis y plan hacia la meta | Análisis y plan: «Registro diario», tablas y plan |
| Cuentas, perfiles, flujos, horarios o un canal nuevo | Documento maestro | Documento maestro: la sección que cambie y «Pendientes» |
| Cualquier otro | Documento maestro, sección «Empieza aquí» | El documento que toque |

Las contraseñas, llaves y tokens nunca se copian a un documento, aunque aparezcan en un chat.

## Volumen y estilo actuales (19 dic)

Cada canal publica al día **7 Shorts** (7, 9 y 11 AM; 3, 5, 7 y 9 PM) y **1 video largo** (1 PM). La revisión diaria de las 9:37 PM revisa todos los videos que de verdad se subieron hoy, no solo 3. Los Shorts de Enty Sports salen en **2D ilustrado** (`sports/ilustrado.py`, guía del campo `dibujo` en `GUIONISTA-SPORTS.md`); los largos de Sports siguen en 3D. Para los Shorts 2D, la revisión corre además `python -m sports.calidad2d` con los guiones del día y `--cola`, y se fija en que el dibujo muestre lo que dice la voz.

## Errores: verlos una vez y que no regresen

Cada error que se ve en un video (lo diga SM o lo encuentre la revisión de las 9:37 PM) se anota en `CALIDAD.md` con una regla que lo mida sola en `sports/calidad2d.py` (Shorts) o `sports/calidad3d.py` (largos), se corrige en el código y se resume en la sección «Catálogo de errores» de Parámetros de edición. Los Shorts de Sports salen en 2D ilustrado (`sports/ilustrado.py`); sus errores llevan regla en `sports/calidad2d.py`. Antes de fusionar un cambio de Sports, `python -m sports.calidad2d --matriz --cola` (2D) y `python -m sports.calidad --matriz --cola` (3D, largos) tienen que salir en 0 (el pull request los corre solos). En Stories, los errores de composición de los Shorts (sol, marca de agua o personajes encimados) llevan regla en `enty/calidad.py`; `python -m enty.calidad --todos` tiene que salir en 0 antes de fusionar un cambio de `enty/` y la revisión de las 9:37 PM corre `--cola`. Este control nunca detiene ni retrasa una publicación: el video sale a su hora y la corrección es para los siguientes.

## Dónde está cada cosa

| | Enty Stories | Enty Sports |
|---|---|---|
| Código | `enty/` | `sports/` |
| Guiones de Shorts | `cuentos/` (guía `GUIONISTA.md`) | `guiones-sports/` (guía `GUIONISTA-SPORTS.md`) |
| Guiones de largos | `largos/` (guía `LARGOS.md`) | `largos-sports/` |
| Historial de lo publicado | `data/historial.json`, `data/historial_largos.json` | `data/sports/historial.json`, `data/sports/historial_largos.json` |
| Números de redes | `data/analisis/` | `data/sports/analisis/` |

El `README.md` explica cómo funciona cada flujo de GitHub Actions y cómo probar en local.
