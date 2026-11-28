---
name: reportar-bug
description: Plantilla y proceso para registrar, clasificar, investigar y verificar bugs de un juego en Unreal (logs, crashes, pasos de reproducción). Usar cuando el Director describa un fallo, pegue un log o pida arreglar un bug.
---

# Reportar y gestionar bugs

## Plantilla
```markdown
## [S1|S2|S3|S4] Título corto y concreto
- **Nivel / zona:**
- **Build / rama:**
- **Frecuencia:** siempre | a veces (x/10) | una vez
- **Pasos:**
  1.
  2.
- **Esperado:**
- **Obtenido:**
- **Log / captura:**
- **Causa probable:**  (archivo, Blueprint o sistema)
- **Asignado a:**  (agente)
- **Estado:** nuevo | confirmado | en curso | arreglado | verificado | no se arregla
```

## Gravedad
| | Significado | Ejemplos |
|---|---|---|
| **S1** | Crash, cuelgue, progreso imposible, pérdida de partida | puerta que no abre, crash al cargar |
| **S2** | Mecánica rota con rodeo | enemigo atascado, puzle que se resuelve mal |
| **S3** | Visual/audio/texto incorrecto | texto sin traducir, sonido que no suena |
| **S4** | Cosmético | z-fighting, sombra rara |

## Investigar
- Log del editor/juego: `Saved/Logs/<Proyecto>.log` → buscar `Error`, `Warning`, `Ensure`, `Fatal`, `Accessed None`.
- Crash: `Saved/Crashes/<carpeta>/` → `CrashContext.runtime-xml` y el `.log`; la pila indica la función.
- `Accessed None trying to read property X` → Blueprint usando una referencia nula (falta `IsValid`).
- Errores que dependen del orden de carga → `BeginPlay` vs constructor, referencias aún no inicializadas.

## Dónde se registran
GitHub Issues (plantilla en `.github/ISSUE_TEMPLATE/bug.yml`) si el repo lo usa; si no, un archivo por bug en `docs/bugs/`.

## Verificar un arreglo
Repetir los pasos, probar casos vecinos, cargar partida guardada si aplica, sin errores nuevos en el log.
