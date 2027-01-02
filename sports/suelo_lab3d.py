"""El piso del laboratorio 3D visto de cerca (ver sports/lab3d.py): la arcilla, el tartán y el pasto con grano, manchas y
relieve, y las rayas gastadas, no recién pintadas.

Lista de SM del 28 dic: «la tierra batida parece una superficie lisa pintada» (162), «el césped posee poca textura y
variación cromática» (163) y «las líneas deportivas tienen una limpieza y uniformidad excesivas» (164). El dibujo del piso
es una imagen plana: por más detalle que se le pinte, no cambia con la luz. Lo que falta se pone en el material, igual para
el piso que pinta el laboratorio y para el de siempre: un grano fino que cambia el tono y da relieve (solo de cerca: de
lejos no se distingue y titilaría al moverse la cámara), manchas grandes (en el pasto, además, unas más amarillas y otras
más azules) y un desgaste que deja ver, a través de las rayas blancas, el suelo que tienen junto.

La cámara y el control siguen midiendo las rayas en la imagen (`escena_lab3d._tono`): el grano no es una línea.

Y la sombra de contacto (misma lista: «las sombras de contacto de los zapatos son insuficientes», 157; «las de los objetos
pequeños pierden definición», 158; «falta profundidad en las sombras de contacto entre los dedos y el balón», 149). Las
luces del estudio son anchas: su sombra es suave y no llega hasta la suela, y el zapato parecía flotar aun pisando. Lo que
sostiene algo y lo que se carga se oscurecen junto a lo que los toca (`contacto`): el material mide, en cada punto, cuánto
cielo le tapa algo cercano, y con eso baja su color (`tono_de_contacto`).
"""
from __future__ import annotations

from sports import talla_lab3d

# clase de piso -> grano fino (cuántos por unidad y cuánto cambia el tono), manchas (lo mismo), relieve, cuánto se gasta
# una raya y cuánto cambia de matiz una mancha. Una unidad son unos 43 cm. «arcilla» es todo piso rojizo de grano: la
# tierra batida y el tartán de la pista.
GRANO = {"arcilla": {"fino": (22.0, 0.11), "manchas": (0.8, 0.04), "relieve": 0.35, "gasta": 0.5, "matiz": 0.0},
         "pasto": {"fino": (13.0, 0.11), "manchas": (0.45, 0.075), "relieve": 0.4, "gasta": 0.5, "matiz": 0.03},
         "asfalto": {"fino": (26.0, 0.09), "manchas": (0.35, 0.05), "relieve": 0.3, "gasta": 0.35, "matiz": 0.0}}
BLANCO_DESDE = 0.62            # un pixel del dibujo con sus tres colores por encima de esto (0 a 1) es de una raya
JUNTO = 40                     # a cuántos pixeles del dibujo se mira el suelo que una raya tiene junto (la más ancha mide 24)
CERCA, LEJOS = 14.0, 40.0      # unidades desde la cámara: hasta CERCA el grano fino va entero y desde LEJOS ya no se pone

# La sombra de contacto, por clase: hasta dónde busca lo que le tapa el cielo a un punto (unidades del mundo), cuánto color
# pierde el punto que no ve nada de cielo, la potencia con que cae (junta la sombra a lo que toca: sin ella es una mancha
# ancha y pálida), cuántos rayos tira cada muestra y, si solo cuenta en las caras que ven hacia arriba, entre qué valores
# de la normal entra (una pared se ennegrecería junto al piso, que le tapa medio cielo). «piso» es lo que sostiene: el
# piso, un pedestal, una mesa. «en_mano», lo que se carga: de cerca, entre los dedos.
CONTACTO = {"piso": {"alcance": 0.4, "fuerza": 0.9, "gama": 3.0, "muestras": 4, "arriba": (0.6, 0.9)},
            "en_mano": {"alcance": 0.08, "fuerza": 0.8, "gama": 2.0, "muestras": 4, "arriba": None}}
