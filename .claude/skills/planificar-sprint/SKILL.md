---
name: planificar-sprint
description: Planificar un sprint o una fase del proyecto (backlog priorizado, tareas por agente, dependencias, criterios de hecho) y generar informes de estado. Usar cuando el Director pregunte qué hacer ahora, cómo vamos, o quiera organizar la siguiente fase.
---

# Planificar sprint

1. Leer `docs/ESTADO.md`, issues abiertos, `docs/lore/preguntas-abiertas.md`, informes de rendimiento recientes.
2. Preguntar al Director (si no lo ha dicho) el **objetivo del sprint** en una frase y su duración.
3. Construir el backlog con la prioridad del agente `diseno-juego`.
4. Partir cada tarea hasta que quepa en 1-2 sesiones de trabajo y tenga criterio de "hecho" medible.
5. Marcar dependencias y las tareas que **usan el MCP** (no se paralelizan entre sí).
6. Marcar qué necesita aprobación del Director.
7. Escribir el plan en `docs/ESTADO.md` (sección "Sprint actual") y reflejarlo en el tablero: los tickets
   del sprint en «Por hacer» (skill `tablero-tickets`). Las features sin definir pasan por `reunion-feature`.

## Fases típicas para llegar a versión final
1. **Congelar contenido** — no entran mecánicas nuevas.
2. **Historia** — biblia de lore cerrada, textos definitivos.
3. **Bugs S1/S2 a cero.**
4. **Localización** — textos definitivos traducidos y revisados.
5. **Rendimiento** — todos los niveles dentro del presupuesto.
6. **Pulido** — iluminación, audio, niveles.
7. **Release** — `checklist-release`.

## Informe de estado
Hecho · En curso · Bloqueado · Decisiones que necesita el Director (con opciones). Máximo 15 líneas.
