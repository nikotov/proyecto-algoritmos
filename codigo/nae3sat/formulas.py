"""Fórmulas 3-CNF, verificadores en aritmética entera, fuerza bruta y generadores.

Convención DIMACS: la variable i (1..n) es el literal +i; su negación es -i.
Una asignación es una lista de n enteros 0/1: a[i-1] es el valor de la variable i.
Nada de este módulo usa el solver de programación entera.
"""
from __future__ import annotations

import itertools
import random
from dataclasses import dataclass
from typing import Iterator, Sequence


@dataclass(frozen=True)
class Formula:
    """Fórmula en CNF con exactamente tres literales de variables distintas por cláusula.

    Es el mismo formato de entrada para 3-SAT y para NAE-3SAT: lo único que cambia
    es la condición que debe cumplir cada cláusula.
    """

    n: int
    clauses: tuple

    def __post_init__(self):
        if self.n < 0:
            raise ValueError("n debe ser >= 0")
        for cl in self.clauses:
            if len(cl) != 3:
                raise ValueError(f"cláusula {cl} no tiene exactamente 3 literales")
            if any(l == 0 or abs(l) > self.n for l in cl):
                raise ValueError(f"cláusula {cl} usa una variable fuera de 1..{self.n}")
            if len({abs(l) for l in cl}) != 3:
                raise ValueError(f"cláusula {cl} repite variables")

    @property
    def m(self) -> int:
        return len(self.clauses)

    def __str__(self) -> str:
        def lit(l):
            return f"x{l}" if l > 0 else f"¬x{-l}"
        return " ∧ ".join("(" + " ∨ ".join(lit(l) for l in cl) + ")" for cl in self.clauses)


def crear(n: int, clauses: Sequence[Sequence[int]]) -> Formula:
    return Formula(n, tuple(tuple(int(l) for l in cl) for cl in clauses))


# --------------------------------------------------------------------------- #
# Verificadores (independientes del solver, solo enteros)
# --------------------------------------------------------------------------- #
def valor_literal(l: int, a: Sequence[int]) -> int:
    v = a[abs(l) - 1]
    return v if l > 0 else 1 - v


def _asignacion_valida(F: Formula, a: Sequence[int]) -> bool:
    return len(a) == F.n and all(v in (0, 1) and int(v) == v for v in a)


def verificador_3sat(F: Formula, a: Sequence[int]) -> bool:
    """Certificado de 3-SAT: cada cláusula tiene al menos un literal verdadero. O(m)."""
    if not _asignacion_valida(F, a):
        return False
    return all(sum(valor_literal(l, a) for l in cl) >= 1 for cl in F.clauses)


def verificador_nae(F: Formula, a: Sequence[int]) -> bool:
    """Certificado de NAE-3SAT: cada cláusula tiene entre 1 y 2 literales verdaderos. O(m)."""
    if not _asignacion_valida(F, a):
        return False
    return all(1 <= sum(valor_literal(l, a) for l in cl) <= 2 for cl in F.clauses)


# --------------------------------------------------------------------------- #
# Fuerza bruta (solo oráculo, instancias pequeñas)
# --------------------------------------------------------------------------- #
def _todas(F: Formula) -> Iterator[tuple]:
    return itertools.product((0, 1), repeat=F.n)


def soluciones_3sat(F: Formula) -> Iterator[tuple]:
    return (a for a in _todas(F) if verificador_3sat(F, a))


def soluciones_nae(F: Formula) -> Iterator[tuple]:
    return (a for a in _todas(F) if verificador_nae(F, a))


def fuerza_bruta_3sat(F: Formula):
    return next(soluciones_3sat(F), None)


def fuerza_bruta_nae(F: Formula):
    return next(soluciones_nae(F), None)


# --------------------------------------------------------------------------- #
# Generadores con semilla
# --------------------------------------------------------------------------- #
def formula_aleatoria(n: int, m: int, rng: random.Random) -> Formula:
    """m cláusulas, cada una con 3 variables distintas y signos al azar (n >= 3)."""
    cls = []
    for _ in range(m):
        vs = rng.sample(range(1, n + 1), 3)
        cls.append(tuple(v if rng.random() < 0.5 else -v for v in vs))
    return Formula(n, tuple(cls))


def formula_aleatoria_semilla(n: int, m: int, semilla: int) -> Formula:
    return formula_aleatoria(n, m, random.Random(semilla))


def ocho_patrones() -> Formula:
    """Los 8 patrones de signos sobre x1,x2,x3: insatisfacible para 3-SAT."""
    cls = [tuple(s * v for s, v in zip(signos, (1, 2, 3)))
           for signos in itertools.product((1, -1), repeat=3)]
    return Formula(3, tuple(cls))


def cuatro_patrones_nae() -> Formula:
    """Cuatro cláusulas sobre 3 variables, insatisfacible para NAE-3SAT.

    NAE es simétrica bajo complemento: la cláusula con signos s prohíbe las asignaciones
    s y ¬s. Estas cuatro clases prohíben las 8 asignaciones posibles.
    """
    return Formula(3, ((1, 2, 3), (-1, 2, 3), (1, -2, 3), (1, 2, -3)))


def generar_con_cuotas(predicado, cuota_si, cuota_no, semilla, n_rango, ratio_rango):
    """Genera (formula, etiqueta) con semilla fija hasta completar las cuotas «sí» y «no».

    predicado(F) -> bool es la respuesta exacta (fuerza bruta). Devuelve lista ordenada.
    """
    rng = random.Random(semilla)
    si, no = [], []
    intentos = 0
    while len(si) < cuota_si or len(no) < cuota_no:
        intentos += 1
        if intentos > 200000:
            raise RuntimeError("no se completaron las cuotas")
        n = rng.randint(*n_rango)
        m = max(1, round(n * rng.uniform(*ratio_rango)))
        F = formula_aleatoria(n, m, rng)
        ans = predicado(F)
        destino, cuota = (si, cuota_si) if ans else (no, cuota_no)
        if len(destino) < cuota:
            destino.append(F)
    return [(F, True) for F in si] + [(F, False) for F in no]