APOYOS = ("lab_pedestal", "lab_mesa", "lab_madera")      # materiales de lo que sostiene cosas sin ser el piso
PELOTAS = ("balon", "pelota")                            # nombres de lo que se carga y se toca con los dedos
TELONES = ("tribuna", "gradas")                          # materiales de lo que lleva el público pintado: no sostiene
TENDIDO = 0.25                 # lo que sostiene es tendido: su alto no pasa de esta parte de su lado más corto
PLANA = 0.03                   # alto (unidades) de lo que cuenta como pintado sobre el piso: una raya, una mancha (1.3 cm)
ACHATADA = 0.5                 # y lo pintado es achatado: su alto no pasa de esta parte de su lado más corto (una gota no)


def clase(ruta) -> str | None:
    """La clase del dibujo de un piso por el color de su suelo, sin contar las rayas: «arcilla», «pasto» o None (la duela,
    el cemento, el hielo y la alberca se quedan como están; también si el dibujo no se puede abrir)."""
    from PIL import Image
    try:
        datos = Image.open(ruta).convert("RGB").resize((64, 64)).tobytes()
    except OSError:
        return None
    todos = [datos[k:k + 3] for k in range(0, len(datos), 3)]
    suelo = [p for p in todos if min(p) < BLANCO_DESDE * 255] or todos
    r, g, b = (sum(p[k] for p in suelo) / len(suelo) / 255 for k in range(3))
    if g > 1.25 * r and g > 1.25 * b:
        return "pasto"
    if r > 1.5 * g and r > 1.6 * b and r > 0.4:       # el lodo y la duela también tiran al rojo, pero mucho menos
        return "arcilla"
    return None


def tono_de_contacto(libre: float, que: str = "piso") -> float:
    """Por cuánto se multiplica el color de un punto según la parte del cielo cercano que ve libre (de 0 a 1; 1 es que
    nada lo tapa dentro del alcance). Es la cuenta que hace el material (`contacto`), aquí sin Blender para probarla."""
    c = CONTACTO[que]
    return 1.0 - c["fuerza"] * (1.0 - max(0.0, min(1.0, libre)) ** c["gama"])


def sostiene(material: str, objeto: str, dx: float, dy: float, dz: float) -> bool:
    """¿Es piso para la sombra de contacto? Lo grande y tendido (`dx`, `dy`, `dz`: lo que mide en el mundo), que no sea un
    telón ni el agua. Un telón o unas gradas miden lo mismo que una cancha, pero están de pie o llevan el público pintado."""
    return (not material.startswith(TELONES) and talla_lab3d.es_piso(objeto, dx, dy)
            and dz <= TENDIDO * min(dx, dy))


def oscurece_de_mas(alto: float, ancho: float, sobre_el_piso: float | None, translucida: bool, da_sombra: bool) -> str | None:
    """Lo que no debe darle sombra de contacto al piso y se la daría: el nodo cuenta como macizo todo lo que los rayos de
    sombra ven. «translucida»: algo que deja ver lo que tiene detrás y queda dentro del alcance (la sombra pintada de una
    red, un charco, un vidrio): ennegrecería el piso que se ve a través de ella. «plana»: algo pintado sobre el piso (una
    raya de cal de 4 mm de alto): se dibujaría una orilla oscura a los lados. `alto` y `ancho` son lo que mide la pieza
    de alto y por su lado más corto, y `sobre_el_piso`, de su base al piso que tiene debajo (None si no hay). None: no
    estorba, o ya no da sombra. Lo pintado es achatado y asoma del piso: una gota que cae mide lo mismo de alto que de
    ancho y da su sombra, y otro piso a la misma altura no tiene orilla que dibujar."""
    if not da_sombra or sobre_el_piso is None or sobre_el_piso > CONTACTO["piso"]["alcance"]:
        return None
    if translucida:
        return "translucida"
    pintada = (ancho > 1e-3 and alto <= PLANA and alto <= ACHATADA * ancho          # (lo encogido a nada no es una pieza)
               and abs(sobre_el_piso) <= PLANA and sobre_el_piso + alto > 1e-4)
    return "plana" if pintada else None


