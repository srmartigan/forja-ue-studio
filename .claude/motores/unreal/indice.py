"""Partes del índice propias de Unreal (las usa .claude/skills/indice-proyecto/scripts/indexar.py).

Interfaz común a todos los motores:
  ETIQUETAS                       textos para INDICE.md
  fuentes(raiz)                   archivos de código a analizar
  firma_extra(raiz)               otros archivos cuyo cambio obliga a reindexar
  modulo(rel)                     módulo/ensamblado al que pertenece un archivo de código (o None)
  parsear(lineas, rel) -> dict    {"tipos", "funciones", "propiedades", "delegados", "loctext"}
  indexar_assets(raiz) -> dict    {"assets": [{"ruta","nombre","tipo","kb"}], "notas": [str]}
"""
import os
import re
from pathlib import Path

ETIQUETAS = {
    "lenguaje": "C++",
    "modulos": "Módulos C++",
    "sin_codigo": "ninguno (proyecto solo Blueprint)",
    "funciones": "UFUNCTION",
    "propiedades": "UPROPERTY",
    "textos": "LOCTEXT",
    "mapa": "Map",
}

PREFIJOS = {
    "BP_": "Blueprint", "B_": "Blueprint", "WBP_": "Widget", "W_": "Widget", "ABP_": "AnimBlueprint",
    "BTT_": "BTTask", "BT_": "BehaviorTree", "BB_": "Blackboard", "EQS_": "EQS",
    "M_": "Material", "MI_": "MaterialInstance", "MF_": "MaterialFunction", "MPC_": "MaterialParamCollection",
    "T_": "Texture", "RT_": "RenderTarget", "SM_": "StaticMesh", "SK_": "SkeletalMesh", "SKM_": "SkeletalMesh",
    "SKEL_": "Skeleton", "PHYS_": "PhysicsAsset", "PA_": "PhysicsAsset", "A_": "Animation", "AS_": "AnimSequence",
    "AM_": "AnimMontage", "BS_": "BlendSpace", "NS_": "Niagara", "NE_": "NiagaraEmitter", "P_": "Particle",
    "S_": "Sound", "SW_": "SoundWave", "SC_": "SoundCue", "MS_": "MetaSound", "SFX_": "Sound", "MUS_": "Music",
    "DT_": "DataTable", "DA_": "DataAsset", "CT_": "CurveTable", "C_": "Curve", "E_": "Enum", "F_": "Struct",
    "ST_": "StringTable", "LS_": "LevelSequence", "SEQ_": "LevelSequence", "IA_": "InputAction",
    "IMC_": "InputMappingContext", "PP_": "PostProcess", "LUT_": "ColorLUT", "Font_": "Font", "FX_": "Effect",
}
CARPETAS_EXCLUIDAS = {"__ExternalActors__", "__ExternalObjects__", "Developers", "Collections"}


def _recorrer(base: Path, exts, excluir=()):
    if not base.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in excluir and not d.startswith(".")]
        for f in filenames:
            if os.path.splitext(f)[1].lower() in exts:
                yield Path(dirpath) / f


def fuentes(raiz: Path):
    bases = [raiz / "Source"]
    if (raiz / "Plugins").is_dir():
        bases += sorted((raiz / "Plugins").glob("*/Source"))
    for b in bases:
        yield from _recorrer(b, {".h", ".cpp"}, {"Intermediate", "Binaries", "ThirdParty"})


def _contenidos(raiz: Path):
    yield raiz / "Content", "/Game"
    if (raiz / "Plugins").is_dir():
        for c in sorted((raiz / "Plugins").glob("*/Content")):
            yield c, f"/{c.parent.name}"


def firma_extra(raiz: Path):
    for base, _ in _contenidos(raiz):
        yield from _recorrer(base, {".uasset", ".umap", ".po"}, CARPETAS_EXCLUIDAS)


def modulo(rel: str):
    partes = rel.split("/")
    if "Source" in partes and len(partes) > partes.index("Source") + 2:
        return partes[partes.index("Source") + 1]
    return None


