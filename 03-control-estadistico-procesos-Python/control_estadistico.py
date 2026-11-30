"""
Control estadístico de procesos: gráficas X̄-R y capacidad del proceso (Cp, Cpk)
Autor: Mtro. Cruz Alberto Osorio Cortés
Herramientas: Python (numpy, pandas, matplotlib)

Qué hace:
    1. Lee mediciones de una característica de calidad en subgrupos
       (datos/mediciones.csv: columnas subgrupo, medicion). Si no existe,
       genera datos de prueba: diámetro de un eje, especificación 25.00 ± 0.05 mm.
    2. Calcula los límites de control de las gráficas X̄ y R.
    3. Detecta señales de proceso fuera de control:
       - Regla 1: un punto fuera de los límites de control.
       - Regla 2: 7 o más puntos seguidos del mismo lado de la línea central.
    4. Calcula los índices de capacidad Cp y Cpk y el porcentaje estimado fuera de especificación.
    5. Genera las gráficas y un reporte de texto con conclusiones.

Uso:
    python control_estadistico.py
    python control_estadistico.py --lie 24.95 --lse 25.05   # con otros límites de especificación
"""

import argparse
from math import erf, sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).parent
DATOS = BASE / "datos" / "mediciones.csv"
SALIDA = BASE / "resultados"

# Constantes para gráficas X̄-R según el tamaño de subgrupo n
CONSTANTES = {  # n: (A2, D3, D4, d2)
    2: (1.880, 0, 3.267, 1.128), 3: (1.023, 0, 2.574, 1.693),
    4: (0.729, 0, 2.282, 2.059), 5: (0.577, 0, 2.114, 2.326),
    6: (0.483, 0, 2.004, 2.534), 7: (0.419, 0.076, 1.924, 2.704),
    8: (0.373, 0.136, 1.864, 2.847), 9: (0.337, 0.184, 1.816, 2.970),
    10: (0.308, 0.223, 1.777, 3.078),
}

AZUL, ROJO, GRIS = "#1F618D", "#C0392B", "#7F8C8D"


def datos_de_prueba(ruta: Path) -> None:
    """25 subgrupos de 5 piezas; a partir del subgrupo 18 el proceso se desplaza (desgaste de herramienta)."""
    rng = np.random.default_rng(2026)
    filas = []
    for s in range(1, 26):
        media = 25.000 + (0.022 if s >= 18 else 0)
        for x in rng.normal(media, 0.011, 5):
            filas.append((s, round(x, 4)))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas, columns=["subgrupo", "medicion"]).to_csv(ruta, index=False)
    print(f"Se generaron datos de prueba en {ruta}")


def normal_cdf(z: float) -> float:
    return 0.5 * (1 + erf(z / sqrt(2)))


def senales(valores: np.ndarray, centro: float, lic: float, lsc: float) -> dict:
    fuera = set(np.where((valores > lsc) | (valores < lic))[0])
    racha = set()
    lado = np.sign(valores - centro)
    inicio = 0
    for i in range(1, len(lado) + 1):
        if i == len(lado) or lado[i] != lado[inicio]:
            if i - inicio >= 7 and lado[inicio] != 0:
                racha.update(range(inicio, i))
            inicio = i
    return {"fuera": sorted(fuera), "racha": sorted(racha - fuera)}


