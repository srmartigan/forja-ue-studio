---
name: pulido-nivel
description: Checklist y proceso para el pase de pulido final de un nivel o escena (flujo, ritmo, colisiones, triggers, guardado, audio, texto, rendimiento). Usar cuando se hable de pulir, cerrar o revisar un nivel para la versión final.
---

# Pulido de nivel

Ficha por nivel en `docs/niveles/<nombre-nivel>.md` (copiar `docs/niveles/_plantilla.md`).
Trabajar con el editor (MCP) **en serie**: un agente usando el editor a la vez. Los nombres concretos de
cada herramienta del motor (límite de caída, navegación, streaming…) están en la skill `motor`.

## Orden recomendado
1. Lore y objetivos del nivel claros (con `diseno-juego`).
2. Bloqueo y flujo → 3. Técnico → 4. Iluminación (`artista-tecnico`) → 5. Audio (`sonido`) y FX (`artista-tecnico`) → 6. Texto (`localizacion`) → 7. Rendimiento (`artista-tecnico`) → 8. Pasada final completa.

## Checklist
### Flujo y ritmo
- [ ] El objetivo se entiende sin texto extra en los primeros 30 s
- [ ] Caminos principales guiados por luz/color/composición
- [ ] No hay callejones sin salida sin recompensa o motivo
- [ ] Alternancia tensión/calma; pico de tensión bien colocado
- [ ] Duración del nivel dentro de lo previsto en el GDD

### Técnico
- [ ] Sin huecos para salir del mapa; límite de caída correcto; bloqueos invisibles donde haga falta
- [ ] El jugador no se queda atascado en geometría (probar esquinas, escaleras, puertas)
- [ ] Navegación de la IA (NavMesh) correcta en todo el nivel
- [ ] Triggers: se disparan una vez (o las que toque), también al cargar partida
- [ ] Checkpoints / guardado: cargar desde cada uno funciona y restaura el estado
- [ ] Puertas, llaves, puzles: no se pueden romper con secuencias inesperadas
- [ ] Sin errores ni avisos en el log/consola al cargar y jugar el nivel
- [ ] Carga por zonas (streaming): sin huecos visibles ni tirones al cargar

### Visual y audio
- [ ] Sin texturas por defecto, mallas sin material ni z-fighting visible
- [ ] Iluminación revisada (ver `pase-iluminacion`)
- [ ] Ambiente sonoro continuo; sin silencios no intencionados; volúmenes equilibrados
- [ ] Efectos de interacción con feedback visual y sonoro

### Texto
- [ ] Todos los textos del nivel localizables (sistema del motor) y traducidos
- [ ] Coherentes con la biblia de lore

### Rendimiento
- [ ] Dentro de `docs/rendimiento/presupuestos.md` en el peor punto del nivel
- [ ] Sin tirones al entrar en zonas nuevas

## Entregable
Ficha del nivel actualizada: checklist con ✅/❌, problemas (gravedad S1-S4), cambios aplicados y pendientes de decisión.
