#!/usr/bin/env python3
"""Un comando que reproduce todo: pruebas, baterías (1.4, 1.5, 2.5) y experimento (3.3).

    python run_all.py            # completo (~15-25 min por el experimento, límite 20 s por instancia)
    python run_all.py --rapido   # versión corta (~1 min) para comprobar que todo corre
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from nae3sat import baterias
from nae3sat.experimento import entorno, main as experimento

RAIZ = Path(__file__).parent
RES = RAIZ / "resultados"


def tabla_baterias():
    RES.mkdir(exist_ok=True)
    fa, fallos_a = baterias.bateria_A()
    fb, fallos_b = baterias.bateria_B()
    hs = baterias.bateria_h_varias_soluciones()
    resumen = {
        "A_instancias": len(fa), "A_si": sum(r["esperado"] for r in fa),
        "A_no": sum(not r["esperado"] for r in fa), "A_fallos": len(fallos_a),
        "A_relajacion_factible": sum(r["relajacion_factible"] for r in fa),
        "A_no_con_relajacion_factible": sum((not r["esperado"]) and r["relajacion_factible"] for r in fa),
        "B_instancias": len(fb), "B_si": sum(r["esperado"] for r in fb),
        "B_no": sum(not r["esperado"] for r in fb), "B_fallos": len(fallos_b),
        "h_soluciones_probadas": hs["total"], "h_exhaustivas": hs["soluciones_exhaustivas"],
        "h_fallos": len(hs["malas"]),
    }
    (RES / "baterias.json").write_text(json.dumps(
        {"resumen": resumen, "A": fa, "B": fb}, indent=1, ensure_ascii=False))
    print(json.dumps(resumen, indent=1))
    if fallos_a or fallos_b or hs["malas"]:
        sys.exit("FALLÓ alguna batería")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rapido", action="store_true")
    a = p.parse_args()
    print("Entorno:", entorno())
    print("\n== 1/3 pruebas (pytest) ==")
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "pytest", "-q"], cwd=RAIZ)
    if r.returncode:
        sys.exit("pytest falló")
    print("\n== 2/3 baterías ==")
    tabla_baterias()
    print("\n== 3/3 experimento ==")
    if a.rapido:
        experimento(["--tamanos", "20", "40", "60", "--instancias", "2", "--tiempo-limite", "5",
                     "--salida", str(RES / "experimento_rapido")])
    else:
        experimento(["--salida", str(RES / "experimento")])
        experimento(["--ratio", "3.0", "--tamanos", "200", "500", "1000", "--instancias", "5",
                     "--salida", str(RES / "experimento_ratio3")])


if __name__ == "__main__":
    main()
