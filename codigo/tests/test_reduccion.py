import itertools

from nae3sat import baterias
from nae3sat.formulas import (crear, formula_aleatoria_semilla, fuerza_bruta_3sat, ocho_patrones,
                              soluciones_3sat, soluciones_nae, verificador_3sat, verificador_nae)
from nae3sat.reduccion import f, h, resolver_B, solucion_comoda


def test_tamano_de_f():
    F = formula_aleatoria_semilla(10, 42, 1)
    G = f(F)
    assert G.n == F.n + F.m + 1 and G.m == 2 * F.m


def test_f_es_correcta_en_las_dos_direcciones_exhaustivo():
    """x «sí» <=> f(x) «sí», por fuerza bruta sobre ambas fórmulas (instancias diminutas)."""
    for semilla in range(40):
        F = formula_aleatoria_semilla(3, 1 + semilla % 5, semilla)   # f(F) <= 3+5+1 = 9 variables
        G = f(F)
        sat = fuerza_bruta_3sat(F) is not None
        nae = next(soluciones_nae(G), None) is not None
        assert sat == nae


def test_testigo_de_la_prueba():
    for semilla in range(30):
        F = formula_aleatoria_semilla(6, 10, semilla)
        for a in soluciones_3sat(F):
            assert verificador_nae(f(F), solucion_comoda(F, a))


def test_h_sobre_TODAS_las_soluciones_de_f():
    for semilla in range(60):
        F = formula_aleatoria_semilla(3, 1 + semilla % 5, 100 + semilla)
        G = f(F)
        for S in soluciones_nae(G):
            assert verificador_3sat(F, h(S, F.n))


def test_h_ignora_complemento():
    F = formula_aleatoria_semilla(4, 6, 5)
    G = f(F)
    for S in itertools.islice(soluciones_nae(G), 200):
        assert h(S, F.n) == h([1 - v for v in S], F.n)


def test_instancia_no_estructurada():
    assert resolver_B(ocho_patrones()) is None


def test_bateria_viaje_completo():
    filas, fallos = baterias.bateria_B()
    assert len(filas) >= 40
    assert sum(r["esperado"] for r in filas) >= 20 and sum(not r["esperado"] for r in filas) >= 20
    assert fallos == []


def test_h_sobre_varias_soluciones_de_una_misma_f():
    r = baterias.bateria_h_varias_soluciones()
    assert r["malas"] == []
    assert r["total"] > 500 and r["soluciones_exhaustivas"] > 100