# ---------------------------------------------------------------- C++
RX_MACRO = re.compile(r"^\s*(UCLASS|USTRUCT|UENUM|UINTERFACE|UFUNCTION|UPROPERTY)\s*\((.*)")
RX_CLASE = re.compile(r"^\s*(class|struct)\s+(?:\w+_API\s+)?(\w+)\s*(?:final\s*)?(?::\s*(?:public|protected|private)\s+([\w:]+))?")
RX_ENUM = re.compile(r"^\s*enum\s+(?:class\s+)?(\w+)")
RX_FUNC = re.compile(r"([\w:]+)\s*\(")
RX_PROP = re.compile(r"^\s*(?:mutable\s+)?([\w:<>,\s\*&]+?)\s*[\*&]?\s*(\w+)\s*(?:=[^;]*)?(?:\[[^\]]*\])?\s*(?::\s*\d+)?;")
RX_DELEG = re.compile(r"DECLARE_\w*DELEGATE\w*\s*\(\s*(\w+)")
RX_NS = re.compile(r'#define\s+LOCTEXT_NAMESPACE\s+"([^"]*)"')
RX_LOCTEXT = re.compile(r'\bLOCTEXT\s*\(\s*"([^"]*)"\s*,\s*"((?:[^"\\]|\\.)*)"')
RX_NSLOCTEXT = re.compile(r'\bNSLOCTEXT\s*\(\s*"([^"]*)"\s*,\s*"([^"]*)"\s*,\s*"((?:[^"\\]|\\.)*)"')
FUNC_IGNORAR = {"virtual", "static", "const", "inline", "FORCEINLINE", "void", "UFUNCTION", "if", "return"}


def _specs(texto: str) -> str:
    texto = texto.strip()
    return texto[:-1].strip() if texto.endswith(")") else texto


def parsear(lineas, rel):
    r = {"tipos": [], "funciones": [], "propiedades": [], "delegados": [], "loctext": []}
    ns, clase_actual, pendiente = "", None, None
    for i, l in enumerate(lineas, 1):
        m = RX_NS.search(l)
        if m:
            ns = m.group(1)
        for m in RX_LOCTEXT.finditer(l):
            r["loctext"].append({"ns": ns, "clave": m.group(1), "texto": m.group(2), "archivo": rel, "linea": i})
        for m in RX_NSLOCTEXT.finditer(l):
            r["loctext"].append({"ns": m.group(1), "clave": m.group(2), "texto": m.group(3), "archivo": rel, "linea": i})
        m = RX_DELEG.search(l)
        if m:
            r["delegados"].append({"nombre": m.group(1), "archivo": rel, "linea": i})
        m = RX_MACRO.match(l)
        if m:
            pendiente = (m.group(1), _specs(m.group(2)), i)
            continue
        if not pendiente or not l.strip() or l.strip().startswith("//"):
            continue
        macro, sp, _ = pendiente
        if macro in ("UCLASS", "USTRUCT", "UINTERFACE"):
            mc = RX_CLASE.match(l)
            if mc:
                clase_actual = mc.group(2)
                r["tipos"].append({"tipo": macro[1:].lower(), "nombre": clase_actual, "padre": mc.group(3) or "",
                                   "specs": sp, "archivo": rel, "linea": i})
                pendiente = None
        elif macro == "UENUM":
            me = RX_ENUM.match(l)
            if me:
                r["tipos"].append({"tipo": "enum", "nombre": me.group(1), "padre": "", "specs": sp, "archivo": rel, "linea": i})
                pendiente = None
        elif macro == "UFUNCTION":
            nombres = [n for n in RX_FUNC.findall(l) if n.split("::")[-1] not in FUNC_IGNORAR]
            if nombres:
                r["funciones"].append({"nombre": nombres[0].split("::")[-1], "clase": clase_actual or "", "specs": sp,
                                       "firma": l.strip()[:160], "archivo": rel, "linea": i})
                pendiente = None
        elif macro == "UPROPERTY":
            mp = RX_PROP.match(l)
            if mp:
                r["propiedades"].append({"nombre": mp.group(2), "tipo": " ".join(mp.group(1).split()), "clase": clase_actual or "",
                                         "specs": sp, "archivo": rel, "linea": i})
                pendiente = None
    return r


# ---------------------------------------------------------------- Assets
def _tipo_por_nombre(nombre: str, ext: str) -> str:
    if ext == ".umap":
        return "Map"
    for pref in sorted(PREFIJOS, key=len, reverse=True):
        if nombre.startswith(pref):
            return PREFIJOS[pref]
    return "?"


def indexar_assets(raiz: Path):
    assets, externos = [], 0
    for base, montaje in _contenidos(raiz):
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            for d in list(dirnames):
                if d in CARPETAS_EXCLUIDAS:
                    if d.startswith("__External"):
                        externos += sum(len(fs) for _, _, fs in os.walk(Path(dirpath) / d))
                    dirnames.remove(d)
            for f in filenames:
                nombre, ext = os.path.splitext(f)
                if ext.lower() not in (".uasset", ".umap"):
                    continue
                p = Path(dirpath) / f
                rel_content = p.relative_to(base).with_suffix("").as_posix()
                assets.append({"ruta": f"{montaje}/{rel_content}", "nombre": nombre,
                               "tipo": _tipo_por_nombre(nombre, ext.lower()), "kb": round(p.stat().st_size / 1024)})
    notas = [f"+{externos} archivos de actores externos de World Partition"] if externos else []
    return {"assets": assets, "notas": notas}
