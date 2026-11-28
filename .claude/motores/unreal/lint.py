"""Revisión rápida de C++ de Unreal tras cada edición (lo usa el hook revisar_edicion.py).

revisar(path, texto) -> (errores, avisos)
  errores → se devuelven a Claude para que los corrija.
  avisos  → se le dan como contexto.
"""
import re
from pathlib import Path

EXTENSIONES = {".h", ".cpp"}


def revisar(path: Path, texto: str):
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
