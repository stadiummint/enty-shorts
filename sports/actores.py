"""Los archivos de los personajes profesionales (Rain y Snow, de Blender Studio): de dónde se bajan y dónde quedan.

No usa Blender, para que una sola máquina los baje para todas:

  python -m sports.actores          # baja los que falten; sale con error si alguno no quedó completo

La prueba 3D del laboratorio los baja así en su trabajo `actores` y las 20 máquinas reciben esa copia. El 24 dic cada
máquina los pedía por su cuenta: 17 descargas a la vez, varias fallaron y esos pedazos salieron con el muñeco viejo."""
from __future__ import annotations

import os
import subprocess
import sys
import zipfile
from pathlib import Path

# «playera», «pantalon»… son las terminaciones de los materiales que se tiñen; «malla» y «partes», cómo se llaman sus
# mallas (`Actor.malla`).
ACTORES = {
    "rain": {"url": "https://studio.blender.org/download-source/files/ec/a3/eca33a5611bd4ac174e6e03c4e5f4c7d-4.blend",
             "coleccion": "CH-rain", "rig": "RIG-rain", "alto": 1.65, "malla": "GEO-rain-",
             "playera": ".top", "pantalon": ".jeans", "pelo": (".hair", ".eyebrows"), "piel": (".body", ".hands"),
             "partes": {"pantalon": "jeans", "playera": "top", "tenis": "shoes"}},
    # Snow solo actúa en el laboratorio 3D (sports/escena_lab3d.py): es el compañero o el rival
    "snow": {"url": "https://studio.blender.org/download-source/files/ba/0f/ba0fe6d810333b1d73c1c359e4dc03cb-6.zip",
             "zip": "Snow/snow_v4.2.blend", "coleccion": "CH-snow", "rig": "RIG-Snow", "alto": 1.86, "malla": "GEO-snow-",
             "realce": 7.0, "playera": ".shirt", "pantalon": ".pants", "pelo": (".hair",), "piel": (".skin", ".skin_darker"),
             "partes": {"pantalon": "pants", "playera": "shirt", "tenis": "shoes_base"}},
}
CACHE = Path(os.getenv("ENTY_ACTORES", str(Path.home() / ".cache" / "enty-actores")))


def descargar(nombre: str = "rain") -> Path | None:
    """Ruta local del .blend del actor; lo baja si no está. None si no se puede (la escena usa el muñeco de siempre)."""
    a = ACTORES[nombre]
    destino = CACHE / nombre / a["zip"] if a.get("zip") else CACHE / f"{nombre}.blend"
    if destino.exists() and destino.stat().st_size > 1_000_000:
        return destino
    tmp = CACHE / f"{nombre}.tmp"
    try:
        CACHE.mkdir(parents=True, exist_ok=True)
        # con curl: el servidor de Blender Studio rechaza al cliente de Python (403)
        subprocess.run(["curl", "-sSfL", "--retry", "3", "--max-time", "600", "-o", str(tmp), a["url"]], check=True)
        if tmp.stat().st_size < 1_000_000:
            raise RuntimeError("archivo incompleto")
        if a.get("zip"):                 # el personaje viene con sus texturas
            zipfile.ZipFile(tmp).extractall(CACHE / nombre)
            tmp.unlink()
        else:
            tmp.rename(destino)
        return destino
    except Exception as exc:  # noqa: BLE001
        print(f"   (no se pudo bajar el actor {nombre}: {str(exc)[:120]})", flush=True)
        tmp.unlink(missing_ok=True)      # una descarga a medias no se queda en la caché de GitHub
        return None


def main() -> None:
    faltan = [n for n in ACTORES if descargar(n) is None]
    if faltan:
        sys.exit(f"ACTOR_FALTA: no se pudo bajar {', '.join(faltan)}")
    print(f"Personajes completos: {', '.join(ACTORES)}")


if __name__ == "__main__":
    main()
