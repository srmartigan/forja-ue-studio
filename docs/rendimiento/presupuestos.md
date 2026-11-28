# Presupuestos de rendimiento

Ajustar a `studio.config.json → rendimiento`.

## Objetivo
- **FPS:** 60 (16,6 ms por frame) en la plataforma de referencia
- **Plataforma de referencia:** PC gama media
- **Resolución / calidad de referencia:** 1080p, calidad Alta

## Reparto por frame (60 FPS)
| Hilo | Presupuesto |
|---|---|
| Game thread | ≤ 10 ms |
| Draw / Render thread | ≤ 10 ms |
| GPU | ≤ 14 ms |
| Frame total | ≤ 16,6 ms |

## Otros límites
- Tirones: ningún frame > 50 ms durante el juego normal (fuera de pantallas de carga)
- Memoria: ≤ X GB RAM, ≤ Y GB VRAM
- Carga de un nivel: ≤ Z s en SSD

## Mediciones por nivel
| Nivel | Fecha | FPS medio | 1% low | Hilo limitante | ¿Cumple? |
|---|---|---|---|---|---|
