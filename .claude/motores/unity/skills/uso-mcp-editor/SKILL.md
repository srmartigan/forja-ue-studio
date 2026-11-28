---
name: uso-mcp-editor
description: Reglas y procedimiento para controlar el editor de Unity vía MCP de forma segura (crear objetos, modificar escenas y prefabs, leer la consola). Consultar antes de la primera llamada al MCP del editor en una sesión, o cuando una llamada falle.
---

# Usar el editor de Unity vía MCP

Unity no trae de serie un servidor MCP configurado en la plantilla. Hay varios **servidores MCP para Unity**
(de la comunidad y de Unity): se instalan como paquete en el proyecto y se añaden a `.mcp.json` siguiendo
las instrucciones de cada uno. Cuál usar lo decide el Director; anótalo en `docs/decisiones/`.

Sin MCP, los agentes trabajan con archivos (`.cs`, `.uxml`, `.uss`, CSV, JSON) y para todo lo que sea
escenas, prefabs, materiales o ajustes del proyecto **dan instrucciones paso a paso al Director**.

## Reglas
1. **Comprobar** antes de la primera llamada: el editor está abierto, el servidor responde y no hay errores
   de compilación en la consola (con errores de compilación muchas herramientas no funcionan).
2. **Una llamada cada vez y un agente cada vez.** El MCP trabaja en el hilo principal del editor.
3. **Leer antes de escribir**: inspeccionar la escena o el prefab (jerarquía, componentes, valores) y
   describir el cambio antes de hacerlo.
4. **Tras crear o cambiar scripts**, esperar a que Unity recompile (domain reload) antes de usar las clases nuevas.
5. **Guardar** la escena o el prefab después de modificarlo, y decir qué se guardó.
6. **Prefabs**: cambiar el prefab (o una variante), no la instancia de la escena, salvo que se pida un override.
7. Nunca borrar ni renombrar assets sin aprobación (rompe referencias). Mover/renombrar siempre desde el editor.
8. Si una llamada falla: leer la consola del editor, no repetir a ciegas; si el editor no responde, avisar al Director.

## Trabajo típico
- Leer la consola tras compilar o al pulsar Play.
- Crear la jerarquía de un blockout, añadir componentes y ajustar valores serializados.
- Revisar luces, Volumes y ajustes de calidad (solo lectura salvo aprobación).
- Ejecutar los tests del Test Runner y leer los resultados.
