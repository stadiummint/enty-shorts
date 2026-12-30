"""Los brazos de quien actúa en el laboratorio 3D (ver sports/lab3d.py): hombro, codo y antebrazo.

Lista de SM del 28 dic: «los antebrazos presentan cambios de grosor poco naturales al flexionarse» (3), «los codos tienen
una deformación angular poco orgánica» (5), «los hombros de los futbolistas presentan una forma demasiado redondeada y
elevada» (6) y «los codos presentan una forma demasiado redondeada al flexionarse» (153). Medido el 30 dic, con dos causas:

1. Las correcciones del modelo. Cada actor trae formas que corrigen el hombro, la clavícula y el codo cuando el brazo se
   mueve, y un controlador las enciende leyendo el giro de un hueso. En el actor alto, que hace a todas las personas con
   ficha, esos controladores responden al lado contrario: la del hombro se enciende al subir el brazo y se queda apagada
   con el brazo abajo, y la del codo, al doblarlo hacia atrás. `al_reves` lo decide con el reposo del hueso y la fórmula
   del controlador, y `voltear` la corrige. Las de la actriz entran bien y no se tocan.
2. El codo torcido. El doblaje de producción copia al hueso del brazo y al del antebrazo el giro de las piezas del muñeco,
   que son cápsulas y giran sobre su eje como caiga: con el codo doblado, el antebrazo llegaba girado sobre sí mismo de 34
   a 179 grados respecto al brazo (306 de 348 lecturas de doce escenas pasaban de 8). Un codo solo se dobla: lo que gira
   es el hombro, con el brazo entero, y la mano respecto al antebrazo. `eje_del_codo` da el eje de esa bisagra (el
   perpendicular al brazo y al antebrazo), `marco` y `sigue` ponen los dos huesos con su eje ahí, y `revisar_codos` mide
   lo que quede torcido.

Este archivo no usa Blender: lo leen las pruebas. Quien lo aplica a los huesos es `actuacion_lab3d`.
"""
from __future__ import annotations

import ast
import bisect
import math
import re

from .manos_lab3d import _arco, _cruz, _de_lado, _girar, _largo, _mas, _punto, _suave, _uni

# Lo que corrige cada forma, por su nombre sin el lado: a dónde va el hueso cuando le toca encenderse
CORRIGEN = {
    "ShouldersDown": "abajo", "ShouldersDownExt": "abajo", "Shoulder_Down": "abajo",        # el brazo baja
    "ClaviclesUp": "arriba",                                                               # la clavícula sube
    "ElbowsBend": "dobla", "ElbowsBendExt": "dobla", "Elbow1": "dobla", "Elbow2": "dobla",  # el codo se flexiona
}
RUMBOS = {"abajo": (0.0, 0.0, -1.0), "arriba": (0.0, 0.0, 1.0)}     # en el espacio del esqueleto, que en reposo va de pie
RECTO_EN_REPOSO = 3.0        # grados: con menos doblez en reposo, el hueso no dice hacia dónde se flexiona
DE_LADO = 0.3                # un giro que lleva la punta casi de lado respecto a ese rumbo (coseno) tampoco lo dice
PRUEBA = (30.0, 60.0, 90.0, 120.0, 150.0)       # los grados con que se prueba la fórmula hacia cada lado
NADA, ALGO = 0.02, 0.5       # al revés: hacia donde debe no pasa de NADA y hacia el otro lado llega a ALGO

_CUENTAS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}
_SIGNOS = {ast.UAdd: lambda a: +a, ast.USub: lambda a: -a}
_FUNCIONES = {"pow": (pow, 2), "max": (max, None), "min": (min, None), "abs": (abs, 1)}


def hacia_donde(clave: str) -> str | None:
    """Qué movimiento corrige la forma `clave` («abajo», «arriba» o «dobla»); None si no es del brazo."""
    return CORRIGEN.get(clave.rsplit(".", 1)[0]) if clave.endswith((".L", ".R")) else None


