#!/usr/bin/env python3
"""Instala o actualiza Forja en un proyecto de videojuego (nuevo o ya empezado).

Detecta el motor (Unreal, Unity, Godot o web) y activa su perfil; o lo eliges con --motor.
Nunca borra nada del usuario. Si un archivo ya existe y es suyo, se respeta o se fusiona; lo que no
se puede fusionar se deja al lado con sufijo '.plantilla'.

Uso:
  python scripts/instalar.py <ruta_proyecto>                    # instalación inicial (detecta el motor)
  python scripts/instalar.py <ruta_proyecto> --motor unity      # elegir el motor (proyecto nuevo)
  python scripts/instalar.py <ruta_proyecto> --actualizar       # refresca agentes, skills, hooks y perfiles
  python scripts/instalar.py <ruta_proyecto> --python py        # comando de Python para los hooks (Windows)
  python scripts/instalar.py <ruta_proyecto> --dry-run          # solo muestra lo que haría
"""
import argparse
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

PLANTILLA = Path(__file__).resolve().parents[1]
IGNORAR = {"__pycache__", ".git", ".DS_Store"}

# Carpetas que son "de la plantilla" y se actualizan con --actualizar
GESTIONADAS = [".claude/agents", ".claude/skills", ".claude/hooks", ".claude/motores", "herramientas"]

# Agentes de versiones anteriores de la plantilla: se retiran al usar --actualizar.
OBSOLETOS = [
    ".claude/agents/productor.md", ".claude/agents/programador-gameplay.md",
    ".claude/agents/migrador-blueprints.md", ".claude/agents/optimizador-rendimiento.md",
    ".claude/agents/qa-bugs.md", ".claude/agents/revisor-codigo.md",
    ".claude/agents/narrativa-lore.md", ".claude/agents/iluminacion.md",
]
# Skills de versiones anteriores (antes solo había Unreal): se retiran al usar --actualizar.
SKILLS_OBSOLETAS = ["ue-compilar", "estandares-cpp-ue", "uso-mcp-unreal"]


