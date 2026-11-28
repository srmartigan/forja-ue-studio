---
name: biblia-lore
description: Mantener y auditar la biblia de lore del juego (canon, personajes, cronología, lugares, misterios) y revisar la coherencia de la historia entre niveles y textos. Usar cuando se hable de historia, lore, guion, personajes, diálogos, notas o "que la historia tenga sentido".
---

# Biblia de lore

## Archivos (en `docs/lore/`)
| Archivo | Contenido |
|---|---|
| `biblia.md` | Premisa, tono, reglas del mundo (qué es posible y qué no), la "verdad" completa de la historia |
| `personajes.md` | Ficha por personaje: quién es, qué quiere, qué oculta, qué sabe el jugador y cuándo |
| `cronologia.md` | Hechos en orden: pasado del mundo + lo que ocurre durante el juego |
| `revelaciones.md` | Qué descubre el jugador en cada nivel (orden de revelación) |
| `preguntas-abiertas.md` | Dudas y contradicciones pendientes de decisión del Director |

Cada hecho de la biblia lleva estado: **[CANON]** (aprobado por el Director) o **[PROPUESTA]**.

## Auditoría de coherencia (paso a paso)
1. Si la biblia está vacía, **reconstruirla** primero desde las fuentes (textos del juego —dónde están: skill
   `motor`—, textos en el código, GDD, notas del Director) marcando todo como [PROPUESTA] y pedir al Director que confirme.
2. Extraer de cada fuente los **hechos** (quién, qué, cuándo, dónde) con referencia al origen.
3. Cruzar hechos contra la biblia y entre sí. Tipos de problema:
   - **Contradicción** — dos fuentes dicen cosas incompatibles.
   - **Hueco** — algo se plantea y nunca se explica / alguien desaparece sin motivo.
   - **Revelación prematura** — el jugador recibe una pista antes de lo previsto en `revelaciones.md`.
   - **Motivación débil** — un personaje actúa sin razón comprensible.
   - **Regla rota** — algo contradice las reglas del mundo.
4. Para cada problema, 2-3 **opciones** con coste: (a) solo texto, (b) cambiar/añadir una nota o
   diálogo, (c) cambiar nivel o cinemática.

## Formato del informe
```
### [Contradicción] El año del incendio
- Fuente A: nota del sótano (Nivel 2) dice 1987  — clave `Notes,Basement_03`
- Fuente B: diálogo del recepcionista (Nivel 4) dice 1992 — clave `Dialog,Receptionist_12`
- Opciones: (a) unificar a 1987 en el diálogo [solo texto] · (b) ...
- Recomendación: (a), porque ...
```
Las decisiones del Director pasan a la biblia como [CANON] y los textos a cambiar se entregan a `localizacion`.

## Consejos para juegos de terror
- El misterio funciona si las pistas son **justas**: al final, el jugador debe poder reinterpretar lo visto.
- Decidir qué queda ambiguo **a propósito** y anotarlo en la biblia como ambigüedad intencionada (no es un hueco).
- Las notas/diarios deben tener una voz distinta por autor.
