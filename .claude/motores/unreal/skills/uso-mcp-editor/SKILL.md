---
name: uso-mcp-editor
description: Reglas y procedimiento para usar el MCP de Unreal Engine (control del editor) de forma segura. Consultar antes de la primera llamada al MCP en una sesión, o cuando una llamada al MCP falle.
---

# Usar el MCP de Unreal

El MCP oficial de Unreal (plugin "Unreal MCP" de Epic) corre **dentro del editor** y escucha por
HTTP local (por defecto `http://127.0.0.1:8000/mcp`, configurado en `.mcp.json`). Si el proyecto usa
otro servidor MCP de la comunidad, cambia `.mcp.json`; estas reglas siguen valiendo.

## Reglas
1. **Secuencial.** El servidor ejecuta las herramientas en el hilo del juego, una detrás de otra.
   No lances llamadas solapadas ni dos agentes usando el MCP a la vez.
2. **Antes de empezar**: comprueba que el servidor responde con una llamada de solo lectura
   (listar herramientas o consultar el nivel abierto). Si no responde → avisa al Director: el editor
   debe estar abierto y el plugin activo.
3. **Leer antes de escribir.** Inspecciona el estado (actores, propiedades, valores) antes de cambiarlo
   y anota el valor anterior para poder deshacer.
4. **Cambios destructivos** (borrar actores/assets, renombrar, mover muchos actores, guardar todo)
   → solo con aprobación del Director.
5. **Guardar**: tras cambios aprobados, guarda solo los paquetes tocados, no "Save All".
6. **PIE (Play In Editor)**: para probar, inicia PIE, ejecuta la prueba, recoge logs y **para PIE**
   antes de seguir editando.
7. Si una herramienta del MCP no existe para lo que necesitas, no improvises con Python del editor
   sin decirlo: propón el script al Director primero.

## Generar la configuración
En el editor: consola → `ModelContextProtocol.GenerateClientConfig` (o `... All` para varios clientes).
Copia el resultado en `.mcp.json` si difiere del que trae la plantilla.

## Si algo falla
- Timeout → el editor puede estar compilando shaders o cargando; espera y reintenta **una** vez.
- Error de herramienta → lee el mensaje, revisa los parámetros, no repitas la misma llamada a ciegas.