def main(lie: float, lse: float) -> None:
    if not DATOS.exists():
        datos_de_prueba(DATOS)
    df = pd.read_csv(DATOS)
    SALIDA.mkdir(exist_ok=True)

    g = df.groupby("subgrupo")["medicion"]
    n = int(g.size().mode()[0])
    A2, D3, D4, d2 = CONSTANTES[n]
    xbar, rango = g.mean().values, (g.max() - g.min()).values
    sub = g.mean().index.values

    x2 = xbar.mean()
    rbar = rango.mean()
    lsc_x, lic_x = x2 + A2 * rbar, x2 - A2 * rbar
    lsc_r, lic_r = D4 * rbar, D3 * rbar

    sx = senales(xbar, x2, lic_x, lsc_x)
    sr = senales(rango, rbar, lic_r, lsc_r)

    # Capacidad (sigma estimada a partir del rango promedio)
    sigma = rbar / d2
    cp = (lse - lie) / (6 * sigma)
    cpk = min(lse - x2, x2 - lie) / (3 * sigma)
    ppm = (normal_cdf((lie - x2) / sigma) + 1 - normal_cdf((lse - x2) / sigma)) * 1e6

    # ---------------- Gráfica X̄-R ----------------
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 2]})
    for ax, val, c, lic, lsc, s, titulo, unidad in [
        (ax1, xbar, x2, lic_x, lsc_x, sx, "Gráfica X̄ (promedio por subgrupo)", "Diámetro (mm)"),
        (ax2, rango, rbar, lic_r, lsc_r, sr, "Gráfica R (rango por subgrupo)", "Rango (mm)"),
    ]:
        ax.plot(sub, val, "-o", color=AZUL, ms=5, lw=1.2)
        for idx, color in [(s["fuera"], ROJO), (s["racha"], "#E67E22")]:
            ax.plot(sub[idx], val[idx], "o", color=color, ms=8, zorder=3)
        ax.axhline(c, color=GRIS, lw=1)
        ax.axhline(lsc, color=ROJO, lw=1, ls="--")
        ax.axhline(lic, color=ROJO, lw=1, ls="--")
        ax.text(sub[-1] + 0.4, lsc, f"LSC {lsc:.4f}", va="center", fontsize=8, color=ROJO, bbox=dict(fc="white", ec="none", pad=1))
        ax.text(sub[-1] + 0.4, lic, f"LIC {lic:.4f}", va="center", fontsize=8, color=ROJO, bbox=dict(fc="white", ec="none", pad=1))
        ax.text(sub[-1] + 0.4, c, f"LC {c:.4f}", va="center", fontsize=8, color=GRIS, bbox=dict(fc="white", ec="none", pad=1))
        ax.set_title(titulo, loc="left", fontweight="bold")
        ax.set_ylabel(unidad)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
    ax2.set_xlabel("Subgrupo")
    ax2.set_xlim(0.5, sub[-1] + 3)
    fig.text(0.01, 0.005, "Rojo: punto fuera de límites · Naranja: 7 o más puntos seguidos del mismo lado",
             fontsize=8, color=GRIS)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(SALIDA / "01_grafica_xbar_r.png", dpi=150)
    plt.close(fig)

    # ---------------- Histograma y capacidad ----------------
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.hist(df["medicion"], bins=20, color="#7FB3D5", edgecolor="white", density=True)
    xs = np.linspace(min(lie, df["medicion"].min()) - 0.01, max(lse, df["medicion"].max()) + 0.01, 300)
    ax.plot(xs, np.exp(-0.5 * ((xs - x2) / sigma) ** 2) / (sigma * sqrt(2 * np.pi)), color=AZUL, lw=2)
    for lim, nombre in [(lie, "LIE"), (lse, "LSE")]:
        ax.axvline(lim, color=ROJO, lw=2)
        ax.text(lim, ax.get_ylim()[1] * 0.95, f" {nombre} {lim}", color=ROJO, fontsize=9, va="top")
    ax.axvline(x2, color=GRIS, ls="--")
    ax.set_title(f"Capacidad del proceso: Cp = {cp:.2f} · Cpk = {cpk:.2f} · {ppm:,.0f} ppm fuera de especificación",
                 loc="left", fontweight="bold")
    ax.set_xlabel("Diámetro (mm)")
    ax.set_yticks([])
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(SALIDA / "02_capacidad_proceso.png", dpi=150)
    plt.close(fig)

    # ---------------- Reporte ----------------
    def interpreta(v):
        if v >= 1.33:
            return "capaz"
        if v >= 1.0:
            return "apenas capaz; requiere vigilancia"
        return "no capaz; produce piezas fuera de especificación"

    estable = not (sx["fuera"] or sx["racha"] or sr["fuera"] or sr["racha"])
    lineas = [
        "REPORTE DE CONTROL ESTADÍSTICO DEL PROCESO",
        "=" * 44,
        f"Subgrupos: {len(sub)} de {n} piezas ({len(df)} mediciones)",
        f"Especificación: {lie} – {lse} mm",
        "",
        "Gráfica X̄:  LC = {:.4f}  LSC = {:.4f}  LIC = {:.4f}".format(x2, lsc_x, lic_x),
        "Gráfica R:  LC = {:.4f}  LSC = {:.4f}  LIC = {:.4f}".format(rbar, lsc_r, lic_r),
        "",
        "Señales en X̄: fuera de límites en subgrupos {}; racha de 7+ en subgrupos {}".format(
            [int(sub[i]) for i in sx["fuera"]] or "ninguno", [int(sub[i]) for i in sx["racha"]] or "ninguno"),
        "Señales en R: fuera de límites en subgrupos {}".format([int(sub[i]) for i in sr["fuera"]] or "ninguno"),
        "",
        f"Sigma estimada (R̄/d2): {sigma:.4f} mm",
        f"Cp  = {cp:.2f} → potencialmente {interpreta(cp)}",
        f"Cpk = {cpk:.2f} → {interpreta(cpk)}",
        f"Fuera de especificación estimado: {ppm:,.0f} ppm",
        "",
        "CONCLUSIÓN",
        ("El proceso está bajo control estadístico." if estable else
         "El proceso NO está bajo control estadístico: hay causas especiales que deben investigarse "
         "(por ejemplo, desgaste de herramienta, cambio de material u operador) antes de evaluar su capacidad."),
    ]
    if cp >= 1.33 and cpk < cp - 0.2:
        lineas.append("La variación es aceptable (Cp alto), pero el proceso está descentrado (Cpk menor): "
                      "centrar la media en el valor nominal mejora la capacidad sin invertir en equipo nuevo.")
    texto = "\n".join(lineas)
    (SALIDA / "reporte_cep.txt").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Gráficas X̄-R y capacidad del proceso")
    p.add_argument("--lie", type=float, default=24.95, help="Límite inferior de especificación")
    p.add_argument("--lse", type=float, default=25.05, help="Límite superior de especificación")
    a = p.parse_args()
    main(a.lie, a.lse)
