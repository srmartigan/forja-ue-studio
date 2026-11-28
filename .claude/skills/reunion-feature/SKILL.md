---
name: reunion-feature
description: Hacer una reunión del equipo de agentes para definir una feature y crear su plan y sus tickets en el tablero. Usar cuando el Director diga "haz la reunión de F-3", "reunión para la feature X", "planifica esta feature", o cuando haya features en estado "Reunión pedida" en el tablero.
---

# Reunión de feature

Una feature se desarrolla en tres pasos: **reunión → plan aprobado → tickets**. El Director decide; el
equipo propone. Datos del tablero: skill `tablero-tickets`.

## 1. Preparar
- Lee la feature en el tablero (nombre, objetivo, plan y acta previos, tickets que ya tenga).
- Lee `docs/ESTADO.md`, lo relevante de `docs/gdd/` y `docs/lore/`, y busca en el índice lo que ya existe
  en el proyecto relacionado con la feature (`buscar.py`).
- Si el objetivo es ambiguo, haz **antes** 1-3 preguntas concretas al Director.

## 2. Convocar (en paralelo)
- Elige solo los agentes que la feature toca. Casi siempre `diseno-juego`; los demás según el caso
  (`programador`, `artista-3d`, `artista-tecnico`, `diseno-niveles`, `sonido`, `localizacion`, `marketing`).
- Lánzalos **a la vez**, con la misma información (objetivo, contexto, lo que ya existe) y esta petición:
  > Reunión de la feature F-N «nombre». Desde tu rol, responde en español y breve:
  > 1. Qué entiendes que hay que hacer en tu área (alcance).
  > 2. Preguntas o decisiones que necesitas del Director.
  > 3. Riesgos y dependencias con otras áreas.
  > 4. Tickets propuestos: título · descripción · criterio de hecho comprobable · prioridad · tamaño (S/M/L) · depende de.
  > Esto es solo una propuesta: no edites archivos ni uses el MCP de Unreal.
- En la reunión **nadie usa el MCP de Unreal ni modifica archivos**, así que pueden ir en paralelo.

## 3. Consolidar
Junta las respuestas en una propuesta para el Director:
```
## Reunión F-N — <nombre>
Participantes: ...
### Alcance acordado (y lo que queda fuera)
### Decisiones que necesita el Director   (con opciones)
### Riesgos
### Orden de trabajo  (fases o hitos)
### Tickets propuestos
| # | Ticket | Agente | Prioridad | Tamaño | Depende de | Criterio de hecho |
```
- Elimina duplicados, parte los tickets grandes (que cada uno quepa en 1-2 sesiones de trabajo) y
  ordénalos por dependencias.
- Señala lo que requiere aprobación según `CLAUDE.md` (canon, diseño jugable, borrar assets…).

## 4. Aprobar y escribir
- Presenta la propuesta y **espera el visto bueno del Director** (puede cambiar tickets).
- Con el visto bueno, escribe en `docs/tablero/` (formato en la skill `tablero-tickets`):
  - Feature: `plan` = alcance + orden de trabajo + riesgos; `acta` = participantes + decisiones del Director;
    `estado` = `planificada`.
  - Tickets: en `por-hacer` los de la primera fase y en `backlog` el resto, con `agente`, `prioridad`,
    `tipo`, `criterio`, `feature` y `creadoPor: "claude"`.
- Si la feature cambia diseño o canon, guarda la decisión en `docs/decisiones/` (ADR).
- Actualiza `docs/ESTADO.md` (sprint actual = tickets en `por-hacer`).

## 5. Desarrollar
Al empezar el primer ticket, la feature pasa a `en-desarrollo` y se crea la rama `feature/<slug>`.
Luego cada ticket sigue el flujo de la skill `tablero-tickets`.
