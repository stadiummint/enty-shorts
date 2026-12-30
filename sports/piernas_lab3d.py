"""Piernas del laboratorio 3D: la geometría, sin Blender, de la pierna que apoya en el piso y del brinco.

Solo la usa el laboratorio (ENTY_3D_LAB=1). Nació de medir cuadro a cuadro al portero del tiro libre (082, 29 dic): agachado
flotaba 5 cm reales sobre el pasto y, al despegar y al caer, la cadera y las rodillas cambiaban de golpe en un solo cuadro.
Las medidas del muñeco son las de `personaje3d.Personaje` (no se cambian aquí): la cadera va 0.04 de su alto abajo de la
raíz y, de pie, el tobillo queda a 0.03 del piso.
"""
from __future__ import annotations

import math

CADERA = 0.04                 # por el alto del muñeco (s): la articulación de la cadera, abajo de la raíz
TOBILLO = 0.03                # y el tobillo sobre el piso con el pie plano (de pie y en `personaje3d._no_hundir`)
SEPARA = 0.1                  # de la raíz a cada cadera, hacia su lado
PUNTA = 0.13                  # del tobillo a donde apoya la punta del pie: lo más que sube el talón
EMPUJE = 0.15                 # segundos que dura el empujón de un brinco, de lo más agachado a dejar el piso, y la frenada al caer
BAJA = 0.2                    # segundos en que se agacha antes de empujar
RECUPERA = 0.45               # y en los que se endereza después de caer
DESPEGA = 0.045               # por s: cuánto más arriba que de pie va la cadera cuando los pies dejan el piso (ya de puntas)
RODILLA_AL_DESPEGAR = 24.0    # grados: así de doblada deja el piso la rodilla y así lo vuelve a tocar (recta de golpe no se ve humana)
AIRE = 0.62                   # segundos en el aire del portero que se lanza
LISTO, FINAL = 0.09, 0.02     # por s: lo agachado que espera el tiro y lo que queda al final, ya viendo la red
ABRE = 10.0                   # grados que abre cada pierna cuando espera
ADELANTE = 0.02               # por s: el pie, adelante de la cadera
CORRE = 0.8                   # unidades del mundo que se va hacia el balón entre que se agacha y que cae
T_SUSPENSION = 0.35           # segundos del arranque del tiro en suspensión a dejar el piso, y los que dura en el aire:
AIRE_SUSPENSION = 0.6         # los tiempos de `personaje3d.tirar_canasta`, para que el balón se suelte donde y cuando lo suelta
VUELA = {"pierna": 5.0, "rodilla": 15.0, "tobillo": -30.0}     # las piernas de quien tira, a medio vuelo
APOYA = 0.012                 # por s: lo que puede ir el tobillo arriba de su altura de pie plano y seguir contando como apoyado
ERGUIDO = 0.03                # por s: lo que puede ir la cadera arriba o abajo de su altura de pie y seguir contando como de pie
SUELA = (0.15, 0.05, -0.04)   # por s: los puntos de la suela que cuida `personaje3d._no_hundir`, adelante del tobillo (punta, medio y talón)
PUNTA_ABAJO = 55.0            # grados: lo más que baja la punta el pie que empuja atrás, con el talón ya arriba
DORSAL, PLANTAR = 20.0, -45.0  # grados: lo que un tobillo da, con la punta hacia la espinilla y hacia abajo (el pie que va en el aire)


def cuerpo_del_festejo(brazo_l: float, brazo_r: float, ladea: float, inclina: float) -> dict:
    """Lo que el resto del cuerpo pone en un festejo que producción posa casi solo con los brazos (lista del 28 dic, 24 y
    95), en grados: el pecho se abre y se echa atrás con el puño arriba y se cierra al bajarlo, los hombros giran con el
    brazo que sube y la cadera se va al lado contrario del torso (`corre_la_cadera`). Con todo en cero, nada cambia."""
    sube = lambda b: max(0.0, min(1.0, (b - 60.0) / 100.0))
    l, r = sube(brazo_l), sube(brazo_r)
    alto = max(l, r)
    return {"inclina": 1.5 * inclina - 6.0 * alto * alto, "ladea": 1.5 * ladea, "gira": 14.0 * (r * r - l * l), "cadera": -0.75 * ladea}


