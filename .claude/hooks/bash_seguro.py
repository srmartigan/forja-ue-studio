#!/usr/bin/env python3
"""PreToolUse (Bash): bloquea comandos destructivos (vale para Unreal, Unity, Godot y web)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _comun import bloquear, config, leer_entrada  # noqa: E402

# Carpetas con trabajo del proyecto en cualquiera de los motores soportados
CARPETAS = (r"(Content|Source|Config|Plugins"           # Unreal
            r"|Assets|Packages|ProjectSettings"          # Unity
            r"|addons|scenes|scripts"                    # Godot
            r"|src|public"                               # web
            r"|docs|\.claude)")

REGLAS = [
    (r"\b(rm|del|erase|Remove-Item)\b[^|;&\n]*\.meta\b", "borrado de archivos .meta de Unity (se pierden las referencias entre assets)"),
    (rf"\brm\s+(-[a-zA-Z]*[rR][a-zA-Z]*\s+)+.*\b{CARPETAS}\b", "borrado recursivo de una carpeta del proyecto"),
    (r"\brm\s+(-[a-zA-Z]*[rR][a-zA-Z]*\s+)+(/|~|\*|\.)(\s|$)", "borrado recursivo de raíz, home o directorio actual"),
    (rf"\bRemove-Item\b.*-Recurse.*\b{CARPETAS}\b", "borrado recursivo (PowerShell) de una carpeta del proyecto"),
    (r"\b(rmdir|rd)\s+/s\b", "borrado recursivo (cmd)"),
    (r"\bdel\s+(/[a-z]\s+)*/s\b", "borrado recursivo (cmd)"),
    (r"\bgit\s+push\b.*(--force\b|--force-with-lease\b|\s-f\b)", "git push forzado (reescribe el remoto)"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard (pierde cambios sin guardar)"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*[fdx]", "git clean (borra archivos no versionados, p. ej. assets nuevos)"),
    (r"\bgit\s+checkout\s+--\s+\.(\s|$)", "descartar todos los cambios"),
    (r"\bgit\s+restore\s+(--\S+\s+)*\.(\s|$)", "descartar todos los cambios"),
    (r"\bgit\s+lfs\s+prune\b", "git lfs prune (puede borrar versiones de assets)"),
    (r"\bgit\s+filter-(branch|repo)\b", "reescritura del historial"),
    (r"\bgit\s+branch\s+-D\b", "borrado forzado de rama"),
    (r"\bformat\s+[a-zA-Z]:", "formateo de disco"),
]


def main():
    try:
        if not config()["hooks"].get("bash_seguro", True):
            sys.exit(0)
        cmd = (leer_entrada().get("tool_input", {}) or {}).get("command", "")
    except Exception:
        sys.exit(0)
    for patron, motivo in REGLAS:
        if re.search(patron, cmd, re.IGNORECASE):
            bloquear(
                f"BLOQUEADO por seguridad: {motivo}.\nComando: {cmd[:200]}\n"
                "Si de verdad hace falta, explícale al Director qué y por qué, y que lo ejecute él."
            )
    sys.exit(0)


if __name__ == "__main__":
    main()
