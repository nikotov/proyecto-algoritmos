#!/usr/bin/env python3
"""Genera index.html a partir de plantilla.html y resultados/experimento.csv (datos reales)."""
import csv, json, statistics, sys
from pathlib import Path

RAIZ = Path(__file__).parent
CSV = RAIZ.parent / "codigo" / "resultados" / "experimento.csv"
LIM = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0

def resumen(filas):
    out = []
    claves = sorted({(float(r["ratio"]), int(r["n"])) for r in filas})
    for ratio, n in claves:
        for camino in ("directo", "desvio"):
            sub = [r for r in filas if float(r["ratio"]) == ratio and int(r["n"]) == n and r["camino"] == camino]
            res = [r for r in sub if r["estado"] in ("SI", "NO")]
            t = [float(r["tiempo_solver"]) if r["estado"] in ("SI", "NO") else LIM for r in sub]
            out.append(dict(n=n, camino=camino, t_mediana=statistics.median(t),
                            fraccion_resuelta=len(res) / len(sub)))
    return out

filas = list(csv.DictReader(open(CSV)))
datos = resumen(filas)
html = (RAIZ / "plantilla.html").read_text()
html = html.replace("/*DATA*/[]", json.dumps(datos)).replace("__LIMITE__", str(int(LIM)))
conc = Path(RAIZ / "conclusion.txt")
c = dict(l.split("=", 1) for l in conc.read_text().splitlines() if "=" in l) if conc.exists() else {}
html = html.replace("__CONCLUSION__", c.get("titulo", "Conclusión")).replace("__OBS__", c.get("obs", "más lento."))
(RAIZ / "index.html").write_text(html)
print("index.html escrito con", len(datos), "puntos")
