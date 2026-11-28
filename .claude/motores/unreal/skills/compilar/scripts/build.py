#!/usr/bin/env python3
"""Compila un proyecto de Unreal Engine usando studio.config.json.

Uso:
  python build.py [--game] [--config Development|DebugGame|Shipping] [--regenerar] [--dry-run]
"""
import argparse
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path


def raiz_proyecto() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    p = Path(__file__).resolve()
    for padre in p.parents:
        if (padre / "studio.config.json").exists():
            return padre
    return Path.cwd()


def cargar_config(raiz: Path) -> dict:
    f = raiz / "studio.config.json"
    if not f.exists():
        sys.exit("No se encuentra studio.config.json en la raíz del proyecto.")
    return json.loads(f.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", action="store_true", help="Compila el target del juego en vez del Editor")
    ap.add_argument("--config", default=None)
    ap.add_argument("--regenerar", action="store_true", help="Regenera los archivos de proyecto")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    raiz = raiz_proyecto()
    cfg = cargar_config(raiz)
    motor = Path(cfg["motor"]["ruta"])
    uproject = raiz / cfg["proyecto"]["uproject"]
    nombre = uproject.stem
    plataforma = cfg["motor"].get("plataforma_build", "Win64")
    conf = a.config or cfg["motor"].get("configuracion_build", "Development")

    es_windows = platform.system() == "Windows"
    batch = motor / "Engine" / "Build" / "BatchFiles"
    if not es_windows:
        batch = batch / ("Mac" if platform.system() == "Darwin" else "Linux")

    if a.regenerar:
        script = batch / ("GenerateProjectFiles.bat" if es_windows else "GenerateProjectFiles.sh")
        cmd = [str(script), f"-project={uproject}", "-game"]
    else:
        script = batch / ("Build.bat" if es_windows else "Build.sh")
        target = nombre if a.game else f"{nombre}Editor"
        cmd = [str(script), target, plataforma, conf, f"-Project={uproject}", "-WaitMutex", "-NoHotReloadFromIDE"]

    print("Comando:", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    if a.dry_run:
        return 0
    if not script.exists():
        print(f"No existe {script}. Revisa motor.ruta en studio.config.json.", file=sys.stderr)
        return 2

    log_dir = raiz / "Saved" / "Logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "claude-build.log"

    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    salida = (proc.stdout or "") + "\n" + (proc.stderr or "")
    log_file.write_text(salida, encoding="utf-8")

    errores, avisos = [], []
    for linea in salida.splitlines():
        if re.search(r"\berror\b|: fatal error|LNK\d{4}", linea, re.I):
            errores.append(linea.strip())
        elif re.search(r"\bwarning\b", linea, re.I):
            avisos.append(linea.strip())

    if "Live Coding" in salida and proc.returncode != 0:
        print("⚠ Live Coding está activo en el editor. Usa Ctrl+Alt+F11 en el editor o ciérralo y repite.")

    print(f"\nResultado: {'OK' if proc.returncode == 0 else 'FALLO'} (código {proc.returncode})")
    print(f"Errores: {len(errores)} · Avisos: {len(avisos)} · Log: {log_file}")
    for e in errores[:40]:
        print("  E:", e)
    if len(errores) > 40:
        print(f"  ... y {len(errores) - 40} más (ver log)")
    for w in avisos[:15]:
        print("  W:", w)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
