#!/usr/bin/env python3
"""PostToolUse (Edit/Write/MultiEdit): revisión rápida del archivo recién editado.

- .h / .cpp → reglas básicas de Unreal (errores → exit 2; avisos → contexto adicional).
- .po      → sintaxis, marcadores {0} y etiquetas <> iguales entre original y traducción.
"""
import re
import sys
from pathlib import Path

HOOKS = Path(__file__).parent
sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(HOOKS.parent / "skills" / "revision-traduccion" / "scripts"))
from _comun import config as cargar_config, json_salida, lanzar_indexado, leer_entrada, raiz  # noqa: E402


def lint_cpp(path: Path, texto: str):
    errores, avisos = [], []
    lineas = texto.splitlines()
    es_h = path.suffix.lower() == ".h"

    if es_h:
        idx_gen = [i for i, l in enumerate(lineas) if re.match(r'\s*#include\s+".*\.generated\.h"', l)]
        if idx_gen:
            despues = [i for i, l in enumerate(lineas) if i > idx_gen[-1] and re.match(r"\s*#include\b", l)]
            if despues:
                errores.append(f"L{despues[0]+1}: hay #include después de '.generated.h'; debe ser el último include.")
        tiene_macro = re.search(r"^\s*(UCLASS|USTRUCT|UINTERFACE)\s*\(", texto, re.M)
        if tiene_macro and "GENERATED_BODY()" not in texto and "GENERATED_UCLASS_BODY()" not in texto:
            errores.append("Hay UCLASS/USTRUCT sin GENERATED_BODY().")
        if tiene_macro and not idx_gen:
            errores.append("Hay UCLASS/USTRUCT pero falta #include \"<Archivo>.generated.h\".")
        for i, l in enumerate(lineas):
            m = re.match(r"^\s*(class\s+)?([UA][A-Z]\w*)\s*\*\s*(\w+)\s*(=\s*nullptr\s*)?;", l)
            if m:
                previa = next((lineas[j] for j in range(i - 1, max(i - 3, -1), -1) if lineas[j].strip()), "")
                if "UPROPERTY" not in previa:
                    avisos.append(f"L{i+1}: puntero crudo '{m.group(2)}* {m.group(3)}' sin UPROPERTY → usar UPROPERTY() TObjectPtr<{m.group(2)}> (si no, el GC puede liberarlo).")

    for i, l in enumerate(lineas, 1):
        s = l.strip()
        if s.startswith("//"):
            continue
        if re.search(r"\bnew\s+[UA][A-Z]\w*\s*\(", s):
            errores.append(f"L{i}: 'new' con un UObject/Actor → usar NewObject<>, CreateDefaultSubobject<> o SpawnActor<>.")
        if re.search(r"FText::FromString\s*\(\s*(TEXT\s*\()?\s*\"", s):
            avisos.append(f"L{i}: FText::FromString con texto literal no se traduce → usar LOCTEXT/NSLOCTEXT.")
        if "bCanEverTick = true" in s:
            avisos.append(f"L{i}: Tick activado. Justifícalo en un comentario o usa timers/eventos.")
        if re.search(r"\b(GetAllActorsOfClass|StaticLoadObject|LoadObject\s*<)", s):
            avisos.append(f"L{i}: llamada costosa ({s[:60]}…). Que no se ejecute por frame; cachear en BeginPlay.")
        if re.search(r'"/Game/[^"]+"', s) and "ConstructorHelpers" not in s:
            avisos.append(f"L{i}: ruta de asset fija en código. Mejor TSoftObjectPtr/UPROPERTY editable.")
    return errores, avisos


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
        if ext in (".h", ".cpp", ".po", ".csv"):
            lanzar_indexado()  # mantiene el índice al día sin bloquear
        if ext in (".h", ".cpp") and cfg.get("lint_cpp", True):
            errores, avisos = lint_cpp(path, path.read_text(encoding="utf-8", errors="replace"))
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
