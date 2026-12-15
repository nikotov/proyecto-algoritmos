#!/usr/bin/env python3
"""Lee resultados/experimento*.csv y genera la tabla LaTeX del informe + estadísticos pareados.

    python analisis.py [--limite 20] [--salida ../informe]
"""
import argparse
import csv
import statistics
from pathlib import Path

RAIZ = Path(__file__).parent


def leer(ruta):
    out = []
    for r in csv.DictReader(open(ruta)):
        out.append(dict(r, n=int(r["n"]), m=int(r["m"]), semilla=int(r["semilla"]), vars=int(r["vars"]),
                        restr=int(r["restr"]), nodos=int(r["nodos"]), tiempo_solver=float(r["tiempo_solver"]),
                        ratio=float(r["ratio"])))
    return out


def tabla(filas, lim):
    ns = sorted({r["n"] for r in filas})
    L = []
    L.append(r"\begin{tabular}{@{}rr rr rr rr rr@{}}\toprule")
    L.append(r" & & \multicolumn{2}{c}{var./restr.} & \multicolumn{2}{c}{resueltas} & \multicolumn{2}{c}{tiempo mediana (s)} & \multicolumn{2}{c}{nodos (mediana)}\\")
    L.append(r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}\cmidrule(lr){9-10}")
    L.append(r"$n$ & $m$ & dir. & desv. & dir. & desv. & dir. & desv. & dir. & desv.\\\midrule")
    for n in ns:
        cel = {}
        for c in ("directo", "desvio"):
            sub = [r for r in filas if r["n"] == n and r["camino"] == c]
            ok = [r for r in sub if r["estado"] in ("SI", "NO")]
            t = [r["tiempo_solver"] if r["estado"] in ("SI", "NO") else lim for r in sub]
            nod = statistics.median([r["nodos"] for r in ok]) if ok else None
            tm = statistics.median(t)
            cel[c] = dict(vr=f"{sub[0]['vars']}/{sub[0]['restr']}", res=f"{len(ok)}/{len(sub)}",
                          t=(f"$\\geq${lim:g}" if tm >= lim * 0.999 else f"{tm:.2f}"),
                          nod=("--" if nod is None else f"{nod:g}"))
        m = [r for r in filas if r["n"] == n][0]["m"]
        L.append(f"{n} & {m} & {cel['directo']['vr']} & {cel['desvio']['vr']} & {cel['directo']['res']} & {cel['desvio']['res']}"
                 f" & {cel['directo']['t']} & {cel['desvio']['t']} & {cel['directo']['nod']} & {cel['desvio']['nod']}\\\\")
    L.append(r"\bottomrule\end{tabular}")
    return "\n".join(L)


def pareados(filas, lim):
    por = {}
    for r in filas:
        por.setdefault((r["n"], r["semilla"]), {})[r["camino"]] = r
    both = [(d["directo"], d["desvio"]) for d in por.values()
            if d["directo"]["estado"] in ("SI", "NO") and d["desvio"]["estado"] in ("SI", "NO")]
    rat = [b["tiempo_solver"] / max(a["tiempo_solver"], 1e-3) for a, b in both]
    dir_gana = sum(a["tiempo_solver"] < b["tiempo_solver"] for a, b in both)
    solo_dir = sum(d["directo"]["estado"] in ("SI", "NO") and d["desvio"]["estado"] not in ("SI", "NO") for d in por.values())
    solo_des = sum(d["desvio"]["estado"] in ("SI", "NO") and d["directo"]["estado"] not in ("SI", "NO") for d in por.values())
    ninguno = sum(d["desvio"]["estado"] not in ("SI", "NO") and d["directo"]["estado"] not in ("SI", "NO") for d in por.values())
    return dict(total=len(por), ambas=len(both), mediana_razon=(statistics.median(rat) if rat else None),
                razon_min=min(rat) if rat else None, razon_max=max(rat) if rat else None,
                directo_gana=dir_gana, solo_directo=solo_dir, solo_desvio=solo_des, ninguno=ninguno)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--limite", type=float, default=20.0)
    p.add_argument("--entrada", default=str(RAIZ / "resultados" / "experimento.csv"))
    p.add_argument("--salida", default=str(RAIZ.parent / "informe"))
    a = p.parse_args()
    filas = leer(a.entrada)
    out = Path(a.salida)
    (out / "tabla_exp.tex").write_text(tabla(filas, a.limite))
    est = pareados(filas, a.limite)
    print("pareados:", est)
    for c in ("directo", "desvio"):
        sub = [r for r in filas if r["camino"] == c]
        ns = sorted({r["n"] for r in sub})
        completo = [n for n in ns if all(r["estado"] in ("SI", "NO") for r in sub if r["n"] == n)]
        alguna = [n for n in ns if any(r["estado"] in ("SI", "NO") for r in sub if r["n"] == n)]
        print(c, "| n con 100% resueltas:", completo, "| n con alguna resuelta:", alguna,
              "| SI:", sum(r["estado"] == "SI" for r in sub), "NO:", sum(r["estado"] == "NO" for r in sub),
              "LIMITE:", sum(r["estado"] == "LIMITE" for r in sub), "ERROR:", sum(r["estado"] == "ERROR" for r in sub),
              "| resueltas que NO pasaron el verificador:",
              sum(r["estado"] in ("SI", "NO") and r["respuesta_verificada"] != "True" for r in sub))
    ctrl = RAIZ / "resultados" / "experimento_ratio3.csv"
    if ctrl.exists():
        cf = leer(ctrl)
        (out / "tabla_ctrl.tex").write_text(tabla(cf, a.limite))
        print("control ratio 3:", pareados(cf, a.limite))


if __name__ == "__main__":
    main()
