#!/usr/bin/env python3
"""SessionStart / SessionEnd: arranca y cierra el tablero local (servidor + ventana).

  python tablero_sesion.py inicio   → registra la sesión, arranca el servidor si hace falta y,
                                      en el primer arranque (source=startup/resume), abre la ventana.
  python tablero_sesion.py fin      → quita la sesión; si no quedan sesiones, cierra servidor y ventana.

Con varias sesiones de Claude Code abiertas en el proyecto, el tablero sigue vivo hasta que se cierra la última.
Se desactiva con studio.config.json → hooks.tablero_auto = false.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _comun import config, leer_entrada, raiz  # noqa: E402


def main():
    try:
        modo = sys.argv[1] if len(sys.argv) > 1 else ""
        if not config()["hooks"].get("tablero_auto", True):
            return
        servidor = raiz() / "herramientas" / "tablero" / "servidor.py"
        if not servidor.exists():
            return
        datos = leer_entrada()
        sesion = str(datos.get("session_id") or "sin-id")
        if modo == "inicio":
            cmd = [sys.executable, str(servidor), "iniciar", "--sesion", sesion]
            if datos.get("source", "startup") in ("startup", "resume"):
                cmd.append("--abrir")
        elif modo == "fin":
            # /clear cierra una sesión y abre otra al momento: no cerramos el tablero en ese caso.
            if datos.get("reason") == "clear":
                return
            cmd = [sys.executable, str(servidor), "parar", "--sesion", sesion]
        else:
            return
        subprocess.run(cmd, cwd=str(raiz()), capture_output=True, timeout=25,
                       stdin=subprocess.DEVNULL)
    except Exception:
        pass


if __name__ == "__main__":
    main()
