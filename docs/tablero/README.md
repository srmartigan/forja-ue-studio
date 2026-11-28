# Tablero de features y tickets

Aquí se guardan los datos del tablero (lo crea y lo usa `herramientas/tablero/servidor.py`):

```
features/F-001.md            una feature: cabecera con campos + secciones Objetivo / Plan / Acta de la reunión
tickets/T-0001.json          un ticket: columna, agente, prioridad, criterio de hecho, tareas, imágenes…
adjuntos/T-0001/01-xxx.png   imágenes adjuntas a un ticket
```

Las carpetas se crean solas al arrancar el tablero. Todo son archivos de texto (salvo las imágenes,
que van por Git LFS), así que se versionan con git y Claude y los agentes los leen directamente.

Formato completo y flujo de trabajo: skill `.claude/skills/tablero-tickets/SKILL.md`.
