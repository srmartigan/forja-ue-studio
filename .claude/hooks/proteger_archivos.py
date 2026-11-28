#!/usr/bin/env python3
"""PreToolUse (Edit/Write/MultiEdit/NotebookEdit): protege binarios y carpetas generadas.

- Binarios de Unreal (.uasset, .umap...) → bloqueado: se tocan solo vía MCP de Unreal.
- Carpetas generadas (Binaries/, Intermediate/, Saved/...) → bloqueado.
- Archivos sensibles (DefaultEngine.ini, .uproject, Build.cs) → se pide confirmación al humano.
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
            f"BLOQUEADO: '{rel}' es un archivo binario ({ext}). No se puede editar como texto.\n"
            "Usa el MCP de Unreal para modificar assets o pide al Director que lo haga en el editor."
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
