#!/usr/bin/env python3
"""Tablero del estudio: servidor local + datos en archivos del repositorio.

Los datos viven en docs/tablero/ (configurable en studio.config.json → tablero.datos):
  features/F-001.md     una feature: cabecera con campos + secciones Objetivo / Plan / Acta
  tickets/T-0001.json   un ticket

Uso:
  python herramientas/tablero/servidor.py servir            # servidor en primer plano
  python herramientas/tablero/servidor.py resumen           # resumen en Markdown (lo usa el hook)
  python herramientas/tablero/servidor.py iniciar --sesion ID [--abrir]   # lo usa el hook SessionStart
  python herramientas/tablero/servidor.py parar --sesion ID               # lo usa el hook SessionEnd
  python herramientas/tablero/servidor.py estado            # ¿está en marcha? ¿en qué URL?

Solo escucha en 127.0.0.1. Sin dependencias externas.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
APP = "tablero-estudio"

COLUMNAS = ["backlog", "por-hacer", "en-curso", "revision", "hecho"]
ESTADOS = ["idea", "reunion", "planificada", "en-desarrollo", "hecha"]
PRIORIDADES = ["alta", "media", "baja"]
AGENTES = ["", "director", "diseno-juego", "programador", "artista-3d", "artista-tecnico",
           "diseno-niveles", "sonido", "localizacion", "marketing"]
TIPOS = ["", "Gameplay", "Arte", "Nivel", "Audio", "Texto", "Rendimiento", "Bug", "Herramientas", "Marketing"]

CAMPOS_TICKET = ["num", "titulo", "descripcion", "criterio", "notas", "columna", "feature", "agente",
                 "prioridad", "tipo", "orden", "tareas", "imagenes", "creado", "actualizado", "creadoPor"]
MAX_TAREAS = 200

# Imágenes adjuntas a tickets: docs/tablero/adjuntos/T-0001/<archivo>. Sin SVG (puede llevar scripts).
TIPOS_IMAGEN = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp"}
MIME_POR_EXT = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
MAX_IMAGEN = 20 * 1024 * 1024
RE_ARCHIVO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(png|jpg|jpeg|gif|webp)$")
CAMPOS_FEATURE = ["num", "nombre", "estado", "color", "orden", "reunionPedida", "creado", "actualizado"]
SECCIONES = [("objetivo", "Objetivo"), ("plan", "Plan"), ("acta", "Acta de la reunión")]

RE_ID = {"features": re.compile(r"^F-\d{3,5}$"), "tickets": re.compile(r"^T-\d{4,6}$")}
EXT = {"features": ".md", "tickets": ".json"}
MAX_TEXTO = 50_000


# ---------------------------------------------------------------- configuración

def raiz() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and (Path(env) / "studio.config.json").exists():
        return Path(env).resolve()
    return AQUI.parents[1]


def config() -> dict:
    try:
        return json.loads((raiz() / "studio.config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def cfg_tablero() -> dict:
    t = config().get("tablero", {}) or {}
    return {"puerto": int(t.get("puerto", 8765)), "datos": t.get("datos", "docs/tablero"),
            "abrir_ventana": bool(t.get("abrir_ventana", True))}


def dir_datos() -> Path:
    return raiz() / cfg_tablero()["datos"]


def dir_runtime() -> Path:
    d = raiz() / ".claude" / "tablero-runtime"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


# ---------------------------------------------------------------- datos

def _escribir_atomico(ruta: Path, texto: str):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(texto, encoding="utf-8", newline="\n")
    os.replace(tmp, ruta)


def feature_a_md(f: dict) -> str:
    lineas = ["---"]
    for k in CAMPOS_FEATURE:
        if k in f:
            lineas.append(f"{k}: {json.dumps(f[k], ensure_ascii=False)}")
    lineas.append("---")
    for clave, titulo in SECCIONES:
        lineas += ["", f"## {titulo}", "", (f.get(clave) or "").strip()]
    return "\n".join(lineas).rstrip() + "\n"


def md_a_feature(texto: str) -> dict:
    texto = texto.replace("\r\n", "\n")
    f: dict = {}
    m = re.match(r"^---\n(.*?)\n---\n?", texto, re.S)
    cuerpo = texto
    if m:
        for linea in m.group(1).splitlines():
            if ":" not in linea:
                continue
            k, v = linea.split(":", 1)
            try:
                f[k.strip()] = json.loads(v.strip())
            except Exception:
                f[k.strip()] = v.strip()
        cuerpo = texto[m.end():]
    titulos = {t: c for c, t in SECCIONES}
    partes = re.split(r"^## (" + "|".join(re.escape(t) for _, t in SECCIONES) + r")[ \t]*$", cuerpo, flags=re.M)
    for i in range(1, len(partes) - 1, 2):
        f[titulos[partes[i]]] = partes[i + 1].strip()
    for c, _ in SECCIONES:
        f.setdefault(c, "")
    return f


def ruta_doc(tipo: str, id_: str) -> Path:
    if tipo not in RE_ID or not RE_ID[tipo].match(id_ or ""):
        raise ValueError("id no válido")
    return dir_datos() / tipo / (id_ + EXT[tipo])


def leer(tipo: str, id_: str) -> dict | None:
    p = ruta_doc(tipo, id_)
    if not p.exists():
        return None
    texto = p.read_text(encoding="utf-8", errors="replace")
    d = md_a_feature(texto) if tipo == "features" else json.loads(texto)
    d["id"] = id_
    return d


def listar(tipo: str) -> list[dict]:
    carpeta = dir_datos() / tipo
    if not carpeta.exists():
        return []
    salida = []
    for p in sorted(carpeta.glob("*" + EXT[tipo])):
        try:
            d = leer(tipo, p.stem)
            if d:
                salida.append(d)
        except Exception:
            continue
    return salida


def firma() -> str:
    h = hashlib.sha1()
    for tipo in ("features", "tickets"):
        carpeta = dir_datos() / tipo
        if carpeta.exists():
            for p in sorted(carpeta.iterdir()):
                if p.suffix == EXT[tipo]:
                    st = p.stat()
                    h.update(f"{p.name}:{st.st_mtime_ns}:{st.st_size};".encode())
    return h.hexdigest()


def _limpiar(tipo: str, datos: dict) -> dict:
    """Solo campos conocidos y valores válidos."""
    limpio = {}
    campos = CAMPOS_FEATURE + [c for c, _ in SECCIONES] if tipo == "features" else CAMPOS_TICKET
    for k in campos:
        if k not in datos or k in ("num", "creado"):
            continue
        v = datos[k]
        if k == "orden":
            n = float(v) if isinstance(v, (int, float)) else 0.0
            limpio[k] = int(n) if n.is_integer() else n
        elif isinstance(v, str) or v is None:
            limpio[k] = (v or "")[:MAX_TEXTO]
    rules = {"columna": COLUMNAS, "estado": ESTADOS, "prioridad": PRIORIDADES, "agente": AGENTES, "tipo": TIPOS}
    for k, validos in rules.items():
        if k in limpio and limpio[k] not in validos:
            del limpio[k]
    if "color" in limpio and not re.match(r"^#[0-9a-fA-F]{6}$", limpio["color"]):
        del limpio["color"]
    if "feature" in limpio and limpio["feature"] and not RE_ID["features"].match(limpio["feature"]):
        limpio["feature"] = ""
    if limpio.get("reunionPedida") == "":
        limpio["reunionPedida"] = None
    if tipo == "tickets" and isinstance(datos.get("tareas"), list):
        limpio["tareas"] = _limpiar_tareas(datos["tareas"])
    return limpio


def _limpiar_tareas(lista: list) -> list[dict]:
    """Checklist del ticket: [{"id", "texto", "hecha"}], sin vacías ni ids repetidos."""
    import uuid
    salida, vistos = [], set()
    for t in lista[:MAX_TAREAS]:
        if not isinstance(t, dict):
            continue
        texto = str(t.get("texto") or "").strip()[:500]
        if not texto:
            continue
        id_ = str(t.get("id") or "")
        if not re.match(r"^[A-Za-z0-9_-]{1,40}$", id_) or id_ in vistos:
            id_ = uuid.uuid4().hex[:8]
        vistos.add(id_)
        salida.append({"id": id_, "texto": texto, "hecha": bool(t.get("hecha"))})
    return salida


def progreso_tareas(t: dict) -> tuple[int, int]:
    tareas = t.get("tareas") or []
    return sum(1 for x in tareas if isinstance(x, dict) and x.get("hecha")), len(tareas)


def _guardar(tipo: str, id_: str, d: dict):
    d = {k: v for k, v in d.items() if k != "id"}
    if tipo == "features":
        _escribir_atomico(ruta_doc(tipo, id_), feature_a_md(d))
    else:
        orden = {k: d[k] for k in CAMPOS_TICKET if k in d}
        _escribir_atomico(ruta_doc(tipo, id_), json.dumps(orden, ensure_ascii=False, indent=2) + "\n")


_bloqueo = threading.Lock()


def crear(tipo: str, datos: dict) -> dict:
    with _bloqueo:
        existentes = listar(tipo)
        num = max([int(x.get("num") or 0) for x in existentes] + [0]) + 1
        id_ = (f"F-{num:03d}" if tipo == "features" else f"T-{num:04d}")
        d = {"num": num, **_limpiar(tipo, datos), "creado": ahora(), "actualizado": ahora()}
        if tipo == "tickets":
            d.setdefault("columna", "backlog")
            d.setdefault("prioridad", "media")
            d.setdefault("creadoPor", "tablero")
        else:
            d.setdefault("estado", "idea")
            if d["estado"] == "reunion" and not d.get("reunionPedida"):
                d["reunionPedida"] = ahora()
        _guardar(tipo, id_, d)
        return leer(tipo, id_)


class Conflicto(Exception):
    def __init__(self, actual):
        self.actual = actual


def actualizar(tipo: str, id_: str, cambios: dict, base: str | None) -> dict:
    with _bloqueo:
        actual = leer(tipo, id_)
        if actual is None:
            raise FileNotFoundError(id_)
        if base and actual.get("actualizado") != base:
            raise Conflicto(actual)
        nuevo = {**actual, **_limpiar(tipo, cambios), "actualizado": ahora()}
        if tipo == "features" and nuevo.get("estado") == "reunion" and actual.get("estado") != "reunion" \
                and not cambios.get("reunionPedida"):
            nuevo["reunionPedida"] = ahora()
        _guardar(tipo, id_, nuevo)
        return leer(tipo, id_)


def borrar(tipo: str, id_: str):
    with _bloqueo:
        p = ruta_doc(tipo, id_)
        if p.exists():
            p.unlink()
        if tipo == "tickets":
            carpeta = dir_adjuntos(id_)
            if carpeta.exists():
                shutil.rmtree(carpeta, ignore_errors=True)


# ---------------------------------------------------------------- imágenes de tickets

def dir_adjuntos(id_ticket: str) -> Path:
    if not RE_ID["tickets"].match(id_ticket or ""):
        raise ValueError("id no válido")
    return dir_datos() / "adjuntos" / id_ticket


def _tipo_real(datos: bytes) -> str | None:
    """Tipo de imagen según los bytes (no nos fiamos de la extensión ni del navegador)."""
    if datos.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if datos.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if datos[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if datos[:4] == b"RIFF" and datos[8:12] == b"WEBP":
        return "image/webp"
    return None


def _slug(nombre: str) -> str:
    import unicodedata
    base = Path(nombre or "imagen").stem
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9]+", "-", base).strip("-").lower()
    return (base or "imagen")[:60]


def añadir_imagen(id_ticket: str, datos: bytes, nombre: str) -> dict:
    mime = _tipo_real(datos)
    if not mime:
        raise ValueError("Solo se admiten imágenes PNG, JPG, GIF o WebP.")
    with _bloqueo:
        t = leer("tickets", id_ticket)
        if t is None:
            raise FileNotFoundError(id_ticket)
        carpeta = dir_adjuntos(id_ticket)
        carpeta.mkdir(parents=True, exist_ok=True)
        imagenes = list(t.get("imagenes") or [])
        n = 1 + max([int(m.group(1)) for i in imagenes for m in [re.match(r"^(\d+)-", i.get("archivo", ""))] if m] + [0])
        archivo = f"{n:02d}-{_slug(nombre)}{TIPOS_IMAGEN[mime]}"
        tmp = carpeta / (archivo + ".tmp")
        tmp.write_bytes(datos)
        os.replace(tmp, carpeta / archivo)
        imagenes.append({"archivo": archivo, "nombre": (nombre or archivo)[:200], "bytes": len(datos), "subido": ahora()})
        t["imagenes"] = imagenes
        t["actualizado"] = ahora()
        _guardar("tickets", id_ticket, t)
        return leer("tickets", id_ticket)


def quitar_imagen(id_ticket: str, archivo: str) -> dict:
    if not RE_ARCHIVO.match(archivo or ""):
        raise ValueError("archivo no válido")
    with _bloqueo:
        t = leer("tickets", id_ticket)
        if t is None:
            raise FileNotFoundError(id_ticket)
        ruta = dir_adjuntos(id_ticket) / archivo
        if ruta.exists():
            ruta.unlink()
        t["imagenes"] = [i for i in (t.get("imagenes") or []) if i.get("archivo") != archivo]
        t["actualizado"] = ahora()
        _guardar("tickets", id_ticket, t)
        return leer("tickets", id_ticket)


# ---------------------------------------------------------------- resumen (para el hook y para Claude)

def resumen(url: str | None = None) -> str:
    fs, ts = listar("features"), listar("tickets")
    nombre = {f["id"]: f.get("nombre", "") for f in fs}
    out = ["### Tablero (docs/tablero/)" + (f" · {url}" if url else "")]
    if not fs and not ts:
        return out[0] + "\nVacío: aún no hay features ni tickets."
    reuniones = [f for f in fs if f.get("estado") == "reunion"]
    if reuniones:
        out.append("**Reuniones pedidas** (skill `reunion-feature`): " +
                   ", ".join(f"{f['id']} «{f.get('nombre', '')}»" for f in reuniones))
    activas = [f for f in fs if f.get("estado") in ("planificada", "en-desarrollo")]
    for f in activas:
        mios = [t for t in ts if t.get("feature") == f["id"]]
        hechos = sum(1 for t in mios if t.get("columna") == "hecho")
        out.append(f"- {f['id']} «{f.get('nombre', '')}» ({f.get('estado')}) — {hechos}/{len(mios)} tickets hechos")
    for col, titulo in (("en-curso", "En curso"), ("revision", "En revisión"), ("por-hacer", "Por hacer")):
        lista = sorted([t for t in ts if t.get("columna") == col], key=lambda t: t.get("orden") or 0)
        if lista:
            out.append(f"**{titulo}:**")
            for t in lista[:12]:
                feat = f" [{t['feature']}]" if t.get("feature") in nombre else ""
                imgs = len(t.get("imagenes") or [])
                extra = f" · {imgs} imagen{'es' if imgs != 1 else ''}" if imgs else ""
                hechas, total = progreso_tareas(t)
                if total:
                    extra = f" · tareas {hechas}/{total}" + extra
                out.append(f"- {t['id']}{feat} {t.get('titulo', '')} · {t.get('agente') or 'sin asignar'}{extra}")
            if len(lista) > 12:
                out.append(f"- … y {len(lista) - 12} más")
    return "\n".join(out)


# ---------------------------------------------------------------- servidor HTTP

class Manejador(BaseHTTPRequestHandler):
    server_version = "TableroEstudio/1.0"

    def log_message(self, fmt, *args):
        pass

    def _json(self, codigo: int, obj):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _permitido(self) -> bool:
        # Las escrituras exigen una cabecera propia: un sitio web ajeno no puede enviarla sin
        # preflight CORS, y este servidor no responde a preflights.
        host = (self.headers.get("Host") or "").split(":")[0]
        return self.headers.get("X-Tablero") == "1" and host in ("127.0.0.1", "localhost")

    def _cuerpo(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("demasiado grande")
        datos = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(datos, dict):
            raise ValueError("se esperaba un objeto")
        return datos

    def _ruta(self):
        partes = [p for p in self.path.split("?")[0].split("/") if p]
        return partes

    def do_GET(self):
        p = self._ruta()
        if not p or p == ["index.html"]:
            html = (AQUI / "tablero.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        elif len(p) == 3 and p[0] == "adjuntos" and RE_ID["tickets"].match(p[1]) and RE_ARCHIVO.match(p[2]):
            ruta = dir_adjuntos(p[1]) / p[2]
            if not ruta.is_file():
                return self._json(404, {"error": "no encontrado"})
            datos = ruta.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", MIME_POR_EXT.get(ruta.suffix.lower(), "application/octet-stream"))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "private, max-age=3600")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        elif p == ["api", "ping"]:
            self._json(200, {"app": APP, "raiz": str(raiz()), "proyecto": config().get("proyecto", {}).get("nombre", "")})
        elif p == ["api", "firma"]:
            self._json(200, {"firma": firma()})
        elif p == ["api", "datos"]:
            self._json(200, {"firma": firma(), "features": listar("features"), "tickets": listar("tickets"),
                             "proyecto": config().get("proyecto", {}).get("nombre", "")})
        else:
            self._json(404, {"error": "no encontrado"})

    def _escritura(self, metodo: str):
        if not self._permitido():
            return self._json(403, {"error": "prohibido"})
        p = self._ruta()
        try:
            if p == ["api", "apagar"] and metodo == "POST":
                self._json(200, {"ok": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if len(p) < 3 or p[0] != "api" or p[1] not in RE_ID:
                return self._json(404, {"error": "no encontrado"})
            tipo = p[1]
            # Imágenes de un ticket: POST /api/tickets/T-0001/imagenes (cuerpo = bytes de la imagen)
            #                        DELETE /api/tickets/T-0001/imagenes/<archivo>
            if tipo == "tickets" and len(p) >= 4 and p[3] == "imagenes":
                if metodo == "POST" and len(p) == 4:
                    n = int(self.headers.get("Content-Length") or 0)
                    if n <= 0 or n > MAX_IMAGEN:
                        return self._json(413, {"error": "La imagen supera los 20 MB."})
                    from urllib.parse import unquote
                    nombre = unquote(self.headers.get("X-Nombre") or "imagen")
                    return self._json(201, añadir_imagen(p[2], self.rfile.read(n), nombre))
                if metodo == "DELETE" and len(p) == 5:
                    return self._json(200, quitar_imagen(p[2], p[4]))
                return self._json(405, {"error": "método no permitido"})
            if metodo == "POST" and p[2] == "nuevo":
                return self._json(201, crear(tipo, self._cuerpo()))
            id_ = p[2]
            if metodo == "PUT":
                datos = self._cuerpo()
                return self._json(200, actualizar(tipo, id_, datos.get("cambios", {}), datos.get("base")))
            if metodo == "DELETE":
                borrar(tipo, id_)
                return self._json(200, {"ok": True})
            self._json(405, {"error": "método no permitido"})
        except Conflicto as c:
            self._json(409, {"error": "conflicto", "actual": c.actual})
        except FileNotFoundError:
            self._json(404, {"error": "no existe"})
        except (ValueError, json.JSONDecodeError) as e:
            self._json(400, {"error": str(e)})

    def do_POST(self):
        self._escritura("POST")

    def do_PUT(self):
        self._escritura("PUT")

    def do_DELETE(self):
        self._escritura("DELETE")


def ping(puerto: int, timeout=0.6) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/ping", timeout=timeout) as r:
            d = json.loads(r.read())
            return d if d.get("app") == APP else {"ajeno": True}
    except Exception:
        return None


def es_nuestro(d: dict | None) -> bool:
    return bool(d) and d.get("app") == APP and Path(d.get("raiz", "")).resolve() == raiz()


def servir(puerto: int):
    dir_datos().joinpath("features").mkdir(parents=True, exist_ok=True)
    dir_datos().joinpath("tickets").mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    print(f"Tablero en http://localhost:{puerto}  (Ctrl+C para parar)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


# ---------------------------------------------------------------- ciclo de vida (hooks)

def _estado_path() -> Path:
    return dir_runtime() / "estado.json"


def leer_estado() -> dict:
    try:
        return json.loads(_estado_path().read_text(encoding="utf-8"))
    except Exception:
        return {"sesiones": {}}


def guardar_estado(e: dict):
    _escribir_atomico(_estado_path(), json.dumps(e, indent=2))


def pid_vivo(pid) -> bool:
    if not pid:
        return False
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"], capture_output=True, text=True, timeout=5)
            return str(int(pid)) in r.stdout
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def matar_arbol(pid):
    if not pid_vivo(pid):
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True, timeout=10)
        else:
            os.killpg(os.getpgid(int(pid)), signal.SIGTERM)
    except Exception:
        try:
            os.kill(int(pid), signal.SIGTERM)
        except Exception:
            pass


def _popen_desacoplado(cmd: list[str], log: Path | None = None) -> int:
    salida = open(log, "ab") if log else subprocess.DEVNULL
    kw = dict(stdin=subprocess.DEVNULL, stdout=salida, stderr=subprocess.STDOUT if log else subprocess.DEVNULL,
              cwd=str(raiz()))
    if os.name == "nt":
        base = 0x00000200 | 0x08000000  # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:
            return subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw).pid  # + CREATE_BREAKAWAY_FROM_JOB
        except OSError:
            return subprocess.Popen(cmd, creationflags=base, **kw).pid
    return subprocess.Popen(cmd, start_new_session=True, **kw).pid


def buscar_navegador() -> str | None:
    candidatos = []
    if os.name == "nt":
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                candidatos += [Path(base) / "Microsoft/Edge/Application/msedge.exe",
                               Path(base) / "Google/Chrome/Application/chrome.exe"]
    elif sys.platform == "darwin":
        candidatos += [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                       Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    for c in candidatos:
        if c.exists():
            return str(c)
    for n in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        w = shutil.which(n)
        if w:
            return w
    return None


def abrir_ventana(url: str) -> int | None:
    """Abre el tablero en una ventana propia (modo app de Edge/Chrome con perfil aparte) para
    poder cerrarla al terminar. Si no hay navegador compatible, usa el predeterminado (no se cierra solo)."""
    nav = buscar_navegador()
    if nav:
        perfil = dir_runtime() / "perfil-navegador"
        return _popen_desacoplado([nav, f"--app={url}", f"--user-data-dir={perfil}", "--no-first-run",
                                   "--no-default-browser-check", "--disable-sync", "--window-size=1440,900"])
    import webbrowser
    webbrowser.open(url)
    return None


def asegurar_servidor() -> tuple[str | None, str]:
    """Arranca el servidor si no está en marcha. Devuelve (url, mensaje)."""
    est = leer_estado()
    base = cfg_tablero()["puerto"]
    if est.get("puerto") and es_nuestro(ping(est["puerto"])):
        return f"http://localhost:{est['puerto']}", "ya estaba en marcha"
    for puerto in range(base, base + 10):
        d = ping(puerto)
        if es_nuestro(d):
            est["puerto"] = puerto
            guardar_estado(est)
            return f"http://localhost:{puerto}", "ya estaba en marcha"
        if d is not None:
            continue  # puerto ocupado por otra cosa
        try:
            import socket
            with socket.socket() as s:
                s.bind(("127.0.0.1", puerto))
        except OSError:
            continue
        pid = _popen_desacoplado([sys.executable, str(AQUI / "servidor.py"), "servir", "--puerto", str(puerto)],
                                 log=dir_runtime() / "servidor.log")
        for _ in range(30):
            time.sleep(0.1)
            if es_nuestro(ping(puerto, 0.3)):
                est.update({"puerto": puerto, "pid": pid})
                guardar_estado(est)
                return f"http://localhost:{puerto}", "arrancado"
        matar_arbol(pid)
        return None, "el servidor no respondió (ver .claude/tablero-runtime/servidor.log)"
    return None, "no hay puerto libre"


def iniciar(sesion: str, abrir: bool) -> str:
    est = leer_estado()
    sesiones = est.setdefault("sesiones", {})
    limite = time.time() - 24 * 3600
    for k in [k for k, v in sesiones.items() if v < limite]:
        del sesiones[k]
    if sesion:
        sesiones[sesion] = time.time()
    guardar_estado(est)
    url, msg = asegurar_servidor()
    if not url:
        return f"Tablero: no se pudo arrancar ({msg})."
    est = leer_estado()
    if abrir and cfg_tablero()["abrir_ventana"] and not pid_vivo(est.get("ventana_pid")):
        est["ventana_pid"] = abrir_ventana(url)
        guardar_estado(est)
    return url


def parar(sesion: str, forzar=False) -> str:
    est = leer_estado()
    est.setdefault("sesiones", {}).pop(sesion, None)
    guardar_estado(est)
    if est["sesiones"] and not forzar:
        return f"Tablero sigue abierto: quedan {len(est['sesiones'])} sesiones."
    puerto = est.get("puerto")
    if puerto and es_nuestro(ping(puerto)):
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{puerto}/api/apagar", data=b"{}", method="POST",
                                         headers={"X-Tablero": "1", "Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=2).read()
        except Exception:
            pass
    time.sleep(0.3)
    matar_arbol(est.get("pid"))
    matar_arbol(est.get("ventana_pid"))
    guardar_estado({"sesiones": {}})
    return "Tablero cerrado."


def main():
    ap = argparse.ArgumentParser(description="Tablero del estudio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("servir")
    s.add_argument("--puerto", type=int, default=None)
    sub.add_parser("resumen")
    sub.add_parser("estado")
    i = sub.add_parser("iniciar")
    i.add_argument("--sesion", default="")
    i.add_argument("--abrir", action="store_true")
    p = sub.add_parser("parar")
    p.add_argument("--sesion", default="")
    p.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "servir":
        servir(a.puerto or cfg_tablero()["puerto"])
    elif a.cmd == "resumen":
        est = leer_estado()
        url = f"http://localhost:{est['puerto']}" if est.get("puerto") and es_nuestro(ping(est["puerto"])) else None
        print(resumen(url))
    elif a.cmd == "estado":
        est = leer_estado()
        vivo = est.get("puerto") and es_nuestro(ping(est["puerto"]))
        print(f"En marcha: http://localhost:{est['puerto']} · sesiones: {len(est.get('sesiones', {}))}" if vivo
              else "Parado.")
    elif a.cmd == "iniciar":
        print(iniciar(a.sesion, a.abrir))
    elif a.cmd == "parar":
        print(parar(a.sesion, a.forzar))


if __name__ == "__main__":
    main()
