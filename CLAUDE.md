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

## Dónde está cada cosa

| | Enty Stories | Enty Sports |
|---|---|---|
| Código | `enty/` | `sports/` |
| Guiones de Shorts | `cuentos/` (guía `GUIONISTA.md`) | `guiones-sports/` (guía `GUIONISTA-SPORTS.md`) |
| Guiones de largos | `largos/` (guía `LARGOS.md`) | `largos-sports/` |
| Historial de lo publicado | `data/historial.json`, `data/historial_largos.json` | `data/sports/historial.json`, `data/sports/historial_largos.json` |
| Números de redes | `data/analisis/` | `data/sports/analisis/` |

El `README.md` explica cómo funciona cada flujo de GitHub Actions y cómo probar en local.
