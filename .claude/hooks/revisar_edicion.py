#!/usr/bin/env python3
"""PostToolUse (Edit/Write/MultiEdit): revisión rápida del archivo recién editado.

- Código del motor activo → reglas de .claude/motores/<motor>/lint.py (errores → exit 2; avisos → contexto).
- .po                     → sintaxis, marcadores {0} y etiquetas <> iguales entre original y traducción.
Además relanza el índice en segundo plano si el archivo es de los que el motor indexa.
"""
import sys
from pathlib import Path

HOOKS = Path(__file__).parent
sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(HOOKS.parent / "skills" / "revision-traduccion" / "scripts"))
from _comun import (config as cargar_config, json_salida, lanzar_indexado, leer_entrada,  # noqa: E402
                    modulo_motor, perfil_motor, raiz)


def validar_po(path: Path, texto: str, origen: str = "en"):
    try:
        import po_tool
    except Exception:
        return [], []
    try:
        ents = po_tool.parsear_po(texto)
    except po_tool.ErrorPO as ex:
        return [f"Sintaxis .po inválida: {ex}"], []
    errores, avisos = [], []
    for e, tipo, det in po_tool.problemas(ents, es_origen=path.parent.name.lower() == origen.lower()):
        msg = f"L{e.linea} [{e.clave}] {tipo}: {det}"
        (errores if tipo in ("MARCADORES", "ETIQUETAS") else avisos).append(msg)
    vacias = sum(1 for a in avisos if " VACÍA:" in a)
    avisos = [a for a in avisos if " VACÍA:" not in a]
    if vacias:
        avisos.insert(0, f"{vacias} entradas sin traducir.")
    return errores, avisos


def main():
    try:
        datos = leer_entrada()
        cfg_total = cargar_config()
        cfg = cfg_total["hooks"]
        ruta = (datos.get("tool_input", {}) or {}).get("file_path", "")
        if not ruta:
            sys.exit(0)
        path = Path(ruta)
        if not path.is_absolute():
            path = raiz() / path
        ext = path.suffix.lower()
        perfil = perfil_motor()
        if ext in set(perfil.get("reindexar_al_editar", [".po", ".csv"])):
            lanzar_indexado()  # mantiene el índice al día sin bloquear
        lint_activo = cfg.get("lint_codigo", cfg.get("lint_cpp", True))
        lint = modulo_motor("lint") if lint_activo else None
        if lint and ext in getattr(lint, "EXTENSIONES", set()):
            errores, avisos = lint.revisar(path, path.read_text(encoding="utf-8", errors="replace"))
        elif ext == ".po" and cfg.get("validar_po", True):
            errores, avisos = validar_po(path, path.read_text(encoding="utf-8-sig", errors="replace"),
                                         cfg_total.get("idiomas", {}).get("origen", "en"))
        else:
            sys.exit(0)
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)

    nombre = path.name
    if errores:
        msg = f"Problemas en {nombre} (corrígelos):\n- " + "\n- ".join(errores[:20])
        if avisos:
            msg += "\nAvisos:\n- " + "\n- ".join(avisos[:10])
        print(msg, file=sys.stderr)
        sys.exit(2)
    if avisos:
        json_salida({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": f"Avisos en {nombre}:\n- " + "\n- ".join(avisos[:15]),
            }
        })
    sys.exit(0)


if __name__ == "__main__":
    main()
