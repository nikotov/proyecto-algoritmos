# Proyecto final CMP-4007 — 3-SAT → NAE-3SAT con programación entera (par 12)

Nicolás Tovar · Joshua Reinoso. **B = 3-SAT, A = NAE-3SAT.** El único solver es `scipy.optimize.milp` (HiGHS);
la fuerza bruta solo se usa como oráculo en instancias pequeñas.

## Reproducir todo (un comando)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run_all.py            # pruebas + baterías + experimento completo (~25 min, límite de 60 s por instancia)
python run_all.py --rapido   # versión corta (~1 min)
```

Escribe `resultados/baterias.json`, `resultados/experimento*.csv|png|pdf` y el log por pantalla.
Probado con Python 3.10, numpy 1.26.4, scipy 1.15.3, matplotlib 3.8.1, pytest 9.1.1.

## Demostración en vivo (viaje completo sobre una instancia nueva)

```bash
python demo.py --cnf instancia.cnf                              # DIMACS, 3 literales por cláusula
python demo.py --clausulas "1 -2 3, -1 2 4, 2 -3 -4" --n 4
python demo.py --aleatoria 8 20 --semilla 3                     # n=8, m=20
```

Imprime `f(x)`, el estado crudo del solver (0 = solución, 2 = infactible; cualquier otro NO es un «no»),
`S`, `h(S)`, ambos verificadores y la comparación con fuerza bruta.

## Mapa del código

| Archivo | Contenido |
|---|---|
| `nae3sat/formulas.py` | `Formula`, `verificador_3sat`, `verificador_nae` (enteros, sin solver), fuerza bruta, generadores con semilla |
| `nae3sat/problema_A.py` | `resolver_A` (milp), `relajacion_A`, enumeración de soluciones con cortes no-good |
| `nae3sat/reduccion.py` | `f`, `h`, `solucion_comoda`, `resolver_B = h(resolver_A(f(x)))` |
| `nae3sat/problema_B_directo.py` | 3-SAT como ILP sin pasar por A (camino directo del experimento) |
| `nae3sat/baterias.py` | baterías con semilla (A: 61, B: 61, h sobre 1112 soluciones) |
| `nae3sat/experimento.py` | parte 3: comparación directo vs desvío |
| `tests/` | pruebas de pytest (`pytest -q`) |

## Reglas que respeta el código

* Toda solución del solver se **redondea y se verifica** en enteros; el estado se lee: 0 → solución, 2 → «no»,
  cualquier otro (`LIMITE`, `ERROR`) levanta `SolverError` o se cuenta como no resuelta, nunca como «no».
* `h` se prueba sobre varias soluciones de una misma `f(x)` (enumeración con el solver, complementos,
  la solución de la prueba y enumeración exhaustiva por fuerza bruta).
