---
name: perfilado-rendimiento
description: Cómo medir y analizar el rendimiento de un juego en Unity (Profiler, Frame Debugger, Memory Profiler, Profile Analyzer, Rendering Debugger) y encontrar cuellos de botella de CPU, GPU, memoria y carga. Usar cuando se hable de FPS, tirones, ms, optimización, memoria, GC o tiempos de carga.
---

# Perfilado de rendimiento (Unity)

Objetivos en `docs/rendimiento/presupuestos.md`. **Primero medir, luego tocar**: cada cambio con un
número antes y otro después, en las mismas condiciones (misma escena, mismo punto, misma calidad).

## 1. Medir donde cuenta
- El editor añade coste: las medidas buenas son en una **Development Build** con *Autoconnect Profiler*,
  en la máquina de referencia (`studio.config.json → rendimiento`). En el editor, solo para orientarse.
- Repetir la medición varias veces y quedarse con la mediana del tramo representativo.

## 2. ¿Qué limita? (Profiler → CPU Usage, vista Timeline)
| Señal | Significa | Dónde mirar |
|---|---|---|
| Hilo principal lleno de scripts (`Update`, `FixedUpdate`, `Physics`) | CPU de juego | Hierarchy ordenada por *Self ms*; `GC.Alloc` |
| `Gfx.WaitForPresent` / `Gfx.WaitForGPU` alto | **GPU** | Frame Debugger, Rendering Debugger, módulo GPU |
| Render thread / `Camera.Render` alto | Envío de dibujado | Draw calls, batches, SetPass calls (módulo Rendering) |
| Picos aislados | Tirones | Instanciar, cargar escenas/assets, GC, compilación de shaders |
| `GC.Collect` periódico | Basura en memoria | Columna *GC Alloc*: asignaciones por frame |

**Deep Profile** solo de forma puntual (multiplica el coste). Para medir un bloque propio:
`ProfilerMarker` en código, o `ProfilerRecorder` para leer métricas desde el juego.

## 3. Arreglos habituales
- **CPU**: cachear `GetComponent`/`Find`/`Camera.main`, quitar trabajo de `Update` (eventos, temporizadores),
  pools en vez de `Instantiate`/`Destroy`, cero asignaciones por frame, física con menos colisionadores y capas bien configuradas.
- **Dibujado**: SRP Batcher (URP/HDRP), GPU Instancing, static batching, atlas de sprites, menos materiales distintos, LOD Group, occlusion culling.
- **GPU**: sombras (distancia, cascadas, resolución), número de luces por objeto, transparencias superpuestas,
  post-proceso, resolución de render (escalado), shaders caros.
- **Memoria y carga**: compresión e importación de texturas (Max Size, mipmaps), audio en streaming para música,
  Addressables en vez de referencias que cargan medio juego, Memory Profiler para ver qué ocupa.

## 4. Herramientas
- **Profiler** (Window → Analysis → Profiler) · **Profile Analyzer** (comparar capturas antes/después)
- **Frame Debugger** (qué se dibuja y por qué no se agrupa) · **Rendering Debugger** (URP/HDRP)
- **Memory Profiler** (paquete) para capturas de memoria · **Stats** del Game view para una idea rápida.
- Vía MCP se pueden abrir ventanas y leer valores; las capturas `.data` las guarda el Director o el MCP.

## 5. Informe
`docs/rendimiento/informe-<fecha>-<escena>.md`: situación medida (FPS, ms CPU/GPU, GC Alloc/frame, memoria),
causa probable, cambios propuestos ordenados por impacto/esfuerzo, qué necesita aprobación (p. ej. bajar
calidad visual) y medición final.