def del_que_se_mueve(deporte: str, visto: str | None) -> str | None:
    """La clase del piso que corre bajo los que compiten: la carretera es asfalto (su gris, por el color solo, sería también
    el del cemento) y la pista, lo que diga su dibujo (`visto`). El fondo de la alberca se queda como está."""
    return "asfalto" if deporte == "ciclismo" else visto if deporte == "atletismo" else None


def _lineal(c) -> tuple:
    """Un color de imagen (sRGB, de 0 a 1) como lo quieren los nodos de Blender."""
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def _nodo(nt, tipo: str, nombre: str | None = None, **valores):
    n = nt.nodes.new(f"ShaderNode{tipo}")
    if nombre:
        n.name = nombre
    for k, v in valores.items():
        if k in ("operation", "data_type", "blend_type"):
            setattr(n, k, v)
        else:
            n.inputs[k].default_value = v
    return n


def _ruido(nt, lugar, nombre: str, por_unidad: float, detalle: float, aspereza: float = 0.6):
    """Un ruido medido en el mundo (el grano mide lo mismo en cualquier piso). Su salida va de 0 a 1, alrededor de 0.5."""
    n = _nodo(nt, "TexNoise", nombre, Scale=por_unidad, Detail=detalle, Roughness=aspereza)
    nt.links.new(lugar, n.inputs["Vector"])
    return n.outputs[0]                                  # «Fac» en Blender 4.2, «Factor» en el 5


def _de_cerca(nt):
    """1 junto a la cámara y 0 de LEJOS en adelante: lo que de lejos mide menos que un pixel no se pone."""
    n = _nodo(nt, "MapRange", "grano_de_cerca", **{"From Min": CERCA, "From Max": LEJOS, "To Min": 1.0, "To Max": 0.0})
    nt.links.new(_nodo(nt, "CameraData").outputs["View Distance"], n.inputs["Value"])
    return n.outputs[0]


def _relieve(nt, fino, cerca, cuanto: float):
    """El relieve del grano fino, que se apaga con la distancia."""
    fuerza = _nodo(nt, "Math", operation="MULTIPLY")
    fuerza.inputs[1].default_value = cuanto
    nt.links.new(cerca, fuerza.inputs[0])
    relieve = _nodo(nt, "Bump", "piso_relieve", Distance=0.03)
    nt.links.new(fuerza.outputs[0], relieve.inputs["Strength"])
    nt.links.new(fino, relieve.inputs["Height"])
    nt.links.new(relieve.outputs[0], nt.nodes["Principled BSDF"].inputs["Normal"])


def _desgaste(nt, lugar, hasta: float):
    """Cuánto se ha gastado la cal en cada lugar: de casi nada a `hasta`, por manchas de un palmo."""
    n = _nodo(nt, "MapRange", **{"From Min": 0.4, "From Max": 0.66, "To Min": 0.08, "To Max": hasta})
    nt.links.new(_ruido(nt, lugar, "grano_gasta", 2.6, 2.0, 0.7), n.inputs["Value"])
    return n.outputs[0]


