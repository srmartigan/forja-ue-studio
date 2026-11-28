---
name: adaptar-plantilla
description: Configura la plantilla del estudio para este proyecto - detecta el motor (Unreal, Unity, Godot o web) o deja que el Director lo elija si el proyecto es nuevo, activa su perfil, rellena studio.config.json y CLAUDE.md y crea la primera versión de docs/ESTADO.md. Usar justo después de instalar la plantilla, cuando no hay motor configurado, o cuando el Director diga "configura el proyecto", "cambia de motor" o "/adaptar-plantilla".
---

# Adaptar la plantilla a este proyecto

Hazlo en este orden y enseña al Director lo detectado antes de escribir nada definitivo.

## 1. Motor
```bash
python .claude/motores/motor.py detectar     # ¿qué motor usa este proyecto?
python .claude/motores/motor.py lista        # perfiles disponibles
```
- **Proyecto existente**: la detección mira `*.uproject` (Unreal), `ProjectSettings/ProjectVersion.txt`
  + `Assets/` (Unity), `project.godot` (Godot) o `package.json` con Phaser/Three.js/Babylon/PixiJS… (web).
  Enseña al Director lo detectado (motor, versión, nombre) y confírmalo.
- **Proyecto nuevo** (no detecta nada): pregunta al Director qué motor quiere usar, con las opciones que
  salen en `lista`. Si elige uno sin perfil todavía, díselo: los agentes de producción, diseño, lore,
  localización y marketing sirven, pero las skills técnicas habría que escribirlas.
- **Activar** el perfil (copia las skills técnicas del motor y ajusta protección de archivos, `.gitignore`,
  `.gitattributes` y `.mcp.json`; no borra nada del usuario):
  ```bash
  python .claude/motores/motor.py activar auto --dry-run   # o: activar unity --dry-run
  python .claude/motores/motor.py activar auto
  ```
- Tras activar, **lee la skill `motor`** del perfil: a partir de aquí manda ella para todo lo técnico.
- Cambiar de motor más adelante es repetir `activar <otro>`: las skills del motor anterior se retiran y
  el tablero y los documentos no se tocan.

## 2. Detectar el resto (según la skill `motor`)
- Código: módulos/ensamblados/carpetas de scripts y si el proyecto tiene código o solo lógica visual.
- Idiomas existentes y dónde están los textos (ajustar `idiomas.ruta_localizacion`).
- Configuración global relevante (render, calidad, plataformas).
- Número aproximado de niveles/escenas (solo contar, no abrir).
- `git status`, ramas, si hay Git LFS (`git lfs ls-files | head`).
- Editor vía MCP: ¿hay un servidor en `.mcp.json` y responde? (skill `uso-mcp-editor`).

## 3. Preguntar al Director
Lo que no se puede detectar: género y tono, plataformas, FPS objetivo, PC de referencia, estado y
prioridades de esta fase, ruta del editor/motor si no es la estándar.

## 4. Escribir
- `studio.config.json` con lo detectado y respondido.
- Sección 8 de `CLAUDE.md` ("Específico de este proyecto"), incluido el motor y su versión.
- `docs/ESTADO.md` con la foto actual.
- Un archivo por nivel/escena principal en `docs/niveles/` a partir de `_plantilla.md` (solo nombre y ruta).

## 5. Indexar y comprobar
- `python .claude/skills/indice-proyecto/scripts/indexar.py` (en Unreal, pedir además `exportar_desde_editor.py`).
- Skill `compilar`: comprobar que encuentra el motor (modo simulación si lo tiene) y, si hay código, compilar una vez.
- Tablero: `python herramientas/tablero/servidor.py estado`; si el puerto 8765 está ocupado, cambiar
  `tablero.puerto` (skill `tablero-tickets`).

## 6. Proponer
El primer sprint con `planificar-sprint`, o la primera feature para una reunión (`reunion-feature`).
