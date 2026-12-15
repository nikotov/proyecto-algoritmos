"""Problema A = NAE-3SAT como programa entero (scipy.optimize.milp, HiGHS).

Formulación (factibilidad, sin objetivo):
    variables      x_i ∈ {0,1}, i = 1..n            (x_i = valor de la variable i)
    restricciones  1 <= ℓ1 + ℓ2 + ℓ3 <= 2  por cada cláusula (ℓ = x_i  o  1 - x_i)
Con n variables y m cláusulas: n variables y m restricciones dobles (2m desigualdades).
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .formulas import Formula, verificador_nae


class SolverError(RuntimeError):
    """El solver no dio un «sí» ni un «no» confiable (límite de tiempo, «Solve error»...)."""


@dataclass
class Resultado:
    estado: str                 # 'SI' | 'NO' | 'LIMITE' | 'ERROR'
    status: int                 # status crudo de scipy (0 = solución, 2 = infactible)
    solucion: Optional[list]    # asignación redondeada y VERIFICADA, o None
    nodos: int                  # res.mip_node_count
    tiempo: float               # segundos de pared dentro del solver
    n_vars: int
    n_restr: int
    mensaje: str = ""


def matriz_nae(F: Formula):
    """(A, lo, hi) con lo <= A x <= hi equivalente a «cada cláusula tiene 1 o 2 literales verdaderos»."""
    A = np.zeros((F.m, F.n))
    lo = np.zeros(F.m)
    hi = np.zeros(F.m)
    for j, cl in enumerate(F.clauses):
        neg = 0
        for l in cl:
            if l > 0:
                A[j, l - 1] += 1
            else:
                A[j, -l - 1] -= 1       # (1 - x) = 1 + (-x): la constante 1 pasa a los límites
                neg += 1
        lo[j], hi[j] = 1 - neg, 2 - neg
    return A, lo, hi


def _cortes_no_good(soluciones: Sequence[Sequence[int]], n: int):
    """Corte entero que excluye exactamente una asignación s: Σ_{s_i=0} x_i + Σ_{s_i=1}(1-x_i) >= 1."""
    A = np.zeros((len(soluciones), n))
    lo = np.zeros(len(soluciones))
    for r, s in enumerate(soluciones):
        for i, v in enumerate(s):
            A[r, i] = -1 if v else 1
        lo[r] = 1 - sum(s)
    return A, lo, np.full(len(soluciones), np.inf)


def resolver_A_detalle(F: Formula, tiempo_limite: Optional[float] = None,
                       objetivo: Optional[np.ndarray] = None,
                       excluir: Sequence[Sequence[int]] = ()) -> Resultado:
    """Resuelve NAE-3SAT con milp. `objetivo` (opcional) solo sirve para variar la solución devuelta;
    `excluir` agrega cortes no-good para no repetir soluciones ya vistas."""
    A, lo, hi = matriz_nae(F)
    if len(excluir):
        Ac, loc, hic = _cortes_no_good(excluir, F.n)
        A, lo, hi = np.vstack([A, Ac]), np.concatenate([lo, loc]), np.concatenate([hi, hic])
    c = np.zeros(F.n) if objetivo is None else np.asarray(objetivo, dtype=float)
    opciones = {} if tiempo_limite is None else {"time_limit": float(tiempo_limite)}
    t0 = time.perf_counter()
    res = milp(c=c, integrality=np.ones(F.n), bounds=Bounds(0, 1),
               constraints=LinearConstraint(A, lo, hi), options=opciones)
    dt = time.perf_counter() - t0
    nodos = int(getattr(res, "mip_node_count", 0) or 0)
    base = dict(status=int(res.status), nodos=nodos, tiempo=dt,
                n_vars=F.n, n_restr=F.m + len(excluir), mensaje=str(res.message))
    # El solver no se cree: se redondea y se verifica en enteros, sin importar el status.
    if res.x is not None:
        x = [int(v) for v in np.round(res.x)]
        if verificador_nae(F, x) and not any(tuple(x) == tuple(s) for s in excluir):
            return Resultado("SI", solucion=x, **base)
    if res.status == 2:
        return Resultado("NO", solucion=None, **base)
    if res.status == 1:
        return Resultado("LIMITE", solucion=None, **base)
    return Resultado("ERROR", solucion=None, **base)


def resolver_A(F: Formula, tiempo_limite: Optional[float] = None):
    """Devuelve un certificado (lista 0/1) o None si NAE-3SAT dice «no».
    Cualquier estado que no sea «solución verificada» o «infactible» levanta SolverError."""
    r = resolver_A_detalle(F, tiempo_limite)
    if r.estado == "SI":
        return r.solucion
    if r.estado == "NO":
        return None
    raise SolverError(f"milp devolvió status {r.status}: {r.mensaje}")


def relajacion_A(F: Formula):
    """Relajación lineal (x ∈ [0,1] continuas). Devuelve (factible, x)."""
    A, lo, hi = matriz_nae(F)
    res = milp(c=np.zeros(F.n), integrality=np.zeros(F.n), bounds=Bounds(0, 1),
               constraints=LinearConstraint(A, lo, hi))
    return res.status == 0, (None if res.x is None else res.x)


def enumerar_soluciones_A(F: Formula, limite: int = 50, aleatorio=None):
    """Hasta `limite` soluciones distintas de NAE-3SAT usando solo el solver (cortes no-good).
    Con `aleatorio` (random.Random) cada solve usa un objetivo aleatorio para diversificar."""
    vistas = []
    while len(vistas) < limite:
        obj = None if aleatorio is None else np.array([aleatorio.uniform(-1, 1) for _ in range(F.n)])
        r = resolver_A_detalle(F, objetivo=obj, excluir=vistas)
        if r.estado != "SI":
            if r.estado in ("LIMITE", "ERROR"):
                raise SolverError(r.mensaje)
            break
        vistas.append(tuple(r.solucion))
    return vistas
