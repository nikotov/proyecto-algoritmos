"""Baterías de pruebas con semilla (evidencia, no demostración): A, B, y h sobre varias soluciones."""
from __future__ import annotations

import itertools
import random

from .formulas import (Formula, cuatro_patrones_nae, fuerza_bruta_3sat, fuerza_bruta_nae,
                       generar_con_cuotas, ocho_patrones, soluciones_nae, verificador_3sat,
                       verificador_nae)
from .problema_A import enumerar_soluciones_A, relajacion_A, resolver_A_detalle
from .reduccion import f, h, resolver_B, solucion_comoda

SEMILLA_A = 20260001
SEMILLA_B = 20260002
SEMILLA_H = 20260003


def instancias_A(cuota=30):
    """NAE-3SAT: cuota «sí» + cuota «no» aleatorias (n 4..14) + la instancia «no» estructurada."""
    pares = generar_con_cuotas(lambda F: fuerza_bruta_nae(F) is not None, cuota, cuota,
                               SEMILLA_A, (4, 14), (1.2, 4.5))
    return pares + [(cuatro_patrones_nae(), False)]


def instancias_B(cuota=30):
    """3-SAT: cuota «sí» + cuota «no» aleatorias (n 3..12) + la instancia «no» estructurada."""
    pares = generar_con_cuotas(lambda F: fuerza_bruta_3sat(F) is not None, cuota, cuota,
                               SEMILLA_B, (3, 12), (3.0, 9.0))
    return pares + [(ocho_patrones(), False)]


def bateria_A(cuota=30):
    """1.4 / 1.5: solver vs fuerza bruta, verificador sobre cada certificado, y relajación."""
    filas, fallos = [], []
    for k, (F, esperado) in enumerate(instancias_A(cuota)):
        r = resolver_A_detalle(F)
        si_solver = r.estado == "SI"
        if r.estado not in ("SI", "NO"):
            fallos.append((k, "estado " + r.estado))
        if si_solver != esperado:
            fallos.append((k, "solver y fuerza bruta discrepan"))
        if si_solver and not verificador_nae(F, r.solucion):
            fallos.append((k, "certificado no pasa el verificador"))
        rel_ok, _ = relajacion_A(F)
        filas.append(dict(id=k, n=F.n, m=F.m, esperado=esperado, solver=r.estado,
                          relajacion_factible=rel_ok, nodos=r.nodos))
    return filas, fallos


def bateria_B(cuota=30):
    """2.5: resolver_B = h(resolver_A(f(x))) vs fuerza bruta de B, con verificador_3sat."""
    filas, fallos = [], []
    for k, (F, esperado) in enumerate(instancias_B(cuota)):
        G = f(F)
        a = resolver_B(F)
        if (a is not None) != esperado:
            fallos.append((k, "el viaje completo discrepa de la fuerza bruta"))
        if a is not None and not verificador_3sat(F, a):
            fallos.append((k, "h(S) no pasa el verificador de B"))
        filas.append(dict(id=k, n=F.n, m=F.m, n_G=G.n, m_G=G.m, esperado=esperado,
                          viaje=("SI" if a is not None else "NO")))
    return filas, fallos


def bateria_h_varias_soluciones(max_soluciones=40, instancias=12):
    """2.5: h probada sobre VARIAS soluciones de una misma f(x), no solo la primera del solver.

    Fuentes de soluciones: (i) enumeración con cortes no-good y objetivos aleatorios (solo solver);
    (ii) enumeración EXHAUSTIVA por fuerza bruta en instancias diminutas (todas las soluciones);
    (iii) el complemento de cada una; (iv) el testigo constructivo de la prueba.
    """
    rng = random.Random(SEMILLA_H)
    total, malas, distintas_h = 0, [], 0
    # (i) + (iii) + (iv): instancias «sí» de tamaño medio
    pares = generar_con_cuotas(lambda F: fuerza_bruta_3sat(F) is not None, instancias, 0,
                               SEMILLA_H, (4, 9), (2.0, 4.0))
    for F, _ in pares:
        G = f(F)
        soluciones = enumerar_soluciones_A(G, max_soluciones, aleatorio=rng)
        soluciones += [tuple(1 - v for v in s) for s in soluciones]
        a0 = fuerza_bruta_3sat(F)
        soluciones.append(tuple(solucion_comoda(F, a0)))
        imagenes = set()
        for S in soluciones:
            assert verificador_nae(G, S)
            a = h(S, F.n)
            total += 1
            imagenes.add(tuple(a))
            if not verificador_3sat(F, a):
                malas.append((F, S))
        distintas_h += len(imagenes)
    # (ii) exhaustiva: instancias de 3-SAT con n=3 y pocas cláusulas -> G tiene <= 3+m+1 <= 10 variables
    exhaustivas = 0
    for F, _ in generar_con_cuotas(lambda F: fuerza_bruta_3sat(F) is not None, 10, 0,
                                   SEMILLA_H + 1, (3, 3), (0.7, 1.7)):
        G = f(F)
        for S in soluciones_nae(G):          # TODAS las soluciones de f(F)
            exhaustivas += 1
            total += 1
            if not verificador_3sat(F, h(S, F.n)):
                malas.append((F, S))
    return dict(total=total, malas=malas, soluciones_exhaustivas=exhaustivas,
                imagenes_distintas=distintas_h)
