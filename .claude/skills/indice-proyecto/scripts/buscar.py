#!/usr/bin/env python3
"""Busca en el índice del proyecto (.claude/indice/) sin recorrer el disco.

Uso:
  python buscar.py <término>                      # busca en todo
  python buscar.py <término> --en clases|funciones|propiedades|assets|textos|blueprints
  python buscar.py --hijos ACharacter             # clases que heredan de X (en Unreal, también Blueprints)
  python buscar.py --usa /Game/Audio/S_Door       # Unreal: Blueprints que dependen de un asset (requiere blueprints.json)
  python buscar.py --tipo Map                     # assets de un tipo (Map, Blueprint, Scene, Prefab, Material...)
Opciones: --max N (por defecto 25), --exacto
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def raiz():
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    for p in AQUI.parents:
        if (p / ".claude" / "indice").is_dir():
            return p
    return Path.cwd()


def cargar(nombre, defecto):
    f = raiz() / ".claude" / "indice" / nombre
    if not f.exists():
        return defecto
    if nombre.endswith(".tsv"):
        with f.open(encoding="utf-8") as fh:
            return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
    return json.loads(f.read_text(encoding="utf-8"))


def coincide(texto, q, exacto):
    texto = (texto or "")
    return texto.lower() == q if exacto else q in texto.lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("termino", nargs="?")
    ap.add_argument("--en", choices=["clases", "funciones", "propiedades", "assets", "textos", "blueprints", "delegados"])
    ap.add_argument("--hijos")
    ap.add_argument("--usa")
    ap.add_argument("--tipo")
    ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--exacto", action="store_true")
    a = ap.parse_args()

    if not (raiz() / ".claude" / "indice" / "meta.json").exists():
        print("No hay índice. Ejecuta: python .claude/skills/indice-proyecto/scripts/indexar.py")
        return 1

    vacio = {"tipos": [], "funciones": [], "propiedades": [], "delegados": [], "loctext": []}
    cpp = cargar("codigo.json", None) or cargar("cpp.json", vacio)  # cpp.json: índices de versiones anteriores
    assets = cargar("assets.json", {"assets": []})["assets"]
    bps = cargar("blueprints.json", {"blueprints": []}).get("blueprints", [])
    try:
        motor_id = (json.loads((raiz() / "studio.config.json").read_text(encoding="utf-8")).get("motor") or {}).get("id", "")
    except Exception:
        motor_id = ""

    if a.hijos:
        q = a.hijos.lower()
        print(f"## Heredan de {a.hijos}")
        directos = [t for t in cpp["tipos"] if (t.get("padre") or "").lower() == q]
        for t in directos:
            print(f"  clase  {t['nombre']}  — {t['archivo']}:{t['linea']}")
        nombres = {q} | {t["nombre"].lower() for t in directos}
        for b in bps:
            padre = (b.get("padre") or "").lower()
            if any(padre.endswith(n) or padre.endswith(n.lstrip("ua")) for n in nombres):
                print(f"  BP   {b['nombre']}  ({b.get('padre')})  — {b['ruta']}")
        if not bps and motor_id == "unreal":
            print("  (sin blueprints.json: ejecuta exportar_desde_editor.py en el editor para ver Blueprints)")
        return 0

    if a.usa:
        q = a.usa.lower()
        for b in bps:
            if any(q in d.lower() for d in b.get("dependencias", [])):
                print(f"  {b['ruta']}")
        return 0

    if a.tipo:
        lista = [x for x in assets if x["tipo"].lower() == a.tipo.lower()]
        for x in lista[: a.max * 4]:
            print(f"  {x['ruta']}  ({x['kb']} KB)")
        print(f"Total: {len(lista)}")
        return 0

    if not a.termino:
        ap.print_help()
        return 1
    q = a.termino.lower()
    secciones = {
        "clases": [(f"{t['tipo']:<9}{t['nombre']} : {t['padre'] or '-'}", f"{t['archivo']}:{t['linea']}")
                   for t in cpp["tipos"] if coincide(t["nombre"], q, a.exacto)],
        "funciones": [(f"{f['clase']}::{f['nombre']}  [{f['specs'][:50]}]", f"{f['archivo']}:{f['linea']}")
                      for f in cpp["funciones"] if coincide(f["nombre"], q, a.exacto)],
        "propiedades": [(f"{p['clase']}.{p['nombre']} ({p['tipo']})  [{p['specs'][:50]}]", f"{p['archivo']}:{p['linea']}")
                        for p in cpp["propiedades"] if coincide(p["nombre"], q, a.exacto)],
        "delegados": [(d["nombre"], f"{d['archivo']}:{d['linea']}") for d in cpp["delegados"] if coincide(d["nombre"], q, a.exacto)],
        "assets": [(f"{x['tipo']:<16}{x['ruta']}", f"{x['kb']} KB") for x in assets if coincide(x["nombre"], q, a.exacto) or (not a.exacto and q in x["ruta"].lower())],
        "blueprints": [(f"{b['nombre']} : {b.get('padre', '?')}", b["ruta"]) for b in bps
                       if coincide(b["nombre"], q, a.exacto) or coincide(b.get("padre"), q, a.exacto)],
    }
    textos = []
    if a.en in (None, "textos"):
        for fila in cargar("textos.tsv", []):
            valores = [v for k, v in fila.items() if k not in ("fuente",)]
            if any(coincide(v, q, a.exacto) for v in valores if v):
                textos.append((f"{fila['clave']}: {fila.get('origen', '')[:80]}", fila.get("fuente", "")))
        for l in cpp["loctext"]:
            if coincide(l["texto"], q, a.exacto) or coincide(l["clave"], q, a.exacto):
                textos.append((f"LOCTEXT {l['ns']},{l['clave']}: {l['texto'][:70]}", f"{l['archivo']}:{l['linea']}"))
    secciones["textos"] = textos

    hay = False
    for nombre, filas in secciones.items():
        if a.en and nombre != a.en:
            continue
        if not filas:
            continue
        hay = True
        print(f"\n## {nombre} ({len(filas)})")
        for desc, donde in filas[: a.max]:
            print(f"  {desc}   — {donde}")
        if len(filas) > a.max:
            print(f"  … {len(filas) - a.max} más (usa --max)")
    if not hay:
        print(f"Sin resultados para '{a.termino}'. Si es nuevo, el índice puede estar desactualizado: indexar.py --si-cambio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