def vestir(nt, que: str | None = None, con=None):
    """Le pone el grano al material del piso (`nt`, su árbol de nodos) y devuelve la salida con el color ya trabajado, para
    quien siga la cadena (`escena_lab3d._rebote_gris`). `con` es el objeto que se lleva al piso (la pista y la carretera
    corren hacia atrás con «mundo»): el grano se mide desde él y va pegado al piso. Si el piso no es de arcilla ni de pasto, devuelve el color del dibujo."""
    import bpy
    imagen = nt.nodes["Image Texture"]
    color = imagen.outputs["Color"]
    if que is None:
        que = clase(bpy.path.abspath(imagen.image.filepath))
    if que not in GRANO or nt.nodes.get("grano_fino"):
        return color
    g = GRANO[que]
    if con is None:
        lugar = _nodo(nt, "NewGeometry").outputs["Position"]
    else:
        pegado = _nodo(nt, "TexCoord", "grano_pegado")
        pegado.object = con
        lugar = pegado.outputs["Object"]
    cerca = _de_cerca(nt)
    fino = _ruido(nt, lugar, "grano_fino", g["fino"][0], 2.0)
    manchas = _ruido(nt, lugar, "grano_manchas", g["manchas"][0], 3.0, 0.5)
    # 1. las rayas: donde el dibujo es blanco y el desgaste es alto, asoma el suelo que la raya tiene junto. Se mira el
    # dibujo a dos lados, en escuadra, y se toma lo más oscuro: de una raya, al menos un lado cae en el suelo; de una base,
    # que es ancha, los dos caen en la base y se queda blanca
    partes = _nodo(nt, "SeparateColor")
    nt.links.new(color, partes.inputs[0])
    menor = _nodo(nt, "Math", operation="MINIMUM")
    nt.links.new(partes.outputs[0], menor.inputs[0])
    nt.links.new(partes.outputs[1], menor.inputs[1])
    menor2 = _nodo(nt, "Math", operation="MINIMUM")
    nt.links.new(menor.outputs[0], menor2.inputs[0])
    nt.links.new(partes.outputs[2], menor2.inputs[1])
    limite = _lineal((BLANCO_DESDE,) * 3)[0]
    es_raya = _nodo(nt, "MapRange", **{"From Min": limite * 0.6, "From Max": limite * 1.25, "To Min": 0.0, "To Max": 1.0})
    nt.links.new(menor2.outputs[0], es_raya.inputs["Value"])
    cuanto = _nodo(nt, "Math", "raya_gastada", operation="MULTIPLY")
    nt.links.new(es_raya.outputs[0], cuanto.inputs[0])
    nt.links.new(_desgaste(nt, lugar, g["gasta"]), cuanto.inputs[1])
    # por dónde se lee el dibujo: el que se repite a lo largo de la pista ya trae su propia cuenta
    uv = imagen.inputs["Vector"].links[0].from_socket if imagen.inputs["Vector"].is_linked else _nodo(nt, "TexCoord").outputs["UV"]
    ancho, alto = (max(1, v) for v in imagen.image.size)
    junto = _nodo(nt, "Mix", "suelo_junto", data_type="RGBA", blend_type="DARKEN")
    junto.inputs[0].default_value = 1.0
    for k, (dx, dy) in enumerate(((2, 1), (-1, 2))):
        corre = _nodo(nt, "VectorMath", operation="ADD")
        corre.inputs[1].default_value = (dx * JUNTO / 5 ** 0.5 / ancho, dy * JUNTO / 5 ** 0.5 / alto, 0.0)
        nt.links.new(uv, corre.inputs[0])
        otra = _nodo(nt, "TexImage", f"dibujo_junto_{k}")
        otra.image, otra.interpolation, otra.extension = imagen.image, imagen.interpolation, imagen.extension
        nt.links.new(corre.outputs[0], otra.inputs["Vector"])
        nt.links.new(otra.outputs["Color"], junto.inputs[6 + k])
    con_raya = _nodo(nt, "Mix", data_type="RGBA", blend_type="MIX")
    nt.links.new(cuanto.outputs[0], con_raya.inputs[0])
    nt.links.new(color, con_raya.inputs[6])
    nt.links.new(junto.outputs[2], con_raya.inputs[7])
    # 2. el tono: 1 + grano (de cerca) + manchas, alrededor de cero
    a, b = g["fino"][1], g["manchas"][1]
    centrado = _nodo(nt, "Math", operation="SUBTRACT")
    centrado.inputs[1].default_value = 0.5
    nt.links.new(fino, centrado.inputs[0])
    visible = _nodo(nt, "Math", operation="MULTIPLY")
    nt.links.new(centrado.outputs[0], visible.inputs[0])
    nt.links.new(cerca, visible.inputs[1])
    suma = _nodo(nt, "Math", operation="MULTIPLY_ADD")
    suma.inputs[1].default_value, suma.inputs[2].default_value = 2 * a, 1.0 - b
    nt.links.new(visible.outputs[0], suma.inputs[0])
    tono = _nodo(nt, "Math", operation="MULTIPLY_ADD")
    tono.inputs[1].default_value = 2 * b
    nt.links.new(manchas, tono.inputs[0])
    nt.links.new(suma.outputs[0], tono.inputs[2])
    con_grano = _nodo(nt, "Mix", "piso_con_grano", data_type="RGBA", blend_type="MULTIPLY")
    con_grano.inputs[0].default_value = 1.0
    nt.links.new(con_raya.outputs[2], con_grano.inputs[6])
    nt.links.new(tono.outputs[0], con_grano.inputs[7])
    salida = con_grano.outputs[2]
    if g["matiz"]:                                    # el pasto: manchas más secas y manchas más frescas
        matiz = _nodo(nt, "Math", operation="MULTIPLY_ADD")
        matiz.inputs[1].default_value, matiz.inputs[2].default_value = 2 * g["matiz"], 0.5 - g["matiz"]
        nt.links.new(manchas, matiz.inputs[0])
        tinte = _nodo(nt, "HueSaturation", Saturation=1.0, Value=1.0)
        tinte.inputs[3].default_value = 1.0
        nt.links.new(matiz.outputs[0], tinte.inputs["Hue"])
        nt.links.new(salida, tinte.inputs["Color"])
        salida = tinte.outputs[0]
    # 3. el relieve del grano
    _relieve(nt, fino, cerca, g["relieve"])
    nt.links.new(salida, nt.nodes["Principled BSDF"].inputs["Base Color"])
    return salida


