#!/usr/bin/env python3
"""Indexa un proyecto de Unreal para que la IA encuentre las cosas rápido.

Genera en .claude/indice/:
  INDICE.md      Resumen legible (módulos, clases, assets por tipo, mapas, textos)
  cpp.json       Clases, structs, enums, delegados, UFUNCTION, UPROPERTY, LOCTEXT (archivo:línea)
  assets.json    Assets de Content/ y Plugins/*/Content con tipo inferido por prefijo
  textos.tsv     Todas las claves de localización con su texto en cada idioma
  meta.json      Firma del proyecto para saber si el índice está desactualizado
(blueprints.json lo genera, opcionalmente, el script del editor exportar_desde_editor.py)

Uso:
  python indexar.py                 # indexa todo
  python indexar.py --si-cambio     # solo si algo cambió desde la última vez
  python indexar.py --silencioso
  python indexar.py --segundo-plano --si-cambio   # no bloquea: proceso aparte (lo usan los hooks)
  python indexar.py --vigilar 30                  # queda vigilando y reindexa al detectar cambios
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "revision-traduccion" / "scripts"))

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


def raiz_proyecto() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    for p in AQUI.parents:
        if (p / "studio.config.json").exists() or list(p.glob("*.uproject")):
            return p
    return Path.cwd()


def recorrer(base: Path, exts, excluir=()):
    if not base.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in excluir and not d.startswith(".")]
        for f in filenames:
            if os.path.splitext(f)[1].lower() in exts:
                yield Path(dirpath) / f


def fuentes_cpp(raiz: Path):
    bases = [raiz / "Source"] + sorted((raiz / "Plugins").glob("*/Source")) if (raiz / "Plugins").is_dir() else [raiz / "Source"]
    for b in bases:
        yield from recorrer(b, {".h", ".cpp"}, {"Intermediate", "Binaries", "ThirdParty"})


def contenidos(raiz: Path):
    yield raiz / "Content", "/Game"
    if (raiz / "Plugins").is_dir():
        for c in sorted((raiz / "Plugins").glob("*/Content")):
            yield c, f"/{c.parent.name}"


def firma(raiz: Path) -> dict:
    n, mx = 0, 0.0
    for p in fuentes_cpp(raiz):
        n += 1; mx = max(mx, p.stat().st_mtime)
    for base, _ in contenidos(raiz):
        for p in recorrer(base, {".uasset", ".umap", ".po"}, CARPETAS_EXCLUIDAS):
            n += 1; mx = max(mx, p.stat().st_mtime)
    return {"archivos": n, "mtime_max": round(mx, 2)}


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


def specs(texto: str) -> str:
    texto = texto.strip()
    return texto[:-1].strip() if texto.endswith(")") else texto


def parsear_cpp(lineas, rel):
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
            pendiente = (m.group(1), specs(m.group(2)), i)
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


def indexar_cpp(raiz: Path, cache: dict):
    """Usa caché por archivo (mtime + tamaño): solo se vuelven a leer los archivos que cambiaron."""
    total = {"modulos": Counter(), "tipos": [], "funciones": [], "propiedades": [], "delegados": [], "loctext": []}
    nueva_cache, releidos = {}, 0
    for p in fuentes_cpp(raiz):
        rel = p.relative_to(raiz).as_posix()
        st = p.stat()
        huella = [round(st.st_mtime, 2), st.st_size]
        partes = rel.split("/")
        if "Source" in partes and len(partes) > partes.index("Source") + 2:
            total["modulos"][partes[partes.index("Source") + 1]] += 1
        entrada = cache.get(rel)
        if entrada and entrada.get("h") == huella:
            datos = entrada["d"]
        else:
            try:
                datos = parsear_cpp(p.read_text(encoding="utf-8", errors="replace").splitlines(), rel)
            except Exception:
                continue
            releidos += 1
        nueva_cache[rel] = {"h": huella, "d": datos}
        for k in ("tipos", "funciones", "propiedades", "delegados", "loctext"):
            total[k].extend(datos[k])
    total["modulos"] = dict(total["modulos"])
    return total, nueva_cache, releidos


# ---------------------------------------------------------------- Assets
def tipo_por_nombre(nombre: str, ext: str) -> str:
    if ext == ".umap":
        return "Map"
    for pref in sorted(PREFIJOS, key=len, reverse=True):
        if nombre.startswith(pref):
            return PREFIJOS[pref]
    return "?"


def indexar_assets(raiz: Path):
    assets, externos = [], 0
    for base, montaje in contenidos(raiz):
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
                assets.append({"ruta": f"{montaje}/{rel_content}", "nombre": nombre, "tipo": tipo_por_nombre(nombre, ext.lower()),
                               "kb": round(p.stat().st_size / 1024)})
    return {"assets": assets, "actores_externos_world_partition": externos}


# ---------------------------------------------------------------- Textos
def indexar_textos(raiz: Path, cfg: dict):
    try:
        import po_tool
    except Exception:
        return [], []
    ruta_loc = raiz / cfg.get("idiomas", {}).get("ruta_localizacion", "Content/Localization/Game")
    por_clave = defaultdict(dict)
    idiomas = []
    if ruta_loc.is_dir():
        for po in sorted(ruta_loc.glob("*/*.po")):
            idioma = po.parent.name
            idiomas.append(idioma)
            try:
                ents = po_tool.leer_po(po)
            except Exception:
                continue
            for e in ents:
                d = por_clave[e.clave]
                d["_origen"] = e.msgid
                d[idioma] = e.msgstr
                fuentes = [c[2:].strip() for c in e.comentarios if c.startswith("#:")]
                if fuentes:
                    d["_fuente"] = fuentes[0]
    return idiomas, por_clave


# ---------------------------------------------------------------- Salida
def escribir(raiz: Path, cpp, assets, idiomas, textos, bps):
    out = raiz / ".claude" / "indice"
    out.mkdir(parents=True, exist_ok=True)
    (out / "cpp.json").write_text(json.dumps(cpp, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "assets.json").write_text(json.dumps(assets, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "textos.tsv").open("w", encoding="utf-8") as fh:
        fh.write("clave\torigen\t" + "\t".join(idiomas) + "\tfuente\n")
        limpio = lambda s: (s or "").replace("\t", " ").replace("\n", "\\n")
        for clave, d in sorted(textos.items()):
            fh.write("\t".join([limpio(clave), limpio(d.get("_origen"))] + [limpio(d.get(i)) for i in idiomas] + [limpio(d.get("_fuente"))]) + "\n")

    tipos_assets = Counter(a["tipo"] for a in assets["assets"])
    mapas = sorted(a["ruta"] for a in assets["assets"] if a["tipo"] == "Map")
    por_carpeta = Counter("/".join(a["ruta"].split("/")[:3]) for a in assets["assets"])
    clases = [t for t in cpp["tipos"] if t["tipo"] == "class"]

    L = [f"# Índice del proyecto — generado {time.strftime('%Y-%m-%d %H:%M')}",
         "", "> No editar a mano. Regenerar: `/indice-proyecto` o `python .claude/skills/indice-proyecto/scripts/indexar.py`.",
         "> Buscar: `python .claude/skills/indice-proyecto/scripts/buscar.py <término>`", "",
         "## Resumen",
         f"- Módulos C++: {', '.join(f'{k} ({v} archivos)' for k, v in cpp['modulos'].items()) or 'ninguno (proyecto solo Blueprint)'}",
         f"- Clases: {len(clases)} · Structs: {sum(t['tipo']=='struct' for t in cpp['tipos'])} · Enums: {sum(t['tipo']=='enum' for t in cpp['tipos'])}"
         f" · UFUNCTION: {len(cpp['funciones'])} · UPROPERTY: {len(cpp['propiedades'])} · LOCTEXT: {len(cpp['loctext'])}",
         f"- Assets: {len(assets['assets'])} (+{assets['actores_externos_world_partition']} archivos de actores externos de World Partition)",
         f"- Textos localizados: {len(textos)} claves · idiomas: {', '.join(idiomas) or 'sin .po exportados'}",
         f"- Blueprints con datos del editor: {'sí (' + str(len(bps)) + ')' if bps else 'no — ejecutar exportar_desde_editor.py en el editor'}",
         "", "## Mapas"] + [f"- `{m}`" for m in mapas] + [
         "", "## Assets por tipo"] + [f"- {t}: {n}" for t, n in tipos_assets.most_common()] + [
         "", "## Carpetas principales"] + [f"- `{c}`: {n}" for c, n in por_carpeta.most_common(25)] + [
         "", "## Clases C++ (nombre → padre — archivo)"]
    for c in sorted(clases, key=lambda t: t["nombre"])[:300]:
        L.append(f"- `{c['nombre']}` → {c['padre'] or '-'} — {c['archivo']}:{c['linea']}")
    if len(clases) > 300:
        L.append(f"- … {len(clases) - 300} más en cpp.json")
    if bps:
        hijos = defaultdict(list)
        for b in bps:
            hijos[b.get("padre") or "?"].append(b["nombre"])
        L += ["", "## Blueprints por clase padre"]
        for padre, lista in sorted(hijos.items(), key=lambda kv: -len(kv[1]))[:60]:
            L.append(f"- **{padre}** ({len(lista)}): {', '.join(sorted(lista)[:12])}{' …' if len(lista) > 12 else ''}")
    (out / "INDICE.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def _vivo(pid: int) -> bool:
    try:
        if os.name == "nt":
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not h:
                return False
            ctypes.windll.kernel32.CloseHandle(h)
            return True
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def tomar_cerrojo(out: Path) -> bool:
    """Evita dos indexaciones simultáneas. Si ya hay una, deja marca de 'pendiente' y sale."""
    out.mkdir(parents=True, exist_ok=True)
    lock = out / ".lock"
    if lock.exists():
        try:
            info = json.loads(lock.read_text())
            if _vivo(info["pid"]) and time.time() - info["t"] < 1800:
                (out / ".pendiente").touch()
                return False
        except Exception:
            pass
    lock.write_text(json.dumps({"pid": os.getpid(), "t": time.time()}))
    return True


def soltar_cerrojo(out: Path):
    try:
        (out / ".lock").unlink()
    except Exception:
        pass


def lanzar_segundo_plano(extra_args):
    """Relanza este script como proceso independiente y vuelve inmediatamente."""
    out_log = raiz_proyecto() / ".claude" / "indice"
    out_log.mkdir(parents=True, exist_ok=True)
    log = open(out_log / "indexar.log", "a", encoding="utf-8")
    cmd = [sys.executable, str(Path(__file__).resolve())] + extra_args
    kw = dict(stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=str(raiz_proyecto()))
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_GROUP | NO_WINDOW
    else:
        kw["start_new_session"] = True
    subprocess.Popen(cmd, **kw)


def una_pasada(raiz: Path, cfg: dict, si_cambio: bool, silencioso: bool) -> int:
    out = raiz / ".claude" / "indice"
    t0 = time.time()
    f = firma(raiz)
    meta_path = out / "meta.json"
    if si_cambio and meta_path.exists():
        try:
            if json.loads(meta_path.read_text(encoding="utf-8")).get("firma") == f:
                if not silencioso:
                    print("Índice al día; no hace falta regenerar.")
                return 0
        except Exception:
            pass
    cache_path = out / "cache_cpp.json"
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    except Exception:
        cache = {}
    cpp, nueva_cache, releidos = indexar_cpp(raiz, cache)
    assets = indexar_assets(raiz)
    idiomas, textos = indexar_textos(raiz, cfg)
    bps = []
    if (out / "blueprints.json").exists():
        try:
            bps = json.loads((out / "blueprints.json").read_text(encoding="utf-8")).get("blueprints", [])
        except Exception:
            pass
    escribir(raiz, cpp, assets, idiomas, textos, bps)
    cache_path.write_text(json.dumps(nueva_cache, ensure_ascii=False), encoding="utf-8")
    meta_path.write_text(json.dumps({"firma": f, "generado": time.time(),
                                     "duracion_s": round(time.time() - t0, 2)}, indent=1), encoding="utf-8")
    if not silencioso:
        print(f"[{time.strftime('%H:%M:%S')}] Índice generado en {time.time() - t0:.1f}s · {releidos} archivos C++ releídos · "
              f"{len(cpp['tipos'])} tipos C++, {len(assets['assets'])} assets, {len(textos)} textos.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--si-cambio", action="store_true", help="Solo regenera si algo cambió")
    ap.add_argument("--silencioso", action="store_true")
    ap.add_argument("--segundo-plano", action="store_true", help="Lanza la indexación como proceso aparte y vuelve al instante")
    ap.add_argument("--vigilar", type=int, metavar="SEG", default=0,
                    help="Se queda corriendo y reindexa cuando detecta cambios (comprueba cada SEG segundos)")
    a = ap.parse_args()

    if a.segundo_plano:
        extra = ["--silencioso"] + (["--si-cambio"] if a.si_cambio else [])
        lanzar_segundo_plano(extra)
        if not a.silencioso:
            print("Indexación lanzada en segundo plano (log: .claude/indice/indexar.log).")
        return 0

    raiz = raiz_proyecto()
    out = raiz / ".claude" / "indice"
    cfg = {}
    if (raiz / "studio.config.json").exists():
        cfg = json.loads((raiz / "studio.config.json").read_text(encoding="utf-8"))

    if a.vigilar:
        print(f"Vigilando cambios cada {a.vigilar}s. Ctrl+C para salir.")
        try:
            while True:
                if tomar_cerrojo(out):
                    try:
                        una_pasada(raiz, cfg, True, True)
                    finally:
                        soltar_cerrojo(out)
                time.sleep(a.vigilar)
        except KeyboardInterrupt:
            return 0

    if not tomar_cerrojo(out):
        if not a.silencioso:
            print("Ya hay una indexación en marcha; se repetirá al terminar.")
        return 0
    try:
        while True:
            (out / ".pendiente").unlink(missing_ok=True)
            una_pasada(raiz, cfg, a.si_cambio, a.silencioso)
            if not (out / ".pendiente").exists():
                break
            a.si_cambio = True  # hubo cambios durante la indexación: una pasada más
    finally:
        soltar_cerrojo(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
