#!/usr/bin/env python3
"""Demostración del viaje completo  resolver_B(x) = h(resolver_A(f(x)))  sobre una instancia nueva.

    python demo.py --cnf instancia.cnf            # DIMACS (cada cláusula con 3 literales)
    python demo.py --clausulas "1 -2 3, -1 2 4, 2 -3 -4" --n 4
    python demo.py --aleatoria 6 14 --semilla 7   # n=6 variables, m=14 cláusulas
"""
import argparse
import random

from nae3sat.formulas import (Formula, formula_aleatoria_semilla, fuerza_bruta_3sat, verificador_3sat,
                              verificador_nae)
from nae3sat.problema_A import relajacion_A, resolver_A_detalle
from nae3sat.reduccion import f, h


def leer_dimacs(ruta):
    n, cls = 0, []
    for linea in open(ruta):
        t = linea.split()
        if not t or t[0] in ("c", "%"):
            continue
        if t[0] == "p":
            n = int(t[2])
            continue
        lits = [int(v) for v in t if v != "0"]
        if lits:
            cls.append(tuple(lits))
    return Formula(n, tuple(cls))


def main():
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--cnf")
    g.add_argument("--clausulas")
    g.add_argument("--aleatoria", type=int, nargs=2, metavar=("N", "M"))
    p.add_argument("--n", type=int)
    p.add_argument("--semilla", type=int, default=0)
    p.add_argument("--limite", type=float, default=60)
    a = p.parse_args()
    if a.cnf:
        F = leer_dimacs(a.cnf)
    elif a.clausulas:
        cls = [tuple(int(v) for v in c.split()) for c in a.clausulas.split(",")]
        F = Formula(a.n or max(abs(l) for c in cls for l in c), tuple(cls))
    else:
        F = formula_aleatoria_semilla(a.aleatoria[0], a.aleatoria[1], a.semilla)

    print(f"x  = instancia de 3-SAT: n={F.n} variables, m={F.m} cláusulas")
    if F.m <= 12:
        print("     ", F)
    G = f(F)
    print(f"f(x) = instancia de NAE-3SAT: {G.n} variables ({F.n} originales + z + {F.m} y_j), {G.m} cláusulas")
    if F.m <= 6:
        for j, cl in enumerate(G.clauses):
            print(f"      C'{j+1}: {cl}")
    r = resolver_A_detalle(G, a.limite)
    print(f"solver (HiGHS): status={r.status} -> {r.estado}   nodos={r.nodos}  tiempo={r.tiempo:.3f}s")
    print("      mensaje:", r.mensaje)
    if r.estado == "SI":
        S = r.solucion
        print(f"S = {S}")
        print("verificador_NAE(f(x), S) =", verificador_nae(G, S), " (z =", S[F.n], ")")
        asig = h(S, F.n)
        print(f"h(S) = {asig}")
        ok = verificador_3sat(F, asig)
        print("verificador_3SAT(x, h(S)) =", ok)
        print("=> x es «sí»;  h(S) lo certifica" if ok else "!!! h(S) NO satisface x: error")
    elif r.estado == "NO":
        print("El solver terminó con estado 2 (infactible) => f(x) es «no» => x es «no» (3-SAT insatisfacible)")
    else:
        print("El solver NO dio un «sí» ni un «no» (límite de tiempo o error): no se concluye nada.")
    if F.n <= 20:
        bf = fuerza_bruta_3sat(F)
        print("fuerza bruta de B:", "«sí»" if bf is not None else "«no»",
              "| coincide:", (bf is not None) == (r.estado == "SI") if r.estado in ("SI", "NO") else "n/a")
    fact, _ = relajacion_A(G)
    print("relajación lineal de f(x):", "factible (¡no informa nada!)" if fact else "infactible")


if __name__ == "__main__":
    main()
