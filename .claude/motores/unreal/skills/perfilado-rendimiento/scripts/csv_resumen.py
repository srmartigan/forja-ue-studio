#!/usr/bin/env python3
"""Resume una captura del CSV Profiler de Unreal (csvprofile start/stop).

Uso: python csv_resumen.py archivo.csv [--objetivo-fps 60] [--top 15]
"""
import argparse
import csv
import math
import sys
from pathlib import Path

CLAVES = {
    "FrameTime": ["FrameTime"],
    "GameThread": ["GameThreadTime", "GameThread"],
    "RenderThread": ["RenderThreadTime", "RenderThread"],
    "RHIThread": ["RHIThreadTime", "RHIThread"],
    "GPU": ["GPUTime", "GPU/Total", "GPU"],
}


def percentil(vals, p):
    if not vals:
        return float("nan")
    s = sorted(vals)
    k = (len(s) - 1) * p / 100.0
    f, c = math.floor(k), math.ceil(k)
    return s[int(k)] if f == c else s[f] + (s[c] - s[f]) * (k - f)


def leer(path: Path):
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        filas = list(csv.reader(fh))
    if not filas:
        sys.exit("CSV vacío")
    cab = [c.strip() for c in filas[0]]
    columnas = {c: [] for c in cab}
    for fila in filas[1:]:
        # Las capturas de UE terminan con filas de metadatos ([HasHeaderRowAtEnd], [Platform]...)
        if not fila or fila[0].startswith("["):
            break
        if [c.strip() for c in fila] == cab:  # cabecera repetida al final
            break
        for nombre, valor in zip(cab, fila):
            try:
                columnas[nombre].append(float(valor))
            except ValueError:
                pass
    return {k: v for k, v in columnas.items() if v}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--objetivo-fps", type=float, default=60)
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()

    cols = leer(Path(a.csv))
    presupuesto = 1000.0 / a.objetivo_fps
    n = max((len(v) for v in cols.values()), default=0)
    print(f"Archivo: {a.csv}")
    print(f"Frames: {n} · Objetivo: {a.objetivo_fps:.0f} FPS = {presupuesto:.2f} ms\n")
    print(f"{'Métrica':<14}{'media':>9}{'p95':>9}{'p99':>9}{'máx':>9}{'>presup.':>10}")

    for etiqueta, candidatos in CLAVES.items():
        col = next((cols[c] for c in candidatos if c in cols), None)
        if not col:
            continue
        fuera = sum(1 for x in col if x > presupuesto) / len(col) * 100
        media = sum(col) / len(col)
        print(f"{etiqueta:<14}{media:>9.2f}{percentil(col,95):>9.2f}{percentil(col,99):>9.2f}{max(col):>9.2f}{fuera:>9.1f}%")

    ft = next((cols[c] for c in CLAVES["FrameTime"] if c in cols), None)
    if ft:
        media = sum(ft) / len(ft)
        print(f"\nFPS medio ≈ {1000/media:.1f} · 1% low ≈ {1000/percentil(ft,99):.1f}")
        hitches = sum(1 for x in ft if x > presupuesto * 2)
        print(f"Tirones (frames > {presupuesto*2:.1f} ms): {hitches}")

    excluir = {c for lista in CLAVES.values() for c in lista}
    resto = [(k, sum(v) / len(v)) for k, v in cols.items() if k not in excluir and "/" in k]
    resto.sort(key=lambda kv: kv[1], reverse=True)
    if resto:
        print(f"\nTop {a.top} estadísticas por media (ms o unidad propia):")
        for k, m in resto[: a.top]:
            print(f"  {m:>9.3f}  {k}")


if __name__ == "__main__":
    main()
