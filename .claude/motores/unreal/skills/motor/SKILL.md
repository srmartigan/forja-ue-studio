---
name: motor
description: Reglas técnicas del motor de este proyecto (Unreal Engine 5) - carpetas, archivos que no se tocan, lenguaje y estándar de código, cómo compilar, editor vía MCP, logs, localización y equivalencias para cada rol. Consultar SIEMPRE antes de tocar el proyecto o de proponer trabajo técnico.
---

# Motor del proyecto: Unreal Engine 5

Los datos concretos (versión, ruta del motor, `.uproject`, módulo) están en `studio.config.json`.

## Carpetas
| Carpeta | Qué es | ¿Se edita? |
|---|---|---|
| `Source/` | C++ del juego (un módulo por carpeta) | Sí, siguiendo `estandares-codigo` |
| `Content/` | Assets (`.uasset`, `.umap`) | **No como texto**: vía MCP o el Director |
| `Config/` | `.ini` del proyecto | Con aprobación del Director (afecta a todo el juego) |
| `Plugins/` | Plugins del proyecto | Su `Source/` sí; su `Content/` no |
| `Binaries/` `Intermediate/` `Saved/` `DerivedDataCache/` | Generados por el motor | **Nunca** (`Saved/Logs` se puede leer) |

## Reglas no negociables
- **Nunca editar binarios** (`.uasset`, `.umap`…) con herramientas de texto: un hook lo bloquea.
  Los assets se tocan **solo** a través del MCP de Unreal o se le pide al Director.
- **El MCP de Unreal ejecuta en el hilo del juego, en serie.** Nunca dos agentes usando el MCP a la vez.
  Antes de usarlo, comprobar que el editor está abierto y responde (skill `uso-mcp-editor`).
- **C++** según `estandares-codigo`: prefijos U/A/F/E/I/T, `TObjectPtr` + `UPROPERTY` para punteros a
  UObject, `.generated.h` siempre el último include, nada de `new` con UObjects.
- **Texto para el jugador** → `FText` localizable (`LOCTEXT`/`NSLOCTEXT` o String Tables), nunca `FString` a pelo.
- **Después de editar C++, compilar** (skill `compilar`) antes de dar la tarea por terminada.
- Valores de diseño en `UPROPERTY(EditDefaultsOnly)`, DataTables o Curve Tables, no en el código.

## Equivalencias por rol
| Rol | En Unreal se usa… |
|---|---|
| Lógica de juego | C++ (`Source/`) + Blueprints hijos para contenido y ajustes; pasar a C++ la lógica caliente (`migrar-blueprint-a-cpp`) |
| Datos de diseño | DataTables y Curve Tables (exportables a CSV), Data Assets |
| Input | Enhanced Input (`IA_` acciones, `IMC_` contextos) |
| UI | UMG (`WBP_`), Common UI |
| Materiales y shaders | Material Editor (`M_` maestro → `MI_` instancias), Custom Depth/Stencil para resaltados |
| VFX | Niagara (`NS_`) |
| Iluminación | Lumen, Virtual Shadow Maps, Post Process Volumes (`pase-iluminacion`) |
| Mallas | Nanite para estáticas densas; LODs para el resto; colisión `UCX_` |
| Audio | MetaSounds (`MS_`), Sound Classes/Submixes, atenuación (`ATT_`), concurrencia (`SCON_`) |
| Niveles | World Partition / subniveles, NavMesh, volúmenes de bloqueo, `KillZ` |
| Animación | Animation Blueprints (`ABP_`), Montages, Anim Notifies para sincronizar sonido y efectos |
| Guardado | `USaveGame` + subsistemas |
| Rendimiento | `stat unit`, CSV Profiler, Unreal Insights (`perfilado-rendimiento`) |
| Build | UnrealBuildTool / RunUAT (`compilar`, `checklist-release`) |

## Nombres de assets
`BP_` Blueprint · `WBP_` widget · `SM_` malla estática · `SK_` esquelética · `T_` textura (`_D`/`_N`/`_ORM`) ·
`M_` material · `MI_` instancia · `NS_` Niagara · `MS_` MetaSound · `SW_` Sound Wave · `DT_` DataTable ·
`DA_` Data Asset · `ST_` String Table · `IA_`/`IMC_` input · `ABP_` Animation Blueprint · `L_`/`Map_` niveles.

## Logs y errores
- Log del editor y del juego: `Saved/Logs/<Proyecto>.log` → buscar `Error`, `Warning`, `Ensure`, `Fatal`, `Accessed None`.
- Crash: `Saved/Crashes/<carpeta>/` → `CrashContext.runtime-xml` y el `.log`; la pila indica la función.
- `Accessed None trying to read property X` → Blueprint con una referencia nula (falta `IsValid`).

## Localización
- `Content/Localization/Game/<idioma>/Game.po` (Localization Dashboard → Export Text): texto editable.
- `.archive` / `.manifest` los genera el motor; `.locres` es binario: **no editar**.
- String Tables (`ST_`) son assets: exportar a CSV vía MCP o editor para revisarlas.

## Índice del proyecto
El índice lee el C++ de `Source/` (clases, `UFUNCTION`, `UPROPERTY`, delegados, `LOCTEXT`) y los assets de
`Content/` por prefijo. Para la clase padre y dependencias de los Blueprints, ejecutar
`exportar_desde_editor.py` dentro del editor (skill `indice-proyecto`).
