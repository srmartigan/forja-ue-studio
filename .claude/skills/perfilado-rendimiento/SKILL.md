---
name: perfilado-rendimiento
description: Cómo medir y analizar el rendimiento de un juego en Unreal Engine 5 (stat unit, CSV Profiler, Unreal Insights, memreport) y resumir capturas CSV con un script. Usar cuando se hable de FPS, tirones, ms, optimización, memoria o tiempos de carga.
---

# Perfilar rendimiento

## Reglas
- Medir siempre en las mismas condiciones: mismo punto del nivel, misma resolución y calidad.
- **No medir en el editor para conclusiones finales**: usar `Standalone Game` o una build
  `Development` empaquetada. El editor sirve para diagnóstico rápido.
- Comparar contra `docs/rendimiento/presupuestos.md`.

## Comandos de consola útiles
| Comando | Para qué |
|---|---|
| `stat fps`, `stat unit` | FPS y ms de Game / Draw / GPU — el mayor es el cuello de botella |
| `stat unitgraph` | Ver picos (tirones) en el tiempo |
| `stat game` | Coste de Tick, Blueprints, IA |
| `stat gpu` / `profilegpu` | Coste por pase de GPU (Lumen, sombras, translúcidos, post) |
| `stat scenerendering` | Draw calls, primitivas |
| `stat streaming` / `memreport -full` | Texturas y memoria |
| `t.MaxFPS 0` / `r.VSync 0` | Quitar límites al medir |
| `csvprofile start` / `csvprofile stop` | Graba CSV en `Saved/Profiling/CSV/` |
| `trace.start default,cpu,gpu,frame,bookmark` | Captura para Unreal Insights (`.utrace`) |

## Resumir una captura CSV
```bash
python .claude/skills/perfilado-rendimiento/scripts/csv_resumen.py Saved/Profiling/CSV/<archivo>.csv
python .claude/skills/perfilado-rendimiento/scripts/csv_resumen.py <archivo>.csv --objetivo-fps 60 --top 15
```
Saca media, p95, p99 y máximo de FrameTime, GameThread, RenderThread y GPU, % de frames fuera de
presupuesto, y las estadísticas más costosas.

## Pistas por hilo
- **Game**: Tick de muchos actores, Blueprints con bucles, IA (BehaviorTree/EQS cada frame), física, GC (picos periódicos → `gc.TimeBetweenPurgingPendingKillObjects`, pooling).
- **Draw/RHI**: muchos actores únicos → instancing (ISM/HISM), HLOD, merge de mallas; World Partition / culling.
- **GPU**: Lumen (calidad, `r.Lumen.*`), Virtual Shadow Maps con muchas luces que proyectan sombra, niebla volumétrica, translúcidos superpuestos, resolución → TSR/escalado.
- **Tirones al entrar en zonas**: carga síncrona de assets, compilación de shaders (PSO caching), streaming.

## Informe
Guardar en `docs/rendimiento/informe-<AAAA-MM-DD>-<nivel>.md`: condiciones, números, causa, cambios propuestos por impacto/esfuerzo, resultado tras aplicar.
