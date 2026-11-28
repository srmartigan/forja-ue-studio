---
name: pase-iluminacion
description: Proceso para el pase de iluminación de una escena en Unity (URP, HDRP o Built-in - luces baked/mixed/realtime, lightmaps, Light Probes o Adaptive Probe Volumes, Reflection Probes, Volumes de post-proceso, exposición, sombras) equilibrando atmósfera, legibilidad y rendimiento. Usar cuando se hable de iluminación, luces, oscuridad, exposición o atmósfera.
---

# Pase de iluminación (Unity)

Mira primero `studio.config.json → motor.render_pipeline`: **URP**, **HDRP** o **Built-in** cambian las herramientas.

## Objetivos
1. **Atmósfera** acorde al tono del juego (fuentes de luz motivadas, contraste intencionado).
2. **Legibilidad**: el camino y lo interactivo se ven siempre, aunque la escena sea oscura.
3. **Consistencia** entre escenas: exposición, temperatura de color, grading.
4. **Coste**: dentro de `docs/rendimiento/presupuestos.md`.

## Proceso
1. **Inventario** (vía MCP, solo lectura): luces por tipo y modo (*Realtime / Mixed / Baked*), cuántas
   proyectan sombra, rangos e intensidades; Lighting Settings (lightmapper, resolución, modo de iluminación
   mixta); probes (Light Probe Groups o **Adaptive Probe Volumes** en Unity 6); Reflection Probes; Volumes
   de post-proceso (Tonemapping, Bloom, Color Adjustments, Exposure en HDRP); calidad de sombras.
2. **Base**: cielo/ambiente y luz principal → luces de relleno motivadas → acentos para guiar al jugador.
3. **Iluminación estática horneada** donde la escena no cambia (más barata y bonita); *Mixed* o *Realtime*
   solo para lo que se mueve o cambia. Objetos dinámicos iluminados con probes.
4. **Post-proceso** con Volumes globales y locales; un perfil por ambiente para mantener la coherencia.
5. **Propuesta** al Director: `objeto → propiedad → valor actual → propuesto → motivo`, con capturas antes/después.
6. Aplicar **solo lo aprobado**, una llamada MCP cada vez, y volver a hornear (*Generate Lighting*) si cambia lo estático.

## Coste (medir con el Profiler y el Frame Debugger, skill `perfilado-rendimiento`)
- **URP**: límite de luces por objeto (Forward) o Forward+ para muchas luces; sombras de luces adicionales caras.
- **HDRP**: sombras de área y volumétricos caros; ajustar con los Frame Settings de la cámara.
- Distancia y cascadas de sombra, resolución de lightmaps, número y resolución de Reflection Probes, transparencias superpuestas.

Nunca cambiar el **render pipeline**, los Quality Settings ni los Graphics Settings sin aprobación: afectan a todo el juego.