def modulo_motores():
    """.claude/motores/motor.py de la plantilla (detección y activación de perfiles de motor)."""
    ruta = PLANTILLA / ".claude" / "motores" / "motor.py"
    spec = importlib.util.spec_from_file_location("forja_motor", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

acciones = []


def log(tipo, ruta, detalle=""):
    acciones.append((tipo, ruta, detalle))


def archivos(base: Path):
    for p in sorted(base.rglob("*")):
        if p.is_file() and not any(parte in IGNORAR for parte in p.parts):
            yield p


def copiar(src: Path, dst: Path, sobrescribir: bool, dry: bool, destino: Path):
    rel = dst.relative_to(destino).as_posix()
    if dst.exists():
        if not sobrescribir:
            return
        if dst.read_bytes() == src.read_bytes():
            return
        log("ACTUALIZA", rel)
    else:
        log("CREA", rel)
    if not dry:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def fusionar_dict(base: dict, extra: dict) -> dict:
    """Añade a base las claves de extra que falten (recursivo). No pisa valores existentes."""
    for k, v in extra.items():
        if k not in base:
            base[k] = v
        elif isinstance(base[k], dict) and isinstance(v, dict):
            fusionar_dict(base[k], v)
    return base


def fusionar_settings(dst: Path, src: Path, python_cmd: str, dry: bool, destino: Path):
    nuevo = json.loads(src.read_text(encoding="utf-8"))
    # Ajustar el comando de Python de los hooks
    for eventos in nuevo.get("hooks", {}).values():
        for grupo in eventos:
            for h in grupo.get("hooks", []):
                h["command"] = re.sub(r"^python\b", python_cmd, h["command"])
    if not dst.exists():
        log("CREA", ".claude/settings.json")
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(nuevo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return
    actual = json.loads(dst.read_text(encoding="utf-8"))
    cambios = 0
    perms = actual.setdefault("permissions", {})
    for clave, lista in nuevo.get("permissions", {}).items():
        existentes = perms.setdefault(clave, [])
        for regla in lista:
            if regla not in existentes:
                existentes.append(regla)
                cambios += 1
    hooks = actual.setdefault("hooks", {})
    for evento, grupos in nuevo.get("hooks", {}).items():
        actuales = hooks.setdefault(evento, [])
        comandos = {h.get("command", "") for g in actuales for h in g.get("hooks", [])}
        for g in grupos:
            scripts = [m.group(0) for h in g["hooks"] for m in [re.search(r"[\w\-]+\.py", h["command"])] if m]
            ya_esta = any(s in c for s in scripts for c in comandos)
            if not ya_esta:
                actuales.append(g)
                cambios += 1
    if "$schema" not in actual and "$schema" in nuevo:
        actual = {"$schema": nuevo["$schema"], **actual}
    if cambios:
        log("FUSIONA", ".claude/settings.json", f"{cambios} reglas/hooks añadidos")
        if not dry:
            dst.write_text(json.dumps(actual, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def anexar_lineas(dst: Path, src: Path, dry: bool, destino: Path):
    nuevas = src.read_text(encoding="utf-8").splitlines()
    if not dst.exists():
        log("CREA", dst.name)
        if not dry:
            shutil.copy2(src, dst)
        return
    actuales = set(l.strip() for l in dst.read_text(encoding="utf-8", errors="replace").splitlines())
    faltan = [l for l in nuevas if l.strip() and not l.startswith("#") and l.strip() not in actuales]
    if faltan:
        log("FUSIONA", dst.name, f"{len(faltan)} líneas añadidas")
        if not dry:
            with dst.open("a", encoding="utf-8") as fh:
                fh.write("\n# --- Añadido por la plantilla del estudio ---\n" + "\n".join(faltan) + "\n")


def detectar(destino: Path) -> dict:
    """Config inicial: la de la plantilla con el nombre del proyecto y los idiomas que se vean.
    Lo propio del motor (versión, rutas, protección) lo añade después la activación del perfil."""
    cfg = json.loads((PLANTILLA / "studio.config.json").read_text(encoding="utf-8"))
    cfg["proyecto"]["nombre"] = destino.name
    loc = destino / "Content" / "Localization" / "Game"
    if loc.is_dir():
        idiomas = sorted(p.name for p in loc.iterdir() if p.is_dir())
        if idiomas:
            origen = "en" if "en" in idiomas else idiomas[0]
            cfg["idiomas"]["origen"] = origen
            cfg["idiomas"]["objetivo"] = [i for i in idiomas if i != origen]
    return cfg


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("destino")
    ap.add_argument("--actualizar", action="store_true", help="Sobrescribe agentes, skills y hooks con la versión de la plantilla")
    ap.add_argument("--python", default="python", help="Comando de Python para los hooks (python, py, python3)")
    ap.add_argument("--motor", default="auto",
                    help="Motor del proyecto: auto (detectar), unreal, unity, godot, web o ninguno")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    destino = Path(a.destino).expanduser().resolve()
    if not destino.is_dir():
        sys.exit(f"No existe la carpeta {destino}")
    if destino == PLANTILLA:
        sys.exit("El destino es la propia plantilla.")
    dry = a.dry_run
    motores = modulo_motores()
    deteccion = motores.detectar(destino)

    # 1. Agentes, skills, hooks
    for carpeta in GESTIONADAS:
        for src in archivos(PLANTILLA / carpeta):
            dst = destino / src.relative_to(PLANTILLA)
            copiar(src, dst, sobrescribir=a.actualizar, dry=dry, destino=destino)
    if a.actualizar:
        for rel in OBSOLETOS:
            viejo = destino / rel
            if viejo.is_file():
                log("ELIMINA", rel, "agente obsoleto")
                if not dry:
                    viejo.unlink()
        for nombre in SKILLS_OBSOLETAS:
            vieja = destino / ".claude" / "skills" / nombre
            if vieja.is_dir():
                log("ELIMINA", f".claude/skills/{nombre}", "skill de una versión anterior")
                if not dry:
                    shutil.rmtree(vieja)

    # 2. settings.json y .mcp.json (fusión)
    fusionar_settings(destino / ".claude" / "settings.json", PLANTILLA / ".claude" / "settings.json", a.python, dry, destino)

    # 3. studio.config.json
    cfg_dst = destino / "studio.config.json"
    if cfg_dst.exists():
        actual = json.loads(cfg_dst.read_text(encoding="utf-8"))
        base = json.loads((PLANTILLA / "studio.config.json").read_text(encoding="utf-8"))
        antes = json.dumps(actual, sort_keys=True)
        fusionar_dict(actual, base)
        if json.dumps(actual, sort_keys=True) != antes:
            log("FUSIONA", "studio.config.json", "claves nuevas añadidas")
            if not dry:
                cfg_dst.write_text(json.dumps(actual, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        log("CREA", "studio.config.json")
        if not dry:
            cfg_dst.write_text(json.dumps(detectar(destino), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. CLAUDE.md
    if not a.actualizar:
        claude_dst = destino / "CLAUDE.md"
        if claude_dst.exists():
            alt = destino / "CLAUDE.plantilla.md"
            log("CREA", "CLAUDE.plantilla.md", "ya tenías CLAUDE.md: fusiona a mano o con Claude")
            if not dry:
                shutil.copy2(PLANTILLA / "CLAUDE.md", alt)
        else:
            copiar(PLANTILLA / "CLAUDE.md", claude_dst, False, dry, destino)

        # 5. docs/ y .github/ (solo lo que falte)
        for carpeta in ["docs", ".github"]:
            for src in archivos(PLANTILLA / carpeta):
                rel = src.relative_to(PLANTILLA).as_posix()
                # Las features y tickets de la plantilla son de ejemplo: cada proyecto empieza su tablero vacío.
                if rel.startswith(("docs/tablero/features/", "docs/tablero/tickets/", "docs/tablero/adjuntos/")):
                    continue
                copiar(src, destino / src.relative_to(PLANTILLA), False, dry, destino)

        # 6. .gitignore / .gitattributes
        anexar_lineas(destino / ".gitignore", PLANTILLA / ".gitignore", dry, destino)
        anexar_lineas(destino / ".gitattributes", PLANTILLA / ".gitattributes", dry, destino)

    # 7. Motor: detectar o usar el elegido, y activar su perfil
    id_motor, datos_motor = None, None
    actual_id = ""
    if cfg_dst.exists():
        try:
            actual_id = (json.loads(cfg_dst.read_text(encoding="utf-8")).get("motor") or {}).get("id", "")
        except Exception:
            pass
    if a.motor == "auto":
        if deteccion and deteccion["disponible"]:
            id_motor, datos_motor = deteccion["id"], deteccion["datos"]
        elif deteccion:
            log("AVISO", "motor", f"se ha detectado {deteccion['nombre']}, pero aún no tiene perfil: "
                                  "solo se instalan las partes comunes")
        elif actual_id:
            id_motor = actual_id
    elif a.motor != "ninguno":
        id_motor = a.motor
        if deteccion and deteccion["id"] == id_motor:
            datos_motor = deteccion["datos"]
    if id_motor:
        if id_motor not in motores.perfiles():
            sys.exit(f"No hay perfil para «{id_motor}». Disponibles: {', '.join(motores.perfiles())}")
        if dry and not cfg_dst.exists():
            log("ACTIVA", f"motor {id_motor}", "simulación: se copiarían sus skills y su configuración")
        else:
            for h in motores.activar(destino, id_motor, datos_motor, dry):
                tipo, _, resto = h.partition(" ")
                log(tipo, resto.strip())

    # Resumen
    print(f"\n{'[SIMULACIÓN] ' if dry else ''}Plantilla → {destino}\n")
    if not acciones:
        print("Nada que hacer: todo está al día.")
    for tipo, ruta, det in acciones:
        print(f"  {tipo:<10} {ruta}" + (f"  ({det})" if det else ""))
    if not dry and not a.actualizar:
        nombre = motores.NOMBRES.get(id_motor, "") if id_motor else ""
        print("\nSiguientes pasos:\n"
              + (f"  1. Motor: {nombre}. Abre su editor (con su servidor MCP si lo usas).\n" if id_motor else
                 "  1. Sin motor configurado: /adaptar-plantilla te dejará elegirlo.\n")
              + "  2. En la carpeta del proyecto ejecuta:  claude\n"
                "  3. Escribe:  /adaptar-plantilla")


if __name__ == "__main__":
    main()
