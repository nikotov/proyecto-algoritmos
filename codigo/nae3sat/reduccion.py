"""La reducción 3-SAT -> NAE-3SAT: los dos algoritmos f (traducción) y h (regreso).

Para cada cláusula C_j = (a ∨ b ∨ c) de la fórmula original F (n variables):
    f:  se agregan una variable global z = x_{n+1} y una variable fresca y_j = x_{n+1+j}, y
        C_j  ->  NAE(a, b, y_j)  y  NAE(¬y_j, c, z)
    h:  si S(z) = 1 se complementa S entero; se devuelven las primeras n posiciones.
"""
from __future__ import annotations

from typing import Optional, Sequence

from .formulas import Formula, valor_literal, verificador_3sat
from .problema_A import resolver_A


def f(F: Formula) -> Formula:
    """Traduce una instancia de 3-SAT en una de NAE-3SAT: n+m+1 variables, 2m cláusulas. O(m)."""
    n = F.n
    z = n + 1
    clausulas = []
    for j, (a, b, c) in enumerate(F.clauses, start=1):
        y = n + 1 + j
        clausulas.append((a, b, y))
        clausulas.append((-y, c, z))
    return Formula(n + F.m + 1, tuple(clausulas))


def h(S: Sequence[int], n: int) -> list:
    """Regreso: para CUALQUIER solución S de f(F), devuelve una asignación de las n variables de F. O(n+m)."""
    S = list(S)
    if S[n] == 1:                      # S[n] es el valor de z = x_{n+1}
        S = [1 - v for v in S]         # el complemento de una solución NAE es solución NAE
    return S[:n]


def solucion_comoda(F: Formula, a: Sequence[int]) -> list:
    """La solución «cómoda» que construye la prueba de (⇒): z = 0, y_j = ¬(ℓ_a ∨ ℓ_b). Solo para pruebas."""
    S = list(a) + [0]
    for (la, lb, lc) in F.clauses:
        S.append(0 if (valor_literal(la, a) or valor_literal(lb, a)) else 1)
    return S


def resolver_B(F: Formula, tiempo_limite: Optional[float] = None):
    """resolver_B(x) = h(resolver_A(f(x))): devuelve una asignación que satisface F, o None.
    La salida pasa por el verificador de 3-SAT; si no pasara, es un error (nunca un «sí» sin verificar)."""
    S = resolver_A(f(F), tiempo_limite)
    if S is None:
        return None
    a = h(S, F.n)
    if not verificador_3sat(F, a):
        raise AssertionError("h(S) no satisface F: la reducción o el solver fallaron")
    return a
