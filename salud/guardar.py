"""Guarda en main los archivos de historial sin perder nada aunque otro flujo haya escrito al mismo tiempo.

Antes: `git pull --rebase` fallaba si dos flujos tocaban el mismo JSON, y se perdía el registro de lo que ya se
subió (al día siguiente se volvía a subir: video duplicado y cuota gastada). Ahora se fusiona el JSON entrada por
entrada (por slug) con lo que haya en main y se reintenta hasta que el push entra.

Uso (en GitHub Actions, al final de cada flujo):
  python -m salud.guardar "Mensaje del commit" data/historial.json data/historial_largos.json
"""
import json
import subprocess
import sys
import time
from pathlib import Path

FALTA = object()


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check)


def leer_de(ref: str, path: str):
    r = git("show", f"{ref}:{path}", check=False)
    if r.returncode:
        return FALTA
    try:
        return json.loads(r.stdout)
    except ValueError:
        return FALTA


def _clave(x):
    return x.get("slug") if isinstance(x, dict) else None


def fusionar(base, mio, suyo):
    """Fusión de tres vías: lo que cambié yo se aplica sobre lo que hay en main sin borrar lo de los demás."""
    if mio == base:
        return suyo
    if suyo == base or suyo is FALTA:
        return mio
    if mio is FALTA:
        return suyo
    if isinstance(mio, dict) and isinstance(suyo, dict):
        b = base if isinstance(base, dict) else {}
        out = {}
        for k in list(suyo) + [k for k in mio if k not in suyo]:
            v = fusionar(b.get(k, FALTA), mio.get(k, FALTA), suyo.get(k, FALTA))
            if v is not FALTA:
                out[k] = v
        return out
    if isinstance(mio, list) and isinstance(suyo, list) and all(_clave(x) for x in mio + suyo):
        b = {_clave(x): x for x in base} if isinstance(base, list) and all(_clave(x) for x in base) else {}
        m = {_clave(x): x for x in mio}
        out, vistos = [], set()
        for x in suyo:
            k = _clave(x)
            vistos.add(k)
            v = fusionar(b.get(k, FALTA), m.get(k, FALTA), x)
            if v is not FALTA:
                out.append(v)
        out += [x for x in mio if _clave(x) not in vistos and _clave(x) not in b]
        return out
    return mio  # mismo dato cambiado en los dos lados: gana el más reciente (el mío)


def guardar(mensaje: str, rutas: list[str], intentos: int = 8) -> None:
    git("config", "user.name", "enty-bot")
    git("config", "user.email", "enty-bot@users.noreply.github.com")
    base_ref = git("rev-parse", "HEAD").stdout.strip()
    mios = {}
    for r in rutas:
        p = Path(r)
        if p.exists():
            try:
                mios[r] = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                print(f"⚠ {r} no es JSON válido; no lo guardo.")
    cambiados = {r: v for r, v in mios.items() if v != leer_de(base_ref, r)}
    if not cambiados:
        print("Nada nuevo que guardar.")
        return
    for i in range(1, intentos + 1):
        f = git("fetch", "-q", "origin", "main", check=False)
        if f.returncode:
            print(f"fetch falló ({f.stderr.strip()[:200]}); reintento")
            time.sleep(5 * i)
            continue
        git("checkout", "-q", "-f", "--detach", "FETCH_HEAD")
        for r, mio in cambiados.items():
            v = fusionar(leer_de(base_ref, r), mio, leer_de("FETCH_HEAD", r))
            Path(r).parent.mkdir(parents=True, exist_ok=True)
            Path(r).write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
            git("add", r)
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            print("Main ya tenía todo.")
            return
        git("commit", "-q", "-m", mensaje)
        p = git("push", "-q", "origin", "HEAD:main", check=False)
        if p.returncode == 0:
            print(f"✓ Guardado en main ({', '.join(cambiados)})")
            return
        print(f"Intento {i}: main cambió mientras guardaba; vuelvo a fusionar. {p.stderr.strip()[:200]}")
        time.sleep(3 * i)
    sys.exit("No pude guardar el historial en main después de varios intentos.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    guardar(sys.argv[1], sys.argv[2:])