def corre_la_cadera(grados: float, pierna: float) -> float:
    """Cuánto se va de lado la cadera cuando las dos piernas, con los pies puestos, giran esos grados."""
    return pierna * math.sin(math.radians(grados))


# De pie con el peso en una pierna, por s: a cuánto del centro va el pie que carga, a cuánto el que descansa y cuánto se adelanta.
# Todas las escenas usaban la primera: los pies quedaban a lo mismo en todo el Short (lista de SM del 28 dic, 26).
POSTURAS = (
    {"planta": 0.105, "libre": 0.145, "delante": 0.075},
    {"planta": 0.118, "libre": 0.182, "delante": 0.050},
    {"planta": 0.093, "libre": 0.112, "delante": 0.115},
    {"planta": 0.112, "libre": 0.164, "delante": 0.095},
    {"planta": 0.105, "libre": 0.122, "delante": 0.040},
)


def postura(slug: str, escena: int, quien: int = 0) -> dict:
    """Cómo se para esta persona en esta escena: siempre igual para el mismo guion, distinta de la escena de junto y de quien
    está a su lado."""
    return POSTURAS[(sum(map(ord, slug)) + escena * 2 + quien) % len(POSTURAS)]


def _poco_a_poco(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def plantada(cadera: float, muslo: float, pierna: float, adelante: float = 0.0, abre: float = 0.0,
             rodilla_min: float = 0.0, punta: float = 0.0) -> dict:
    """Los ángulos de una pierna con el pie en el piso. `cadera` es lo que hay, a plomo, de la articulación de la cadera
    al tobillo con el pie plano; `adelante`, lo que el pie va al frente de la cadera, y `abre`, los grados que la pierna
    se abre hacia su lado (abierta, baja menos: sin contarlo el pie quedaba en el aire). Regresa `pierna`, `rodilla` y
    `tobillo` (los ángulos que pide `Personaje.pose`) y `talon`: cuánto queda el tobillo arriba de su altura de pie
    plano. `personaje3d._piernas_plantadas` deja el tobillo a 0.07 del alto del muñeco y de pie va a 0.03: agachado, el
    muñeco flotaba 4 a 5 cm reales (medido el 29 dic en el portero de 082 y en el festejo de 113); aquí queda en el piso.
    Si la cadera sube más de lo que da la pierna con la rodilla doblada `rodilla_min` grados, la pierna ya no se estira
    más: sube el talón y el pie se pone de puntas (`punta`: del tobillo a donde apoyan los dedos), como al empujar un
    brinco. Con `rodilla_min` 0, de pie la pierna queda recta."""
    b = math.radians(abre)
    baja = cadera / max(0.2, math.cos(b))                         # lo que baja en su propio plano
    d = math.hypot(adelante, baja)
    tope = math.sqrt(muslo * muslo + pierna * pierna + 2 * muslo * pierna * math.cos(math.radians(rodilla_min)))
    alcanza = min(max(d, abs(muslo - pierna) + 1e-6), tope)
    linea = math.atan2(adelante, baja)
    a = math.acos(max(-1.0, min(1.0, (muslo * muslo + alcanza * alcanza - pierna * pierna) / (2 * muslo * alcanza))))
    doblez = math.pi - math.acos(max(-1.0, min(1.0, (muslo * muslo + pierna * pierna - alcanza * alcanza) / (2 * muslo * pierna))))
    talon = max(0.0, (d - alcanza) * math.cos(linea) * math.cos(b))
    de_puntas = math.degrees(math.asin(min(1.0, talon / punta))) if punta > 0 and talon > 0 else 0.0
    pr, rr = math.degrees(linea + a), math.degrees(doblez)
    return {"pierna": pr, "rodilla": rr, "tobillo": rr - pr - de_puntas, "talon": talon}


def de_pie(tobillos: tuple, raiz: float, alto: float, s: float) -> bool:
    """¿Quedó de pie, con los dos pies en el piso? `tobillos` son las alturas de sus dos tobillos sobre el piso; `raiz`,
    la de su raíz, y `alto`, la que tiene de pie. Quien acaba de patear queda así, con el pie de apoyo adelante: si la
    jugada que sigue es quedarse de pie, los pies se quedan donde los plantó en vez de juntarse solos (088, 29 dic). A
    media zancada, agachado o en el aire, no: ahí la jugada que entra lo endereza poco a poco."""
    return all(z <= (TOBILLO + APOYA) * s for z in tobillos) and abs(raiz - alto) <= ERGUIDO * s


def brinco(t: float, aire: float, g: float, despega: float, empuje: float = EMPUJE) -> float:
    """La altura de la cadera, respecto a estar de pie, de quien brinca: los pies dejan el piso en t = 0 y lo vuelven a
    tocar en t = `aire` (segundos), con la gravedad `g` del mundo; `despega` es la altura a la que lo dejan (ya de
    puntas). Antes de despegar empuja `empuje` segundos desde lo más agachado, con aceleración pareja, y deja el piso
    justo con la velocidad del vuelo; al caer frena igual. Ni la altura ni la velocidad se cortan: el portero de 082
    subía 26 cm del mundo en el cuadro en que despegaba y bajaba 37 en el que caía (29 dic). Antes del empujón y después
    de la frenada regresa lo más agachado: de ahí sigue quien arma la jugada."""
    v0 = 0.5 * g * aire
    if t < -empuje:
        return despega - 0.5 * v0 * empuje
    if t < 0:
        return despega + v0 * t + 0.5 * (v0 / empuje) * t * t
    if t <= aire:
        return despega + v0 * t - 0.5 * g * t * t
    u = t - aire
    if u < empuje:
        return despega - v0 * u + 0.5 * (v0 / empuje) * u * u
    return despega - 0.5 * v0 * empuje


def atajada(t: float, t_v: float, s: float, muslo: float, pierna: float, g: float, aire: float = AIRE) -> dict:
    """La cadera y las piernas del portero que se lanza, en el segundo `t` contado desde que deja el piso (el tiro
    empezó `t_v` segundos antes del brinco). Regresa `alto` (la raíz respecto a estar de pie), `corre` (lo que se ha ido
    hacia el balón, a su izquierda), `en_el_aire` y, para cada pierna (`l`, `r`), `pierna`, `rodilla`, `tobillo`, `abre`
    (grados hacia su lado) y `talon`. Espera agachado con un vaivén que se apaga, se agacha más, empuja (`brinco`), vuela
    con las piernas pasando de la pose con que dejó el piso a la del aire y a la de caer, frena y se endereza. Mientras
    se agacha y empuja, los pies se quedan donde estaban: la cadera se va hacia el balón y la pierna de atrás se estira
    hasta quedar de puntas."""
    largo = muslo + pierna
    v0 = 0.5 * g * aire
    despega = DESPEGA * s
    fondo = despega - 0.5 * v0 * EMPUJE
    quieto = -EMPUJE - BAJA
    if t < quieto:
        vaiven = math.sin(2 * math.pi * 2.4 * (t + t_v)) * _poco_a_poco((quieto - t) / 0.2)
        alto = -(LISTO + 0.02 * vaiven) * s
    elif t < -EMPUJE:
        alto = -LISTO * s + (fondo + LISTO * s) * _poco_a_poco((t - quieto) / BAJA)
    elif t <= aire + EMPUJE:
        alto = brinco(t, aire, g, despega)
    else:
        alto = fondo + (-FINAL * s - fondo) * _poco_a_poco((t - aire - EMPUJE) / RECUPERA)

    def se_fue(cuando: float) -> float:
        return CORRE * _poco_a_poco((cuando - quieto) / (aire - quieto))

    def en_el_piso(alto_: float, ahora: float, puso: float, alto_puso: float, de_puntas: bool) -> dict:
        """Las dos piernas con la cadera a `alto_` y los pies donde quedaron al plantarlos (cuando se había ido `puso`
        y la cadera iba a `alto_puso`). `de_puntas`: está empujando o frenando, y la rodilla no se estira del todo: sube
        el talón; cuando espera o ya se enderezó, los pies van planos."""
        sale = {}
        for lado, sx in (("l", 1), ("r", -1)):
            afuera = (largo + alto_puso) * math.tan(math.radians(ABRE)) - sx * (ahora - puso)
            abre = math.degrees(math.atan2(afuera, largo + alto_))
            sale[lado] = {**plantada(largo + alto_, muslo, pierna, ADELANTE * s, abre, RODILLA_AL_DESPEGAR if de_puntas else 0.0, PUNTA * s),
                          "abre": abre}
        return sale

    corre = se_fue(t)
    if t < quieto:                                    # espera: los pies van con él
        piernas = en_el_piso(alto, 0.0, 0.0, alto, False)
    elif t < 0:                                       # se agacha y empuja con los pies donde estaban
        piernas = en_el_piso(alto, corre, 0.0, -LISTO * s, t >= -EMPUJE)
    elif t <= aire:                                   # del despegue a la pose del aire y a la de caer
        deja, toca = en_el_piso(despega, se_fue(0.0), 0.0, -LISTO * s, True), en_el_piso(despega, CORRE, CORRE, despega, True)
        vuela = {"l": {"pierna": -6.0, "rodilla": 22.0, "tobillo": -26.0, "abre": 13.0},
                 "r": {"pierna": 22.0, "rodilla": 55.0, "tobillo": -24.0, "abre": 5.0}}
        k, u = math.sin(math.pi * t / aire), _poco_a_poco(t / aire)
        piernas = {lado: {**{n: (1 - k) * ((1 - u) * deja[lado][n] + u * toca[lado][n]) + k * vuela[lado][n]
                             for n in ("pierna", "rodilla", "tobillo", "abre")}, "talon": 0.0} for lado in "lr"}
    else:                                             # cae y frena con los pies donde tocaron
        piernas = en_el_piso(alto, CORRE, CORRE, despega, t <= aire + EMPUJE)
    return {"alto": alto, "corre": corre, "en_el_aire": 0 <= t <= aire, **piernas}


def suspension(t: float, s: float, muslo: float, pierna: float, g: float, viene: float = 0.0) -> dict:
    """La cadera y las piernas de quien tira en suspensión, a los `t` segundos de arrancar el tiro; `viene` es la altura
    de su raíz, respecto a estar de pie, con que llega de la espera. Regresa `alto` (la raíz respecto a estar de pie),
    `en_el_aire` y, iguales para las dos piernas, `pierna`, `rodilla`, `tobillo` y `talon`. Se agacha, empuja
    (`brinco`), deja el piso a los `T_SUSPENSION` segundos, vuela `AIRE_SUSPENSION`, frena al caer y se endereza.
    `personaje3d.tirar_canasta` lo agacha 0.18 de su alto y arranca el vuelo desde la altura de pie: la cadera subía 22
    cm reales en el cuadro del despegue y las rodillas pasaban de 73 grados a 15 (120, 29 dic). Aquí ni la altura ni la
    velocidad se cortan, y los pies siguen en el piso hasta que lo dejan de puntas."""
    largo, aire, despega = muslo + pierna, AIRE_SUSPENSION, DESPEGA * s
    fondo = despega - 0.25 * g * aire * EMPUJE
    u = t - T_SUSPENSION                              # segundos desde que deja el piso
    if u < -EMPUJE:
        alto = viene + (fondo - viene) * _poco_a_poco(t / (T_SUSPENSION - EMPUJE))
    elif u <= aire + EMPUJE:
        alto = brinco(u, aire, g, despega)
    else:
        alto = fondo * (1 - _poco_a_poco((u - aire - EMPUJE) / RECUPERA))
    if 0 <= u <= aire:                                # de la pose con que dejó el piso a la del aire y de regreso
        deja = plantada(largo + despega, muslo, pierna, ADELANTE * s, 0.0, RODILLA_AL_DESPEGAR, PUNTA * s)
        k = math.sin(math.pi * u / aire)
        una = {**{n: (1 - k) * deja[n] + k * VUELA[n] for n in VUELA}, "talon": 0.0}
    else:
        una = plantada(largo + alto, muslo, pierna, ADELANTE * s, 0.0, RODILLA_AL_DESPEGAR if -EMPUJE <= u <= aire + EMPUJE else 0.0, PUNTA * s)
    return {"alto": alto, "en_el_aire": 0 <= u <= aire, **una}


def zancada(fase: float, amp: float, corre: bool, s: float, muslo: float, pierna: float) -> dict:
    """Las piernas y la altura de la raíz en un punto del ciclo de zancada (`fase`, radianes; `amp`, lo que abre el
    muslo, radianes; `corre`, si va corriendo). Regresa `alto` (la raíz sobre el piso) y, de cada pierna, `pierna_`,
    `rodilla_` y `tobillo_` (los grados que pide `Personaje.pose`). Los muslos y las rodillas son los de
    `personaje3d.paso`; cambian la altura y los pies. Allá la altura sale de la pierna que va hacia atrás hasta la
    zancada máxima y de la de adelante después, y las dos cuentas no coinciden: en cada paso la raíz subía de golpe (6.5
    cm reales en un cuadro en los corredores de 093, medido el 29 dic) y los pies giraban 24 y 56 grados en ese cuadro,
    porque el pie plano se le daba a la pierna que va en el aire. Aquí la altura es una sola cuenta, la de la pierna de
    adelante, a los dos lados del apoyo (más el vuelo de quien corre): la cadera va pareja. El pie de apoyo va plano
    mientras está adelante de la cadera; cuando queda atrás empuja de puntas, lo justo para que la punta siga a la
    altura del otro pie (hasta `PUNTA_ABAJO`), y en el aire la punta sube poco a poco hasta caer plano, sin doblar el
    tobillo más de lo que da (`DORSAL`, `PLANTAR`): allá el pie del aire iba plano con la rodilla doblada 110 grados, es
    decir, con el tobillo doblado 110 grados hacia la espinilla.
    Ningún punto de la suela queda bajo el piso: si hiciera falta, sube el cuerpo lo justo (como `_no_hundir`)."""
    sn, cs = math.sin(fase), math.cos(fase)
    g = math.degrees(amp)
    k0 = 14.0 if corre else 6.0                       # la rodilla de la pierna de apoyo y lo que se dobla la que va en el aire:
    flex = (95.0 if corre else 45.0) * min(1.15, amp / (0.55 if corre else 0.3))      # los números de `personaje3d.paso`
    vuelo = 0.07 * s * min(1.0, amp / 0.55) * abs(sn) ** 3 if corre else 0.0
    kr = math.radians(k0)

    def de_puntas(atras: float) -> float:
        """Los grados que baja la punta el pie de apoyo cuando su muslo va `atras` radianes detrás de la cadera."""
        hueco = 2 * pierna * math.sin(atras) * math.sin(kr)          # lo que le falta a esa pierna para llegar a donde llega la de adelante
        a, b = SUELA[0] * s, TOBILLO * s
        return min(PUNTA_ABAJO, math.degrees(math.asin(min(1.0, (b + hueco) / math.hypot(a, b))) - math.atan2(b, a)))

    sale = {}
    for lado, signo in (("l", 1.0), ("r", -1.0)):
        p, va = signo * g * sn, signo * cs            # `va` > 0: esa pierna va hacia adelante, en el aire; si no, es la de apoyo
        rodilla = k0 + flex * max(0.0, va) ** 1.2
        if va <= 0:
            tobillo = rodilla - p - (de_puntas(math.radians(-p)) if p < 0 else 0.0)
        else:                                         # en el aire: la punta que dejó abajo sube poco a poco hasta caer plano,
            baja = de_puntas(amp) * (1 - _poco_a_poco((signo * sn + 1) / 2))          # sin doblar el tobillo más de lo que un tobillo da
            tobillo = min(DORSAL, max(PLANTAR, rodilla - p - baja))
        sale.update({f"pierna_{lado}": p, f"rodilla_{lado}": rodilla, f"tobillo_{lado}": tobillo})
    abre = amp * abs(sn)
    alto = muslo * math.cos(abre) + pierna * math.cos(abre - kr) + (CADERA + TOBILLO) * s + vuelo
    for lado in "lr":                                 # ningún punto de la suela bajo el piso
        p, k, t = (math.radians(sale[f"{n}_{lado}"]) for n in ("pierna", "rodilla", "tobillo"))
        punta = p - k + t                             # lo que el pie levanta la punta
        alto = max(alto, CADERA * s + muslo * math.cos(p) + pierna * math.cos(p - k)
                   + max(TOBILLO * s * math.cos(punta) - a * s * math.sin(punta) for a in SUELA))
    return {"alto": alto, **sale}
