#!/usr/bin/env python3
"""Indexa el proyecto para que la IA encuentre las cosas rápido (Unreal, Unity, Godot o web).

Lo propio de cada motor (qué archivos de código leer y cómo, qué es un asset) está en
.claude/motores/<motor>/indice.py; este script es común.

Genera en .claude/indice/:
  INDICE.md      Resumen legible (módulos, clases, assets por tipo, escenas/mapas, textos)
  codigo.json    Clases, funciones, propiedades, delegados/eventos y textos localizables (archivo:línea)
  assets.json    Assets del proyecto con su tipo
  textos.tsv     Claves de localización (.po) con su texto en cada idioma
  meta.json      Firma del proyecto para saber si el índice está desactualizado
(En Unreal, blueprints.json lo genera, opcionalmente, el script del editor exportar_desde_editor.py)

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


def raiz_proyecto() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    for p in AQUI.parents:
        if (p / "studio.config.json").exists():
            return p
    return Path.cwd()


def modulo_motor(raiz: Path):
    """indice.py del motor activo (.claude/motores/<motor>/indice.py), o None si no hay motor."""
    try:
        import importlib.util
        ruta = raiz / ".claude" / "motores" / "motor.py"
        spec = importlib.util.spec_from_file_location("forja_motor", ruta)
        motor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(motor)
        return motor.cargar_modulo(raiz, "indice")
    except Exception:
        return None


def firma(raiz: Path, mod) -> dict:
    n, mx = 0, 0.0
    if mod:
        for p in list(mod.fuentes(raiz)) + list(mod.firma_extra(raiz)):
            n += 1; mx = max(mx, p.stat().st_mtime)
    return {"archivos": n, "mtime_max": round(mx, 2)}


# ---------------------------------------------------------------- Código
VACIO = {"tipos": [], "funciones": [], "propiedades": [], "delegados": [], "loctext": []}


def indexar_codigo(raiz: Path, cache: dict, mod):
    """Usa caché por archivo (mtime + tamaño): solo se vuelven a leer los archivos que cambiaron."""
    total = {"modulos": Counter(), **{k: [] for k in VACIO}}
    nueva_cache, releidos = {}, 0
    if not mod:
        total["modulos"] = {}
        return total, nueva_cache, releidos
    for p in mod.fuentes(raiz):
        rel = p.relative_to(raiz).as_posix()
        st = p.stat()
        huella = [round(st.st_mtime, 2), st.st_size]
        m = mod.modulo(rel)
        if m:
            total["modulos"][m] += 1
        entrada = cache.get(rel)
        if entrada and entrada.get("h") == huella:
            datos = entrada["d"]
        else:
            try:
                datos = mod.parsear(p.read_text(encoding="utf-8", errors="replace").splitlines(), rel)
            except Exception:
                continue
            releidos += 1
        nueva_cache[rel] = {"h": huella, "d": datos}
        for k in VACIO:
            total[k].extend(datos.get(k, []))
    total["modulos"] = dict(total["modulos"])
    return total, nueva_cache, releidos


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
def escribir(raiz: Path, cpp, assets, idiomas, textos, bps, mod=None):
    et = {"lenguaje": "código", "modulos": "Módulos", "sin_codigo": "ninguno", "funciones": "funciones",
          "propiedades": "propiedades", "textos": "textos en código", "mapa": "Map",
          **(getattr(mod, "ETIQUETAS", {}) if mod else {})}
    out = raiz / ".claude" / "indice"
    out.mkdir(parents=True, exist_ok=True)
    (out / "codigo.json").write_text(json.dumps(cpp, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "assets.json").write_text(json.dumps(assets, ensure_ascii=False, indent=1), encoding="utf-8")
    with (out / "textos.tsv").open("w", encoding="utf-8") as fh:
        fh.write("clave\torigen\t" + "\t".join(idiomas) + "\tfuente\n")
        limpio = lambda s: (s or "").replace("\t", " ").replace("\n", "\\n")
        for clave, d in sorted(textos.items()):
            fh.write("\t".join([limpio(clave), limpio(d.get("_origen"))] + [limpio(d.get(i)) for i in idiomas] + [limpio(d.get("_fuente"))]) + "\n")

    tipos_assets = Counter(a["tipo"] for a in assets["assets"])
    mapas = sorted(a["ruta"] for a in assets["assets"] if a["tipo"] == et["mapa"])
    por_carpeta = Counter("/".join(a["ruta"].split("/")[:3]) for a in assets["assets"])
    clases = [t for t in cpp["tipos"] if t["tipo"] == "class"]
    motor_txt = "sin motor configurado (/adaptar-plantilla)" if not mod else et["lenguaje"]

    L = [f"# Índice del proyecto — generado {time.strftime('%Y-%m-%d %H:%M')}",
         "", "> No editar a mano. Regenerar: `/indice-proyecto` o `python .claude/skills/indice-proyecto/scripts/indexar.py`.",
         "> Buscar: `python .claude/skills/indice-proyecto/scripts/buscar.py <término>`", "",
         "## Resumen",
         f"- Código: {motor_txt}",
         f"- {et['modulos']}: {', '.join(f'{k} ({v} archivos)' for k, v in cpp['modulos'].items()) or et['sin_codigo']}",
         f"- Clases: {len(clases)} · Structs: {sum(t['tipo']=='struct' for t in cpp['tipos'])} · Enums: {sum(t['tipo']=='enum' for t in cpp['tipos'])}"
         f" · {et['funciones']}: {len(cpp['funciones'])} · {et['propiedades']}: {len(cpp['propiedades'])} · {et['textos']}: {len(cpp['loctext'])}",
         f"- Assets: {len(assets['assets'])}" + "".join(f" ({n})" for n in assets.get("notas", [])),
         f"- Textos localizados (.po): {len(textos)} claves · idiomas: {', '.join(idiomas) or 'sin .po exportados'}"]
    if mod and getattr(mod, "ETIQUETAS", {}).get("lenguaje") == "C++":
        L.append(f"- Blueprints con datos del editor: {'sí (' + str(len(bps)) + ')' if bps else 'no — ejecutar exportar_desde_editor.py en el editor'}")
    L += ["", f"## {et.get('mapas', 'Mapas / escenas')}"] + [f"- `{m}`" for m in mapas] + [
         "", "## Assets por tipo"] + [f"- {t}: {n}" for t, n in tipos_assets.most_common()] + [
         "", "## Carpetas principales"] + [f"- `{c}`: {n}" for c, n in por_carpeta.most_common(25)] + [
         "", f"## Clases {et['lenguaje']} (nombre → padre — archivo)"]
    for c in sorted(clases, key=lambda t: t["nombre"])[:300]:
        L.append(f"- `{c['nombre']}` → {c['padre'] or '-'} — {c['archivo']}:{c['linea']}")
    if len(clases) > 300:
        L.append(f"- … {len(clases) - 300} más en codigo.json")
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
    mod = modulo_motor(raiz)
    f = firma(raiz, mod)
    meta_path = out / "meta.json"
    if si_cambio and meta_path.exists():
        try:
            if json.loads(meta_path.read_text(encoding="utf-8")).get("firma") == f:
                if not silencioso:
                    print("Índice al día; no hace falta regenerar.")
                return 0
        except Exception:
            pass
    cache_path = out / "cache_codigo.json"
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    except Exception:
        cache = {}
    cpp, nueva_cache, releidos = indexar_codigo(raiz, cache, mod)
    assets = mod.indexar_assets(raiz) if mod else {"assets": [], "notas": []}
    idiomas, textos = indexar_textos(raiz, cfg)
    bps = []
    if (out / "blueprints.json").exists():
        try:
            bps = json.loads((out / "blueprints.json").read_text(encoding="utf-8")).get("blueprints", [])
        except Exception:
            pass
    escribir(raiz, cpp, assets, idiomas, textos, bps, mod)
    cache_path.write_text(json.dumps(nueva_cache, ensure_ascii=False), encoding="utf-8")
    meta_path.write_text(json.dumps({"firma": f, "generado": time.time(),
                                     "duracion_s": round(time.time() - t0, 2)}, indent=1), encoding="utf-8")
    if not silencioso:
        print(f"[{time.strftime('%H:%M:%S')}] Índice generado en {time.time() - t0:.1f}s · {releidos} archivos de código releídos · "
              f"{len(cpp['tipos'])} tipos, {len(assets['assets'])} assets, {len(textos)} textos.")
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
