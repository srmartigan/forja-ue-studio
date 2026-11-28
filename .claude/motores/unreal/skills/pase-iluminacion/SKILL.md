---
name: pase-iluminacion
description: Proceso para el pase de iluminación de un nivel en UE5 (Lumen, sombras, exposición, niebla, post-proceso) equilibrando atmósfera, legibilidad y rendimiento. Usar cuando se hable de iluminación, luces, oscuridad, exposición, Lumen o atmósfera.
---

# Pase de iluminación (UE5)

## 1. Inventario (solo lectura, vía MCP)
- Luces por tipo (Directional, Point, Spot, Rect, Sky) y movilidad (Static/Stationary/Movable).
- Cuántas proyectan sombra, radios de atenuación, intensidades y temperatura de color.
- PostProcessVolumes: exposición (min/max EV100 o manual), bloom, grading, viñeta, grano.
- Niebla: Exponential Height Fog, volumétrica, Sky Atmosphere.
- Lumen: método de GI y reflejos, calidad, distancia.

## 2. Diagnóstico
- **Exposición automática** en juegos oscuros suele "levantar" la oscuridad y romper el tono →
  fijar rangos estrechos o exposición manual por zona.
- **Legibilidad**: el camino y los objetos interactivos deben distinguirse (luz de acento, rim light, emisivos sutiles).
- **Fuentes motivadas**: cada luz debería justificarse (lámpara, ventana, linterna).
- **Consistencia** entre niveles: mismos rangos de exposición y grading base (usar un LUT o ajustes compartidos).
- **Coste**: luces Movable con sombra solapadas, radios enormes, Rect Lights con sombra, muchas luces con niebla volumétrica activada.

## 3. Propuesta
Tabla: `Actor | Propiedad | Actual | Propuesto | Motivo (atmósfera/legibilidad/rendimiento)`.
Esperar aprobación del Director para cambios de aspecto; los de rendimiento sin cambio visual apreciable se pueden aplicar informando.

## 4. Aplicar y medir
- Cambios uno a uno vía MCP; anotar valores anteriores para poder revertir.
- Medir GPU antes/después (`stat gpu`, `profilegpu`) con `artista-tecnico`.
- Revisar con `r.Lumen` / vistas de depuración (Lit, Lighting Only, Light Complexity).

## Valores de referencia útiles
- Luces pequeñas decorativas: sin sombra, radio ajustado al espacio.
- Linterna del jugador: Spot Movable con sombra, la única luz "cara" que se permite siempre.
- Vista *Light Complexity* en verde/azul en la mayoría del nivel.
