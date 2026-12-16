# Guía para escribir los cuentos de Enty

Esta guía la sigue Claude en la tarea diaria. Cada día escribe **3 cuentos nuevos**, los guarda en `cuentos/` y los sube a `main`. GitHub Actions los convierte en Shorts.

## Pasos de la tarea diaria

1. Lee `data/historial.json` y los nombres de archivo de `cuentos/` para no repetir tramas, combinaciones de lugar y tema, ni moralejas.
2. Escribe 3 cuentos que sean distintos entre sí: cambia el tema, el lugar, el protagonista y la hora del día.
3. Guarda cada uno como `cuentos/NNN-slug.json`, con NNN el siguiente número libre.
4. Valida con `python -m enty.validar cuentos/NNN-slug.json` y corrige lo que marque.
5. Haz commit y push a `main`.

## El elenco (siempre igual, no inventes otros diseños)

| nombre | quién es | cómo se comporta |
|---|---|---|
| enty | brotecito turquesa, curioso, amable y valiente | casi siempre está; anima a los demás |
| lumi | luciérnaga tímida cuya pancita brilla | habla bajito, ayuda de noche, le cuesta pedir cosas |
| nubi | nubecita esponjosa y sensible | si se pone triste llueve; cuando está feliz riega flores |
| tito | caracol lento con lentes, sabio y paciente | da buenos consejos, nunca tiene prisa |
| kiki | colibrí rapidísima, alegre e impaciente | se apura demasiado y a veces se equivoca |

Puedes mencionar animalitos o personajes extra en la narración, pero en pantalla solo aparecen estos cinco.

## Reglas del cuento

- Para niños de 3 a 7 años. Original de verdad: nada de cuentos clásicos, películas ni personajes existentes.
- 6 escenas. Cada escena tiene 1 o 2 frases cortas, de 12 a 20 palabras en español. El total debe quedar entre 40 y 55 segundos.
- Estructura: gancho en la primera frase, un problema pequeño, la ayuda de un amigo o una buena acción, y un final cálido con la moraleja implícita.
- La versión en inglés es una adaptación natural, no literal, de largo parecido.
- Sin texto en pantalla, sin marcas comerciales, sin miedo intenso ni burlas.
- Los diálogos se escriben con raya en español (—¡Hola!) y con comillas en inglés.

## Formato JSON

```json
{
  "slug": "minusculas-con-guiones-unico",
  "theme": "tema en 2-4 palabras",
  "setting": "lugar principal",
  "moral_es": "moraleja en una frase",
  "title_es": "máx. 60 caracteres",
  "title_en": "max 60 characters",
  "description_es": "2-3 frases para mamás y papás",
  "description_en": "2-3 sentences for parents",
  "scenes": [
    {
      "narration_es": "...",
      "narration_en": "...",
      "escenario": {"lugar": "jardin", "hora": "dia", "clima": "despejado"},
      "protagonista": "enty",
      "personajes": [
        {"nombre": "enty", "x": 0.35, "expresion": "feliz", "accion": "saltar", "mirar": "derecha", "tamano": "normal"}
      ],
      "objetos": [{"nombre": "manzana", "x": 0.7, "tamano": "normal", "lugar": "suelo"}]
    }
  ]
}
```

Valores permitidos:
- `lugar`: jardin, bosque, estanque, playa, nieve, girasoles, cueva, huerto, colina
- `hora`: dia, atardecer, noche
- `clima`: despejado, lluvia, nieve, hojas, luciernagas, burbujas
- `expresion`: feliz, triste, sorpresa, risa
- `accion`: quieto, saltar, caminar, volar, temblar, bailar, saludar
- `mirar`: derecha, izquierda
- `tamano`: pequeno, normal, grande
- `objetos.nombre`: semilla, manzana, pelota, regalo, estrella, flor, hongo, hoja, cometa, piedra, fresa, concha, libro, farol, corazon
- `x` va de 0.15 (izquierda) a 0.85 (derecha). Separa a los personajes al menos 0.25 entre sí.
- Máximo 3 personajes por escena, salvo en la escena final, que puede tener hasta 5.
- `protagonista` es quien está actuando en esa escena: se mueve un poco más.

Consejo visual: la expresión y la acción deben contar lo que dice la narración. Si alguien está triste, usa `triste`. Si algo sorprende, usa `sorpresa` y `saltar`. Si se celebra, usa `risa` y `bailar`.
