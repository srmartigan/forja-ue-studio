---
name: ue-compilar
description: Compila el proyecto de Unreal Engine (target Editor o Game) con UnrealBuildTool y resume los errores. Usar después de cualquier cambio en C++ (Source/), al migrar Blueprints, o cuando el Director pida "compila" o "¿compila?".
---

# Compilar el proyecto

El script lee `studio.config.json` (ruta del motor, `.uproject`, plataforma, configuración).

```bash
python .claude/skills/ue-compilar/scripts/build.py            # Editor, Development
python .claude/skills/ue-compilar/scripts/build.py --game     # target del juego
python .claude/skills/ue-compilar/scripts/build.py --regenerar # regenera archivos de proyecto
```
(En Windows puede ser `py` en lugar de `python`.)

Devuelve código 0 si compila. Imprime solo errores y avisos agrupados por archivo; el log completo
queda en `Saved/Logs/claude-build.log`.

## Si falla
1. **"Live Coding is active"** → el editor está abierto con Live Coding. Opciones: pedir al Director
   que pulse `Ctrl+Alt+F11` en el editor (compila con Live Coding), usar el MCP si expone compilación,
   o cerrar el editor y repetir. Cambios en `.h` (nuevas `UPROPERTY`, clases nuevas) **requieren
   cerrar el editor** y compilar completo: Live Coding no los aplica bien.
2. **Errores de C++** → arréglalos empezando por el **primero** (los siguientes suelen ser consecuencia).
3. **`.generated.h` / UHT** → revisa macros `UCLASS/USTRUCT/UENUM`, `GENERATED_BODY()` y que
   `#include "X.generated.h"` sea el último include.
4. **Enlazado (LNK2019 / undefined symbol)** → falta un módulo en `*.Build.cs`
   (`PublicDependencyModuleNames`) o falta el `MODULENAME_API` en la clase.
5. No digas que algo está terminado hasta que compile.
