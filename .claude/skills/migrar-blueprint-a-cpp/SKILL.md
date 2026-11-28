---
name: migrar-blueprint-a-cpp
description: Procedimiento para auditar Blueprints y migrar su lógica a C++ (clase base C++ + Blueprint hijo) sin cambiar el comportamiento. Usar cuando se hable de optimizar Blueprints, pasar BP a C++, o cuando el perfilado señale Blueprints en el Game thread.
---

# Migrar Blueprint → C++

## 1. Auditoría (qué merece migrarse)
Puntuar cada Blueprint (vía MCP, solo lectura) con esta tabla:

| Señal | Puntos |
|---|---|
| Usa Event Tick con lógica real | +3 |
| Bucles (ForEach) sobre arrays grandes o por frame | +3 |
| Lo usan muchas instancias a la vez (enemigos, pickups) | +2 |
| Casts / Get All Actors repetidos | +2 |
| Lógica matemática o de estado compleja | +2 |
| Sistema central que otros sistemas usan (inventario, guardado, interacción) | +2 |
| Es secuencia de un nivel concreto / cinemática / ajuste de arte | −3 |
| Cambia a menudo por diseño | −2 |

≥5 → candidato fuerte. 3-4 → solo si el perfilado lo confirma. ≤2 → se queda en Blueprint.

Entregar al Director: `Blueprint | Puntos | Motivo | Esfuerzo (S/M/L) | Ganancia esperada`.

## 2. Ficha del Blueprint (antes de tocar nada)
- Clase padre actual, componentes, variables (tipo, valor por defecto, ¿editable por instancia?).
- Funciones y eventos: entradas, salidas, quién los llama.
- Dispatchers / interfaces implementadas.
- Dónde se usa (niveles, otros BPs) — para no romper referencias.
- Comportamiento observable a conservar (lista de comprobaciones para después).

## 3. Diseño de la clase C++
- Nueva clase `A<Nombre>Base` / `U<Nombre>ComponentBase` que hereda del **mismo padre** que el BP.
- Variables del BP → `UPROPERTY` **con el mismo nombre** si se van a sustituir (evita perder valores
  al reparentar; si coinciden nombre y tipo, el BP hijo puede quedarse con la de C++ tras eliminar la suya).
- Lógica caliente → C++. Ganchos visuales/sonido → `BlueprintImplementableEvent`.
- Lo que diseño quiere poder cambiar → `BlueprintNativeEvent`.
- Dispatchers → `DECLARE_DYNAMIC_MULTICAST_DELEGATE` con `UPROPERTY(BlueprintAssignable)`.

## 4. Implementar y compilar
Seguir `estandares-cpp-ue`. Compilar con `ue-compilar` **con el editor cerrado** si hay headers nuevos.

## 5. Reparentar y limpiar (vía MCP o instrucciones al Director)
1. Hacer copia de seguridad: commit previo en git (el `.uasset` va por LFS).
2. Class Settings → Parent Class → nueva clase C++.
3. Sustituir nodos migrados por llamadas a las funciones C++; borrar variables duplicadas
   (solo tras comprobar que las de C++ tienen los valores correctos).
4. Compilar el Blueprint y corregir avisos.

## 6. Verificar
- Repasar la lista de comprobaciones de la ficha en PIE.
- Medición antes/después (`artista-tecnico`): `stat game`, `stat unit`, o captura de Insights.
- Registrar en `docs/decisiones/` si cambia la arquitectura.
