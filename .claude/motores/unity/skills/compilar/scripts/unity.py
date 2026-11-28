#!/usr/bin/env python3
"""Compila y prueba un proyecto de Unity desde la línea de comandos y resume los errores.

Uso:
  python .claude/skills/compilar/scripts/unity.py                  # comprobar que compila (batchmode)
  python .claude/skills/compilar/scripts/unity.py --log-editor     # leer errores del Editor.log (editor abierto)
  python .claude/skills/compilar/scripts/unity.py --tests editmode # ejecutar tests (editmode | playmode)
  python .claude/skills/compilar/scripts/unity.py --metodo Build.Windows   # build con un método estático propio
  python .claude/skills/compilar/scripts/unity.py --dry-run        # solo muestra el comando

Con el editor abierto, Unity no deja abrir el mismo proyecto en batchmode: en ese caso se lee el
Editor.log (los errores de compilación del editor abierto) en lugar de lanzar otra instancia.
Lee la ruta del editor de studio.config.json → motor.ruta (o la deduce de la versión y Unity Hub).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

RX_ERROR = re.compile(r"^(?P<archivo>.+?\.cs)\((?P<linea>\d+),(?P<col>\d+)\):\s*(?P<tipo>error|warning)\s+(?P<codigo>CS\d+):\s*(?P<msg>.*)$")


def raiz() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    for p in Path(__file__).resolve().parents:
        if (p / "studio.config.json").exists():
            return p
    return Path.cwd()


def config(r: Path) -> dict:
    try:
        return json.loads((r / "studio.config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def editor(cfg: dict) -> Path | None:
    candidatos = []
    if os.environ.get("UNITY_EDITOR"):
        candidatos.append(os.environ["UNITY_EDITOR"])
    if cfg.get("motor", {}).get("ruta"):
        candidatos.append(cfg["motor"]["ruta"])
    ver = cfg.get("proyecto", {}).get("version_motor", "")
    if ver:
        candidatos += [f"C:/Program Files/Unity/Hub/Editor/{ver}/Editor/Unity.exe",
                       f"/Applications/Unity/Hub/Editor/{ver}/Unity.app/Contents/MacOS/Unity",
                       str(Path.home() / f"Unity/Hub/Editor/{ver}/Editor/Unity")]
    for c in candidatos:
        if c and Path(c).exists():
            return Path(c)
    return None


def editor_log() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", "")) / "Unity" / "Editor" / "Editor.log"
    if sys.platform == "darwin":
        return Path.home() / "Library/Logs/Unity/Editor.log"
    return Path.home() / ".config/unity3d/Editor.log"


def resumir_log(texto: str, desde_ultima_compilacion: bool = False) -> int:
    lineas = texto.splitlines()
    if desde_ultima_compilacion:
        marcas = [i for i, l in enumerate(lineas) if "Starting script compilation" in l or "CompileScripts" in l
                  or "Requested script compilation" in l]
        if marcas:
            lineas = lineas[marcas[-1]:]
    errores, avisos = {}, {}
    for l in lineas:
        m = RX_ERROR.match(l.strip())
        if m:
            clave = (m["archivo"], m["linea"], m["codigo"])
            (errores if m["tipo"] == "error" else avisos)[clave] = f"{m['archivo']}:{m['linea']} {m['codigo']} {m['msg']}"
    otros = [l.strip() for l in lineas if re.search(r"Scripts have compiler errors|Aborting batchmode due to failure|"
                                                    r"It looks like another Unity instance is running", l)]
    print(f"Errores: {len(errores)} · Avisos: {len(avisos)}")
    for e in list(errores.values())[:40]:
        print("  ERROR  " + e)
    for a in list(avisos.values())[:15]:
        print("  aviso  " + a)
    for o in sorted(set(otros)):
        print("  " + o)
    return 1 if errores or any("another Unity instance" in o or "Aborting" in o for o in otros) else 0


def resumir_tests(xml: Path) -> int:
    if not xml.exists():
        print("No se generó el archivo de resultados de tests (mira el log).")
        return 1
    raiz_xml = ET.parse(xml).getroot()
    total, pasan, fallan = (raiz_xml.get(k, "?") for k in ("total", "passed", "failed"))
    print(f"Tests: {total} · pasan: {pasan} · fallan: {fallan}")
    for caso in raiz_xml.iter("test-case"):
        if caso.get("result") == "Failed":
            msg = (caso.findtext("failure/message") or "").strip().splitlines()
            print(f"  FALLA  {caso.get('fullname')}: {msg[0] if msg else ''}")
    return 0 if str(fallan) == "0" else 1


def main():
    ap = argparse.ArgumentParser(description="Compilar y probar un proyecto de Unity")
    ap.add_argument("--tests", choices=["editmode", "playmode"])
    ap.add_argument("--metodo", help="Método estático a ejecutar (p. ej. Build.Windows) para hacer una build")
    ap.add_argument("--log-editor", action="store_true", help="Solo leer los errores del Editor.log")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    r = raiz()
    abierto = (r / "Temp" / "UnityLockfile").exists()
    if a.log_editor or (abierto and not a.tests and not a.metodo):
        log = editor_log()
        if abierto and not a.log_editor:
            print("El editor tiene el proyecto abierto: leo los errores de compilación de su Editor.log.")
        if not log.exists():
            print(f"No encuentro el Editor.log en {log}.")
            return 1
        return resumir_log(log.read_text(encoding="utf-8", errors="replace"), desde_ultima_compilacion=True)
    if abierto:
        print("El editor tiene el proyecto abierto y Unity no permite otra instancia en batchmode.\n"
              "Cierra el editor para ejecutar tests o builds desde aquí, o lánzalos desde el editor (Test Runner).")
        return 1

    cfg = config(r)
    exe = editor(cfg)
    if not exe and not a.dry_run:
        print("No encuentro el editor de Unity. Pon su ruta en studio.config.json → motor.ruta "
              "(o en la variable UNITY_EDITOR).")
        return 1
    tmp = Path(tempfile.gettempdir())
    log = tmp / "forja-unity.log"
    cmd = [str(exe or "<Unity>"), "-batchmode", "-nographics", "-projectPath", str(r), "-logFile", str(log)]
    xml = tmp / "forja-unity-tests.xml"
    if a.tests:
        cmd += ["-runTests", "-testPlatform", "EditMode" if a.tests == "editmode" else "PlayMode", "-testResults", str(xml)]
        if xml.exists():
            xml.unlink()
    else:
        if a.metodo:
            cmd += ["-executeMethod", a.metodo]
        cmd += ["-quit"]
    print("Comando: " + " ".join(f'"{c}"' if " " in c else c for c in cmd))
    if a.dry_run:
        return 0
    print("Ejecutando Unity en batchmode (puede tardar varios minutos la primera vez)…")
    proceso = subprocess.run(cmd)
    codigo_log = resumir_log(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else 1
    if a.tests:
        return resumir_tests(xml)
    print(f"Log completo: {log}")
    return proceso.returncode or codigo_log


if __name__ == "__main__":
    sys.exit(main())
