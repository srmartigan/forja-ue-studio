---
name: reportar-bug
description: Plantilla y proceso para registrar, clasificar, investigar y verificar bugs de un juego (logs, crashes, pasos de reproducción). Usar cuando el Director describa un fallo, pegue un log o pida arreglar un bug.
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
- **Causa probable:**  (archivo, script, asset o sistema)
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
- **Dónde están los logs y crashes** de este motor y los errores típicos: skill `motor` (sección *Logs y errores*).
  Se pueden leer aunque estén en carpetas protegidas.
- Buscar primero errores y excepciones con su pila: la pila indica el archivo y la función.
- Referencias nulas → objeto destruido o aún no inicializado (orden de carga, eventos de inicio).
- Errores que dependen del orden de carga → inicialización vs primer frame, referencias aún no listas.

## Dónde se registran
GitHub Issues (plantilla en `.github/ISSUE_TEMPLATE/bug.yml`) si el repo lo usa; si no, un archivo por bug en `docs/bugs/`.

## Verificar un arreglo
Repetir los pasos, probar casos vecinos, cargar partida guardada si aplica, sin errores nuevos en el log.
