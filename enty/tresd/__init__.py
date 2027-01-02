"""Enty Stories en 3D: los mismos cuentos, el mismo elenco y la misma puesta en escena de `enty/estudio.py`, en Blender.

- `plano.py` (Python normal): convierte cada escena del cuento en un plano JSON, cuadro por cuadro, con las posiciones,
  la cámara y la actuación que ya calcula el 2D. Así el 3D hereda sus reglas (nadie encimado, el sol libre, etc.).
- `escena.py` (el Python que tiene `bpy`): arma el lugar, los personajes y los objetos, y renderiza.
"""
