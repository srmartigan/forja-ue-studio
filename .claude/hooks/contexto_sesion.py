#!/usr/bin/env python3
"""SessionStart: añade al contexto de Claude un resumen del proyecto al abrir la sesión."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _comun import config, lanzar_indexado, perfil_motor, raiz  # noqa: E402


def git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=raiz(), capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def resumen_tablero(cfg) -> str:
    """Resumen del tablero (docs/tablero/) para que Claude sepa qué hay en curso al empezar."""
    try:
        import importlib.util
        ruta = raiz() / "herramientas" / "tablero" / "servidor.py"
        if not ruta.exists():
            return ""
        spec = importlib.util.spec_from_file_location("tablero_servidor", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        puerto = cfg.get("tablero", {}).get("puerto", 8765)
        texto = mod.resumen(f"http://localhost:{puerto}")
        if len(texto) > 2500:
            texto = texto[:2500] + "\n… (completo: python herramientas/tablero/servidor.py resumen)"
        return texto
    except Exception:
        return ""


def main():
    try:
        cfg = config()
        if not cfg["hooks"].get("contexto_al_iniciar", True):
            return
        p = cfg.get("proyecto", {})
        perfil = perfil_motor()
        if perfil:
            motor_txt = f"{perfil.get('nombre', '?')} {p.get('version_motor', '')}".strip()
        else:
            motor_txt = "motor sin configurar"
        partes = [
            f"## Contexto del estudio — {p.get('nombre', '?')} ({motor_txt})",
            "Recuerda: el humano es el Director y Diseñador Principal; habla con él en español.",
        ]
        if perfil:
            partes.append("Reglas técnicas del motor: skill `motor` (consúltala antes de tocar el proyecto). "
                          "Si se usa el MCP del editor: es secuencial, nunca dos agentes a la vez.")
        else:
            partes.append("No hay motor configurado: propón al Director ejecutar /adaptar-plantilla "
                          "(detecta Unreal, Unity, Godot o web, o le deja elegir).")
        rama = git("rev-parse", "--abbrev-ref", "HEAD")
        if rama:
            cambios = git("status", "--porcelain")
            n = len([l for l in cambios.splitlines() if l.strip()])
            partes.append(f"Rama: {rama} · archivos con cambios sin commit: {n}")
            log = git("log", "--oneline", "-5")
            if log:
                partes.append("Últimos commits:\n" + log)
        indice = raiz() / ".claude" / "indice" / "INDICE.md"
        lanzado = lanzar_indexado()
        if indice.exists():
            partes.append("Índice del proyecto: .claude/indice/INDICE.md · buscar con "
                          "`python .claude/skills/indice-proyecto/scripts/buscar.py <término>` antes de usar Grep/Glob."
                          + (" (actualizándose en segundo plano)" if lanzado else ""))
        elif lanzado:
            partes.append("Índice del proyecto: generándose en segundo plano por primera vez (.claude/indice/).")
        estado = raiz() / "docs" / "ESTADO.md"
        if estado.exists():
            texto = estado.read_text(encoding="utf-8", errors="replace")
            if len(texto) > 3000:
                texto = texto[:3000] + "\n… (ver docs/ESTADO.md completo)"
            partes.append("### docs/ESTADO.md\n" + texto)
        partes.append(resumen_tablero(cfg))
        print("\n".join(p for p in partes if p))
    except Exception:
        pass


if __name__ == "__main__":
    main()
