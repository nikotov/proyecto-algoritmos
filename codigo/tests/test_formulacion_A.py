import itertools
import numpy as np
import pytest

from nae3sat import baterias
from nae3sat.formulas import (Formula, crear, cuatro_patrones_nae, formula_aleatoria_semilla,
                              fuerza_bruta_nae, verificador_nae)
from nae3sat.problema_A import (SolverError, matriz_nae, relajacion_A, resolver_A,
                                resolver_A_detalle)


def test_matriz_equivale_al_verificador_en_todas_las_asignaciones():
    """El teorema de la formulación, verificado exhaustivamente: A x en [lo,hi] <=> verificador_nae."""
    for semilla in range(30):
        F = formula_aleatoria_semilla(5, 7, semilla)
        A, lo, hi = matriz_nae(F)
        for a in itertools.product((0, 1), repeat=F.n):
            v = A @ np.array(a)
            factible = bool(np.all(v >= lo - 1e-9) and np.all(v <= hi + 1e-9))
            assert factible == verificador_nae(F, a)


def test_bateria_A_coincide_con_fuerza_bruta():
    filas, fallos = baterias.bateria_A()
    assert len(filas) >= 40
    assert sum(r["esperado"] for r in filas) >= 20 and sum(not r["esperado"] for r in filas) >= 20
    assert fallos == []


def test_relajacion_siempre_factible_y_caso_no():
    U = cuatro_patrones_nae()
    assert fuerza_bruta_nae(U) is None
    assert resolver_A_detalle(U).status == 2          # el entero dice «infactible»
    factible, x = relajacion_A(U)
    assert factible                                    # pero la relajación lineal dice «sí»
    filas, _ = baterias.bateria_A()
    assert all(r["relajacion_factible"] for r in filas)  # x_i = 1/2 funciona siempre


def test_punto_medio_factible():
    for semilla in range(20):
        F = formula_aleatoria_semilla(6, 30, semilla)
        A, lo, hi = matriz_nae(F)
        v = A @ np.full(F.n, 0.5)
        assert np.all(v >= lo) and np.all(v <= hi)


def test_verificador_rechaza_basura():
    F = crear(3, [(1, 2, 3)])
    assert verificador_nae(F, (1, 0, 0))
    assert not verificador_nae(F, (1, 1, 1)) and not verificador_nae(F, (0, 0, 0))
    assert not verificador_nae(F, (1, 0))             # largo incorrecto
    assert not verificador_nae(F, (2, 0, 0))          # valor fuera de {0,1}


def test_estado_distinto_de_0_y_2_no_es_un_no(monkeypatch):
    import nae3sat.problema_A as pa

    class Falso:
        x = None
        status = 4
        message = "Solve error"
        mip_node_count = 0

    monkeypatch.setattr(pa, "milp", lambda **kw: Falso())
    with pytest.raises(SolverError):
        resolver_A(crear(3, [(1, 2, 3)]))
