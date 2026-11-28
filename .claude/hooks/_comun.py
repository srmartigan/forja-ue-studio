"""Utilidades compartidas por los hooks del estudio.

Los hooks reciben JSON por stdin (Claude Code). Convención:
  exit 0            → continuar
  exit 2 + stderr   → bloquear (PreToolUse) o devolver el mensaje a Claude (PostToolUse)
  stdout JSON       → decisiones avanzadas (ask / additionalContext)
Ante cualquier error interno el hook deja pasar (exit 0) para no bloquear el trabajo.
"""
import fnmatch
import json
import os
import sys
from pathlib import Path

DEFAULTS = {
    "hooks": {"bloquear_binarios": True, "bash_seguro": True, "lint_cpp": True,
              "validar_po": True, "contexto_al_iniciar": True,
              "indexar_en_segundo_plano": True, "tablero_auto": True},
    "extensiones_binarias": [".uasset", ".umap", ".ubulk", ".uexp", ".locres", ".pak", ".utoc", ".ucas"],
    "rutas_protegidas": ["Binaries/", "Intermediate/", "Saved/", "DerivedDataCache/", ".git/"],
    "rutas_con_aviso": [],
}


def raiz() -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2]


def config() -> dict:
    cfg = dict(DEFAULTS)
    try:
        f = raiz() / "studio.config.json"
        if f.exists():
            datos = json.loads(f.read_text(encoding="utf-8"))
            cfg.update(datos)
            cfg["hooks"] = {**DEFAULTS["hooks"], **datos.get("hooks", {})}
    except Exception:
        pass
    return cfg


def leer_entrada() -> dict:
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def ruta_relativa(ruta: str) -> str:
    """Ruta relativa a la raíz del proyecto, con '/' y en minúsculas para comparar."""
    if not ruta:
        return ""
    p = Path(ruta)
    try:
        if p.is_absolute():
            p = p.resolve().relative_to(raiz().resolve())
    except Exception:
        pass
    rel = p.as_posix()
    while rel.startswith("./"):
        rel = rel[2:]
    return rel.lower()


def coincide(rel: str, patron: str) -> bool:
    pat = patron.replace("\\", "/").lower()
    if pat.endswith("/"):
        return rel.startswith(pat) or fnmatch.fnmatch(rel, pat + "*")
    return fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(Path(rel).name, pat)


def bloquear(mensaje: str):
    print(mensaje, file=sys.stderr)
    sys.exit(2)


def json_salida(obj: dict):
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(0)


def lanzar_indexado():
    """Lanza el indexador en segundo plano (no bloquea). Silencioso ante cualquier error."""
    try:
        import subprocess
        script = raiz() / ".claude" / "skills" / "indice-proyecto" / "scripts" / "indexar.py"
        if not script.exists() or not config()["hooks"].get("indexar_en_segundo_plano", True):
            return False
        subprocess.Popen([sys.executable, str(script), "--segundo-plano", "--si-cambio", "--silencioso"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         cwd=str(raiz()))
        return True
    except Exception:
        return False
