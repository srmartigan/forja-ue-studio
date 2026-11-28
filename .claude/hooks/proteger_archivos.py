#!/usr/bin/env python3
"""PreToolUse (Edit/Write/MultiEdit/NotebookEdit): protege binarios y carpetas generadas.

Las listas salen de studio.config.json (las completa el perfil del motor activo, .claude/motores/<motor>/):
- extensiones_binarias → bloqueado: assets del motor (.uasset, .unity, .tscn…) se tocan vía editor/MCP.
- rutas_protegidas     → bloqueado: carpetas generadas (Binaries/, Library/, .godot/, node_modules/…).
- rutas_con_aviso      → se pide confirmación al humano (configuración global del proyecto).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _comun import bloquear, config, coincide, json_salida, leer_entrada, ruta_relativa  # noqa: E402


def main():
    try:
        datos = leer_entrada()
        cfg = config()
        if not cfg["hooks"].get("bloquear_binarios", True):
            sys.exit(0)
        ti = datos.get("tool_input", {}) or {}
        ruta = ti.get("file_path") or ti.get("notebook_path") or ""
        if not ruta:
            sys.exit(0)
        rel = ruta_relativa(ruta)
        ext = Path(rel).suffix.lower()
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)

    if ext in [e.lower() for e in cfg.get("extensiones_binarias", [])]:
        bloquear(
            f"BLOQUEADO: '{rel}' es un asset o archivo binario ({ext}). No se edita como texto.\n"
            "Modifícalo desde el editor del motor (vía MCP si está disponible; ver skill `motor`) "
            "o pide al Director que lo haga."
        )

    for patron in cfg.get("rutas_protegidas", []):
        if coincide(rel, patron):
            bloquear(
                f"BLOQUEADO: '{rel}' está en una ruta protegida ({patron}). "
                "Son archivos generados por el motor o internos; no se editan."
            )

    for patron in cfg.get("rutas_con_aviso", []):
        if coincide(rel, patron):
            json_salida({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": (
                        f"'{rel}' es un archivo de configuración del proyecto ({patron}). "
                        "Afecta a todo el juego: confirma que quieres este cambio."
                    ),
                }
            })
    sys.exit(0)


if __name__ == "__main__":
    main()
