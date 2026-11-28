---
name: adaptar-plantilla
description: Adapta la plantilla del estudio a un proyecto concreto de Unreal - detecta .uproject, módulos, versión del motor, idiomas y estado, rellena studio.config.json y CLAUDE.md, y crea la primera versión de docs/ESTADO.md. Usar justo después de instalar la plantilla en un proyecto, o cuando el Director diga "configura el proyecto" o "/adaptar-plantilla".
---

# Adaptar la plantilla a este proyecto

Hazlo en este orden y enseña al Director lo detectado antes de escribir nada definitivo.

1. **Detectar**
   - `*.uproject` en la raíz → nombre, `EngineAssociation` (versión), módulos y plugins.
   - `Source/*/` → módulos C++ (si no hay `Source/`, el proyecto es solo Blueprint: avisar de que
     para migrar a C++ hay que añadir una clase C++ desde el editor primero).
   - `Content/Localization/` → idiomas existentes.
   - `Config/DefaultEngine.ini` → RHI, Lumen/Nanite, ajustes relevantes.
   - Número aproximado de niveles: `Content/**/*.umap` (solo contar, no abrir).
   - `git status`, ramas, si hay Git LFS (`git lfs ls-files | head`).
   - MCP: ¿responde el servidor de `.mcp.json`?
2. **Preguntar** al Director lo que no se puede detectar: género y tono, plataformas, FPS objetivo,
   PC de referencia, estado y prioridades de esta fase, ruta del motor si no es la estándar.
3. **Escribir**
   - `studio.config.json` con lo detectado y respondido.
   - Sección 8 de `CLAUDE.md` ("Específico de este proyecto").
   - `docs/ESTADO.md` con la foto actual.
   - Un archivo por nivel en `docs/niveles/` a partir de `_plantilla.md` (solo nombre y ruta).
4. **Indexar**: `python .claude/skills/indice-proyecto/scripts/indexar.py` y pedir al Director que ejecute
   `exportar_desde_editor.py` en el editor (o hacerlo vía MCP) para tener los Blueprints.
5. **Comprobar**
   - `python .claude/skills/ue-compilar/scripts/build.py --dry-run` muestra rutas correctas.
   - Si hay Source/, compilar una vez.
6. **Tablero**: comprobar que arranca (`python herramientas/tablero/servidor.py estado`) y que `docs/tablero/`
   existe; si el puerto 8765 está ocupado, cambiar `tablero.puerto` (skill `tablero-tickets`).
7. **Proponer** el primer sprint con `planificar-sprint`.

Si el proyecto no es de Unreal (p. ej. Godot o Unity), avisar: los agentes de producción, lore,
localización y QA sirven, pero las skills técnicas de UE hay que sustituirlas.
