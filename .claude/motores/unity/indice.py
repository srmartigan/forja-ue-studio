"""Partes del índice propias de Unity (las usa .claude/skills/indice-proyecto/scripts/indexar.py).

Interfaz común a todos los motores: ETIQUETAS, fuentes, firma_extra, modulo, parsear, indexar_assets
(ver .claude/motores/unreal/indice.py).
"""
import json
import os
import re
from pathlib import Path

ETIQUETAS = {
    "lenguaje": "C#",
    "modulos": "Ensamblados / carpetas de scripts",
    "sin_codigo": "ninguno",
    "funciones": "métodos",
    "propiedades": "campos serializados",
    "textos": "textos localizados en código",
    "mapa": "Scene",
    "mapas": "Escenas",
}

TIPOS = {
    ".unity": "Scene", ".prefab": "Prefab", ".mat": "Material", ".shader": "Shader", ".shadergraph": "ShaderGraph",
    ".shadersubgraph": "ShaderSubGraph", ".hlsl": "Shader", ".compute": "ComputeShader", ".vfx": "VFXGraph",
    ".png": "Texture", ".jpg": "Texture", ".jpeg": "Texture", ".tga": "Texture", ".psd": "Texture", ".exr": "Texture",
    ".hdr": "Texture", ".tif": "Texture", ".tiff": "Texture", ".fbx": "Model", ".obj": "Model", ".blend": "Model",
    ".glb": "Model", ".anim": "Animation", ".controller": "AnimatorController", ".overridecontroller": "AnimatorOverride",
    ".mask": "AvatarMask", ".wav": "Audio", ".mp3": "Audio", ".ogg": "Audio", ".aif": "Audio", ".aiff": "Audio",
    ".mixer": "AudioMixer", ".asset": "Asset", ".playable": "Timeline", ".signal": "TimelineSignal",
    ".inputactions": "InputActions", ".asmdef": "AssemblyDefinition", ".asmref": "AssemblyReference",
    ".ttf": "Font", ".otf": "Font", ".fontsettings": "Font", ".uxml": "UIDocument", ".uss": "UIStyle",
    ".physicmaterial": "PhysicsMaterial", ".physicsmaterial2d": "PhysicsMaterial2D", ".spriteatlas": "SpriteAtlas",
    ".spriteatlasv2": "SpriteAtlas", ".rendertexture": "RenderTexture", ".lighting": "LightingSettings",
    ".terrainlayer": "TerrainLayer", ".mp4": "Video", ".webm": "Video", ".json": "Data", ".csv": "Data",
    ".txt": "Text", ".bytes": "Data",
}
EXCLUIR = {"Library", "Temp", "Obj", "obj", "Logs", "UserSettings", "Build", "Builds", "MemoryCaptures", "Recordings"}

_ENSAMBLADOS: dict = {}


def _recorrer(base: Path, filtro):
    if not base.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in EXCLUIR and not d.startswith(".") and not d.endswith("~")]
        for f in filenames:
            if filtro(f):
                yield Path(dirpath) / f


def _bases(raiz: Path):
    yield raiz / "Assets"
    paquetes = raiz / "Packages"
    if paquetes.is_dir():  # solo paquetes locales (embebidos), no la caché de Library/PackageCache
        for p in sorted(paquetes.iterdir()):
            if p.is_dir() and (p / "package.json").exists():
                yield p


def fuentes(raiz: Path):
    _ENSAMBLADOS.clear()
    for base in _bases(raiz):
        for asm in _recorrer(base, lambda f: f.endswith(".asmdef")):
            try:
                nombre = json.loads(asm.read_text(encoding="utf-8-sig")).get("name") or asm.stem
            except Exception:
                nombre = asm.stem
            _ENSAMBLADOS[asm.parent.relative_to(raiz).as_posix()] = nombre
        yield from _recorrer(base, lambda f: f.endswith(".cs"))


def firma_extra(raiz: Path):
    yield from _recorrer(raiz / "Assets", lambda f: not f.endswith(".meta") and not f.endswith(".cs"))


def modulo(rel: str):
    carpeta = rel.rsplit("/", 1)[0]
    while carpeta:
        if carpeta in _ENSAMBLADOS:
            return _ENSAMBLADOS[carpeta]
        if "/" not in carpeta:
            break
        carpeta = carpeta.rsplit("/", 1)[0]
    partes = rel.split("/")
    if partes[0] == "Assets":
        es_editor = "Editor" in partes[1:-1]
        return "Assembly-CSharp-Editor" if es_editor else "Assembly-CSharp"
    return partes[1] if len(partes) > 2 else partes[0]


# ---------------------------------------------------------------- C#
RX_NS = re.compile(r"^\s*namespace\s+([\w\.]+)")
RX_TIPO = re.compile(r"^\s*(?:\[[^\]]*\]\s*)*(?:(?:public|internal|private|protected|static|sealed|abstract|partial|readonly|ref|unsafe)\s+)*"
                     r"(class|struct|interface|enum|record)\s+(\w+)(?:\s*<[^>{]*>)?\s*(?::\s*([\w\.<>,\s]+?))?\s*(?:where\b.*)?\{?\s*$")
