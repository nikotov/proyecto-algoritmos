"""Parte 3: ¿vale la pena el desvío?  Camino directo (3-SAT como ILP) vs camino con desvío
(f -> ILP de NAE-3SAT -> h), sobre las MISMAS instancias, con semilla y límite de tiempo fijo."""
from __future__ import annotations

import argparse
import csv
import platform
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import scipy

from .formulas import formula_aleatoria_semilla, verificador_3sat
from .problema_A import resolver_A_detalle
from .problema_B_directo import resolver_B_directo_detalle
from .reduccion import f, h

CAMPOS = ["ratio", "n", "m", "semilla", "camino", "vars", "restr", "estado", "status",
          "tiempo_solver", "tiempo_total", "nodos", "respuesta_verificada"]


def correr(tamanos, ratio, instancias, tiempo_limite, base_semilla, log=print):
    filas = []
    for n in tamanos:
        m = round(ratio * n)
        for k in range(instancias):
            semilla = base_semilla + 1000 * n + k
            F = formula_aleatoria_semilla(n, m, semilla)
            # Camino directo
            t0 = time.perf_counter()
            d = resolver_B_directo_detalle(F, tiempo_limite)
            t_dir = time.perf_counter() - t0
            ok_d = (d.estado == "SI" and verificador_3sat(F, d.solucion)) or d.estado == "NO"
            # Camino con desvío: f, solver sobre NAE-3SAT, h, y verificador de B
            t0 = time.perf_counter()
            G = f(F)
            r = resolver_A_detalle(G, tiempo_limite)
            a = h(r.solucion, n) if r.estado == "SI" else None
            t_des = time.perf_counter() - t0
            ok_r = (r.estado == "SI" and verificador_3sat(F, a)) or r.estado == "NO"
            # Control cruzado: si ambos terminaron, deben coincidir
            if d.estado in ("SI", "NO") and r.estado in ("SI", "NO") and d.estado != r.estado:
                raise AssertionError(f"los dos caminos discrepan (n={n}, semilla={semilla})")
            for camino, res, tt, ok in (("directo", d, t_dir, ok_d), ("desvio", r, t_des, ok_r)):
                filas.append(dict(ratio=ratio, n=n, m=m, semilla=semilla, camino=camino,
                                  vars=res.n_vars, restr=res.n_restr, estado=res.estado,
                                  status=res.status, tiempo_solver=round(res.tiempo, 4),
                                  tiempo_total=round(tt, 4), nodos=res.nodos,
                                  respuesta_verificada=ok))
            log(f"n={n:4d} ratio={ratio} sem={semilla}: directo {d.estado:6s} {d.tiempo:6.2f}s"
                f" nodos={d.nodos:5d} | desvío {r.estado:6s} {r.tiempo:6.2f}s nodos={r.nodos:5d}")
    return filas


def guardar_csv(filas, ruta):
    with open(ruta, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)


def resumen(filas, tiempo_limite):
    """Una fila por (ratio, n, camino): fracción resuelta, mediana de tiempo (timeouts = límite), nodos."""
    claves = sorted({(r["ratio"], r["n"]) for r in filas})
    out = []
    for ratio, n in claves:
        for camino in ("directo", "desvio"):
            sub = [r for r in filas if r["ratio"] == ratio and r["n"] == n and r["camino"] == camino]
            resueltas = [r for r in sub if r["estado"] in ("SI", "NO")]
            tiempos = [r["tiempo_solver"] if r["estado"] in ("SI", "NO") else tiempo_limite for r in sub]
            out.append(dict(ratio=ratio, n=n, camino=camino, instancias=len(sub),
                            fraccion_resuelta=len(resueltas) / len(sub),
                            vars=sub[0]["vars"], restr=sub[0]["restr"],
                            t_mediana=statistics.median(tiempos), t_min=min(tiempos), t_max=max(tiempos),
                            nodos_mediana=(statistics.median([r["nodos"] for r in resueltas])
                                           if resueltas else float("nan")),
                            n_si=sum(r["estado"] == "SI" for r in sub),
                            n_no=sum(r["estado"] == "NO" for r in sub)))
    return out