def calcula(formula: str, valor: float, nombre: str = "var") -> float:
    """Lo que da la fórmula de un controlador cuando lo que lee (`nombre`) vale `valor`. Solo cuentas: números, `pi`,
    + - * / **, y pow, max, min y abs. Con cualquier otra cosa, ValueError: no se ejecuta nada de lo que diga."""
    try:
        arbol = ast.parse(formula.strip(), mode="eval")
    except (SyntaxError, ValueError) as e:
        raise ValueError(f"no se sabe leer «{formula}»") from e
    nombres = {nombre: float(valor), "pi": math.pi}

    def vale(n) -> float:
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return float(n.value)
        if isinstance(n, ast.Name) and n.id in nombres:
            return nombres[n.id]
        if isinstance(n, ast.BinOp) and type(n.op) in _CUENTAS:
            return _CUENTAS[type(n.op)](vale(n.left), vale(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SIGNOS:
            return _SIGNOS[type(n.op)](vale(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FUNCIONES and not n.keywords:
            funcion, cuantos = _FUNCIONES[n.func.id]
            if (len(n.args) == cuantos) if cuantos else (len(n.args) >= 2):
                return funcion(*(vale(a) for a in n.args))
        raise ValueError(f"no se sabe leer «{formula}»")

    try:
        sale = vale(arbol.body)
    except (ArithmeticError, TypeError) as e:
        raise ValueError(f"«{formula}» no da un número con {valor}") from e
    if not isinstance(sale, float) or not math.isfinite(sale):
        raise ValueError(f"«{formula}» no da un número con {valor}")
    return sale


def al_doblar(padre, hueso) -> tuple:
    """Hacia dónde se flexiona una articulación: lo que el hueso ya va doblado en reposo respecto a su padre (los dos, el
    rumbo de cada hueso). (0, 0, 0) si en reposo van derechos."""
    p, h = _uni(padre), _uni(hueso)
    doblez = _mas(h, p, -_punto(h, p))
    return doblez if _largo(doblez) >= math.sin(math.radians(RECTO_EN_REPOSO)) else (0.0, 0.0, 0.0)


def sentido(eje, largo, hacia) -> int:
    """El signo del giro sobre `eje` que lleva la punta del hueso (que va hacia `largo`) hacia `hacia`: 1, -1, o 0 si
    ese giro no la acerca ni la aleja, o no se sabe."""
    lleva = _cruz(eje, largo)                 # hacia dónde se mueve la punta con un giro positivo
    a, b = _largo(lleva), _largo(hacia)
    if a < 1e-6 or b < 1e-6:
        return 0
    coseno = _punto(lleva, hacia) / (a * b)
    return 0 if abs(coseno) < DE_LADO else (1 if coseno > 0 else -1)


def al_reves(formula: str, sentido: int, nombre: str = "var") -> bool:
    """Si la corrección entra al revés: con el hueso girando hacia donde ella corrige (`sentido`) se queda apagada, y
    girando al lado contrario se enciende. Sin sentido, o con una fórmula que no se sabe leer, no se afirma nada."""
    if not sentido:
        return False
    try:
        debido = max(calcula(formula, sentido * math.radians(g), nombre) for g in PRUEBA)
        contra = max(calcula(formula, -sentido * math.radians(g), nombre) for g in PRUEBA)
    except ValueError:
        return False
    return debido <= NADA and contra >= ALGO


def voltear(formula: str, nombre: str = "var") -> str:
    """La misma fórmula leyendo el giro con el signo cambiado."""
    return re.sub(rf"\b{re.escape(nombre)}\b", f"(-{nombre})", formula)


# ---------------------------------------------------------------- el codo, de bisagra

CODO_RECTO, CODO_DOBLADO = 10.0, 18.0     # grados de flexión: con menos del primero no se sabe hacia dónde dobla el codo y su
#                                           eje es el del hombro sin girar (en reposo el codo del actor alto ya va doblado
#                                           8.7); del segundo en adelante, el del plano del brazo. A 18 van los brazos en
#                                           alto del festejo: cuando el plano mandaba desde 30, el eje quedaba a medio
#                                           camino y la mano del actor alto, girada de 62 a 67 grados respecto al hueso
#                                           del antebrazo (139, escena 4, 30 dic); con el plano desde 18, 7
SE_VE_DOBLADO = 30.0         # desde esta flexión se ve hacia dónde dobla el codo: de aquí en adelante se revisa el hombro
MAX_TORSION = 8.0            # grados que el antebrazo puede ir girado sobre su eje respecto al brazo (CODO_TORCIDO)
MAX_GIRO_HOMBRO = 120.0      # y lo más que gira el brazo entero en el hombro, hacia adentro o hacia afuera (HOMBRO_TORCIDO):
#                              manos arriba y mano en la panza son un cuarto de vuelta; lo que pide más no lo da un hombro
MAX_SALTO_HOMBRO = 45.0      # grados que el brazo puede girar sobre sí mismo de un cuadro al siguiente (HOMBRO_A_GIROS, `giro_entre`)
SUBE_GIRANDO = 80.0          # grados que el hombro gira hacia afuera al subir el brazo de la horizontal. Medido el 30 dic
#                              en los muñecos (11 739 lecturas de 62 escenas): con el brazo arriba los codos doblan más
#                              hacia afuera que con los brazos en cruz, de 55 a 66 grados de mediana a cualquier altura y
#                              hasta 160 con el brazo al frente; con 80, ninguna lectura queda a más de 105 de este punto
YA_ARRIBA = 0.4              # lo que el brazo apunta hacia arriba (de 0 a 1) cuando ya lleva todo ese giro
FLEXIONADO = 80.0            # desde esta flexión, la corrección del codo tiene que ir encendida (CORRECCION_DORMIDA)
COLGANDO = 15.0              # y la del hombro, con el brazo a menos de esto del abajo del pecho
ENCENDIDA = 0.5              # lo menos que vale una corrección encendida


def flexion(brazo, antebrazo) -> float:
    """Los grados que va doblado el codo: 0 con el brazo derecho."""
    u, v = _uni(brazo), _uni(antebrazo)
    return math.degrees(math.atan2(_largo(_cruz(u, v)), _punto(u, v)))


def bisagra_en_reposo(brazo, antebrazo) -> tuple:
    """El eje del codo como lo trae el esqueleto en reposo: perpendicular al brazo y al antebrazo, del lado hacia el que
    el codo ya va doblado. (0, 0, 0) si en reposo van derechos."""
    eje = _cruz(_uni(brazo), _uni(antebrazo))
    return _uni(eje) if _largo(eje) >= math.sin(math.radians(RECTO_EN_REPOSO)) else (0.0, 0.0, 0.0)


def al_subir(sube: float) -> float:
    """Los grados que el hombro gira hacia afuera por llevar el brazo en alto. `sube` es lo que el brazo apunta hacia
    arriba (su coseno con el arriba del pecho): nada en la horizontal o más abajo, SUBE_GIRANDO desde YA_ARRIBA."""
    return SUBE_GIRANDO * _suave(sube / YA_ARRIBA)


def desde_la_cruz(brazo0, eje0, brazo) -> tuple:
    """El eje del codo de reposo (`eje0`, con el brazo hacia `brazo0`: los brazos en cruz, como los lleva el pecho en este
    cuadro), llevado por el giro más corto que pone el brazo donde va ahora. De él parte el del hombro sin girar
    (`sin_girar`). No sirve para medir lo que el brazo gira de un cuadro al siguiente: cerca del lado contrario al del
    reposo (el brazo cruzado por delante del pecho) cambia mucho con poco que se mueva el brazo (`giro_entre`)."""
    u = _uni(brazo)
    return _de_lado(_arco(_uni(brazo0), u, eje0), u)


def sin_girar(brazo0, eje0, brazo, arriba) -> tuple:
    """El eje del codo con el hombro sin girar: el de los brazos en cruz (`desde_la_cruz`), girado hacia afuera lo que un
    hombro gira al subir el brazo (`al_subir`; `arriba` es el arriba del pecho). Hacia afuera es hacia donde sube la mano
    que con el brazo en cruz dobla al frente; de qué lado queda lo dice el eje de reposo, que en un brazo apunta hacia
    abajo y en el otro hacia arriba. Con el de los brazos en cruz a secas, las poses naturales con el brazo en alto se
    leían a 150 grados (lo que un hombro no da) y el brazo en alto casi derecho doblaba el codo hacia atrás."""
    u, arriba = _uni(brazo), _uni(arriba)
    afuera = 1.0 if _punto(eje0, arriba) > 0.0 else -1.0
    return _girar(desde_la_cruz(brazo0, eje0, u), u, afuera * al_subir(_punto(u, arriba)))


def gira_el_hombro(neutro, eje, brazo) -> float:
    """Los grados que el brazo va girado sobre sí mismo en el hombro: del eje del codo con el hombro sin girar (`neutro`)
    al que lleva (`eje`), alrededor del brazo."""
    u = _uni(brazo)
    a, b = _de_lado(neutro, u), _de_lado(eje, u)
    return math.degrees(math.atan2(_punto(u, _cruz(a, b)), _punto(a, b)))


def giro_entre(brazo1, eje1, brazo2, eje2) -> float:
    """Los grados que el brazo gira sobre sí mismo de un cuadro al siguiente: su eje del codo de antes (`eje1`, con el
    brazo hacia `brazo1`), llevado al rumbo de ahora por el giro más corto, contra el de ahora (`eje2`, hacia `brazo2`).
    Así no cuenta el cambio de rumbo, por rápido que sea, ni depende de hacia dónde apunta el brazo: contado desde los
    brazos en cruz, el brazo que cruza por delante del pecho sin girar se leía girando de 66 a 125 grados."""
    u1, u2 = _uni(brazo1), _uni(brazo2)
    return gira_el_hombro(_arco(u1, u2, eje1), eje2, u2)


def desvio(brazo0, eje0, brazo, antebrazo, arriba) -> float | None:
    """Lo que el hombro va girado en un cuadro, leído del plano del brazo: del eje del codo con el hombro sin girar
    (`sin_girar`) al perpendicular al brazo y al antebrazo. None si el codo dobla menos de CODO_DOBLADO: no se ve."""
    u, v = _uni(brazo), _uni(antebrazo)
    if flexion(u, v) < CODO_DOBLADO:
        return None
    return gira_el_hombro(sin_girar(brazo0, eje0, u, arriba), _cruz(u, v), u)


def recuerdo(giros: dict) -> dict:
    """{cuadro: grados}: el giro del hombro que lleva en cada cuadro un brazo derecho, que no dice hacia dónde dobla.
    `giros` = {cuadro: lo que el hombro va girado ahí (`desvio`), o None si tampoco se ve}, de toda la escena. Es el del
    cuadro más cercano en que sí se ve: antes del primero, el del primero; después del último, el del último; entre
    dos, de uno a otro poco a poco (y por el lado del hombro sin girar, no dando la vuelta por la espalda); y 0, el del
    hombro sin girar, si nunca se ve. Un brazo de verdad que se estira conserva el giro que traía su hombro: con el del
    hombro sin girar a secas, al soltar el balón en el tiro de básquetbol el brazo giraba 79 grados sobre sí mismo en un
    cuadro (120, escena 1) y 70 en la brazada (110, escena 1)."""
    sabidos = sorted(f for f, g in giros.items() if g is not None)
    lleva = {}
    for f, g in giros.items():
        if g is not None:
            lleva[f] = g
            continue
        k = bisect.bisect_left(sabidos, f)
        antes = sabidos[k - 1] if k else None
        despues = sabidos[k] if k < len(sabidos) else None
        if antes is None and despues is None:
            lleva[f] = 0.0
        elif antes is None or despues is None:
            lleva[f] = giros[despues if antes is None else antes]
        else:
            lleva[f] = giros[antes] + (giros[despues] - giros[antes]) * _suave((f - antes) / (despues - antes))
    return lleva


def recuerdo_de(rumbos: dict, brazo0, eje0, arriba=(0.0, 0.0, 1.0)) -> dict:
    """El `recuerdo` de un brazo en toda la escena. `rumbos` = {cuadro: (rumbo del brazo alto, rumbo del antebrazo)},
    vistos desde el pecho, como `brazo0` y `eje0` (el brazo y el eje del codo en reposo) y `arriba`."""
    return recuerdo({f: desvio(brazo0, eje0, alto, bajo, arriba) for f, (alto, bajo) in rumbos.items()})


def de_partida(neutro, brazo, grados: float) -> tuple:
    """El eje del codo del que parte un brazo derecho: el del hombro sin girar (`neutro`), girado alrededor del brazo
    los grados que su hombro recuerda (`recuerdo`)."""
    u = _uni(brazo)
    return _girar(_de_lado(neutro, u), u, grados)


def eje_del_codo(neutro, brazo, antebrazo) -> tuple:
    """El eje sobre el que dobla el codo en este cuadro: el perpendicular al brazo y al antebrazo. Con el brazo casi
    derecho ese plano no existe (o baila con cualquier temblor): ahí es el de partida (`neutro`: el del hombro sin
    girar, con el giro que el hombro recuerda, `de_partida`), y entre CODO_RECTO y CODO_DOBLADO pasa de uno a otro
    girando alrededor del brazo, sin brincar."""
    u, v = _uni(brazo), _uni(antebrazo)
    neutro = _de_lado(neutro, u)
    peso = _suave((flexion(u, v) - CODO_RECTO) / (CODO_DOBLADO - CODO_RECTO))
    if peso <= 0.0:
        return neutro
    return _girar(neutro, u, peso * gira_el_hombro(neutro, _cruz(u, v), u))


def _columna(m, j: int) -> tuple:
    return (m[0][j], m[1][j], m[2][j])


def _de_columnas(x, y, z) -> tuple:
    return tuple((x[i], y[i], z[i]) for i in range(3))


def _por_matriz(a, b) -> tuple:
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _traspuesta(m) -> tuple:
    return tuple(_columna(m, i) for i in range(3))


def marco(largo, eje, suyo) -> tuple:
    """El giro de un hueso (sus tres filas) que lo pone a lo largo de `largo` con su eje del codo en `eje`. `suyo` es ese
    eje como lo lleva el hueso en sus propios ejes (perpendicular a su Y, que es su largo)."""
    y = _uni(largo)
    x = _de_lado(eje, y)
    suyo = _de_lado(suyo, (0.0, 1.0, 0.0))
    aqui = _de_columnas(x, y, _cruz(x, y))                                # el eje, el largo y el tercero, donde van
    alla = _de_columnas(suyo, (0.0, 1.0, 0.0), _cruz(suyo, (0.0, 1.0, 0.0)))   # y en los ejes del hueso
    return _por_matriz(aqui, _traspuesta(alla))


def relacion(alto, bajo) -> tuple:
    """El giro del antebrazo visto desde el brazo, con los dos en reposo."""
    return _por_matriz(_traspuesta(alto), bajo)


def sigue(alto, relacion, antebrazo) -> tuple:
    """El giro del antebrazo que sigue al brazo (`alto`): como en reposo, más el giro más corto que lo lleva hacia
    `antebrazo`. Así no gira nada sobre su propio eje respecto al brazo."""
    suelto = _por_matriz(alto, relacion)
    va, quiero = _columna(suelto, 1), _uni(antebrazo)
    return _de_columnas(*(_arco(va, quiero, _columna(suelto, j)) for j in range(3)))


def torsion(alto, bajo, relacion) -> float:
    """Los grados que el antebrazo va girado sobre su propio eje respecto al brazo, contando desde el reposo (0 en un codo
    que solo se dobla)."""
    m = _por_matriz(_traspuesta(relacion), _por_matriz(_traspuesta(alto), bajo))
    return math.degrees(2.0 * math.atan2(m[0][2] - m[2][0], 1.0 + m[0][0] + m[1][1] + m[2][2]))


def _gira(previo: dict | None, q: dict) -> float | None:
    """Lo que el brazo de la lectura `q` giró sobre sí mismo desde la lectura `previo` (`giro_entre`), sin signo; None si
    no son cuadros seguidos."""
    if not previo or previo["cuadro"] != q["cuadro"] - 1:
        return None
    return abs(giro_entre(previo["brazo"], previo["eje"], q["brazo"], q["eje"]))


def mayor_giro(serie: list) -> float:
    """Lo más que un brazo gira sobre sí mismo de un cuadro al siguiente, en grados, vaya doblado o derecho
    (`giro_entre`, con «brazo» y «eje» de cada lectura). 0 si no hay dos cuadros seguidos."""
    mayor, antes = 0.0, {}
    for q in sorted(serie, key=lambda q: q["cuadro"]):
        mayor = max(mayor, _gira(antes.get(q["lado"]), q) or 0.0)
        antes[q["lado"]] = q
    return mayor


def revisar_codos(serie: list) -> list:
    """Las fallas de los brazos de quien actúa. `serie`: una lectura por cuadro y lado, con «cuadro», «lado», «flexion»,
    «torsion» (la del antebrazo respecto al brazo), «hombro» (lo que el brazo gira en el hombro, contando desde lo que
    gira solo por ir en alto: `sin_girar`) y, vistos desde el pecho, «brazo» (hacia dónde va) y «eje» (su eje del
    codo): con esos dos se mide lo que gira sobre sí mismo de un cuadro al siguiente (`giro_entre`), vaya doblado o
    derecho; con «hombro» no se puede, porque su punto de partida cambia con la altura del brazo. De cada regla y lado,
    el peor cuadro."""
    peores = {}

    def anota(regla: str, q: dict, grados: float) -> None:
        clave = (regla, q["lado"])
        if clave not in peores or grados > peores[clave]["grados"]:
            peores[clave] = {"regla": regla, "lado": q["lado"], "cuadro": q["cuadro"], "grados": grados}

    antes = {}
    for q in sorted(serie, key=lambda q: q["cuadro"]):
        if abs(q["torsion"]) > MAX_TORSION:
            anota("CODO_TORCIDO", q, abs(q["torsion"]))
        doblado = q["flexion"] >= SE_VE_DOBLADO
        if doblado and abs(q["hombro"]) > MAX_GIRO_HOMBRO:
            anota("HOMBRO_TORCIDO", q, abs(q["hombro"]))
        salto = _gira(antes.get(q["lado"]), q)
        if salto is not None and salto > MAX_SALTO_HOMBRO:
            anota("HOMBRO_A_GIROS", q, salto)
        antes[q["lado"]] = q
    return sorted(peores.values(), key=lambda f: (f["regla"], f["lado"]))


def dormidas(lecturas: list) -> list:
    """Las correcciones del modelo que van apagadas cuando les toca: la del codo con el codo doblado (FLEXIONADO o más) y
    la del hombro con el brazo colgando a lo largo del cuerpo (a COLGANDO o menos del abajo del pecho; contra el piso, a
    quien nada le avisaba en falso). `lecturas`: «cuadro», «lado», «flexion», «codo» (lo que vale la corrección del codo;
    None si el actor no la trae), «caida» (grados del brazo al abajo del pecho) y «hombro» (lo que vale la del hombro, o
    None)."""
    fallas = []
    for q in lecturas:
        if q["codo"] is not None and q["flexion"] >= FLEXIONADO and q["codo"] < ENCENDIDA:
            fallas.append({"cuadro": q["cuadro"], "lado": q["lado"], "cual": "codo", "vale": q["codo"]})
        if q["hombro"] is not None and q["caida"] <= COLGANDO and q["hombro"] < ENCENDIDA:
            fallas.append({"cuadro": q["cuadro"], "lado": q["lado"], "cual": "hombro", "vale": q["hombro"]})
    return fallas
