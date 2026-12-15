"""B = 3-SAT formulado directamente como programa entero (camino directo del experimento).

    x_i ∈ {0,1};   ℓ1 + ℓ2 + ℓ3 >= 1  por cada cláusula.   n variables, m restricciones.
"""
from __future__ import annotations

import time
from typing import Optional

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .formulas import Formula, verificador_3sat
from .problema_A import Resultado


def matriz_3sat(F: Formula):
    A = np.zeros((F.m, F.n))
    lo = np.zeros(F.m)
    for j, cl in enumerate(F.clauses):
        neg = 0
        for l in cl:
            if l > 0:
                A[j, l - 1] += 1
            else:
                A[j, -l - 1] -= 1
                neg += 1
        lo[j] = 1 - neg
    return A, lo, np.full(F.m, np.inf)


def resolver_B_directo_detalle(F: Formula, tiempo_limite: Optional[float] = None) -> Resultado:
    A, lo, hi = matriz_3sat(F)
    opciones = {} if tiempo_limite is None else {"time_limit": float(tiempo_limite)}
    t0 = time.perf_counter()
    res = milp(c=np.zeros(F.n), integrality=np.ones(F.n), bounds=Bounds(0, 1),
               constraints=LinearConstraint(A, lo, hi), options=opciones)
    dt = time.perf_counter() - t0
    nodos = int(getattr(res, "mip_node_count", 0) or 0)
    base = dict(status=int(res.status), nodos=nodos, tiempo=dt, n_vars=F.n, n_restr=F.m,
                mensaje=str(res.message))
    if res.x is not None:
        x = [int(v) for v in np.round(res.x)]
        if verificador_3sat(F, x):
            return Resultado("SI", solucion=x, **base)
    if res.status == 2:
        return Resultado("NO", solucion=None, **base)
    if res.status == 1:
        return Resultado("LIMITE", solucion=None, **base)
    return Resultado("ERROR", solucion=None, **base)