def grafica(filas, tiempo_limite, ruta_base):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    res = [r for r in resumen(filas, tiempo_limite)]
    ratios = sorted({r["ratio"] for r in res})
    principal = max(ratios, key=lambda q: sum(1 for r in res if r["ratio"] == q))
    sub = [r for r in res if r["ratio"] == principal]
    estilos = {"directo": ("#1f77b4", "o", "Directo: 3-SAT como ILP"),
               "desvio": ("#d95f02", "s", "Desvío: f → NAE-3SAT ILP → h")}
    plt.rcParams.update({"font.size": 11, "axes.labelsize": 11, "legend.fontsize": 10})
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.6))
    for camino, (col, mk, lab) in estilos.items():
        s = sorted((r for r in sub if r["camino"] == camino), key=lambda r: r["n"])
        ns = [r["n"] for r in s]
        ax[0].plot(ns, [r["t_mediana"] for r in s], marker=mk, color=col, label=lab)
        ax[0].fill_between(ns, [r["t_min"] for r in s], [r["t_max"] for r in s], color=col, alpha=0.15)
        ax[1].plot(ns, [r["fraccion_resuelta"] for r in s], marker=mk, color=col, label=lab)
    ax[0].axhline(tiempo_limite, color="gray", ls="--", lw=1)
    ax[0].set_yscale("log"); ax[0].set_ylabel("tiempo del solver (s)")
    ax[1].set_ylabel("fracción resuelta"); ax[1].set_ylim(-0.05, 1.05)
    for a in ax:
        a.set_xlabel(f"n (variables de 3-SAT), m = {principal}·n"); a.grid(alpha=0.3)
    ax[0].legend(loc="lower right")
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(f"{ruta_base}.{ext}", dpi=170)
    plt.close(fig)


def leer_csv(ruta):
    filas = []
    for r in csv.DictReader(open(ruta)):
        filas.append(dict(r, ratio=float(r["ratio"]), n=int(r["n"]), m=int(r["m"]), semilla=int(r["semilla"]),
                          vars=int(r["vars"]), restr=int(r["restr"]), status=int(r["status"]),
                          tiempo_solver=float(r["tiempo_solver"]), tiempo_total=float(r["tiempo_total"]),
                          nodos=int(r["nodos"])))
    return filas


def entorno():
    return (f"python {sys.version.split()[0]}, scipy {scipy.__version__}, numpy {np.__version__}, "
            f"{platform.system()} {platform.machine()}, {platform.processor() or 'cpu?'}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tamanos", type=int, nargs="+", default=[20, 40, 60, 80, 100, 125, 150, 175, 200, 250])
    p.add_argument("--ratio", type=float, default=4.26)
    p.add_argument("--instancias", type=int, default=5)
    p.add_argument("--tiempo-limite", type=float, default=20.0)
    p.add_argument("--semilla", type=int, default=2026)
    p.add_argument("--salida", default="resultados/experimento")
    p.add_argument("--solo-grafica", action="store_true",
                   help="no corre nada: redibuja la gráfica desde <salida>.csv")
    a = p.parse_args(argv)
    if a.solo_grafica:
        grafica(leer_csv(a.salida + ".csv"), a.tiempo_limite, a.salida)
        print("Gráfica regenerada:", a.salida)
        return
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    print("Entorno:", entorno())
    filas = correr(a.tamanos, a.ratio, a.instancias, a.tiempo_limite, a.semilla)
    guardar_csv(filas, a.salida + ".csv")
    print("\nResumen:")
    for r in resumen(filas, a.tiempo_limite):
        print(f"ratio={r['ratio']} n={r['n']:4d} {r['camino']:8s} vars={r['vars']:5d} restr={r['restr']:5d} "
              f"resueltas={r['fraccion_resuelta']:.1f} t_med={r['t_mediana']:7.2f}s nodos_med={r['nodos_mediana']}")
    grafica(filas, a.tiempo_limite, a.salida)
    print(f"\nEscrito: {a.salida}.csv, {a.salida}.png/.pdf")


if __name__ == "__main__":
    main()