def cal(mat, pasto=(0.16, 0.46, 0.22)) -> None:
    """Las rayas que el laboratorio pone sobre el pasto como piezas (la meta, las áreas): cal gastada por donde se pisa, que
    deja ver el pasto, y con su grano. Eran tiras de un blanco parejo."""
    nt = mat.node_tree
    if nt is None or nt.nodes.get("grano_gasta"):
        return
    bsdf = nt.nodes["Principled BSDF"]
    lugar = _nodo(nt, "NewGeometry").outputs["Position"]
    mezcla = _nodo(nt, "Mix", data_type="RGBA", blend_type="MIX")
    mezcla.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
    mezcla.inputs[7].default_value = (*_lineal(pasto), 1)
    nt.links.new(_desgaste(nt, lugar, GRANO["pasto"]["gasta"]), mezcla.inputs[0])
    _relieve(nt, _ruido(nt, lugar, "grano_fino", GRANO["pasto"]["fino"][0], 2.0), _de_cerca(nt), GRANO["pasto"]["relieve"])
    nt.links.new(mezcla.outputs[2], bsdf.inputs["Base Color"])


def lleva_contacto(mat) -> bool:
    """Si el material ya se oscurece junto a lo que lo toca y eso llega a su color (nadie lo desconectó después)."""
    nt = mat.node_tree if mat else None
    bsdf = nt.nodes.get("Principled BSDF") if nt else None
    if bsdf is None or nt.nodes.get("contacto_ao") is None:
        return False
    color = bsdf.inputs["Base Color"]
    if not (color.is_linked and color.links[0].from_node.name == "contacto"):
        return False
    # y solo para lo que ve la cámara: el sombreado con sombra sale nada más por la mezcla que elige según el rayo
    camara, liso = nt.nodes.get("contacto_camara"), nt.nodes.get("contacto_liso")
    if camara is None or liso is None or not camara.outputs[0].is_linked:
        return False
    de = [e.from_socket for k in range(3) for e in camara.inputs[k].links]
    return (len(de) == 3 and de[0].name == "Is Camera Ray" and de[1].node == liso and de[2].node == bsdf
            and all(e.to_node == camara for e in bsdf.outputs[0].links))


