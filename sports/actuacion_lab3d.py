"""Las manos y la cara de los actores del laboratorio 3D (ver sports/lab3d.py): agarrar de verdad, parpadear y cambiar de
gesto.

SM (24 dic): «las manos no tienen físicas con el balón y lo traspasa». Antes la mano se ponía cerca del balón con una forma
fija. Aquí la palma queda tangente al balón y cada falange se cierra hasta tocarlo (nunca más adentro); el balón, las manos
y los brazos se mueven juntos, y `hondura` mide con la malla del actor cuánto entra la mano en el balón.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

from sports import brazos_lab3d, manos_lab3d, ropa_lab3d

ABAJO = Vector((0, 0, -1))                       # la palma en reposo (brazos en cruz) ve hacia abajo
ARRIBA = Vector((0, 0, 1))                       # el arriba del esqueleto, que en reposo va de pie


class _Mano:
    """Medidas de una mano del actor en reposo (metros del actor)."""

    def __init__(self, act, lado: str):
        self.act, self.L, self.sx = act, lado.upper(), 1 if lado == "l" else -1
        h = act.pb[f"FK-Hand.{self.L}"].bone
        self.reposo = h.matrix_local.to_3x3()
        self.muneca = h.head_local.copy()
        nudillo = act.pb[f"FK-Middle1.{self.L}"].bone.head_local
        self.dir = (nudillo - self.muneca)
        self.largo = self.dir.length * manos_lab3d.PALMA       # de la muñeca al centro de la palma
        self.dir.normalize()
        cuerpo = act.malla("body")
        self.piel = BVHTree.FromPolygons([v.co for v in cuerpo.data.vertices], [tuple(p.vertices) for p in cuerpo.data.polygons])
        self.abajo = (ABAJO - self.dir * ABAJO.dot(self.dir)).normalized()
        self.grueso = self._piel(self.muneca + self.dir * self.largo, 0.014)
        t = act.pb[f"FK-Index1.{self.L}"].bone.head_local - act.pb[f"FK-Pinky1.{self.L}"].bone.head_local
        t = t - self.dir * t.dot(self.dir)
        self.al_pulgar = (t - self.abajo * t.dot(self.abajo)).normalized()     # del meñique al índice, a lo ancho de la palma
        self.eje_abre = self.dir.cross(self.al_pulgar).normalized()           # girar sobre él lleva un dedo hacia el pulgar

    def _piel(self, punto: Vector, si_no: float, hacia: Vector | None = None) -> float:
        """Del hueso a la piel de la palma (o hacia donde diga `hacia`: la yema del pulgar no ve hacia abajo)."""
        loc, _, _, dist = self.piel.ray_cast(punto, hacia or self.abajo, 0.04)
        return dist if loc is not None else si_no

    def palma(self) -> Vector:
        return self.muneca + self.dir * self.largo + self.abajo * self.grueso

    def _pulgar(self, opone: float, abre: float, media: float, punta: float) -> dict:
        """El pulgar: gira sobre el eje de la mano hasta quedar frente a la palma (se opone), se separa de los dedos en el
        plano de la palma y cierra sus dos falanges (grados)."""
        huesos = [self.act.pb.get(f"FK-Thumb{k}.{self.L}") for k in (1, 2, 3)]
        if huesos[0] is None:
            return {}
        b = huesos[0].bone
        u = (b.tail_local - b.head_local).normalized()

        def hacia(eje: Vector, meta: Vector) -> Vector:
            """`eje` con el signo que lleva el pulgar hacia `meta`."""
            return eje if (Matrix.Rotation(0.2, 3, eje) @ u).dot(meta) > u.dot(meta) else -eje
        gira = (Matrix.Rotation(math.radians(opone), 3, hacia(self.dir, self.abajo))
                @ Matrix.Rotation(math.radians(abre), 3, hacia(self.abajo, self.al_pulgar)))
        m = b.matrix_local.to_3x3()
        out = {huesos[0].name: (m.inverted() @ gira @ m).to_quaternion()}
        for h, g in zip(huesos[1:], (media, punta)):
            if h is not None:
                out[h.name] = Quaternion((1.0, 0.0, 0.0), math.radians(g))     # el eje x de sus falanges es el que las cierra
        return out

    def _dedo(self, hueso, k: int, grados: float, abre: float):
        """El giro de una falange en sus ejes: se dobla hacia la palma y, la primera, además se abre hacia el pulgar."""
        b = hueso.bone
        eje = (b.tail_local - b.head_local).cross(self.abajo).normalized()
        gira = Matrix.Rotation(math.radians(grados), 3, eje)
        if k == 0:
            gira = Matrix.Rotation(math.radians(abre), 3, self.eje_abre) @ gira
        m = b.matrix_local.to_3x3()
        return (m.inverted() @ gira @ m).to_quaternion()

    def forma(self, gesto: str) -> dict:
        """{hueso: giro} de los dedos para ese gesto de `manos_lab3d.FORMAS`: cada falange con su ángulo, los dedos en abanico
        y el pulgar opuesto (lista del 28 dic: 7, 8, 9, 145 y 146)."""
        f = manos_lab3d.FORMAS[gesto]
        out = {}
        for dedo in manos_lab3d.DEDOS:
            *falanges, abre = f[dedo]
            for k, grados in enumerate(falanges):
                h = self.act.pb.get(f"FK-{dedo}{k + 1}.{self.L}")
                if h is not None:
                    out[h.name] = self._dedo(h, k, grados, abre)
        out.update(self._pulgar(*f["Thumb"]))
        return out

    def cerrar(self, r: float) -> dict:
        """Cuánto gira cada falange para quedar apoyada en una esfera de radio `r` (metros del actor) pegada a la palma. Los
        dedos van abiertos en abanico y el pulgar opuesto (`manos_lab3d.FORMAS["balon"]`): juntos y derechos, la mano parecía
        recargada en el balón y no sujetándolo (lista del 28 dic, 133 y 145)."""
        centro = self.palma() + self.abajo * r
        abanico = manos_lab3d.FORMAS["balon"]
        out = {}

        def toca(cadena: list, giros: list, desde: int) -> float:
            """Lo que falta para que la falange más cercana toque (negativo = ya está adentro). `cadena` = [(raíz, punta,
            eje, grueso)] de cada falange; la primera matriz de la cuenta es la que abre el dedo."""
            m = toca.abre.copy()
            peor = 9.0
            for n, ((a, b, eje, gordo), g) in enumerate(zip(cadena, giros)):
                m = m @ Matrix.Translation(a) @ Matrix.Rotation(g, 4, eje) @ Matrix.Translation(-a)
                if desde <= n:
                    for k in (0.35, 0.7, 1.0):
                        peor = min(peor, ((m @ a.lerp(b, k)) - centro).length - r - gordo * (1.0 if k < 1 else 0.7))
            return peor

        def apoya(cadena: list, giros: list, primera: int, lo0: float, hi0: float, natural: float) -> None:
            """Cierra cada falange, de la raíz a la punta, hasta que toca el balón (nunca más adentro)."""
            for n in range(primera, len(cadena)):
                lo, hi = lo0, hi0
                prueba = giros[:]
                prueba[n] = hi
                if toca(cadena, prueba, n) > 0:                # ni cerrada del todo alcanza: se queda natural
                    giros[n] = natural
                    continue
                for _ in range(22):
                    prueba[n] = (lo + hi) / 2
                    if toca(cadena, prueba, n) > 0:
                        lo = prueba[n]
                    else:
                        hi = prueba[n]
                giros[n] = lo
        for dedo in manos_lab3d.DEDOS:
            huesos = [self.act.pb.get(f"FK-{dedo}{k}.{self.L}") for k in (1, 2, 3)]
            huesos = [b for b in huesos if b is not None]
            if not huesos:
                continue
            raiz = huesos[0].bone.head_local.copy()
            eje = (huesos[0].bone.tail_local - raiz).cross(self.abajo).normalized()
            cadena = [(b.bone.head_local.copy(), b.bone.tail_local.copy(), eje,
                       self._piel((b.bone.head_local + b.bone.tail_local) / 2, 0.009)) for b in huesos]
            abre = math.radians(abanico[dedo][3])
            toca.abre = Matrix.Translation(raiz) @ Matrix.Rotation(abre, 4, self.eje_abre) @ Matrix.Translation(-raiz)
            giros = [0.0] * len(huesos)
            apoya(cadena, giros, 0, math.radians(-22), math.radians(82), math.radians(38))
            for n, (b, g) in enumerate(zip(huesos, giros)):
                gira = Matrix.Rotation(g, 3, eje)
                if n == 0:
                    gira = Matrix.Rotation(abre, 3, self.eje_abre) @ gira
                m = b.bone.matrix_local.to_3x3()
                out[b.name] = (m.inverted() @ gira @ m).to_quaternion()
        # el pulgar se opone a los dedos y sus dos falanges se cierran sobre el balón; si de entrada queda adentro, se opone menos
        huesos = [self.act.pb.get(f"FK-Thumb{k}.{self.L}") for k in (1, 2, 3)]
        if all(b is not None for b in huesos):
            opone, separa, _, _ = abanico["Thumb"]
            raiz = huesos[0].bone.head_local.copy()
            # el grueso de cada falange se mide hacia su yema (el eje z del hueso): con el de un dedo, el pulgar entraba 1 cm
            ejes = [b.bone.matrix_local.to_3x3() for b in huesos]
            cadena = [(b.bone.head_local.copy(), b.bone.tail_local.copy(), m @ Vector((1.0, 0.0, 0.0)),
                       self._piel((b.bone.head_local + b.bone.tail_local) / 2, 0.012, (m @ Vector((0.0, 0.0, 1.0))).normalized()))
                      for b, m in zip(huesos, ejes)]
            m0 = huesos[0].bone.matrix_local.to_3x3()
            for menos in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
                base = self._pulgar(opone * menos, separa, 0.0, 0.0)[huesos[0].name]
                gira = m0 @ base.to_matrix() @ m0.inverted()
                toca.abre = Matrix.Translation(raiz) @ gira.to_4x4() @ Matrix.Translation(-raiz)
                if toca(cadena[:1], [0.0], 0) >= 0 or menos == 0.0:
                    break
            giros = [0.0, 0.0, 0.0]
            apoya(cadena, giros, 1, math.radians(-8), math.radians(70), math.radians(16))
            out[huesos[0].name] = base
            for b, g in zip(huesos[1:], giros[1:]):
                out[b.name] = Quaternion((1.0, 0.0, 0.0), g)
        return out


def _lo_que_lee(act, controlador):
    """(clave, variable, hueso) de un controlador que enciende una forma del actor leyendo el giro de un solo hueso de su
    esqueleto sobre uno de sus ejes; None si no es de esos."""
    ruta, dr = controlador.data_path, controlador.driver
    if not (ruta.startswith('key_blocks["') and ruta.endswith('"].value')) or dr.type != "SCRIPTED" or len(dr.variables) != 1:
        return None
    v = dr.variables[0]
    t = v.targets[0]
    if v.type != "TRANSFORMS" or t.id != act.rig or t.transform_space != "LOCAL_SPACE" or t.transform_type not in ("ROT_X", "ROT_Y", "ROT_Z"):
        return None
    hueso = act.rig.data.bones.get(t.bone_target)
    return (ruta[len('key_blocks["'):-len('"].value')], v, hueso) if hueso is not None else None


def despertar(act) -> list:
    """Lista del 28 dic, 6, 5 y 153. Voltea los controladores de las formas que corrigen el hombro, la clavícula y el codo
    cuando responden al lado contrario del que dice su nombre (`brazos_lab3d.al_reves`): en el actor alto, la del hombro
    quedaba apagada con el brazo abajo y la del codo no entraba al flexionarlo. Lo decide con el reposo de cada hueso, así
    que no toca las que ya entran bien (las de la actriz) y, llamado dos veces, la segunda no cambia nada. Regresa las
    que volteó, como «malla:clave»."""
    volteadas = []
    for o in act.mallas:
        claves = getattr(o.data, "shape_keys", None)
        if not claves or not claves.animation_data:
            continue
        for d in claves.animation_data.drivers:
            lee = _lo_que_lee(act, d)
            que = lee and brazos_lab3d.hacia_donde(lee[0])
            if not que:
                continue
            clave, v, hueso = lee
            reposo = hueso.matrix_local.to_3x3()
            eje, largo = tuple(reposo.col["XYZ".index(v.targets[0].transform_type[-1])]), tuple(reposo.col[1])
            if que == "dobla":
                if hueso.parent is None:
                    continue
                hacia = brazos_lab3d.al_doblar(tuple(hueso.parent.matrix_local.to_3x3().col[1]), largo)
            else:
                hacia = brazos_lab3d.RUMBOS[que]
            if brazos_lab3d.al_reves(d.driver.expression, brazos_lab3d.sentido(eje, largo, hacia), v.name):
                d.driver.expression = brazos_lab3d.voltear(d.driver.expression, v.name)
                volteadas.append(f"{o.name}:{clave}")
    return volteadas


def _filas(m) -> tuple:
    return tuple(tuple(fila) for fila in m)


class _Bisagra:
    """Un brazo del actor en reposo, para poner su codo de bisagra (`brazos_lab3d`): sus tres huesos, el eje del codo como
    lo lleva el hueso del brazo, cómo va el antebrazo respecto al brazo y el pecho, que es quien carga al hombro."""

    def __init__(self, act, lado: str):
        L = lado.upper()
        self.alto, self.bajo, self.mano = (act.pb[f"FK-{h}.{L}"] for h in ("Upperarm", "Forearm", "Hand"))
        a, b, m = self.alto.bone, self.bajo.bone, self.mano.bone
        self.brazo0 = (b.head_local - a.head_local).normalized()
        alto0, bajo0 = a.matrix_local.to_3x3(), b.matrix_local.to_3x3()
        eje0 = Vector(brazos_lab3d.bisagra_en_reposo(tuple(self.brazo0), tuple(m.head_local - b.head_local)))
        if eje0.length < 0.5:                                # derecho en reposo: no lo dice. En los dos actores es su X
            eje0 = alto0.col[0].normalized()
        self.eje0 = eje0
        self.suyo = tuple(alto0.inverted() @ eje0)
        self.relacion = _filas(alto0.inverted() @ bajo0)
        self.pecho = act.pb["FK-Chest"]
        self.pecho0 = self.pecho.bone.matrix_local.to_3x3().inverted()
        self.recuerdo = {}                                   # {cuadro: el giro que su hombro recuerda} (`recordar_codos`)

    def visto_del_pecho(self, v: Vector) -> tuple:
        """Un rumbo del rig en este cuadro, como se ve desde el pecho (en los ejes del esqueleto en reposo)."""
        lleva = self.pecho.matrix.to_3x3().normalized() @ self.pecho0
        return tuple(lleva.inverted() @ Vector(v))

    def sin_girar(self, brazo: Vector) -> tuple:
        """El eje del codo con el hombro sin girar, para el brazo que va hacia `brazo` (en el rig), en este cuadro. La
        altura del brazo se mide contra el arriba del pecho, que es quien carga al hombro."""
        lleva = self.pecho.matrix.to_3x3().normalized() @ self.pecho0
        return brazos_lab3d.sin_girar(tuple(lleva @ self.brazo0), tuple(lleva @ self.eje0), tuple(brazo), tuple(lleva @ ARRIBA))

    def de_partida(self, brazo: Vector, f: int) -> tuple:
        """El eje del codo del que parte el brazo que va hacia `brazo` (en el rig) en el cuadro `f` cuando va derecho y no
        dice hacia dónde dobla: el del hombro sin girar, girado lo que su hombro traía en el cuadro doblado más cercano
        (`recordar_codos`). Sin recuerdo de ese cuadro, el del hombro sin girar."""
        return brazos_lab3d.de_partida(self.sin_girar(brazo), tuple(brazo), self.recuerdo.get(f, 0.0))

    def caida(self, brazo: Vector) -> float:
        """Los grados que le faltan al brazo que va hacia `brazo` (en el rig) para colgar a lo largo del cuerpo, en este
        cuadro: se mide contra el abajo del pecho. Contra el piso, a quien nada (que va acostada) el brazo que apunta al
        fondo de la alberca le contaba como colgando, y va al frente de su cuerpo."""
        lleva = self.pecho.matrix.to_3x3().normalized() @ self.pecho0
        return math.degrees(brazo.angle(lleva @ ABAJO))


def _bisagra(act, lado: str) -> _Bisagra:
    suyas = act.__dict__.setdefault("_bisagras", {})
    if lado not in suyas:
        suyas[lado] = _Bisagra(act, lado)
    return suyas[lado]


def recordar_codos(act, muneco, quien: dict) -> None:
    """Lista del 28 dic, 3, 5 y 153. Deja dicho, de toda la escena, el giro del hombro que lleva cada brazo de quien actúa
    cuando va derecho (`brazos_lab3d.recuerdo_de`): el del cuadro más cercano en que su codo va doblado. Sale de los
    giros del muñeco en toda la escena (`giros`, que anota escena_lab3d al posar) y de las medidas de quien lo actúa
    (`manos_lab3d.rumbos_de_quien_actua`), no de los cuadros de este trozo: así no cambia de un trozo del video a otro.
    Sin esto el brazo derecho partía siempre del hombro sin girar y, al estirarse de golpe, giraba sobre sí mismo hasta
    79 grados en un cuadro (el tiro de básquetbol, 120, escena 1; la brazada, 110, escena 1)."""
    giros = getattr(muneco, "giros", {})
    for lado in ("l", "r"):
        b = _bisagra(act, lado)
        b.recuerdo = brazos_lab3d.recuerdo_de(manos_lab3d.rumbos_de_quien_actua(quien, giros, lado), tuple(b.brazo0), tuple(b.eje0))


def _marcos(b: _Bisagra, brazo: Vector, antebrazo: Vector, f: int) -> tuple:
    """Los giros (en el rig) del hueso del brazo y del antebrazo que van hacia `brazo` y `antebrazo` en el cuadro `f` con el
    codo de bisagra: el brazo gira en el hombro hasta que su eje del codo queda perpendicular a los dos, y el antebrazo lo
    sigue. El brazo derecho, que no dice hacia dónde dobla, parte del giro que su hombro recuerda (`_Bisagra.de_partida`)."""
    u, v = tuple(brazo.normalized()), tuple(antebrazo.normalized())
    alto = brazos_lab3d.marco(u, brazos_lab3d.eje_del_codo(b.de_partida(brazo, f), u, v), b.suyo)
    return Matrix(alto), Matrix(brazos_lab3d.sigue(alto, b.relacion, v))


def _fija(act, hueso, f: int) -> None:
    """La clave se pone antes de actualizar: si no, Blender vuelve a leer la animación de antes y borra el cambio."""
    hueso.rotation_mode = "QUATERNION"
    hueso.keyframe_insert("rotation_quaternion", frame=f)
    act._upd()


def _poner_brazo(act, lado: str, brazo: Vector, antebrazo: Vector, mano: Matrix, f: int) -> None:
    """Lista del 28 dic, 3, 5 y 153. Pone el brazo y el antebrazo del actor hacia `brazo` y `antebrazo` (rumbos en el rig)
    con el codo de bisagra, y la mano con el giro `mano` (en el rig), en el cuadro `f`. Todo brazo que mueve el
    laboratorio pasa por aquí."""
    b = _bisagra(act, lado)
    alto, bajo = _marcos(b, brazo, antebrazo, f)
    for hueso, giro in ((b.alto, alto), (b.bajo, bajo), (b.mano, mano)):
        nueva = giro.to_4x4()
        nueva.translation = hueso.matrix.translation
        hueso.matrix = nueva
        _fija(act, hueso, f)


def codos_de_bisagra(act, cuadros: list) -> None:
    """Los brazos como los dejó el doblaje de producción, con el codo de bisagra: el hombro, el codo y la muñeca se quedan
    donde están y la mano conserva su giro; lo que cambia es cuánto gira cada hueso sobre su eje. El doblaje copia el giro
    de las piezas del muñeco, que son cápsulas, y el antebrazo llegaba torcido respecto al brazo hasta 179 grados."""
    sc = bpy.context.scene
    for f in cuadros:
        sc.frame_set(f)
        for lado in ("l", "r"):
            b = _bisagra(act, lado)
            hombro, codo, muneca = b.alto.head.copy(), b.bajo.head.copy(), b.mano.head.copy()
            _poner_brazo(act, lado, codo - hombro, muneca - codo, b.mano.matrix.to_3x3(), f)


def medir_codos(act, cuadros: list) -> list:
    """Una lectura por cuadro y lado de los brazos del actor, para `brazos_lab3d.revisar_codos`: lo que dobla el codo, lo
    que el antebrazo va girado sobre su eje respecto al brazo, lo que el brazo gira en el hombro (contando desde lo que
    gira solo por ir en alto, «hombro»), hacia dónde va el brazo y su eje del codo vistos desde el pecho («brazo» y
    «eje»: con ellos se mide lo que gira sobre sí mismo de un cuadro al siguiente) y cuántos grados le faltan para colgar
    a lo largo del cuerpo («caida», contra el abajo del pecho)."""
    sc = bpy.context.scene
    serie = []
    for f in cuadros:
        sc.frame_set(f)
        for lado in ("l", "r"):
            b = _bisagra(act, lado)
            brazo, antebrazo = b.bajo.head - b.alto.head, b.mano.head - b.bajo.head
            alto, bajo = b.alto.matrix.to_3x3().normalized(), b.bajo.matrix.to_3x3().normalized()
            eje = tuple(alto @ Vector(b.suyo))
            serie.append({"cuadro": f, "lado": lado, "flexion": brazos_lab3d.flexion(tuple(brazo), tuple(antebrazo)),
                          "torsion": brazos_lab3d.torsion(_filas(alto), _filas(bajo), b.relacion),
                          "hombro": brazos_lab3d.gira_el_hombro(b.sin_girar(brazo), eje, tuple(brazo)),
                          "brazo": b.visto_del_pecho(brazo.normalized()), "eje": b.visto_del_pecho(eje),
                          "caida": b.caida(brazo)})
    return serie


def correcciones(act, serie: list) -> list:
    """Lo que valen las correcciones que el modelo trae para el codo y el hombro donde más les toca, para
    `brazos_lab3d.dormidas`: de cada brazo, el cuadro en que más dobla el codo y el cuadro en que más cuelga. Se leen del
    cuerpo ya evaluado (las mallas de quien actúa van fuera de la vista y así no se evalúan; mientras se mide, a la vista
    y sin sus modificadores, que no hacen falta para leer una clave)."""
    cuerpo = act.malla("body")
    claves = cuerpo and getattr(cuerpo.data, "shape_keys", None)
    if not claves or not serie:
        return []
    suyas = {}
    for k in claves.key_blocks:
        que = brazos_lab3d.hacia_donde(k.name)
        if que in ("dobla", "abajo"):
            suyas.setdefault((que, k.name[-1].lower()), []).append(k.name)
    elegidas = {}
    for lado in ("l", "r"):
        lecturas = [q for q in serie if q["lado"] == lado]
        for q in (max(lecturas, key=lambda q: q["flexion"]), min(lecturas, key=lambda q: q["caida"])) if lecturas else ():
            elegidas[(q["cuadro"], lado)] = q
    sc = bpy.context.scene
    oculto, modificadores = cuerpo.hide_viewport, [(m, m.show_viewport) for m in cuerpo.modifiers]
    cuerpo.hide_viewport = False
    for m, _ in modificadores:
        m.show_viewport = False
    lecturas = []
    try:
        for (f, lado), q in sorted(elegidas.items()):
            sc.frame_set(f)
            vivas = cuerpo.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks

            def vale(que: str):
                return max(vivas[n].value for n in suyas[(que, lado)]) if (que, lado) in suyas else None
            lecturas.append({"cuadro": f, "lado": lado, "flexion": q["flexion"], "caida": q["caida"], "codo": vale("dobla"),
                             "hombro": vale("abajo")})
    finally:
        cuerpo.hide_viewport = oculto
        for m, visible in modificadores:
            m.show_viewport = visible
    return lecturas


def _brazo(act, lado: str, muneca: Vector, polo: Vector, mano_quiero: Matrix, f: int) -> float:
    """Hombro y codo para que la muñeca quede en `muneca` y la mano con el giro `mano_quiero` (en el rig), con el codo de
    bisagra (`_poner_brazo`). Lo que la mano gira respecto al antebrazo lo reparte la piel del antebrazo, que sigue a la
    mano; el hueso del antebrazo no gira sobre su eje: girado, el codo salía torcido. Regresa lo que faltó para llegar."""
    S, l1, l2 = _medidas(act, lado)
    d = muneca - S
    falta = max(0.0, d.length - (l1 + l2) * 0.998)
    dist = min(d.length, (l1 + l2) * 0.998)
    d.normalize()
    a = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    h = math.sqrt(max(0.0, 1 - a * a)) * l1
    p = (polo - d * polo.dot(d)).normalized()
    codo = d * (a * l1) + p * h                              # del hombro al codo y, abajo, del codo a la muñeca (en el mundo)
    al_rig = act.rig.matrix_world.to_3x3().inverted()
    _poner_brazo(act, lado, al_rig @ codo, al_rig @ (d * dist - codo), mano_quiero, f)
    return falta


def _medidas(act, lado: str) -> tuple:
    """(hombro, largo del brazo alto, largo del antebrazo) del actor en este cuadro, en el mundo."""
    L = lado.upper()
    S = act.mundo(f"FK-Upperarm.{L}")
    return S, (act.mundo(f"FK-Upperarm.{L}", True) - S).length, (act.mundo(f"FK-Forearm.{L}", True) - act.mundo(f"FK-Forearm.{L}")).length


def agarrar(act, ruta: dict, r: float, manos: dict, cuadros: list, polos: dict | None = None, brazos: dict | None = None,
            codos: dict | None = None, suelta: tuple | None = None, pesos: dict | None = None) -> dict:
    """Las `manos` ({"l": (hacia dónde está la palma vista desde el centro del balón, hacia dónde van los dedos)}) agarran el
    balón de radio `r` en los `cuadros`. `ruta[f]` = (centro, giro 3x3) del balón: las manos van pegadas a él.
    El codo de la mano que va a buscar algo sale hacia su polo: el de `polos` ({"l": rumbo}), uno para toda la escena y
    visto desde la cadera de quien actúa, o el de `codos` ({"l": {cuadro: rumbo}}), uno por cuadro y ya en el mundo, para
    quien gira el torso mientras agarra (quien batea lo gira más de 100 grados: `escena_lab3d._swing_del_laboratorio`).
    Con `brazos` ({"r": {cuadro: (rumbo del brazo alto, rumbo del antebrazo)}}) esa mano no va a buscar nada: lleva consigo
    lo que agarra (una raqueta). El actor pone su brazo con los rumbos con los que se diseñó la jugada, así su muñeca queda
    doblada igual aunque su brazo mida distinto, y lo que lleva se va con su mano: regresa {cuadro: centro} de dónde quedó.
    Con `suelta` = (hasta, dura) el agarre va entero hasta el cuadro `hasta` y se suelta en los `dura` que siguen
    (`manos_lab3d.soltando`, la cuenta de `pensativo`): ahí el brazo va de como lo trae en ese cuadro, ya suelto, a este
    agarre, con lo que queda de él, y los dedos ya no se cierran aquí (`abrir`). La mano de arriba de quien batea suelta así
    el bate: de un cuadro al siguiente, la muñeca le brincaba del mango a donde cuelga. Con `pesos` ({cuadro: de 0 a 1}), lo
    mismo cuadro por cuadro: la mano que solo toca una pelota llega a ella y se va (`palmas_lab3d.pesos`)."""
    sc = bpy.context.scene
    listas, movido = {}, {}
    for lado, (u, dedos) in manos.items():
        m = _mano(act, lado)
        u = Vector(u).normalized()
        d = Vector(dedos)
        d = (d - u * d.dot(u)).normalized()
        listas[lado] = (m, u, d, m.cerrar(r / act.s))
    inv = None
    for f in cuadros:
        if f not in ruta:
            continue
        queda = 1.0 if not suelta else manos_lab3d.soltando(f, suelta[0], suelta[1])
        if pesos is not None:
            queda = pesos.get(f, 0.0)
        if queda <= 0.0:
            continue
        sc.frame_set(f)
        act._upd()
        centro, giro = ruta[f]
        inv = act.rig.matrix_world.to_3x3().normalized().inverted()
        for lado, (m, u, d, giros) in listas.items():
            uw, dw = giro @ u, giro @ d
            quiere = Matrix((dw, -uw, dw.cross(-uw))).transposed()
            trae = Matrix((m.dir, m.abajo, m.dir.cross(m.abajo))).transposed()
            gira = quiere @ trae.inverted()
            largo, grueso = m.largo * act.s, m.grueso * act.s
            copia = ((brazos or {}).get(lado) or {}).get(f)
            if copia:                                          # lo lleva: el brazo, con los rumbos con que se diseñó
                S, l1, l2 = _medidas(act, lado)
                _brazo(act, lado, Vector(manos_lab3d.brazo_con(S, copia[0], copia[1], l1, l2)), Vector(copia[0]), inv @ gira @ m.reposo, f)
                movido[f] = Vector(manos_lab3d.llevado(act.mundo(f"FK-Hand.{m.L}"), dw, -uw, largo, grueso, r))
            else:                                              # va a buscarlo: la muñeca, donde la mano queda sobre él
                muneca = Vector(manos_lab3d.muneca_de(centro, dw, -uw, largo, grueso, r))
                suyo = ((codos or {}).get(lado) or {}).get(f)          # el codo de este cuadro, ya en el mundo
                polo = Vector(suyo) if suyo is not None \
                    else act.rig.matrix_world.to_3x3() @ Vector((polos or {}).get(lado, (m.sx * 0.75, 0.25, -0.6)))
                mano = inv @ gira @ m.reposo
                if queda < 1.0:                                # ya lo va soltando: de como va su brazo suelto a este agarre
                    iba = _como_va(act, lado)
                    muneca, polo = iba[0].lerp(muneca, queda), iba[1].lerp(polo.normalized(), queda)
                    mano = iba[2].to_quaternion().slerp(mano.to_quaternion(), queda).to_matrix()
                falta = _brazo(act, lado, muneca, polo, mano, f)
                if falta > 0.02:
                    print(f"   ✗ MANO_NO_LLEGA {lado} cuadro {f}: {falta:.2f}", flush=True)
            if queda < 1.0:
                continue
            for nombre, q in giros.items():
                b = act.rig.pose.bones[nombre]
                b.rotation_mode = "XYZ"
                b.rotation_euler = q.to_euler("XYZ")
                b.keyframe_insert("rotation_euler", frame=f)
    return movido


def amoldar(act, lado: str, r: float, suelta: str, pesos: dict, cuadros: list) -> None:
    """Los dedos de la mano que toca una pelota de radio `r`: con la forma `suelta` cuando no la toca y amoldados a ella
    cuando sí (`_Mano.cerrar`), según `pesos`, con clave en cada uno de los `cuadros` (como `abrir`)."""
    m = _mano(act, lado)
    abierta, puesta = m.forma(suelta), m.cerrar(r / act.s)
    for nombre, q in abierta.items():
        b = act.rig.pose.bones[nombre]
        b.rotation_mode = "XYZ"
        previo = None
        for f in cuadros:
            giro = q.slerp(puesta.get(nombre, q), pesos.get(f, 0.0))
            previo = giro.to_euler("XYZ", previo) if previo is not None else giro.to_euler("XYZ")
            b.rotation_euler = previo
            b.keyframe_insert("rotation_euler", frame=f)


ROZA = 0.02                  # de la mano de quien actúa a la pelota, en metros suyos: más cerca que esto, la toca


def palmas_y_pelotas(act, muneco, cuadros: list) -> dict:
    """{(lado, pelota): [(cuadro, grados)]}: en los cuadros en que una mano de quien actúa toca una pelota o un balón, medido
    con todo ya puesto, los grados entre hacia donde ve su palma y el centro de la pelota. La toca si queda pegada a su
    palma, a su muñeca o a sus nudillos. No cuentan las manos que hacen otra cosa con los dedos (`sin_palma`: la aguja)."""
    from sports import pelota_lab3d
    sc, out = bpy.context.scene, {}
    balones = pelota_lab3d.pelotas()
    for f in cuadros if balones else ():
        sc.frame_set(f)
        act._upd()
        for lado in "lr":
            if lado in getattr(muneco, "sin_palma", ""):
                continue
            m = _mano(act, lado)
            _, _, d, n = (Vector(v) for v in brazo_y_mano(act, lado))
            muneca = act.mundo(f"FK-Hand.{m.L}")
            palma = muneca + d * (m.largo * act.s) + n * (m.grueso * act.s)
            for o, r in balones:
                if o.hide_render:
                    continue
                c = o.matrix_world.translation
                hueco = min((q - c).length - r for q in (muneca, palma, muneca + d * (m.largo * act.s / manos_lab3d.PALMA)))
                if hueco <= ROZA * act.s:
                    out.setdefault((lado, o.name), []).append((f, math.degrees(n.angle(c - palma))))
    return out


def brazo_y_mano(act, lado: str) -> tuple:
    """(brazo alto, antebrazo, dedos, palma) del actor en este cuadro, como rumbos del mundo: del hombro al codo, del codo a
    la muñeca, de la muñeca a los nudillos y hacia donde ve la palma. Con eso `manos_lab3d` mide la muñeca."""
    m = _mano(act, lado)
    alto, bajo, mano = (act.pb[f"FK-{h}.{m.L}"] for h in ("Upperarm", "Forearm", "Hand"))
    mundo = act.rig.matrix_world.to_3x3().normalized()
    gira = mundo @ mano.matrix.to_3x3().normalized() @ m.reposo.inverted()
    return (tuple(mundo @ (alto.tail - alto.head)), tuple(mundo @ (bajo.tail - bajo.head)), tuple(gira @ m.dir), tuple(gira @ m.abajo))


def _a_la_cosa(o, punto: Vector) -> float:
    """Del `punto` (en el mundo) a la caja de la cosa `o`, medida en sus propias coordenadas: 0 si el punto está dentro."""
    suyo = o.matrix_world.inverted() @ punto
    caja = [[c[i] for c in o.bound_box] for i in range(3)]
    cerca = Vector([min(max(suyo[i], min(caja[i])), max(caja[i])) for i in range(3)])
    return (o.matrix_world @ cerca - punto).length


def _a_la_superficie(o, punto: Vector) -> float:
    """Del `punto` (en el mundo) a la superficie de la cosa `o`: a su malla como se va a ver, con sus modificadores, y no a
    su caja (la de una raqueta es tan ancha como su aro, y la de una pelota tiene esquinas donde ella no llega). Sin caras,
    a su caja."""
    vista = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    hay, cerca, _, _ = vista.closest_point_on_mesh(vista.matrix_world.inverted() @ punto)
    return (vista.matrix_world @ cerca - punto).length if hay else _a_la_cosa(o, punto)


def medir_munecas(act, cuadros: list, muneco=None) -> dict:
    """{lado: [(cuadro, flexión, desvío, giro del antebrazo)]} de las dos manos del actor, como quedaron al final (lo que
    se va a ver): se mide después de todo lo que mueve brazos y manos. Con `muneco`, cada medida lleva además lo que la
    muñeca del actor se aparta de la mano del muñeco y dónde va esa, en metros del actor: lo que el vestir le sumó a la
    jugada, que no debe quebrarle el camino a la mano (`manos_lab3d.brincos_de`, MANO_A_BRINCOS). Y, de lo que el muñeco lleva en la
    mano (`en_mano`, y lo que producción le colgó: `utileria`), lo que queda de su mano y de la del actor a la cosa más
    cercana a la del muñeco, en metros del actor, o (None, None): si iba en esa mano, la del actor no se le aparta
    (`manos_lab3d.fuera_de_la_mano`). De la del muñeco se mide todo su tramo (`manos_lab3d.tramo_de_agarre`) a la caja de
    la cosa, que solo dice en qué mano va; de la del actor, del centro de su palma a la superficie de la cosa."""
    sc = bpy.context.scene
    out = {"l": [], "r": []}
    nombre = muneco.raiz.name.removesuffix("_raiz") if muneco is not None else None
    cosas = [o for o in bpy.data.objects if o.type == "MESH" and nombre and nombre in (o.get("en_mano"), o.get("utileria"))]
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        inv = act.rig.matrix_world.inverted()
        a_la_vista = [o for o in cosas if not o.hide_render and f <= o.get("en_mano_hasta", f)]
        for lado in out:
            u, b, d, p = brazo_y_mano(act, lado)
            medida = (f, *manos_lab3d.doblez(b, d, p, lado), manos_lab3d.giro(u, b, d, p, lado))
            if muneco is not None:
                del_muneco, del_actor = muneco.j[f"mano_{lado}"].matrix_world.translation, act.mundo(f"FK-Hand.{lado.upper()}")
                suya = inv @ del_muneco
                # de la mano del muñeco, todo su tramo: solo dice en qué mano va cada cosa. De la de quien lo actúa, el
                # centro de su palma, que es donde va lo que lleva (`manos_lab3d.llevado`), a la superficie de la cosa: desde
                # la pura muñeca, la pelota que el pitcher lleva en los dedos se leía a 57 mm de su mano, que es más larga
                # que la del muñeco (072); y desde todo su tramo, una mano corrida 60 mm a lo largo no se veía
                agarra_el = manos_lab3d.tramo_de_agarre(del_muneco, manos_lab3d.nudillos_del_muneco(
                    muneco.j[f"codo_{lado}"].matrix_world.translation, del_muneco, muneco.s))
                m = _mano(act, lado)
                su_palma = Vector(manos_lab3d.llevado(del_actor, d, p, m.largo * act.s, m.grueso * act.s, 0.0))
                cosa = min(((min(_a_la_cosa(o, Vector(q)) for q in agarra_el), _a_la_superficie(o, su_palma))
                            for o in a_la_vista), default=(None, None))
                medida += (tuple(inv @ del_actor - suya), tuple(suya), tuple(None if c is None else c / act.s for c in cosa))
            out[lado].append(medida)
    return out


def medir_dedos(act, lado: str, cuadros: list) -> list:
    """[(cuadro, {hueso: giro (w, x, y, z)})] de cada falange de la mano `lado`, como quedó en cada cuadro
    (`manos_lab3d.dedos_a_brincos`, DEDOS_A_BRINCOS)."""
    sc = bpy.context.scene
    m = _mano(act, lado)
    huesos = [h for dedo in (*manos_lab3d.DEDOS, "Thumb") for k in (1, 2, 3) if (h := act.pb.get(f"FK-{dedo}{k}.{m.L}")) is not None]
    serie = []
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        serie.append((f, {h.name: tuple(h.matrix_basis.to_quaternion() if h.rotation_mode != "QUATERNION" else h.rotation_quaternion)
                          for h in huesos}))
    return serie


def _mano_con(act, m: _Mano, dedos: Vector, palma: Vector) -> Matrix:
    """El giro del hueso de la mano (en el esqueleto del actor) con el que sus dedos y su palma quedan con esos rumbos del
    mundo."""
    quiere = Matrix((dedos, palma, dedos.cross(palma))).transposed()
    trae = Matrix((m.dir, m.abajo, m.dir.cross(m.abajo))).transposed()
    return act.rig.matrix_world.to_3x3().normalized().inverted() @ quiere @ trae.inverted() @ m.reposo


def _girar_mano(act, m: _Mano, dedos: Vector, palma: Vector, f: int) -> None:
    """La mano, con esos rumbos del mundo y su clave en el cuadro `f`. Falta actualizar al terminar (`act._upd()`)."""
    hueso = act.pb[f"FK-Hand.{m.L}"]
    nueva = _mano_con(act, m, dedos, palma).to_4x4()
    nueva.translation = hueso.matrix.translation
    hueso.matrix = nueva
    hueso.rotation_mode = "QUATERNION"
    hueso.keyframe_insert("rotation_quaternion", frame=f)             # la clave, antes de actualizar (ver `_brazo`)


def manos_del_muneco(act, muneco, cuadros: list) -> None:
    """Las dos manos del actor, saliendo del antebrazo del muñeco sin torcerse (`manos_lab3d.mano_del_muneco`): los dedos
    por donde va su antebrazo y la palma hacia adentro, con el pulgar al frente. Producción le da a la mano el giro de
    la del muñeco más el que el esqueleto del actor trae de reposo, que sale distinto en cada mano: la izquierda de la
    actriz quedaba girada 34 grados sobre el antebrazo en todos los cuadros de todas las escenas (colgando, la palma
    veía al frente, como quien pide algo) y las del actor alto, 10 grados fuera del antebrazo (lista de SM, 114 y 147;
    medido el 29 dic). De aquí parten el brazo suelto, las muñecas (`munecas`) y los gestos; la mano que agarra algo
    o toca un punto se pone después, con lo suyo."""
    sc = bpy.context.scene
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        for lado in "lr":
            giro = muneco.j[f"mano_{lado}"].matrix_world.to_3x3().normalized()
            dedos, palma = (giro @ Vector(v) for v in manos_lab3d.mano_del_muneco(lado))
            _girar_mano(act, _mano(act, lado), dedos, palma, f)
        act._upd()


def munecas(act, cuadros: list) -> dict:
    """Las manos que no llevan nada, acomodadas a su antebrazo. Al doblar al muñeco, la mano del actor copia el giro de la
    del muñeco, que no tiene muñeca (su mano es la punta del antebrazo); como el brazo del actor mide distinto y su codo
    queda en otro lado, la mano salía doblada hasta 90 grados respecto a su propio antebrazo (lista del 28 dic: 4, 59 y
    147). Aquí cada mano se queda con el rumbo que traía hasta donde una muñeca suelta se dobla (`manos_lab3d.COMODA`) y un
    antebrazo gira. Las manos que agarran algo se acomodan después, con su objeto. Regresa cuántos grados movió, lo más,
    cada mano."""
    sc = bpy.context.scene
    movio = {"l": 0.0, "r": 0.0}
    for f in cuadros:
        sc.frame_set(f)
        act._upd()
        for lado in movio:
            u, b, d, p = brazo_y_mano(act, lado)
            cabe = manos_lab3d.acomodar(u, b, d, p, lado, manos_lab3d.COMODA)
            if cabe["movio"] < 0.05:
                continue
            movio[lado] = max(movio[lado], cabe["movio"])
            _girar_mano(act, _mano(act, lado), Vector(cabe["dedos"]), Vector(cabe["palma"]), f)
        act._upd()
    return movio


def punto_de_la_cabeza(act, reposo: Vector) -> Vector:
    """Dónde está en este cuadro un punto de la cabeza dado con el actor en reposo (metros del actor)."""
    b = act.pb["FK-Head"]
    return act.rig.matrix_world @ (b.matrix @ (b.bone.matrix_local.inverted() @ reposo))


def barbilla(act) -> Vector:
    """La punta de la barbilla del actor en reposo, leída de su malla (cada actor la tiene a otra altura)."""
    if getattr(act, "_barbilla", None) is None:
        from sports import reparto_lab3d
        alto = reparto_lab3d.CABEZA[act.nombre]["barba"]
        cara = act.malla("head") or act.malla("body")
        frente = [v.co for v in cara.data.vertices if abs(v.co.x) < 0.012 and alto - 0.015 < v.co.z < alto + 0.03]
        act._barbilla = min(frente, key=lambda v: v.y).copy() if frente else Vector((0.0, -0.15, alto + 0.02))
    return act._barbilla


def _toca(act, m: _Mano, lado: str, punto: Vector, dedos: Vector, palma: Vector, del_puno: Vector, polo: Vector) -> tuple:
    """(dónde va la muñeca, en el mundo; el giro de la mano, en el rig) de la mano `lado` que toca `punto` con el punto suyo
    `del_puno` (medido desde la muñeca, en reposo): con los dedos hacia `dedos` y la palma viendo a `palma` (ejes del
    mundo) hasta donde la muñeca y el antebrazo de este actor pueden (`manos_lab3d.tocar`)."""
    S, l1, l2 = _medidas(act, lado)
    suyo = tuple(del_puno.dot(e) * act.s for e in (m.dir, m.abajo, m.dir.cross(m.abajo)))
    cabe = manos_lab3d.tocar(tuple(S), l1, l2, tuple(polo), tuple(punto), tuple(dedos), tuple(palma), suyo, lado)
    d, p = Vector(cabe["dedos"]), Vector(cabe["palma"])
    quiere = Matrix((d, p, d.cross(p))).transposed()
    trae = Matrix((m.dir, m.abajo, m.dir.cross(m.abajo))).transposed()
    inv = act.rig.matrix_world.to_3x3().normalized().inverted()
    return Vector(cabe["muneca"]), inv @ quiere @ trae.inverted() @ m.reposo


def _como_va(act, lado: str) -> tuple:
    """(la muñeca, en el mundo; hacia dónde va el codo; el giro de la mano, en el rig) del brazo `lado` en este cuadro."""
    L = lado.upper()
    S = act.mundo(f"FK-Upperarm.{L}")
    return act.mundo(f"FK-Hand.{L}"), (act.mundo(f"FK-Forearm.{L}") - S).normalized(), act.pb[f"FK-Hand.{L}"].matrix.to_3x3().normalized()


def pensativo(act, cuadros: list, hasta: int | None = None, suelta: int = 0, sostiene: bool = True) -> list:
    """El puño derecho debajo de la barbilla y la mano izquierda sosteniendo ese codo, medidos en este actor y en cada
    cuadro (la cabeza se mueve mientras piensa). Con las medidas del muñeco el puño quedaba en la clavícula y la otra mano
    en el aire (lista del 28 dic: L10, L11 y L43). Cada mano toca lo suyo con el giro que su brazo puede: con un giro
    fijo, el mismo para todos, el antebrazo izquierdo giraba 105 grados de los 85 que puede y la muñeca derecha se iba
    23 hacia el pulgar (medido el 29 dic).
    La pose se sostiene hasta el cuadro `hasta` y se suelta en los `suelta` que siguen (`manos_lab3d.soltando`): ahí cada
    brazo va de esta pose a lo que hace después, que es como lo trae en ese cuadro. Soltarla de un cuadro al siguiente
    hacía saltar las muñecas de 3 a 5 cm y girar hasta 116 grados. Sin `sostiene`, la izquierda no se toca: cuelga, como la
    dejó la pose (no todos piensan igual: lista del 28 dic, 22). Regresa a cuánto quedaron los nudillos de la barbilla
    en cada cuadro en que la pose va entera (metros del actor)."""
    sc = bpy.context.scene
    md, mi = _mano(act, "r"), _mano(act, "l")
    punta = barbilla(act)
    nudillo = act.pb["FK-Middle1.R"].bone.head_local - md.muneca          # de la muñeca a lo alto del puño cerrado
    lejos = []
    for f in cuadros:
        queda = 1.0 if hasta is None else manos_lab3d.soltando(f, hasta, suelta)
        if queda <= 0.0:
            continue
        sc.frame_set(f)
        act._upd()
        iba = {lado: _como_va(act, lado) for lado in "rl"} if queda < 1.0 else {}
        ejes = act.rig.matrix_world.to_3x3().normalized()               # +x a su izquierda, -y al frente
        barba = punto_de_la_cabeza(act, punta)
        toca = barba + ejes @ Vector((0.0, -0.004, -0.028)) * act.s      # justo debajo de la barbilla
        polos = {"r": ejes @ Vector((-0.5, -0.45, -0.75)), "l": ejes @ Vector((0.75, -0.2, -0.65))}
        pose = {"r": _toca(act, md, "r", toca, ejes @ Vector((0.38, -0.12, 0.92)), ejes @ Vector((-0.25, 1.0, 0.1)), nudillo, polos["r"])}
        _brazo(act, "r", pose["r"][0], polos["r"], pose["r"][1], f)
        act._upd()
        codo = act.mundo("FK-Forearm.R")
        if sostiene:
            pose["l"] = _toca(act, mi, "l", codo + ejes @ Vector((0.012, -0.006, -0.04)) * act.s, ejes @ Vector((-1.0, -0.1, 0.12)),
                              ejes @ Vector((0.0, 0.3, 0.95)), mi.dir * mi.largo + mi.abajo * mi.grueso, polos["l"])
        if queda < 1.0:                                                  # ya la va soltando: de esta pose a lo que sigue
            for lado in pose:
                muneca, polo, mano = iba[lado]
                giro = mano.to_quaternion().slerp(pose[lado][1].to_quaternion(), queda).to_matrix()
                _brazo(act, lado, muneca.lerp(pose[lado][0], queda), polo.lerp(polos[lado].normalized(), queda), giro, f)
            act._upd()
            continue
        if sostiene:
            _brazo(act, "l", pose["l"][0], polos["l"], pose["l"][1], f)
            act._upd()
        lejos.append((act.mundo("FK-Middle1.R") - barba).length / act.s)
    return lejos


def hondura(act, centro: Vector, r: float) -> tuple[float, int]:
    """(cuánto entra la piel del actor en el balón, cuántos vértices lo tocan) en el cuadro actual, en unidades."""
    o = act.malla("body")
    escondida, o.hide_viewport = o.hide_viewport, False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    peor, tocan = 0.0, 0
    for v in me.vertices:
        d = r - ((mw @ v.co) - centro).length
        peor = max(peor, d)
        tocan += d > -0.02
    ev.to_mesh_clear()
    o.hide_viewport = escondida
    return peor, tocan


def claro_a_la_ropa(act, ruta: dict, r: float, cuadros: list, muestras: int = 6) -> tuple:
    """Lo que mide BALON_PEGADO_A_LA_ROPA: (metros de quien actúa, cuadro) de lo menos que queda entre el balón que enseña
    con las dos manos (`ruta` = {cuadro: (centro, giro)} y radio `r`, en el mundo) y su playera y su pantalón (el puño de la
    manga larga no cuenta: va junto a la mano que lo lleva), como salen en el render: ya dobladas y con sus pliegues, sin subdividir, en
    `muestras` de los `cuadros` que se visten y en el último. Negativo: lo que la tela entra en el balón. Sin prendas a la
    vista o sin cuadros, (None, None). Mientras se mide, las prendas se evalúan; al terminar quedan como estaban."""
    prendas = [o for parte, o in ropa_lab3d._prendas(act) if parte != "manga"]
    cuadros = sorted(f for f in cuadros if f in ruta)
    if not prendas or not cuadros:
        return None, None
    sc = bpy.context.scene
    antes = [(o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers]) for o in prendas]
    for o in prendas:
        o.hide_viewport = False
        for m in o.modifiers:
            m.show_viewport = m.show_render and m.type != "SUBSURF"
    mejor, cuadro0 = (None, None), sc.frame_current
    try:
        for f in sorted({*cuadros[::max(1, len(cuadros) // muestras)], cuadros[-1]}):
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            centro = Vector(ruta[f][0])
            for o in prendas:
                ev = o.evaluated_get(dg)
                if ev.hide_render:
                    continue                            # en este cuadro no se dibuja: hay tomas que esconden a quien actúa
                me, mw = ev.to_mesh(), ev.matrix_world
                cerca = (min(((mw @ v.co) - centro).length for v in me.vertices) - r) / act.s if me.vertices else None
                ev.to_mesh_clear()
                if cerca is not None and (mejor[0] is None or cerca < mejor[0]):
                    mejor = (cerca, f)
    finally:
        for o, escondida, mods in antes:
            o.hide_viewport = escondida
            for m, se_ve in mods:
                m.show_viewport = se_ve
        sc.frame_set(cuadro0)
    return mejor


# ---------------------------------------------------------------- la mano suelta y la ropa

class _Abajo:
    """El pantalón y las piernas del actor como quedan en cada cuadro, para medir qué tan metida va una mano (lista del 28
    dic, 114). Mientras se mide, esas dos mallas se evalúan solo con el esqueleto: la malla de reposo ya doblada, sin
    subdividir y sin el grueso de la tela (su cara de afuera es la que cuenta). Cada pierna lleva lo suyo (y las dos, lo
    del centro): así la otra pierna no cuenta como si fuera la tela de esta."""
    LEJOS = 0.32            # metros del actor: más lejos que esto del eje de la cadera o de la pierna, la mano no toca nada

    def __init__(self, act):
        self.act, self.piezas, self.antes = act, [], []
        cuerpo = act.malla("body")
        cintura = act.pb["FK-Thigh.L"].bone.head_local.z + 0.12
        for o in (act.malla("pantalon"), cuerpo):
            if o is None or o.hide_render:
                continue
            me = o.data
            fuera = set()
            if o is cuerpo:                              # de la piel, lo que se dibuja de la cintura para abajo: en reposo los
                g = o.vertex_groups.get("mask_modifier") or o.vertex_groups.get("mask")      # brazos van en cruz, arriba
                fuera = {v.index for v in me.vertices if g is not None and any(x.group == g.index and x.weight > 0 for x in v.groups)}
                fuera |= {v.index for v in me.vertices if v.co.z > cintura}
            caras = {"l": [], "r": []}
            for q in me.polygons:
                if fuera.intersection(q.vertices):
                    continue
                xs = [me.vertices[k].co.x for k in q.vertices]
                if max(xs) > -0.02:
                    caras["l"].append(tuple(q.vertices))
                if min(xs) < 0.02:
                    caras["r"].append(tuple(q.vertices))
            if not (caras["l"] or caras["r"]):
                continue
            self.antes.append((o, o.hide_viewport, [(m, m.show_viewport) for m in o.modifiers]))
            o.hide_viewport = False
            for m in o.modifiers:
                m.show_viewport = m.type == "ARMATURE"
            self.piezas.append((o, caras, len(me.vertices), self._orillas(o) if o is not cuerpo else []))

    def _orillas(self, o) -> list:
        """[(i, j, "abajo" o "arriba", lados)] de las aristas donde la tela se acaba: la orilla de cada pierna del short
        (donde se cortó) y la de la cintura. Ahí la tela, para medir, sigue con un faldón (`manos_lab3d.faldon`)."""
        from collections import Counter
        me = o.data
        corte = o.get("corte")
        cadera = self.act.pb["FK-Thigh.L"].bone.head_local.z
        libres = {e for e, n in Counter(e for q in me.polygons for e in q.edge_keys).items() if n == 1}
        out = []
        for e in me.edges:
            i, j = e.vertices
            a, b = me.vertices[i].co, me.vertices[j].co
            if corte is not None and abs(a.z - corte) < 1e-4 and abs(b.z - corte) < 1e-4:
                out.append((i, j, "abajo", "l" if a.x + b.x > 0 else "r"))
            elif (min(i, j), max(i, j)) in libres and min(a.z, b.z) > max(cadera, (corte or 0.0) + 0.05):
                out.append((i, j, "arriba", ("l" if max(a.x, b.x) > -0.02 else "") + ("r" if min(a.x, b.x) < 0.02 else "")))
        return out

    def cierra(self) -> None:
        for o, escondida, mods in self.antes:
            o.hide_viewport = escondida
            for m, se_ve in mods:
                m.show_viewport = se_ve

    def ahora(self) -> dict:
        """Lo que hay en este cuadro, en el mundo: de cada lado, el eje (de la cadera a la rodilla y al tobillo, en tramos) y
        sus mallas."""
        import numpy as np
        dg = bpy.context.evaluated_depsgraph_get()
        a = self.act
        caderas = {L: a.mundo(f"FK-Thigh.{L.upper()}") for L in "lr"}
        centro = (caderas["l"] + caderas["r"]) / 2
        hay = {L: {"tramos": [(centro, caderas[L]), (caderas[L], a.mundo(f"FK-Shin.{L.upper()}")),
                              (a.mundo(f"FK-Shin.{L.upper()}"), a.mundo(f"FK-Foot.{L.upper()}"))], "arboles": []} for L in "lr"}
        for o, caras, n, orillas in self.piezas:
            ev = o.evaluated_get(dg)
            if len(ev.data.vertices) != n:               # algo más le cambió la malla: no se puede medir contra ella
                continue
            cos = np.empty(3 * n, dtype=np.float32)
            ev.data.vertices.foreach_get("co", cos)
            m = np.array(ev.matrix_world, dtype=np.float32)
            cos = (cos.reshape(n, 3) @ m[:3, :3].T + m[:3, 3]).tolist()
            # el faldón: la tela sigue más allá de cada orilla, cerrándose. Sin él, lo que le falta a la mano cambiaba de
            # golpe cuando un dedo cruzaba la orilla del short (abajo de ella solo hay pierna, más angosta) o la cintura
            mas = {"l": [], "r": []}
            sigue, donde = {}, {}
            arriba = [k for i, j, cual, _ in orillas if cual == "arriba" for k in (i, j)]
            if arriba:
                medio = Vector(np.mean([cos[k] for k in arriba], axis=0).tolist())
                if (medio - centro).length > 1e-6:
                    sigue["arriba"], donde["arriba"] = (medio - centro).normalized(), centro
            for L in "lr":
                pierna = hay[L]["tramos"][1]
                if (pierna[1] - pierna[0]).length > 1e-6:
                    sigue["abajo" + L], donde["abajo" + L] = (pierna[1] - pierna[0]).normalized(), pierna[0]
            largo, nuevos = manos_lab3d.FALDON[0] * a.s, {}
            for i, j, cual, lados in orillas:
                clave = cual if cual == "arriba" else cual + lados
                if clave not in sigue:
                    continue
                for k in (i, j):
                    if (k, clave) not in nuevos:
                        nuevos[k, clave] = len(cos)
                        cos.append(list(manos_lab3d.faldon(cos[k], donde[clave], sigue[clave], largo)))
                for L in lados:
                    mas[L].append((i, j, nuevos[j, clave], nuevos[i, clave]))
            for L in "lr":
                if caras[L]:
                    hay[L]["arboles"].append(BVHTree.FromPolygons(cos, caras[L] + mas[L]))
        return hay

    def afuera(self, hay: dict, punto: Vector) -> tuple:
        """(qué tan afuera queda `punto` de la tela o de la piel, medido desde el eje de la pierna hacia él y negativo si
        está adentro; ese rumbo, hacia afuera). (1e9, None) si queda lejos o no hay nada entre el eje y él. Se mide desde
        el eje y no con la cara más cercana: en la orilla del short la cara más cercana es la de su fondo, que ve hacia
        abajo, y un dedo de afuera contaba como metido."""
        from mathutils.geometry import intersect_point_line
        lejos = self.LEJOS * self.act.s
        mejor = None
        for L, lado in hay.items():
            for a, b in lado["tramos"]:
                c, k = intersect_point_line(punto, a, b)
                c = a if k <= 0 else b if k >= 1 else c
                if mejor is None or (punto - c).length < mejor[0]:
                    mejor = ((punto - c).length, c, L)
        radio, base, L = mejor
        if not 1e-6 < radio < lejos:
            return 1e9, None
        rumbo = (punto - base) / radio
        desde, cara = base + rumbo * lejos, 0.0
        for arbol in hay[L]["arboles"]:
            loc, _nor, _cara, d = arbol.ray_cast(desde, -rumbo, lejos)
            if loc is not None:
                cara = max(cara, lejos - d)
        return (radio - cara, rumbo) if cara > 0 else (1e9, None)


def _puntos_de_la_mano(act, lado: str) -> list:
    """[(punto en el mundo, su grueso en el mundo)] de la mano en este cuadro: la muñeca, la palma y cada falange."""
    m = _mano(act, lado)
    if not hasattr(m, "gruesos"):
        m.gruesos = {}
        for dedo in (*manos_lab3d.DEDOS, "Thumb"):
            for k in (1, 2, 3):
                hueso = act.pb.get(f"FK-{dedo}{k}.{m.L}")
                if hueso is None:
                    continue
                b = hueso.bone
                medio = (b.head_local + b.tail_local) / 2
                lados = [m._piel(medio, manos_lab3d.GRUESO_DE_DEDO, d) for d in (m.abajo, -m.abajo)]
                m.gruesos[hueso.name] = max(0.004, min(0.014, sum(lados) / 2))
    mundo = act.rig.matrix_world
    pts = [(act.mundo(f"FK-Hand.{m.L}"), 1.5 * m.grueso * act.s)]
    giro = mundo.to_3x3().normalized() @ act.pb[f"FK-Hand.{m.L}"].matrix.to_3x3().normalized() @ m.reposo.inverted()
    pts.append((pts[0][0] + giro @ m.dir * (m.largo * act.s), m.grueso * act.s))
    for nombre, r in m.gruesos.items():
        hueso = act.pb[nombre]
        pts.append((mundo @ ((hueso.head + hueso.tail) / 2), r * act.s))
        pts.append((mundo @ hueso.tail, r * act.s))
    return pts


def _falta(abajo: _Abajo, hay: dict, pts: list, libre: float, arriba: Vector) -> Vector:
    """Lo que hay que correr la mano (en el mundo) para que ninguno de sus puntos quede a menos de `libre` del pantalón o
    de la pierna: se empuja hacia afuera de lo que toca, a lo llano (sin subir ni bajar respecto al `arriba` de la
    cadera: `manos_lab3d.llano`), y se vuelve a medir, hasta cuatro veces."""
    corre = Vector((0, 0, 0))
    for _ in range(4):
        peor, empuja = 0.0, Vector((0, 0, 0))
        for punto, grueso in pts:
            sd, nor = abajo.afuera(hay, punto + corre)
            if nor is not None and grueso + libre - sd > 0:
                peor = max(peor, grueso + libre - sd)
                empuja += nor * (grueso + libre - sd)
        if peor < 1e-4 or empuja.length < 1e-9:
            break
        corre += Vector(manos_lab3d.llano(tuple(empuja.normalized() * peor), tuple(arriba)))
    return corre


def _con_el_brazo(hombro: Vector, muneca: Vector, corrida: Vector) -> tuple:
    """(dónde queda la muñeca, lo que gira el brazo entero desde el hombro) al correr la muñeca `corrida` sin doblar ni
    estirar el codo (`manos_lab3d.sin_doblar`): así mueve el vestir la mano que despega o que arrima, y así se cuenta
    antes dónde va a quedar."""
    queda = Vector(manos_lab3d.sin_doblar(tuple(hombro), tuple(muneca), tuple(corrida)))
    return queda, (muneca - hombro).rotation_difference(queda - hombro).to_matrix()


def _arrima(abajo: _Abajo, hay: dict, pts: list, libre: float, arriba: Vector, peso: float, s: float, hombro: Vector) -> Vector:
    """Lo que hay que acercar a la cadera (en el mundo) la mano que va a apoyarse en ella y no la toca: hacia el eje de la
    pierna, a lo llano (`manos_lab3d.llano`), hasta que su punto más cercano quede a `libre` de la tela, y de eso la
    parte `peso` en que la pose ya está puesta (`manos_lab3d.arrimo`). El rumbo es siempre el de la muñeca (`pts[0]`): el
    del punto más cercano cambia de un dedo a otro y la mano brincaría. Lo que le sobra se mide con la mano ya movida
    como la mueve el vestir, girando el brazo entero desde el `hombro` (`_con_el_brazo`), y se busca hasta dónde avanza
    sin pasarse (`manos_lab3d.hasta_tocar`): contando con la mano movida derecho, los nudillos, que van más lejos del
    hombro que la muñeca, entraban 5 mm en el pantalón (105, 29 dic: la cuenta daba 1.7 mm y quedaba a -5.1)."""
    muneca = pts[0][0]
    _, rumbo = abajo.afuera(hay, muneca)
    if rumbo is None or peso <= 0.0:
        return Vector((0, 0, 0))
    hacia = Vector(manos_lab3d.llano(tuple(-rumbo), tuple(arriba)))

    def sobra(cabe: float) -> float:                        # lo que le queda para tocar con la muñeca corrida `cabe`
        gira = _con_el_brazo(hombro, muneca, hacia * cabe)[1]
        cerca = [sd - grueso for punto, grueso in pts for sd, nor in (abajo.afuera(hay, hombro + gira @ (punto - hombro)),)
                 if nor is not None]
        return min(cerca) - libre if cerca else 0.0

    cabe = manos_lab3d.hasta_tocar(sobra, manos_lab3d.ARRIMA_TOPE * s, 1e-4 * s)
    return hacia * (manos_lab3d.arrimo(cabe / s + manos_lab3d.ROPA_LIBRE, peso) * s)


def _libres(muneco, ocupadas: dict | None, quien: dict | None) -> dict:
    """{lado: los cuadros en que ese brazo va suelto}: los que anota la jugada (`sueltos`), menos aquellos en que las dos
    manos van juntas y aquellos en que esa mano lleva algo (`ocupadas`). Van juntas cuando lo dice
    `manos_lab3d.van_juntas` con los giros de los brazos del muñeco en ese cuadro (`giros`, que la jugada deja anotados
    de toda la escena) y las medidas de `quien` lo actúa (`escena_lab3d.CUERPO`; sin ellas, ninguno). A quien nada (`nada`)
    no se le quitan: a donde van juntas las manos del muñeco las suyas no llegan, y se paraban en seco (154, 30 dic)."""
    juntas = set()
    if quien and not getattr(muneco, "nada", False):
        juntas = {f for f, (izq, der) in getattr(muneco, "giros", {}).items() if manos_lab3d.van_juntas(quien, izq, der)}
    return {lado: set(getattr(muneco, "sueltos", {}).get(lado, ())) - juntas - set((ocupadas or {}).get(lado, ())) for lado in "lr"}


def con_sus_rumbos(act, muneco, cuadros: list, ocupadas: dict | None = None, quien: dict | None = None) -> dict:
    """El brazo que va suelto (cuelga, se mece, corre, festeja con los brazos arriba; no va a ningún punto), con los rumbos
    del muñeco y desde el hombro de quien lo actúa (`manos_lab3d.brazo_con`); cuando la mano va abajo, el brazo se abre
    hacia afuera lo que piden sus hombros y cuelga a plomo respecto a la cadera (`manos_lab3d.con_sus_hombros`): con los
    rumbos tal cual, a la actriz, de hombros angostos, la mano le quedaba delante de la cadera, y al actor alto, sobre
    el short y delante del muslo cuando el torso va ladeado. Y la mano, en la medida en que cuelga
    (`manos_lab3d.cuelga`), lleva los dedos por donde va el antebrazo y la palma hacia su pierna
    (`manos_lab3d.palma_a_la_pierna`): de canto contra el muslo, el meñique se le metía hasta 8 cm. Producción pone la muñeca del actor donde
    la tiene el muñeco, que tiene otros hombros y otros brazos: el actor alto, con el torso 8 cm más largo, llevaba el
    brazo colgado estirado del todo, con el codo trabado, hacia una muñeca que no alcanza, y la actriz, de hombros
    angostos, lo llevaba abierto (lista de SM, L21 y 114). Cuáles van sueltos lo dice la jugada (`sueltos`, que anota
    escena_lab3d al posar): el que cuelga y los de estar parado, correr, caminar, patear y festejar. No cuentan los cuadros
    en que esa mano lleva algo (`ocupadas`: lo que sigue a la mano del muñeco se quedaría flotando), ni aquellos en que
    las dos manos van juntas (`manos_lab3d.van_juntas`, con las medidas de `quien` lo actúa). El brazo que va a un punto (toca,
    señala, agarra) se queda como lo deja producción, en su punto. De una forma a la otra se pasa poco a poco
    (`manos_lab3d.suelto`), contando con los cuadros de toda la escena y no solo con los de este trozo: copiar los rumbos solo
    cuando la muñeca del muñeco quedaba fuera de su alcance hacía brincar la mano de la corredora 11 cm de un cuadro al
    siguiente cada vez que el braceo cruzaba esa raya (29 dic). Y al festejar, la mano que va suelta no tapa la cara de
    su dueño: a la actriz, con la cabeza más ancha que los hombros, los dos puños del festejo le quedaban delante de la
    boca; el puño se corre hacia su lado lo que dice `manos_lab3d.libra_la_cara` (sale solo de los giros del brazo del
    muñeco en toda la escena y de las medidas de quien actúa, no de cómo va la cabeza en ese cuadro: así no cambia
    porque la cabeza asienta, ni de un trozo del video a otro) y el brazo gira entero desde el hombro, con el codo
    como iba (`manos_lab3d.sin_doblar`) y con la mano: si la mano se queda como iba, la muñeca se quiebra y el puño queda
    atrás de donde se calculó (19 mm, medido en el festejo de voleibol de playa). Regresa {lado: lo más que su muñeca quedó de la del muñeco, en metros del actor}."""
    sc = bpy.context.scene
    rampa = int(round(manos_lab3d.RAMPA_SUELTO * sc.render.fps))
    libres = _libres(muneco, ocupadas, quien)
    sin_prisa = int(round(manos_lab3d.CARA_SIN_PRISA * sc.render.fps))
    se_abre = {lado: manos_lab3d.libra_la_cara(quien, getattr(muneco, "giros", {}), lado, sin_prisa, getattr(muneco, "festeja", ()))
               if quien else {} for lado in "lr"}
    por_fuera = {lado: manos_lab3d.libra_la_cadera(quien, getattr(muneco, "giros", {}), lado, sin_prisa, getattr(muneco, "a_colgar", {}).get(lado, ()))
                 if quien else {} for lado in "lr"}
    lejos = {"l": 0.0, "r": 0.0}
    for f in cuadros:
        pesos = {lado: manos_lab3d.suelto(f, libres[lado], rampa, 1, sc.frame_end) for lado in "lr"}
        if not any(pesos.values()):
            continue
        sc.frame_set(f)
        act._upd()
        for lado, k in pesos.items():
            if k < 1e-4:
                continue
            m = _mano(act, lado)
            S, l1, l2 = _medidas(act, lado)
            hombro, codo, mano = (muneco.j[f"{n}_{lado}"].matrix_world.translation for n in ("hombro", "codo", "mano"))
            alto, bajo = codo - hombro, mano - codo
            if alto.length < 1e-6 or bajo.length < 1e-6:
                continue
            ahora, su_codo = act.mundo(f"FK-Hand.{m.L}"), act.mundo(f"FK-Forearm.{m.L}")
            arriba = muneco.raiz.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))      # el de la cadera, no el del torso
            costado = muneco.torso.matrix_world.to_3x3().normalized() @ Vector((1, 0, 0))
            alto, bajo = manos_lab3d.con_sus_hombros(tuple(S), tuple(hombro), tuple(mano), tuple(alto), tuple(bajo), l1 + l2, lado,
                                                     tuple(arriba), tuple(costado))
            suya = Vector(manos_lab3d.brazo_con(tuple(S), alto, bajo, l1, l2))
            # la mano que va de paso junto a la cadera pasa por fuera de ella (se corre la muñeca), y al festejar no tapa su propia
            # cara (se corre el puño): las dos, hacia su lado y con el brazo entero girando desde el hombro
            gira = None
            al_lado = muneco.raiz.matrix_world.to_3x3().normalized() @ Vector((1, 0, 0))                 # el de la cadera
            no_cruza = 0.0
            if getattr(muneco, "nada", False):              # y a quien nada las manos no se le enciman al frente
                no_cruza = manos_lab3d.sin_cruzar(m.sx * (suya - muneco.raiz.matrix_world.translation).dot(al_lado) / muneco.s)
            for corre, eje, largo in ((max(por_fuera[lado].get(f, 0.0), no_cruza), al_lado, 0.0),
                                      (se_abre[lado].get(f, 0.0), costado, m.largo * act.s)):
                if corre * muneco.s <= 1e-9:
                    continue
                punto = suya + Vector(bajo).normalized() * largo
                libra = Vector(manos_lab3d.sin_doblar(tuple(S), tuple(punto), tuple(eje * (m.sx * corre * muneco.s))))
                abre = (punto - S).rotation_difference(libra - S).to_matrix()
                alto, bajo, suya = tuple(abre @ Vector(alto)), tuple(abre @ Vector(bajo)), S + abre @ (suya - S)
                gira = abre if gira is None else abre @ gira
            muneca = ahora.lerp(suya, k)
            polo = (su_codo - S).normalized().lerp(Vector(alto), k)
            a_lo_largo = (muneca - S).normalized()
            if (polo - a_lo_largo * polo.dot(a_lo_largo)).length < 1e-3:               # brazo recto: el codo, atrás y afuera
                polo = act.rig.matrix_world.to_3x3().normalized() @ Vector((m.sx * 0.5, 0.8, -0.3))
            lejos[lado] = max(lejos[lado], (muneca - ahora).length / act.s)
            como_va = act.pb[f"FK-Hand.{m.L}"].matrix.to_3x3().normalized()
            if gira is not None:                # y la mano gira con el brazo, en la medida en que ya va suelto: con la mano como
                mundo = act.rig.matrix_world.to_3x3().normalized()       # iba, la muñeca se quebraba y el puño se quedaba atrás
                gira = Quaternion().slerp(gira.to_quaternion(), k).to_matrix()
                como_va = mundo.inverted() @ gira @ mundo @ como_va
            # la mano que cuelga: los dedos por donde va el antebrazo y la palma hacia su pierna, en la medida en que cuelga
            pende = k * manos_lab3d.cuelga(tuple(hombro), tuple(mano), tuple(arriba))
            palma = manos_lab3d.palma_a_la_pierna(bajo, tuple(muneca), tuple(act.mundo(f"FK-Thigh.{m.L}")),
                                                  tuple(act.mundo(f"FK-Shin.{m.L}"))) if pende > 1e-3 else None
            if palma is not None:
                asi = _mano_con(act, m, Vector(bajo).normalized(), Vector(palma))
                como_va = como_va.to_quaternion().slerp(asi.to_quaternion(), pende).to_matrix()
            _brazo(act, lado, muneca, polo, como_va, f)
    return lejos


def palmas_al_colgar(act, muneco, cuadros: list, ocupadas: dict | None = None, quien: dict | None = None) -> dict:
    """{lado: [(cuadro, qué tanto cuelga ese brazo, grados de su palma al rumbo de su pierna)]} de las manos que van sueltas,
    como quedaron al final (se mide después de todo lo que mueve brazos y manos). Lo que cuelga cuenta también lo suelto
    que va el brazo en ese cuadro (`manos_lab3d.suelto`). Con eso se revisa PALMA_LEJOS_DE_LA_PIERNA
    (`manos_lab3d.palma_lejos`): la mano que cuelga lleva la palma hacia su pierna (`manos_lab3d.palma_a_la_pierna`)."""
    sc = bpy.context.scene
    rampa = int(round(manos_lab3d.RAMPA_SUELTO * sc.render.fps))
    libres = _libres(muneco, ocupadas, quien)
    out = {"l": [], "r": []}
    for f in cuadros:
        pesos = {lado: manos_lab3d.suelto(f, libres[lado], rampa, 1, sc.frame_end) for lado in "lr"}
        if not any(pesos.values()):
            continue
        sc.frame_set(f)
        act._upd()
        arriba = muneco.raiz.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))
        for lado, k in pesos.items():
            if k < 1e-4:
                continue
            L = lado.upper()
            hombro, mano = (muneco.j[f"{n}_{lado}"].matrix_world.translation for n in ("hombro", "mano"))
            _, _, dedos, palma = brazo_y_mano(act, lado)
            hacia = manos_lab3d.palma_a_la_pierna(dedos, tuple(act.mundo(f"FK-Hand.{L}")), tuple(act.mundo(f"FK-Thigh.{L}")),
                                                  tuple(act.mundo(f"FK-Shin.{L}")))
            if hacia is None:
                continue
            grados = math.degrees(math.acos(max(-1.0, min(1.0, Vector(palma).normalized().dot(Vector(hacia))))))
            out[lado].append((f, k * manos_lab3d.cuelga(tuple(hombro), tuple(mano), tuple(arriba)), grados))
    return out


def manos_ante_la_cara(act, muneco, cuadros: list, ocupadas: dict | None = None, quien: dict | None = None) -> dict:
    """{lado: [(cuadro, tamaños del muñeco que a esa mano le faltan para dejar libre la cara de su dueño)]} de las manos que
    van sueltas del todo mientras festeja, como quedaron al final (se mide después de todo lo que mueve brazos y manos)
    y contra la cabeza de verdad, como va en ese cuadro: el centro del puño respecto a la punta de la barbilla, y solo
    si está de lleno ante la cara (`manos_lab3d.fuera_de_la_cara`). Con eso se revisa MANO_TAPA_SU_CARA
    (`manos_lab3d.tapan_la_cara`). La mano que toca la barbilla al pensar o que lleva algo no va suelta y no se cuenta:
    esa va a su punto; el braceo de quien corre, tampoco."""
    sc = bpy.context.scene
    rampa = int(round(manos_lab3d.RAMPA_SUELTO * sc.render.fps))
    libres = _libres(muneco, ocupadas, quien)
    festeja = getattr(muneco, "festeja", ())
    cabeza_, punta = act.pb["FK-Head"], barbilla(act)
    out = {"l": [], "r": []}
    for f in cuadros:
        sueltas = [lado for lado in "lr" if f in festeja and manos_lab3d.suelto(f, libres[lado], rampa, 1, sc.frame_end) >= 1.0]
        if not sueltas:
            continue
        sc.frame_set(f)
        act._upd()
        a_la_cabeza = (act.rig.matrix_world @ cabeza_.matrix @ cabeza_.bone.matrix_local.inverted()).inverted()   # del mundo a la cabeza en reposo
        for lado in sueltas:
            m = _mano(act, lado)
            giro = act.rig.matrix_world.to_3x3().normalized() @ act.pb[f"FK-Hand.{m.L}"].matrix.to_3x3().normalized() @ m.reposo.inverted()
            puno = a_la_cabeza @ (act.mundo(f"FK-Hand.{m.L}") + giro @ m.dir * (m.largo * act.s))
            k = act.s / muneco.s                                                       # de metros de quien actúa a tamaños del muñeco
            out[lado].append((f, manos_lab3d.fuera_de_la_cara((m.sx * puno.x * k, (puno.y - punta.y) * k, (puno.z - punta.z) * k),
                                                              de_lleno=True)))
    return out


def _colgado(act, muneco, lado: str, giro_hombro, giro_codo) -> tuple:
    """(muñeca en el mundo, giro de la mano en el esqueleto o None) de quien actúa, en este cuadro, si el brazo `lado` del
    muñeco fuera con esos giros de hombro y de codo (Euler XYZ en radianes, como los deja `Personaje.pose`) y colgara
    suelto. Son los pasos de `con_sus_rumbos`: desde su propio hombro, abierto lo que piden sus hombros y su cadera, y la
    mano con los dedos por donde va el antebrazo y la palma hacia su pierna."""
    m = _mano(act, lado)
    S, l1, l2 = _medidas(act, lado)
    torso = muneco.torso.matrix_world.to_3x3().normalized()
    alto = torso @ Euler(giro_hombro, "XYZ").to_matrix()
    bajo = alto @ Euler(giro_codo, "XYZ").to_matrix() @ Vector((0, 0, -1))
    alto = alto @ Vector((0, 0, -1))
    hombro = muneco.j[f"hombro_{lado}"].matrix_world.translation
    mano = hombro + (alto * 0.28 + bajo * 0.29) * muneco.s                         # lo que miden los brazos del muñeco (personaje3d)
    arriba = muneco.raiz.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))
    alto, bajo = manos_lab3d.con_sus_hombros(tuple(S), tuple(hombro), tuple(mano), tuple(alto), tuple(bajo), l1 + l2, lado, tuple(arriba),
                                             tuple(torso @ Vector((1, 0, 0))))
    muneca = Vector(manos_lab3d.brazo_con(tuple(S), alto, bajo, l1, l2))
    palma = manos_lab3d.palma_a_la_pierna(bajo, tuple(muneca), tuple(act.mundo(f"FK-Thigh.{m.L}")), tuple(act.mundo(f"FK-Shin.{m.L}")))
    return muneca, _mano_con(act, m, Vector(bajo).normalized(), Vector(palma)) if palma is not None else None


def al_ir_a_colgar(act, muneco, cuadros: list) -> dict:
    """La mano que va de paso a colgar, apartada desde antes de lo que va a tocar ya colgada (lista de SM, 114). `despegar`
    mide cada cuadro por separado, y la mano que baja a colgar solo toca el muslo al llegar: en la pregunta que abre cada
    video, lo que había que apartarla aparecía de golpe (0, 1, 50, 78 y 84 mm en cinco cuadros), la mano se frenaba en
    seco y resbalaba 10 cm sobre el muslo, con una esquina de 53 grados en su camino (medido el 29 dic en 119 y 093). La
    jugada deja dicho a dónde va esa mano: `a_colgar` = {lado: {cuadro: (giros del hombro del muñeco ya colgado, giros
    de su codo, parte de la bajada que lleva)}}. En cada uno de esos cuadros se mide, con la mano como va pero puesta ya
    donde va a colgar (`_colgado`), cuánto tendrá que apartarse del pantalón y de la pierna como están en ese cuadro, y
    el brazo entero gira desde el hombro esa parte (`manos_lab3d.de_paso_a_colgar`): llega ya apartado. Lo que falte lo
    cierra `despegar`, que va después. Cada cuadro se resuelve solo, con lo que hay en él y con lo que dejó dicho la
    jugada, que es de toda la escena: sale igual en cada trozo del video. Regresa {lado: lo más que se adelantó esa
    muñeca, en metros del actor}."""
    sc = bpy.context.scene
    va = getattr(muneco, "a_colgar", {})
    corre = {"l": 0.0, "r": 0.0}
    suyos = [f for f in cuadros if any(f in va.get(lado, ()) for lado in corre)]
    if not suyos:
        return corre
    abajo = _Abajo(act)
    libre, tope = manos_lab3d.ROPA_LIBRE * act.s, manos_lab3d.ROPA_TOPE * act.s
    try:
        for f in suyos if abajo.piezas else ():
            sc.frame_set(f)
            act._upd()
            hay = None
            mundo = act.rig.matrix_world.to_3x3().normalized()
            arriba = mundo @ Vector((0, 0, 1))                   # el de la cadera
            for lado in corre:
                giro_hombro, giro_codo, k = va.get(lado, {}).get(f, (None, None, 0.0))
                if k < 1e-4:
                    continue
                m = _mano(act, lado)
                if hay is None:
                    hay = abajo.ahora()
                S = act.mundo(f"FK-Upperarm.{m.L}")
                ahora = act.mundo(f"FK-Hand.{m.L}")
                como_va = mundo @ act.pb[f"FK-Hand.{m.L}"].matrix.to_3x3().normalized()
                colgada, giro = _colgado(act, muneco, lado, giro_hombro, giro_codo)
                lleva = (mundo @ giro if giro is not None else como_va) @ como_va.inverted()     # de la mano como va a ya colgada
                falta = _falta(abajo, hay, [(colgada + lleva @ (punto - ahora), grueso) for punto, grueso in _puntos_de_la_mano(act, lado)],
                               libre, arriba)
                if falta.length > tope:
                    falta *= tope / falta.length
                eje, grados = manos_lab3d.de_paso_a_colgar(tuple(S), tuple(colgada), tuple(falta), k)
                if grados < 1e-3:
                    continue
                gira = Matrix.Rotation(math.radians(grados), 3, Vector(eje))        # el brazo entero, desde el hombro
                muneca = S + gira @ (ahora - S)
                corre[lado] = max(corre[lado], (muneca - ahora).length / act.s)
                polo = gira @ (act.mundo(f"FK-Forearm.{m.L}") - S)
                a_lo_largo = (muneca - S).normalized()
                if (polo - a_lo_largo * polo.dot(a_lo_largo)).length < 1e-3 * act.s:   # brazo recto: el codo, atrás y afuera
                    polo = mundo @ Vector((m.sx * 0.5, 0.8, -0.3))
                _brazo(act, lado, muneca, polo, mundo.inverted() @ gira @ como_va, f)
    finally:
        abajo.cierra()
    return corre


def _girar_cosa(lleva: dict, hombro: Vector, gira: Matrix, f: int) -> None:
    """Lo que la mano lleva en el puño (`lleva["cosa"]`) gira con el brazo alrededor del `hombro`, con su clave en el cuadro
    `f`, y su `ruta` (centro y giro con los que se agarra) queda al día: sigue en el puño como iba."""
    centro, giro = lleva["ruta"][f]
    lleva["ruta"][f] = (hombro + gira @ (centro - hombro), gira @ giro)
    o = lleva.get("cosa")
    if o is None:
        return
    previo = o.rotation_quaternion.copy() if o.rotation_mode == "QUATERNION" else None
    o.matrix_world = Matrix.Translation(hombro) @ gira.to_4x4() @ Matrix.Translation(-hombro) @ o.matrix_world
    o.keyframe_insert("location", frame=f)
    if previo is None:
        o.keyframe_insert("rotation_euler", frame=f)
        return
    if o.rotation_quaternion.dot(previo) < 0:                     # del mismo lado que traía: entre dos cuadros no da la vuelta larga
        o.rotation_quaternion.negate()
    o.keyframe_insert("rotation_quaternion", frame=f)


def despegar(act, cuadros: list, ocupadas: dict | None = None, llevadas: dict | None = None, apoyadas: dict | None = None) -> dict:
    """La mano que no lleva nada, despegada del pantalón y de la pierna (lista del 28 dic, 114). El actor pone la muñeca
    donde la tiene el muñeco, que es más angosto y no lleva short con vuelo: la mano que cuelga quedaba metida en la tela y
    un dedo salía por debajo de la orilla. En cada cuadro se mide la mano contra el pantalón y la pierna como quedaron y
    la muñeca se corre hacia afuera de lo que toca lo que le falte para librar `manos_lab3d.ROPA_LIBRE` (hasta
    `ROPA_TOPE`), a lo llano: sin subir ni bajar respecto a la cadera (`manos_lab3d.llano`). El brazo entero gira desde
    el hombro, con su codo y su mano como iban (`manos_lab3d.sin_doblar`), como un péndulo que la pierna aparta: delante
    de un muslo inclinado, hacia afuera de lo que toca es hacia adelante y hacia arriba, y subir la muñeca le doblaba
    el codo de 17 a 42 grados, con el antebrazo echado 37 grados al frente (medido el 29 dic). Lo
    que se corre cambia parejo con la pose, sin buscar nada: buscar en cada cuadro cuánto abrir el brazo dejaba bien la
    mano que cuelga quieta, pero la que va de paso junto a la cadera (carrera, voleibol) brincaba de 9 a 14 cm de un
    cuadro al siguiente (medido el 29 dic en 18 escenas). Y la mano no se para en seco al llegar a `ROPA_LIBRE`: empieza
    a apartarse `ROPA_FRENA` antes y frena poco a poco (`manos_lab3d.frenada`); parada en seco, la que se acerca al short
    a 13 mm por cuadro quebraba su camino 12 mm en un cuadro (el peloteo de tenis, 119, 30 dic). Cómo cuelga el brazo se
    decide antes (`con_sus_rumbos`).
    Cada cuadro se resuelve solo, con lo que hay en él: el video se arma en pedazos de 45 cuadros (graficos.TROZO_3D)
    que no se ven entre sí, y lo que dependiera de los cuadros de junto saldría distinto, con un brinco, donde se unen
    dos pedazos. `ocupadas` = {lado: cuadros en los que esa mano agarra algo}: esas no se tocan, salvo la que lleva en
    el puño algo que se va con ella (`llevadas` = {lado: {"cosa": el objeto, "ruta": la de su agarre, "cuadros": en
    cuáles lo lleva ella sola}}; la raqueta, lo que se lanza): esa se despega igual y lo que lleva gira con el brazo
    desde el hombro (`_girar_cosa`). El puño con la raqueta entraba 37 mm en el short de la tenista que espera, con el
    mango atravesando la tela. `apoyadas` = {lado: {cuadro: qué tan puesta va la pose, de 0 a 1}}: la mano que va apoyada
    en la cadera (las manos en la cintura) y quedó sin tocarla se arrima lo que le falte, del mismo modo (`_arrima`): con
    el punto de la cintura fijo, el puño quedaba en el aire, de 21 a 49 mm (105, 29 dic). Regresa {lado: lo más que se
    corrió esa muñeca, en metros del actor}; si lo que se corrió le quiebra el camino a la mano se mide al final, con
    todo puesto (`medir_munecas`, MANO_A_BRINCOS)."""
    sc = bpy.context.scene
    abajo = _Abajo(act)
    libre, tope = manos_lab3d.ROPA_LIBRE * act.s, manos_lab3d.ROPA_TOPE * act.s
    frena = manos_lab3d.ROPA_FRENA * act.s
    corre = {"l": 0.0, "r": 0.0}
    try:
        for f in cuadros if abajo.piezas else ():
            sc.frame_set(f)
            act._upd()
            hay = None
            mundo = act.rig.matrix_world.to_3x3().normalized()
            inv = mundo.inverted()
            arriba = mundo @ Vector((0, 0, 1))                   # el de la cadera
            for lado in corre:
                lleva = (llevadas or {}).get(lado)
                con_cosa = lleva is not None and f in lleva["cuadros"]
                if f in (ocupadas or {}).get(lado, ()) and not con_cosa:
                    continue
                m = _mano(act, lado)
                if hay is None:
                    hay = abajo.ahora()
                S = act.mundo(f"FK-Upperarm.{m.L}")
                ahora = act.mundo(f"FK-Hand.{m.L}")
                pts = _puntos_de_la_mano(act, lado)
                peso = (apoyadas or {}).get(lado, {}).get(f, 0.0)
                falta = Vector((0, 0, 0))
                if peso < 1.0:                                  # frena antes de llegar a la tela, sin pararse en seco
                    pide = _falta(abajo, hay, pts, libre + frena, arriba)
                    if pide.length > 1e-9:
                        falta = pide * ((1.0 - peso) * manos_lab3d.frenada(pide.length, frena) / pide.length)
                if peso > 0.0:                                  # la que va a apoyarse en la cadera no frena: llega a tocarla
                    dura = _falta(abajo, hay, pts, libre, arriba)
                    if dura.length < 5e-4 * act.s:              # y si no la toca, se arrima
                        falta += _arrima(abajo, hay, pts, libre, arriba, peso, act.s, S)
                    else:
                        falta += dura * peso
                if falta.length > tope:
                    falta *= tope / falta.length
                if falta.length < 5e-4 * act.s:
                    continue
                corre[lado] = max(corre[lado], falta.length / act.s)
                muneca, gira = _con_el_brazo(S, ahora, falta)   # el brazo entero, desde el hombro, sin doblar ni estirar el codo
                polo = gira @ (act.mundo(f"FK-Forearm.{m.L}") - S)
                a_lo_largo = (muneca - S).normalized()
                if (polo - a_lo_largo * polo.dot(a_lo_largo)).length < 1e-3 * act.s:   # brazo recto: el codo, atrás y afuera
                    polo = mundo @ Vector((m.sx * 0.5, 0.8, -0.3))
                _brazo(act, lado, muneca, polo, inv @ gira @ mundo @ act.pb[f"FK-Hand.{m.L}"].matrix.to_3x3().normalized(), f)
                if con_cosa:                                    # lo que lleva en el puño se va con la mano
                    _girar_cosa(lleva, S, gira, f)
    finally:
        abajo.cierra()
    return corre


def en_la_ropa(act, cuadros: list) -> dict:
    """{lado: (lo más que la mano entra en el pantalón o en la pierna, en metros del actor; en qué cuadro)}, medido con las
    mallas como quedaron al final. Más de `manos_lab3d.ROPA_HONDA` es MANO_EN_LA_ROPA."""
    sc = bpy.context.scene
    abajo = _Abajo(act)
    peor = {"l": (0.0, 0), "r": (0.0, 0)}
    try:
        for f in cuadros if abajo.piezas else ():
            sc.frame_set(f)
            act._upd()
            hay = abajo.ahora()
            for lado in peor:
                for punto, grueso in _puntos_de_la_mano(act, lado):
                    sd, nor = abajo.afuera(hay, punto)
                    if nor is not None and (grueso - sd) / act.s > peor[lado][0]:
                        peor[lado] = ((grueso - sd) / act.s, f)
    finally:
        abajo.cierra()
    return peor


def huecos_de_la_mano(act, apoyadas: dict, cuadros: list) -> dict:
    """{lado: [(cuadro, lo que le falta a esa mano para tocar el pantalón o la pierna, lo puesta que va la pose)]} de las
    manos que van apoyadas en la cadera (`apoyadas` = {lado: {cuadro: de 0 a 1}}, lo deja dicho la jugada), medido con las
    mallas como quedaron al final y en metros del actor: lo que le falta a su punto más cercano, ya sin su grueso. La que
    no tiene nada cerca cuenta como a `_Abajo.LEJOS`. Con eso se revisa MANO_LEJOS_DE_LA_CADERA."""
    if not apoyadas:
        return {}
    sc = bpy.context.scene
    abajo = _Abajo(act)
    serie = {lado: [] for lado in apoyadas}
    try:
        for f in cuadros if abajo.piezas else ():
            if not any(f in apoyadas[lado] for lado in apoyadas):
                continue
            sc.frame_set(f)
            act._upd()
            hay = abajo.ahora()
            for lado in apoyadas:
                if f not in apoyadas[lado]:
                    continue
                cerca = [sd - grueso for punto, grueso in _puntos_de_la_mano(act, lado)
                         for sd, nor in (abajo.afuera(hay, punto),) if nor is not None]
                serie[lado].append((f, min(cerca) / act.s if cerca else abajo.LEJOS, apoyadas[lado][f]))
    finally:
        abajo.cierra()
    return serie


# ---------------------------------------------------------------- cara y dedos que cambian

def _mano(act, lado: str) -> _Mano:
    """Las medidas de esa mano, una sola vez por actor."""
    manos = act.__dict__.setdefault("_manos", {})
    if lado not in manos:
        manos[lado] = _Mano(act, lado)
    return manos[lado]


def poner(act, lado: str, gesto: str, cuadros=()) -> None:
    """La mano `lado` toma la forma `gesto` (manos_lab3d.FORMAS); con `cuadros`, además deja la clave en cada uno."""
    for nombre, q in _mano(act, lado).forma(gesto).items():
        b = act.rig.pose.bones[nombre]
        b.rotation_mode = "XYZ"
        b.rotation_euler = q.to_euler("XYZ")
        for f in cuadros:
            b.keyframe_insert("rotation_euler", frame=f)


def abrir(act, lado: str, de: str, a: str, cuadros: list, hasta: int, dura: int) -> None:
    """La mano `lado` lleva la forma `de` hasta el cuadro `hasta` y pasa a la forma `a` en los `dura` que siguen
    (`manos_lab3d.soltando`), con clave en cada uno de los `cuadros`. La cuenta depende solo del cuadro: el pedazo del
    video que empieza ya que soltó trae la mano abierta (con la forma puesta sin clave se quedaba cerrada hasta el final)
    y los dedos no brincan donde se unen dos pedazos."""
    m = _mano(act, lado)
    cerrada, abierta = m.forma(de), m.forma(a)
    for nombre, q in abierta.items():
        b = act.rig.pose.bones[nombre]
        b.rotation_mode = "XYZ"
        previo = None
        for f in cuadros:
            giro = q.slerp(cerrada.get(nombre, q), manos_lab3d.soltando(f, hasta, dura))
            previo = giro.to_euler("XYZ", previo) if previo is not None else giro.to_euler("XYZ")
            b.rotation_euler = previo
            b.keyframe_insert("rotation_euler", frame=f)


def gestos(act, cambios: list) -> None:
    """`cambios` = [(f0, f1, {"l": gesto, "r": gesto})]: la forma de cada mano por tramos (manos_lab3d.FORMAS)."""
    for f0, f1, manos in cambios:
        for lado, gesto in manos.items():
            poner(act, lado, gesto, {f0, f1})


# cuánto baja el párpado de arriba y cuánto sube el de abajo para cerrar el ojo (metros del actor)
PARPADO = {"snow": ("MSTR-Eyelid_Upper", "MSTR-Eyelid_Lower", 0.030, 0.005), "rain": ("ACT-Eyelid_Upper", "ACT-Eyelid_Lower", 0.030, 0.004)}
# Las caras del laboratorio parten de una de actor3d y mueven lo que esa deja quieto: cada ceja por su lado (sube y se
# frunce), los párpados, la boca hacia un lado y las mejillas. Con las cinco de actor3d el personaje sonreía igual al
# pensar, al explicar y al concentrarse; la sorpresa y el festejo se parecían; las cejas casi no cambiaban, los ojos iban
# abiertos del todo y las sonrisas eran iguales de los dos lados (lista del 28 dic: 28, 29, 30, 31, 35, 36 y 107).
# nombre: (cara de actor3d de la que parte; cejas: sube la izquierda, sube la derecha (metros del actor), ceño de cada una
# (grados: positivo baja la punta de adentro, negativo la sube); párpados: el de arriba de cada ojo (negativo lo baja) y
# el de abajo (positivo lo sube); boca: se corre a su izquierda, sube la comisura izquierda, sube la derecha; mejillas)
CARAS = {
    "duda": ("", (0.012, -0.005, -8, 10), (-0.003, -0.005, 0.0, 0.002), (0.007, 0.004, 0.0), 0.0),
    "explica": ("sonrisa", (0.006, 0.003, 0, 0), (-0.003, -0.003, 0.0, 0.0), (0.0, -0.004, -0.005), 0.0),
    "atento": ("", (-0.005, -0.005, 9, 9), (-0.004, -0.004, 0.002, 0.002), (0.0, 0.0, 0.0), 0.0),
    "triste": ("", (0.0, 0.0, -12, -12), (-0.005, -0.005, 0.0, 0.0), (0.0, -0.005, -0.005), 0.0),
    "amable": ("amable", (0.003, 0.0, 0, 0), (-0.003, -0.003, 0.003, 0.003), (0.003, 0.004, 0.0), 0.004),
    "sonrisa": ("sonrisa", (0.0, 0.002, 0, 0), (-0.003, -0.003, 0.002, 0.002), (0.0, 0.0, 0.002), 0.003),
    "feliz": ("feliz", (0.002, 0.002, 0, 0), (-0.003, -0.003, 0.003, 0.003), (0.0, 0.0, 0.0), 0.005),
    "risa": ("risa", (0.004, 0.004, 0, 0), (-0.004, -0.004, 0.005, 0.005), (0.0, 0.0, 0.0), 0.006),
    "asombro": ("asombro", (0.008, 0.008, 0, 0), (0.003, 0.003, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0),
}
SIN_GESTO = ((0.0, 0.0, 0, 0), (-0.003, -0.003, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0)
MEJILLA = {"rain": "ACT-Cheek_Outer", "snow": "ACT-CheekPuff"}
CENO = {"rain": 1, "snow": -1}          # hacia dónde gira el control de la ceja de cada actor para fruncirla
CARA = ("MSTR-Jaw", "MSTR-Lip_Bottom", "MSTR-Lip_Top", "ACT-Lips_Corner.L", "ACT-Lips_Corner.R", "MSTR-Eyebrow.L", "MSTR-Eyebrow.R",
        "MSTR-Mouth", *(f"{n}.{s}" for n in ("ACT-Eyelid_Upper", "ACT-Eyelid_Lower", "MSTR-Eyelid_Upper", "MSTR-Eyelid_Lower",
                                             "ACT-Cheek_Outer", "ACT-CheekPuff") for s in "LR"))


def _mas(hueso, x: float, y: float, z: float) -> None:
    """Corre un control esos metros del actor en reposo (x a su izquierda, y hacia atrás, z arriba) desde donde está."""
    hueso.location = hueso.location + hueso.bone.matrix_local.to_3x3().inverted() @ Vector((x, y, z))


def cara(act, gesto: str) -> None:
    """Pone la cara `gesto`: una del laboratorio (`CARAS`) o, si no es de esas, la de actor3d con los párpados en reposo."""
    base, cejas, parpados, boca, mejillas = CARAS.get(gesto, (gesto, *SIN_GESTO))
    act.cara(base)
    arriba, abajo = PARPADO[act.nombre][:2]
    for k, lado in enumerate("LR"):
        ceja = act.pb[f"MSTR-Eyebrow.{lado}"]
        _mas(ceja, 0, 0, cejas[k])
        eje = ceja.bone.matrix_local.to_3x3()
        ceja.rotation_mode = "QUATERNION"
        ceja.rotation_quaternion = (eje.inverted() @ Matrix.Rotation(math.radians(cejas[2 + k] * (1 if lado == "L" else -1) * CENO[act.nombre]), 3, "Y") @ eje).to_quaternion()
        act.mover(f"{arriba}.{lado}", 0, 0, parpados[k])
        act.mover(f"{abajo}.{lado}", 0, 0, max(parpados[2 + k], getattr(act, "entrecierra", 0.0)))
        _mas(act.pb[f"ACT-Lips_Corner.{lado}"], 0, 0, boca[1 + k])
        if act.pb.get(f"{MEJILLA[act.nombre]}.{lado}") is not None:
            act.mover(f"{MEJILLA[act.nombre]}.{lado}", 0, 0, mejillas)
    if act.pb.get("MSTR-Mouth") is not None:
        act.mover("MSTR-Mouth", boca[0], 0, 0)
    mas = getattr(act, "exagera", 1.0)                       # quien sale chico al fondo: cejas y boca más marcadas (lista, 37)
    if mas != 1.0:
        for n in CARA:
            b = act.pb.get(n)
            if b is not None and not n.startswith(("MSTR-Jaw", "MSTR-Eyelid", "ACT-Eyelid")):
                b.location = b.location * mas
    act._upd()


def caras(act, cambios: list, fps: int) -> None:
    """`cambios` = [(cuadro, gesto)]: la cara pasa de uno a otro en un cuarto de segundo."""
    dura = max(2, int(0.25 * fps))
    previo = None
    act.caras_puestas = sorted(cambios)
    for f, gesto in act.caras_puestas:
        for g, cuando in ((previo, f), (gesto, f + dura if previo else f)):
            if g is None:
                continue
            cara(act, g)
            for n in CARA:
                b = act.pb.get(n)
                if b is not None:
                    b.keyframe_insert("rotation_euler" if n == "MSTR-Jaw" else "location", frame=cuando)
                    if n.startswith("MSTR-Eyebrow"):
                        b.keyframe_insert("rotation_quaternion", frame=cuando)
        previo = gesto


def _parpados_de(act, f: int) -> tuple:
    """Cómo lleva los párpados la cara que tiene en ese cuadro (arriba izquierdo y derecho, abajo izquierdo y derecho)."""
    gesto = next((g for f0, g in reversed(getattr(act, "caras_puestas", [])) if f0 <= f), None)
    return CARAS.get(gesto, (gesto, *SIN_GESTO))[2] if gesto is not None else (0.0, 0.0, 0.0, 0.0)


def parpadear(act, frames: int, fps: int, fase: float = 0.0) -> None:
    """Un parpadeo cada 2 a 3 segundos (con los ojos siempre abiertos parecían maniquíes). Cierra desde donde la cara de
    ese momento lleva los párpados y regresa ahí."""
    arriba, abajo, baja, sube = PARPADO[act.nombre]
    t, k = 0.9 + fase, 0
    pasos = []
    while t * fps < frames:
        pasos.append(int(t * fps) + 1)
        t += (2.3, 1.7, 2.9)[k % 3]
        k += 1
    for f in pasos:
        for df, cierra in ((0, 0.0), (2, 1.0), (3, 1.0), (7, 0.0)):
            reposo = _parpados_de(act, f + df)
            for i, s in enumerate(("L", "R")):
                act.mover(f"{arriba}.{s}", 0, 0, reposo[i] * (1 - cierra) - baja * cierra)
                act.mover(f"{abajo}.{s}", 0, 0, max(reposo[2 + i] * (1 - cierra) + sube * cierra, getattr(act, "entrecierra", 0.0)))
                for n in (arriba, abajo):
                    act.pb[f"{n}.{s}"].keyframe_insert("location", frame=f + df)


ESPALDAS = math.cos(math.radians(105))       # con la cara a más de 105° de la cámara ya no se le ve


def de_espaldas(act, p, cuadros: list) -> int:
    """Visto de espaldas, la pieza negra de pestañas y cejas del actor asoma fuera del contorno de la cara y se lee como un
    broche o como la pata de unos lentes (lista del 28 dic, 240). En los cuadros en que la cara de `p` ya no se le ve a la
    cámara (o en que el actor no sale), esas piezas no se dibujan. Regresa en cuántos cuadros se quitaron."""
    sc = bpy.context.scene
    piezas = [o for o in (act.malla("eyelashes"), act.malla("eyebrows")) if o is not None]
    cabeza = act.malla("head") or act.malla("body")
    if not piezas or sc.camera is None or cabeza is None:
        return 0
    quitadas = 0
    for f in cuadros:
        sc.frame_set(f)
        frente = (p.cabeza.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
        hacia = (sc.camera.matrix_world.translation - p.cabeza.matrix_world.translation).normalized()
        fuera = cabeza.hide_render or frente.dot(hacia) < ESPALDAS
        quitadas += fuera
        for o in piezas:
            o.hide_render = fuera
            o.keyframe_insert("hide_render", frame=f)
    return quitadas


# ---------------------------------------------------------------- con el balón en las manos

def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# lo más que el blanco de los ojos se aparta del frente de la cara: el resto lo hace la cabeza. Estos actores giran los
# ojos de más: con el blanco a 14° la pupila ya toca el párpado y a 20° el ojo queda en blanco
OJOS = math.radians(8)


def ojos_a(act, blancos: dict, cuadros: list) -> None:
    """Los ojos van a lo que el personaje mira: `blancos` = {cuadro: (punto del mundo, cuánto lo mira de 0 a 1)}. El doblaje
    deja el blanco de los ojos siempre frente a la cara, así que al bajar la cabeza hacia el balón o voltear hacia el
    número los ojos seguían viendo al frente y la mirada no llegaba a lo que tenía en las manos (lista del 28 dic: 34 y
    150)."""
    mira = act.pb.get("TGT-Eyes")
    if mira is None:
        return
    sc, cab = bpy.context.scene, act.pb["FK-Head"]
    for f in cuadros:
        punto, peso = blancos.get(f, (None, 0.0))
        if punto is None or peso <= 0.01:
            continue
        sc.frame_set(f)
        act._upd()
        ojos = cab.head + (cab.tail - cab.head).normalized() * 0.075
        frente = mira.matrix.translation - ojos                          # donde lo dejó el doblaje: frente a la cara
        hacia = act.rig.matrix_world.inverted() @ Vector(punto) - ojos
        giro = frente.rotation_difference(hacia)
        if giro.angle > OJOS:
            giro = Quaternion(giro.axis, OJOS)
        # a la misma distancia de siempre: con el blanco cerca, bizquea
        mira.matrix = Matrix.Translation(ojos + Quaternion().slerp(giro, peso) @ frente)
        mira.keyframe_insert("location", frame=f)


def sostener(p, f0: int, f1: int, fps: int, pos, radio: float, quien: dict, mira: float = 0.0, baja: float = 0.0) -> dict:
    """De frente, con el balón entre las dos manos a la altura del pecho y despegado de él (`manos_lab3d.DESPEGADO`): lo
    mira y lo mece como un volante (balón, manos y brazos juntos: antes el balón giraba solo con las manos quietas), y lo
    ofrece a la cámara (lo adelanta y lo regresa, dos veces) viéndola a ella y con el balón casi quieto
    (`manos_lab3d.ve_el_balon`). Regresa la ruta del balón. Antes lo llevaba a la altura del cinturón, con los brazos casi
    estirados hacia abajo y los codos hacia atrás: de frente cada brazo se veía como un tubo recto del hombro a la mano, y
    el balón no se ofrecía (lista del 28 dic: L61, 231 y 5); después, junto al pecho, a 4 cm de la camiseta, donde de
    frente parecía recargado en ella (148), y girándolo con la mirada en la cámara (150).

    Cómo lo agarra se escoge con las medidas de `quien` lo va a actuar (`manos_lab3d.sostener_balon`): la palma en el
    costado del balón, los dedos hacia el frente y los codos hacia abajo, de modo que la muñeca se quede dentro de lo que
    una mano que sostiene puede (`manos_lab3d.SOSTIENE`). Antes era un agarre fijo, con los dedos hacia arriba y los codos
    abiertos: el antebrazo llegaba de lado y la muñeca se doblaba de 60 a 85 grados hacia el dorso (lista del 28 dic, 147;
    MUNECA_DESVIADA en las 22 escenas de quien sostiene un balón, control del 29 dic). `baja`: lo que va más abajo que un
    balón, en tamaños suyos (una copa alta, para que no le tape la cara)."""
    import sports.personaje3d as P
    s, sc = p.s, bpy.context.scene
    inc = 4.0
    cuadros = range(f0, f1 + 1)
    dura = (f1 - f0) / fps
    pasos = [((c[0], c[1], c[2] - baja), rota) for c, rota in (manos_lab3d.balon_al_pecho((f - f0) / fps, radio / s, dura) for f in cuadros)]
    asi = manos_lab3d.sostener_balon(quien, pasos, radio / s)
    pasos = {f: ((c[0], c[1] - asi["adelanta"], c[2]), rota) for f, (c, rota) in zip(cuadros, pasos)}     # y qué tan lejos del pecho
    previo = {"l": None, "r": None}
    for f in cuadros:
        c, rota = pasos[f]
        kw = {}
        for lado, sx in (("r", -1), ("l", 1)):
            brazo = manos_lab3d.al_sostener(quien, lado, c, rota, radio / s, asi["manos"][lado], asi["polos"][lado])
            previo[lado], (kw[f"eul_hombro_{lado}"], kw[f"eul_codo_{lado}"]) = P._brazo_hacia(s, sx, Vector(brazo["muneca"]) * s, previo[lado],
                                                                                         polo=asi["polos"][lado])
        t = (f - f0) / fps
        ve = manos_lab3d.ve_el_balon(t, dura)                    # mira el balón mientras lo gira; a la cámara, al ofrecerlo
        peso = math.sin(1.3 * t)
        p.pose(f, pos=Vector((pos[0] + 0.012 * s * peso, pos[1], p.alto_cadera)), mira=mira, inclina=inc, cabeza=16 * ve - 3 * (1 - ve),
               cabeza_gira=7 * ve + 3 * peso, pierna_l=2, pierna_r=2, rodilla_l=5, rodilla_r=5, abrep_l=-5, abrep_r=-5, tobillo_l=3, tobillo_r=3, **kw)
    ruta = {}
    for f in cuadros:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = p.torso.matrix_world
        c, rota = pasos[f]
        ruta[f] = (m @ (Vector(c) * s), m.to_3x3().normalized() @ Matrix(rota))
    sc.frame_set(1)
    p.agarre = {"ruta": ruta, "r": radio, "manos": asi["manos"], "polos": asi["polos"], "al_pecho": True}
    p.mirada = {f: (ruta[f][0], manos_lab3d.ve_el_balon((f - f0) / fps, dura)) for f in ruta}
    return ruta


def al_costado(p, f0: int, f1: int, lado: str, radio: float, quien: dict) -> dict:
    """El balón bajo el brazo `lado`, apoyado en la cadera: va pegado al cuerpo y la mano lo aprieta por fuera, hasta donde
    le alcanza a `quien` lo actúa (sus medidas: `manos_lab3d.sostener_al_costado`)."""
    s, sc = p.s, bpy.context.scene
    c = Vector(manos_lab3d.balon_al_costado(lado, radio / s)) * s
    asi = manos_lab3d.sostener_al_costado(quien, lado, radio / s)
    ruta = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        m = p.torso.matrix_world
        ruta[f] = (m @ c, m.to_3x3().normalized())
    sc.frame_set(1)
    p.agarre = {"ruta": ruta, "r": radio, "manos": {lado: asi["mano"]}, "polos": {lado: asi["polo"]}, "al_costado": lado}
    return ruta


def arrimar(act, ag: dict, cuadros: list) -> float:
    """Corre hacia el cuerpo de quien actúa el balón que lleva bajo el brazo (`ag`, de `al_costado`) hasta que descansa en su
    ropa (`manos_lab3d.arrima`), junto con el objeto que lo dibuja. Regresa cuánto, en metros suyos."""
    claro, _ = claro_a_la_ropa(act, ag["ruta"], ag["r"], cuadros)
    va = manos_lab3d.arrima(claro) if claro is not None else 0.0
    if va > 0.0:
        sx = 1.0 if ag["al_costado"] == "l" else -1.0
        antes = dict(ag["ruta"])
        ag["ruta"] = {f: (Vector(c) - Matrix(m).col[0] * (sx * va * act.s), m) for f, (c, m) in antes.items()}
        o = bpy.data.objects.get(ag.get("balon") or "")
        if o:
            sc = bpy.context.scene
            for f, (c, _) in ag["ruta"].items():
                o.location = c
                o.keyframe_insert("location", frame=f)
            sc.frame_set(sc.frame_current)
    return va


def llevar(o, ruta: dict, base=(0.35, 0.1, 0.2)) -> None:
    """El balón sigue su ruta (centro y giro) cuadro por cuadro."""
    from mathutils import Euler
    b = Euler(base).to_matrix()
    o.rotation_mode = "QUATERNION"
    previo = None
    for f, (c, g) in ruta.items():
        q = (g @ b).to_quaternion()
        if previo is not None and q.dot(previo) < 0:
            q.negate()
        previo = q
        o.location, o.rotation_quaternion = c, q
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)
