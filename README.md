# Proyecto Final — CMP-4007 Algoritmos Avanzados (USFQ)

**Par 12: 3-SAT → NAE-3SAT (no todos iguales)**
Pareja 1: Nicolás Tovar y Joshua Reinoso

Reducción polinomial de 3-SAT a NAE-3SAT, usada para resolver 3-SAT con un solver de programación lineal entera (ILP) que solo sabe resolver NAE-3SAT. El repositorio incluye el informe, la presentación y el código con sus pruebas y el experimento.

## La reducción en breve

Para cada cláusula `(a ∨ b ∨ c)` de la fórmula 3-SAT se agregan una variable global `z` y una variable nueva `y_j`, y la cláusula se reemplaza por dos cláusulas NAE:

```
NAE(a, b, y_j)   y   NAE(¬y_j, c, z)
```

- `f` produce n+m+1 variables y 2m cláusulas, en tiempo O(m).
- `h` recupera la solución: si `z = 1` se complementa la solución de NAE, y se conservan las primeras n variables.
- Gracias a la simetría por complemento, `h` funciona con **cualquier** solución de `f(x)`, no solo con la que usa la prueba.

## Estructura

| Carpeta | Contenido |
|---|---|
| [`informe/`](informe/) | Informe en LaTeX y PDF final (`informe.pdf`) |
| [`presentacion/`](presentacion/) | Presentación HTML con animaciones *morph* (`index.html`) |
| [`codigo/`](codigo/) | Implementación en Python, pruebas, baterías, experimento y demo |

## Cómo usar

### Código

Requiere Python 3.10+ (probado con 3.10.4, scipy 1.15.3, numpy 1.26.4).

```bash
cd codigo
pip install -r requirements.txt
python run_all.py            # pruebas + baterías + experimento (~25 min)
python run_all.py --rapido   # versión corta para verificar que todo corre
```

Demo en vivo con una fórmula propia:

```bash
python demo.py --cnf archivo.cnf
python demo.py --aleatoria 20 85
```

Más detalle en [`codigo/README.md`](codigo/README.md).

### Presentación

Abrir `presentacion/index.html` en Chrome, Edge o Safari.
Teclas: `←` / `→` para navegar, `N` para las notas del orador, `F` para pantalla completa.

### Informe

`informe/informe.pdf` es el PDF final. Para recompilarlo:

```bash
cd informe
pdflatex informe.tex && pdflatex informe.tex
```

## Resultados principales

- Baterías: 61 instancias de A y 61 de B coinciden con fuerza bruta; `h` se probó con 1112 soluciones (236 de forma exhaustiva) sin fallos.
- La relajación lineal de NAE-3SAT siempre es factible (`x = ½`), por eso no sirve como certificado de insatisfacibilidad.
- Experimento (3-SAT aleatorio con m = 4.26 n, límite de 20 s, 5 instancias por tamaño): el camino directo resolvió 41 de 50 instancias y el desvío por NAE-3SAT, 32 de 50. En los 32 pares resueltos por ambos, el directo fue más rápido en 28 (razón mediana 3,4×).