def contacto(mat, que: str = "piso") -> bool:
    """La sombra de contacto de un material (`CONTACTO[que]`): un nodo de oclusión mide en cada punto cuánto cielo le tapa
    lo que tiene cerca (cuenta lo que los rayos de sombra ven, como macizo), la potencia junta la sombra a lo que toca y
    el resultado multiplica el color que el material ya tenía, con su dibujo y su grano. En «piso», solo en las caras que
    ven hacia arriba. Va al final de la cadena: se pone cuando el color ya está armado. Devuelve si el material la lleva."""
    nt = mat.node_tree if mat else None
    bsdf = nt.nodes.get("Principled BSDF") if nt else None
    if bsdf is None:
        return False
    if nt.nodes.get("contacto_ao"):
        return lleva_contacto(mat)
    c = CONTACTO[que]
    tapa = nt.nodes.new("ShaderNodeAmbientOcclusion")
    tapa.name, tapa.samples = "contacto_ao", c["muestras"]
    tapa.inputs["Distance"].default_value = c["alcance"]
    cae = _nodo(nt, "Math", operation="POWER")
    cae.inputs[1].default_value = c["gama"]
    nt.links.new(tapa.outputs["AO"], cae.inputs[0])
    tono = _nodo(nt, "MapRange", **{"From Min": 0.0, "From Max": 1.0, "To Min": 1.0 - c["fuerza"], "To Max": 1.0})
    nt.links.new(cae.outputs[0], tono.inputs["Value"])
    mezcla = _nodo(nt, "Mix", "contacto", data_type="RGBA", blend_type="MULTIPLY")
    mezcla.inputs[0].default_value = 1.0
    if c["arriba"]:                                   # cuánto ve hacia arriba la cara: de nada (0) a del todo (1)
        ve = _nodo(nt, "SeparateXYZ")
        nt.links.new(_nodo(nt, "NewGeometry").outputs["Normal"], ve.inputs[0])
        cuenta = _nodo(nt, "MapRange", **{"From Min": c["arriba"][0], "From Max": c["arriba"][1], "To Min": 0.0, "To Max": 1.0})
        nt.links.new(ve.outputs["Z"], cuenta.inputs["Value"])
        nt.links.new(cuenta.outputs[0], mezcla.inputs[0])
    color = bsdf.inputs["Base Color"]
    if color.is_linked:
        nt.links.new(color.links[0].from_socket, mezcla.inputs[6])
    else:
        mezcla.inputs[6].default_value = color.default_value
    nt.links.new(tono.outputs[0], mezcla.inputs[7])
    nt.links.new(mezcla.outputs[2], color)
    _solo_a_la_camara(nt, bsdf, mezcla)
    return True


def _solo_a_la_camara(nt, bsdf, mezcla) -> None:
    """La sombra de contacto solo se mide en lo que ve la cámara. El material queda con dos sombreados: el suyo, ya con la
    sombra, y uno liso con todas sus entradas iguales menos el color (el de antes de la sombra); los mezcla «Is Camera
    Ray», así que a la cámara le toca el primero y a los rebotes, el liso. Cycles se salta la rama que pesa cero junto
    con lo que solo ella usa, y la oclusión deja de medirse en cada rebote que cae en el piso, donde no se ve: medida en
    todos los rayos, alargaba el render de 25 a 49 % al tamaño de los videos (30 dic). Lo que salía del sombreado (la
    salida del material, u otra mezcla) sale ahora de esta."""
    liso = _nodo(nt, "BsdfPrincipled", "contacto_liso")
    liso.distribution, liso.subsurface_method = bsdf.distribution, bsdf.subsurface_method
    for de, a in zip(bsdf.inputs, liso.inputs):
        if hasattr(de, "default_value"):
            a.default_value = de.default_value
        for enlace in de.links:
            nt.links.new(enlace.from_socket, a)
    base, antes = liso.inputs["Base Color"], mezcla.inputs[6]
    for enlace in list(base.links):
        nt.links.remove(enlace)
    if antes.is_linked:
        nt.links.new(antes.links[0].from_socket, base)
    else:
        base.default_value = antes.default_value
    destinos = [enlace.to_socket for enlace in bsdf.outputs[0].links]
    camara = _nodo(nt, "MixShader", "contacto_camara")
    nt.links.new(_nodo(nt, "LightPath").outputs["Is Camera Ray"], camara.inputs[0])
    nt.links.new(liso.outputs[0], camara.inputs[1])
    nt.links.new(bsdf.outputs[0], camara.inputs[2])
    for destino in destinos:
        nt.links.new(camara.outputs[0], destino)