RX_METODO = re.compile(r"^\s*(?:(public|protected|private|internal)\s+)?(?:(?:static|virtual|override|abstract|async|sealed|new|extern|unsafe)\s+)*"
                       r"([\w<>\[\],\.\?]+)\s+(\w+)\s*(?:<[^>]*>)?\s*\(([^)]*)\)?\s*(?:where\b.*)?\{?\s*$")
RX_CAMPO = re.compile(r"^\s*(?:(public|protected|private|internal)\s+)?(?:(?:static|readonly|new)\s+)*"
                      r"([\w<>\[\],\.\?]+)\s+(\w+)\s*(?:=[^;]*)?;\s*(?://.*)?$")
RX_EVENTO = re.compile(r"^\s*(?:public|protected|private|internal)?\s*(?:static\s+)?(?:event\s+([\w<>\[\],\.]+)|(UnityEvent(?:<[^>]*>)?))\s+(\w+)")
RX_DELEGADO = re.compile(r"^\s*(?:public|internal|private|protected)?\s*delegate\s+[\w<>\[\],\.]+\s+(\w+)\s*\(")
RX_LOC = re.compile(r'GetLocalizedString(?:Async)?\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"')
NO_METODO = {"if", "for", "foreach", "while", "switch", "return", "new", "catch", "using", "lock", "fixed", "nameof",
             "typeof", "sizeof", "throw", "await", "yield", "else", "get", "set", "base", "this"}


def _partir_atributos(texto: str) -> list:
    """'SerializeField, Range(0, 10)' -> ['SerializeField', 'Range(0, 10)'] (respeta paréntesis)."""
    partes, nivel, actual = [], 0, ""
    for c in texto:
        if c == "," and nivel == 0:
            partes.append(actual.strip()); actual = ""
            continue
        nivel += (c == "(") - (c == ")")
        actual += c
    partes.append(actual.strip())
    return [x for x in partes if x]


def parsear(lineas, rel):
    r = {"tipos": [], "funciones": [], "propiedades": [], "delegados": [], "loctext": []}
    clase, atributos = "", []
    for i, l in enumerate(lineas, 1):
        s = l.strip()
        if not s or s.startswith("//"):
            continue
        if s.startswith("[") and s.endswith("]"):
            atributos.append(s.strip("[]"))
            continue
        while s.startswith("["):   # atributos en la misma línea: [SerializeField, Range(0, 10)] private float x;
            cierre = s.find("]")
            if cierre < 0:
                break
            atributos += _partir_atributos(s[1:cierre])
            s = s[cierre + 1:].strip()
            l = " " + s
        for m in RX_LOC.finditer(l):
            r["loctext"].append({"ns": m.group(1), "clave": m.group(2), "texto": "", "archivo": rel, "linea": i})
        mt = RX_TIPO.match(l)
        if mt:
            tipo = {"record": "class"}.get(mt.group(1), mt.group(1))
            padre = (mt.group(3) or "").split(",")[0].strip()
            r["tipos"].append({"tipo": tipo, "nombre": mt.group(2), "padre": padre,
                               "specs": ", ".join(atributos), "archivo": rel, "linea": i})
            if tipo in ("class", "struct"):
                clase = mt.group(2)
            atributos = []
            continue
        md = RX_DELEGADO.match(l)
        me = RX_EVENTO.match(l)
        if md or me:
            r["delegados"].append({"nombre": (md.group(1) if md else me.group(3)), "archivo": rel, "linea": i})
            atributos = []
            continue
        mm = RX_METODO.match(l)
        if mm and mm.group(3) not in NO_METODO and mm.group(2) not in NO_METODO and "=" not in l.split("(")[0]:
            r["funciones"].append({"nombre": mm.group(3), "clase": clase, "specs": ", ".join(atributos),
                                   "firma": s[:160], "archivo": rel, "linea": i})
            atributos = []
            continue
        mc = RX_CAMPO.match(l)
        if mc and mc.group(2) not in NO_METODO:
            serializado = any(a.startswith("SerializeField") or a.startswith("SerializeReference") for a in atributos)
            if mc.group(1) == "public" or serializado:
                r["propiedades"].append({"nombre": mc.group(3), "tipo": mc.group(2), "clase": clase,
                                         "specs": ", ".join(atributos), "archivo": rel, "linea": i})
        atributos = []
    return r


# ---------------------------------------------------------------- Assets
def indexar_assets(raiz: Path):
    assets = []
    for base in _bases(raiz):
        for p in _recorrer(base, lambda f: not f.endswith(".meta")):
            ext = p.suffix.lower()
            if ext == ".cs":
                continue
            rel = p.relative_to(raiz).with_suffix("").as_posix()
            assets.append({"ruta": rel, "nombre": p.stem, "tipo": TIPOS.get(ext, ext.lstrip(".") or "?"),
                           "kb": round(p.stat().st_size / 1024)})
    return {"assets": assets, "notas": []}
