from nae3sat import baterias
from nae3sat.formulas import verificador_3sat
from nae3sat.problema_B_directo import resolver_B_directo_detalle


def test_directo_coincide_con_fuerza_bruta():
    for F, esperado in baterias.instancias_B():
        r = resolver_B_directo_detalle(F)
        assert r.estado in ("SI", "NO")
        assert (r.estado == "SI") == esperado
        if r.estado == "SI":
            assert verificador_3sat(F, r.solucion)
