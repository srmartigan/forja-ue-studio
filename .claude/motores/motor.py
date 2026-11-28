#!/usr/bin/env python3
"""Perfiles de motor de Forja: detectar el motor de un proyecto y activar su perfil.

Cada motor vive en .claude/motores/<id>/:
  motor.json   protección de archivos, config por defecto, gitignore/gitattributes, MCP, skills
  skills/      skills técnicas del motor (motor, compilar, estandares-codigo, uso-mcp-editor…)
  lint.py      revisión de código tras cada edición (opcional)
  indice.py    análisis de código y assets para el índice (opcional)

Activar un perfil copia sus skills a .claude/skills/ y ajusta studio.config.json, .gitignore,
.gitattributes y .mcp.json, sin borrar nada del usuario.

Uso:
  python .claude/motores/motor.py detectar            # ¿qué motor usa este proyecto?
  python .claude/motores/motor.py lista               # perfiles disponibles
  python .claude/motores/motor.py estado              # motor activo
  python .claude/motores/motor.py activar unity       # activa un perfil (o "auto" para detectarlo)
  python .claude/motores/motor.py activar auto --dry-run
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent          # .claude/motores
RAIZ_PLANTILLA = AQUI.parents[1]

NOMBRES = {"unreal": "Unreal Engine", "unity": "Unity", "godot": "Godot", "web": "Web (HTML5/JavaScript)"}

# Protección común a cualquier motor (se suma a la de cada perfil)
COMUN_BINARIOS = [".png", ".jpg", ".jpeg", ".gif", ".webp", ".tga", ".exr", ".hdr", ".psd", ".tif", ".tiff",
                  ".fbx", ".obj", ".blend", ".glb", ".wav", ".mp3", ".ogg", ".flac", ".bank", ".mp4", ".mov",
                  ".ttf", ".otf", ".dll", ".exe", ".pdb", ".so", ".dylib", ".zip", ".7z"]
COMUN_PROTEGIDAS = [".git/", ".claude/tablero-runtime/", ".claude/indice/"]


# ---------------------------------------------------------------- perfiles

def perfiles() -> list[str]:
    return sorted(p.parent.name for p in AQUI.glob("*/motor.json"))


def cargar_perfil(id_: str) -> dict | None:
    f = AQUI / id_ / "motor.json"
    if not f.exists():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


def _config(raiz: Path) -> dict:
    try:
        return json.loads((raiz / "studio.config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def motor_activo(raiz: Path) -> str:
    return (_config(raiz).get("motor") or {}).get("id", "") or ""


def cargar_modulo(raiz: Path, nombre: str, id_: str | None = None):
    """Importa .claude/motores/<motor activo>/<nombre>.py, o None si no existe."""
    id_ = id_ or motor_activo(raiz)
    if not id_:
        return None
    ruta = raiz / ".claude" / "motores" / id_ / f"{nombre}.py"
    if not ruta.exists():
        return None
    spec = importlib.util.spec_from_file_location(f"motor_{id_}_{nombre}", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- detección

def _leer(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace")
    except Exception:
        return ""


def _detectar_unreal(raiz: Path):
    ups = sorted(raiz.glob("*.uproject"))
    if not ups:
        return None
    up = ups[0]
    datos = {"proyecto": {"nombre": up.stem, "uproject": up.name}, "motor": {}}
    try:
        j = json.loads(_leer(up))
        ver = str(j.get("EngineAssociation", ""))
        if re.match(r"^\d+\.\d+", ver):
            datos["proyecto"]["version_motor"] = ver
            if os.name == "nt":
                datos["motor"]["ruta"] = f"C:/Program Files/Epic Games/UE_{ver}"
        mods = [m.get("Name") for m in j.get("Modules", []) if m.get("Name")]
        if mods:
            datos["proyecto"]["modulo_principal"] = mods[0]
    except Exception:
        pass
    return {"id": "unreal", "pista": up.name, "datos": datos}


def _detectar_unity(raiz: Path):
    pv = raiz / "ProjectSettings" / "ProjectVersion.txt"
    if not pv.exists() or not (raiz / "Assets").is_dir():
        return None
    datos = {"proyecto": {"nombre": raiz.name}, "motor": {}}
    m = re.search(r"m_EditorVersion:\s*(\S+)", _leer(pv))
    if m:
        ver = m.group(1)
        datos["proyecto"]["version_motor"] = ver
        if os.name == "nt":
            datos["motor"]["ruta"] = f"C:/Program Files/Unity/Hub/Editor/{ver}/Editor/Unity.exe"
        elif sys.platform == "darwin":
            datos["motor"]["ruta"] = f"/Applications/Unity/Hub/Editor/{ver}/Unity.app/Contents/MacOS/Unity"
        else:
            datos["motor"]["ruta"] = str(Path.home() / f"Unity/Hub/Editor/{ver}/Editor/Unity")
    m = re.search(r"^\s*productName:\s*(.+)$", _leer(raiz / "ProjectSettings" / "ProjectSettings.asset"), re.M)
    if m:
        datos["proyecto"]["nombre"] = m.group(1).strip()
    manifest = _leer(raiz / "Packages" / "manifest.json")
    if "com.unity.render-pipelines.high-definition" in manifest:
        datos["motor"]["render_pipeline"] = "HDRP"
    elif "com.unity.render-pipelines.universal" in manifest:
        datos["motor"]["render_pipeline"] = "URP"
    else:
        datos["motor"]["render_pipeline"] = "Built-in"
    datos["motor"]["paquetes"] = sorted(p for p in ("com.unity.localization", "com.unity.inputsystem",
                                                    "com.unity.addressables", "com.unity.test-framework")
                                        if p in manifest)
    return {"id": "unity", "pista": "ProjectSettings/ProjectVersion.txt", "datos": datos}


def _detectar_godot(raiz: Path):
    pg = raiz / "project.godot"
    if not pg.exists():
        return None
    texto = _leer(pg)
    datos = {"proyecto": {"nombre": raiz.name}, "motor": {}}
    m = re.search(r'^config/name\s*=\s*"(.*)"', texto, re.M)
    if m:
        datos["proyecto"]["nombre"] = m.group(1)
    m = re.search(r'config/features\s*=\s*PackedStringArray\(([^)]*)\)', texto)
    if m:
        ver = next((v.strip(' "') for v in m.group(1).split(",") if re.match(r'^\s*"\d', v)), "")
        if ver:
            datos["proyecto"]["version_motor"] = ver
    datos["motor"]["lenguaje"] = "C#" if list(raiz.glob("*.csproj")) else "GDScript"
    return {"id": "godot", "pista": "project.godot", "datos": datos}


LIBRERIAS_WEB = {"phaser": "Phaser", "three": "Three.js", "@babylonjs/core": "Babylon.js", "babylonjs": "Babylon.js",
                 "pixi.js": "PixiJS", "excalibur": "Excalibur", "kaplay": "KAPLAY", "kaboom": "Kaboom",
                 "playcanvas": "PlayCanvas", "@react-three/fiber": "React Three Fiber"}


def _detectar_web(raiz: Path):
    pj = raiz / "package.json"
    if not pj.exists():
        return None
    try:
        j = json.loads(_leer(pj))
    except Exception:
        return None
    deps = {**j.get("dependencies", {}), **j.get("devDependencies", {})}
    libs = [n for k, n in LIBRERIAS_WEB.items() if k in deps]
    if not libs:
        return None
    datos = {"proyecto": {"nombre": j.get("name") or raiz.name}, "motor": {"libreria": libs[0]}}
    datos["motor"]["lenguaje"] = "TypeScript" if "typescript" in deps or (raiz / "tsconfig.json").exists() else "JavaScript"
    for gestor, archivo in (("pnpm", "pnpm-lock.yaml"), ("yarn", "yarn.lock"), ("npm", "package-lock.json")):
        if (raiz / archivo).exists():
            datos["motor"]["gestor_paquetes"] = gestor
            break
    return {"id": "web", "pista": f"package.json ({', '.join(libs)})", "datos": datos}


def detectar(raiz: Path) -> dict | None:
    """Devuelve {"id", "nombre", "pista", "datos", "disponible"} o None si no se reconoce."""
    for f in (_detectar_unreal, _detectar_unity, _detectar_godot, _detectar_web):
        r = f(raiz)
        if r:
            r["nombre"] = NOMBRES[r["id"]]
            r["disponible"] = r["id"] in perfiles()
            return r
    return None


# ---------------------------------------------------------------- activación

def _fusionar_vacios(base: dict, extra: dict):
    """Añade a base lo que falte o esté vacío (no pisa valores del usuario)."""
    for k, v in extra.items():
        if isinstance(v, dict):
            fusionar = base.setdefault(k, {})
            if isinstance(fusionar, dict):
                _fusionar_vacios(fusionar, v)
        elif base.get(k) in (None, "", []):
            base[k] = v


# Datos detectados que siempre se actualizan (hechos del proyecto). El resto de lo detectado
# (ruta del motor, nombre…) solo rellena huecos: puede haberlo cambiado el usuario.
FACTUALES = {("proyecto", "version_motor"), ("proyecto", "uproject"), ("proyecto", "modulo_principal"),
             ("motor", "render_pipeline"), ("motor", "paquetes"), ("motor", "lenguaje"),
             ("motor", "libreria"), ("motor", "gestor_paquetes")}
NOMBRES_PROVISIONALES = {"", "MiJuego"}


def _aplicar_deteccion(cfg: dict, datos: dict, raiz: Path):
    for seccion, valores in datos.items():
        destino = cfg.setdefault(seccion, {})
        for k, v in valores.items():
            if v in (None, "", []):
                continue
            actual = destino.get(k)
            provisional = k == "nombre" and actual in NOMBRES_PROVISIONALES | {raiz.name}
            if (seccion, k) in FACTUALES or actual in (None, "", []) or provisional:
                destino[k] = v


def _union(*listas):
    vistos, salida = set(), []
    for lista in listas:
        for x in lista:
            if x.lower() not in vistos:
                vistos.add(x.lower())
                salida.append(x)
    return salida


def _anexar_lineas(archivo: Path, lineas: list[str], cabecera: str, dry: bool) -> int:
    actuales = set()
    if archivo.exists():
        actuales = {l.strip() for l in archivo.read_text(encoding="utf-8", errors="replace").splitlines()}
    faltan = [l for l in lineas if l.strip() and not l.startswith("#") and l.strip() not in actuales]
    if faltan and not dry:
        previo = archivo.read_text(encoding="utf-8", errors="replace") if archivo.exists() else ""
        sep = "" if not previo or previo.endswith("\n") else "\n"
        archivo.write_text(previo + sep + f"\n# --- {cabecera} ---\n" + "\n".join(faltan) + "\n", encoding="utf-8")
    return len(faltan)


def activar(raiz: Path, id_: str, datos: dict | None = None, dry: bool = False) -> list[str]:
    perfil = cargar_perfil(id_)
    if not perfil:
        raise ValueError(f"No hay perfil para «{id_}». Disponibles: {', '.join(perfiles()) or 'ninguno'}.")
    hechos: list[str] = []

    # 1. Skills del motor → .claude/skills (y retirar las de otros motores)
    destino_skills = raiz / ".claude" / "skills"
    propias = set(perfil.get("skills", []))
    ajenas = set()
    for otro in perfiles():
        if otro != id_:
            ajenas |= set((cargar_perfil(otro) or {}).get("skills", []))
    for nombre in sorted(ajenas - propias):
        d = destino_skills / nombre
        if d.is_dir():
            hechos.append(f"RETIRA     .claude/skills/{nombre} (skill de otro motor)")
            if not dry:
                shutil.rmtree(d)
    origen_skills = AQUI / id_ / "skills"   # perfiles junto a este script (plantilla o proyecto)
    for d in sorted(origen_skills.iterdir()) if origen_skills.is_dir() else []:
        if d.is_dir():
            hechos.append(f"COPIA      .claude/skills/{d.name}")
            if not dry:
                shutil.copytree(d, destino_skills / d.name, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("__pycache__"))

    # 2. studio.config.json
    cfg_path = raiz / "studio.config.json"
    cfg = _config(raiz)
    cfg.setdefault("motor", {})
    cfg["motor"]["id"] = id_
    cfg["motor"]["nombre"] = perfil.get("nombre", NOMBRES.get(id_, id_))
    _fusionar_vacios(cfg, perfil.get("config", {}))
    if datos:
        _aplicar_deteccion(cfg, datos, raiz)
    conocidos_bin, conocidos_rutas, conocidos_aviso = set(COMUN_BINARIOS), set(COMUN_PROTEGIDAS), set()
    for otro in perfiles():
        pr = (cargar_perfil(otro) or {}).get("proteccion", {})
        conocidos_bin |= set(pr.get("extensiones_binarias", []))
        conocidos_rutas |= set(pr.get("rutas_protegidas", []))
        conocidos_aviso |= set(pr.get("rutas_con_aviso", []))
    pr = perfil.get("proteccion", {})
    cfg["extensiones_binarias"] = _union(COMUN_BINARIOS, pr.get("extensiones_binarias", []),
                                         [x for x in cfg.get("extensiones_binarias", []) if x not in conocidos_bin])
    cfg["rutas_protegidas"] = _union(COMUN_PROTEGIDAS, pr.get("rutas_protegidas", []),
                                     [x for x in cfg.get("rutas_protegidas", []) if x not in conocidos_rutas])
    cfg["rutas_con_aviso"] = _union(pr.get("rutas_con_aviso", []),
                                    [x for x in cfg.get("rutas_con_aviso", []) if x not in conocidos_aviso])
    hechos.append(f"CONFIGURA  studio.config.json (motor: {cfg['motor']['nombre']})")
    if not dry:
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. .gitignore / .gitattributes
    for nombre, clave in ((".gitignore", "gitignore"), (".gitattributes", "gitattributes")):
        n = _anexar_lineas(raiz / nombre, perfil.get(clave, []), f"Forja · {perfil.get('nombre', id_)}", dry)
        if n:
            hechos.append(f"FUSIONA    {nombre} ({n} líneas)")

    # 4. .mcp.json: añade los servidores del motor que falten y retira los de otros motores
    #    solo si siguen exactamente como los puso Forja (los que el usuario cambió se respetan).
    mcp_path = raiz / ".mcp.json"
    try:
        mcp = json.loads(mcp_path.read_text(encoding="utf-8")) if mcp_path.exists() else {}
    except Exception:
        mcp = None
    if mcp is not None:
        servidores = mcp.setdefault("mcpServers", {})
        cambios = []
        for otro in perfiles():
            if otro == id_:
                continue
            for k, v in ((cargar_perfil(otro) or {}).get("mcp") or {}).items():
                if servidores.get(k) == v and k not in (perfil.get("mcp") or {}):
                    del servidores[k]
                    cambios.append(f"-{k}")
        for k, v in (perfil.get("mcp") or {}).items():
            if k not in servidores:
                servidores[k] = v
                cambios.append(f"+{k}")
        if cambios:
            hechos.append(f"FUSIONA    .mcp.json ({', '.join(cambios)})")
            if not dry:
                mcp_path.write_text(json.dumps(mcp, indent=2) + "\n", encoding="utf-8")
    return hechos


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="Perfiles de motor de Forja")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detectar")
    sub.add_parser("lista")
    sub.add_parser("estado")
    a_act = sub.add_parser("activar")
    a_act.add_argument("motor", help="unreal, unity, godot, web o auto")
    a_act.add_argument("--dry-run", action="store_true")
    ap.add_argument("--raiz", default=None, help="Carpeta del proyecto (por defecto, la de esta plantilla)")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raiz = Path(a.raiz).resolve() if a.raiz else RAIZ_PLANTILLA

    if a.cmd == "lista":
        for p in perfiles():
            print(f"{p:8} {cargar_perfil(p).get('nombre', p)}")
        faltan = [k for k in NOMBRES if k not in perfiles()]
        if faltan:
            print("Aún sin perfil: " + ", ".join(NOMBRES[k] for k in faltan))
    elif a.cmd == "estado":
        id_ = motor_activo(raiz)
        print(f"Motor activo: {NOMBRES.get(id_, id_)}" if id_ else "Ningún motor activo (usa: activar <motor>)")
    elif a.cmd == "detectar":
        r = detectar(raiz)
        if not r:
            print("No se reconoce ningún motor en " + str(raiz))
            return 1
        print(json.dumps({k: r[k] for k in ("id", "nombre", "pista", "disponible", "datos")}, indent=2, ensure_ascii=False))
    elif a.cmd == "activar":
        id_, datos = a.motor, None
        if id_ == "auto":
            r = detectar(raiz)
            if not r:
                print("No se reconoce el motor. Indica uno: " + ", ".join(perfiles()))
                return 1
            id_, datos = r["id"], r["datos"]
        elif detectar(raiz) and detectar(raiz)["id"] == id_:
            datos = detectar(raiz)["datos"]
        try:
            hechos = activar(raiz, id_, datos, a.dry_run)
        except ValueError as e:
            print(e)
            return 1
        print(("[SIMULACIÓN] " if a.dry_run else "") + f"Perfil «{id_}» activado en {raiz}")
        for h in hechos:
            print("  " + h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
